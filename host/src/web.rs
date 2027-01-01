use crate::calibration::Reference;
use crate::export;
use crate::files::{Attached, MAX_SIZE};
use crate::history::Point;
use crate::hub::{Calibrations, Hub, Labels};
use crate::journal::Records;
use crate::peaks::Peak;
use crate::protocol::{CHANNELS, Preset};
use crate::store::{Part, Run};
use axum::body::Bytes;
use axum::extract::ws::{Message, WebSocket, WebSocketUpgrade};
use axum::extract::{DefaultBodyLimit, Path, Query, Request, State};
use axum::http::{HeaderMap, StatusCode, Uri, header};
use axum::middleware::{self, Next};
use axum::response::{IntoResponse, Response};
use axum::routing::{delete as remove, get, post, put};
use axum::{Json, Router};
use serde::{Deserialize, Serialize};
use std::io;
use std::net::{IpAddr, SocketAddr, UdpSocket};
use std::ops::RangeInclusive;
use std::sync::Arc;
use std::time::Duration;
use tower_http::compression::CompressionLayer;
use tower_http::compression::predicate::{DefaultPredicate, NotForContentType, Predicate};

/// How often browsers hear from the host when nothing changes. They reconnect after a longer silence.
const IDLE: Duration = Duration::from_secs(5);

#[derive(rust_embed::RustEmbed)]
#[folder = "ui/dist"]
struct Assets;

type Shared = State<Arc<Hub>>;

struct Failure(StatusCode, String);
impl From<io::Error> for Failure {
    fn from(e: io::Error) -> Self {
        let status = match e.kind() {
            io::ErrorKind::NotFound => StatusCode::NOT_FOUND,
            io::ErrorKind::InvalidInput => StatusCode::BAD_REQUEST,
            io::ErrorKind::ResourceBusy | io::ErrorKind::AlreadyExists => StatusCode::CONFLICT,
            io::ErrorKind::NotConnected => StatusCode::SERVICE_UNAVAILABLE,
            _ => StatusCode::INTERNAL_SERVER_ERROR,
        };
        Self(status, e.to_string())
    }
}
impl IntoResponse for Failure {
    fn into_response(self) -> Response {
        (self.0, self.1).into_response()
    }
}

/// Disk and serial access must not hold up the async threads.
async fn blocking<T: Send + 'static>(
    hub: Arc<Hub>,
    f: impl FnOnce(&Hub) -> io::Result<T> + Send + 'static,
) -> Result<T, Failure> {
    let result = tokio::task::spawn_blocking(move || f(&hub)).await;
    Ok(result.map_err(io::Error::other)??)
}

pub fn router(hub: Arc<Hub>, listen: SocketAddr) -> Router {
    Router::new()
        .route("/ws", get(socket))
        .route("/api/start", post(start))
        .route("/api/stop", post(stop))
        .route("/api/info", get(info))
        .route("/api/peaks", put(set_peaks))
        .route("/api/bench", get(bench).post(log_bench))
        .route("/api/bench/{id}", remove(remove_bench))
        .route("/api/calibrations", get(calibrations))
        .route("/api/calibrations/{gain}", remove(forget_calibration))
        .route("/api/runs/{id}/calibration", put(calibrate))
        .route("/api/runs", get(runs))
        .route("/api/runs/{id}", get(run).patch(label).delete(delete))
        .route("/api/runs/{id}/history", get(history))
        .route("/api/runs/{id}/files", get(files).post(attach).layer(DefaultBodyLimit::max(MAX_SIZE)))
        .route("/api/runs/{id}/files/{file}", get(attached).delete(detach))
        .route("/api/runs/{id}/csv", get(csv))
        .route("/api/runs/{id}/spe", get(spe))
        .route("/api/runs/{id}/n42", get(n42))
        .fallback(asset)
        .layer(middleware::from_fn(same_site))
        .layer(axum::Extension(listen))
        // Font files are compressed already.
        .layer(
            CompressionLayer::new()
                .compress_when(DefaultPredicate::new().and(NotForContentType::new("font/"))),
        )
        .with_state(hub)
}

/// Stops other websites open in the same browser from reading or controlling the
/// detector, including through DNS names that point at this machine.
async fn same_site(headers: HeaderMap, request: Request, next: Next) -> Response {
    let text = |name| headers.get(name).and_then(|v: &header::HeaderValue| v.to_str().ok());
    let host = text(header::HOST).unwrap_or_default();
    let name = match host.strip_prefix('[').and_then(|h| h.split_once(']')) {
        Some((v6, _)) => v6,
        None => host.split(':').next().unwrap_or_default(),
    };
    let local = name.parse::<IpAddr>().is_ok()
        || (!name.is_empty() && !name.contains('.'))
        || name.ends_with(".local");
    let same = match headers.get(header::ORIGIN) {
        Some(origin) => origin.to_str().is_ok_and(|o| o == format!("http://{host}")),
        None => true,
    };
    if local && same {
        next.run(request).await
    } else {
        (StatusCode::FORBIDDEN, "Open this page by IP address, localhost or a .local name").into_response()
    }
}

async fn socket(upgrade: WebSocketUpgrade, State(hub): Shared) -> Response {
    upgrade.on_upgrade(move |socket| stream(socket, hub))
}

async fn stream(mut socket: WebSocket, hub: Arc<Hub>) {
    let mut live = hub.live.subscribe();
    live.mark_changed();
    loop {
        tokio::select! {
            changed = tokio::time::timeout(IDLE, live.changed()) => {
                if matches!(changed, Ok(Err(_))) { return }
                let state = live.borrow_and_update().clone();
                let Ok(text) = serde_json::to_string(&state) else { return };
                if socket.send(Message::Text(text.into())).await.is_err() { return }
            }
            // Browsers send nothing, so this only notices them leaving.
            message = socket.recv() => if !matches!(message, Some(Ok(_))) { return },
        }
    }
}

#[derive(Deserialize)]
struct Start {
    bench_after: Option<String>,
    #[serde(default)]
    name: String,
    gain: u32,
    #[serde(default)]
    preset: Preset,
    #[serde(default)]
    target: u32,
    /// How many runs. None repeats until stopped.
    repeats: Option<u32>,
}

async fn start(State(hub): Shared, Json(s): Json<Start>) -> Result<StatusCode, Failure> {
    let problem = if !s.gain.is_power_of_two() || s.gain > 128 {
        Some("Gain must be 1, 2, 4 … 128")
    } else if (s.preset == Preset::None) != (s.target == 0) {
        Some("Enter how long the run should last")
    } else if s.repeats == Some(0) || (s.preset == Preset::None && s.repeats != Some(1)) {
        Some("Only runs that end by themselves can repeat")
    } else {
        None
    };
    if let Some(text) = problem {
        return Err(Failure(StatusCode::BAD_REQUEST, text.into()));
    }
    if let Some(previous) = s.bench_after {
        if s.preset != Preset::Real || s.repeats != Some(1) || s.target > 60 || s.name.is_empty() {
            return Err(Failure(StatusCode::BAD_REQUEST, "Expected one timed bench run".into()));
        }
        blocking(hub, move |h| h.bench_start(&previous, &s.name, s.gain, s.target)).await?;
    } else {
        blocking(hub, move |h| h.start(&s.name, s.gain, s.preset, s.target, s.repeats)).await?;
    }
    Ok(StatusCode::ACCEPTED) // the next snapshots confirm it
}

async fn stop(State(hub): Shared) -> Result<StatusCode, Failure> {
    blocking(hub, |h| h.stop()).await?;
    Ok(StatusCode::ACCEPTED)
}

#[derive(Serialize)]
struct Info {
    version: &'static str,
    data: String,
    /// Address for other devices, or None when only this computer can connect.
    network: Option<String>,
}

async fn info(State(hub): Shared, axum::Extension(listen): axum::Extension<SocketAddr>) -> Json<Info> {
    let network = if listen.ip().is_loopback() {
        None
    } else if listen.ip().is_unspecified() {
        // Connecting a UDP socket sends nothing. It only selects the local address.
        UdpSocket::bind("0.0.0.0:0")
            .and_then(|s| s.connect("192.0.2.1:9").and_then(|()| s.local_addr()))
            .ok()
            .map(|a| SocketAddr::new(a.ip(), listen.port()))
    } else {
        Some(listen)
    };
    Json(Info {
        version: env!("CARGO_PKG_VERSION"),
        data: hub.store.dir.display().to_string(),
        network: network.map(|a| format!("http://{a}")),
    })
}

#[derive(Serialize)]
struct Summary {
    id: String,
    name: String,
    source: String,
    started_ms: i64,
    notes: String,
    tags: Vec<String>,
    location: String,
    sample: String,
    setup: String,
    series: Option<Part>,
    gain: u32,
    elapsed_us: u64,
    live_us: u64,
    accepted: u32,
    /// Counts in each requested channel range.
    #[serde(skip_serializing_if = "Vec::is_empty")]
    ranges: Vec<u64>,
}

#[derive(Deserialize)]
struct RunsQuery {
    #[serde(default)]
    ranges: String,
}

async fn runs(State(hub): Shared, Query(q): Query<RunsQuery>) -> Result<Json<Vec<Summary>>, Failure> {
    let ranges = parse_ranges(&q.ranges).ok_or_else(bad_ranges)?;
    let counted = !ranges.is_empty();
    let runs = blocking(hub, move |h| match counted {
        true => Ok(h.store.list()?.into_iter().map(Arc::new).collect()),
        false => h.store.summaries(),
    })
    .await?;
    let summary = |r: &Arc<Run>| Summary {
        id: r.id.clone(),
        name: r.name.clone(),
        source: r.source.clone(),
        started_ms: r.started_ms,
        notes: r.notes.clone(),
        tags: r.tags.clone(),
        location: r.location.clone(),
        sample: r.sample.clone(),
        setup: r.setup.clone(),
        series: r.series.clone(),
        gain: r.data.gain,
        elapsed_us: r.data.elapsed_us,
        live_us: r.data.live_us,
        accepted: r.data.accepted,
        ranges: ranges
            .iter()
            .map(|c| {
                let (first, last) = (usize::from(*c.start()), usize::from(*c.end()));
                r.data.bins.iter().take(last + 1).skip(first).map(|&n| u64::from(n)).sum()
            })
            .collect(),
    };
    Ok(Json(runs.iter().map(summary).collect()))
}

async fn run(State(hub): Shared, Path(id): Path<String>) -> Result<Json<Arc<Run>>, Failure> {
    Ok(Json(blocking(hub, move |h| h.find(&id)).await?))
}

async fn csv(State(hub): Shared, Path(id): Path<String>) -> Result<Response, Failure> {
    download(hub, id, "csv", "text/csv; charset=utf-8", |r| Ok(r.csv())).await
}
async fn spe(State(hub): Shared, Path(id): Path<String>) -> Result<Response, Failure> {
    download(hub, id, "spe", "text/plain; charset=utf-8", |r| Ok(export::spe(r))).await
}
async fn n42(State(hub): Shared, Path(id): Path<String>) -> Result<Response, Failure> {
    download(hub, id, "n42", "application/xml", export::n42).await
}

async fn download(
    hub: Arc<Hub>,
    id: String,
    extension: &str,
    mime: &'static str,
    write: impl FnOnce(&Run) -> io::Result<String>,
) -> Result<Response, Failure> {
    let run = blocking(hub, move |h| h.find(&id)).await?;
    let disposition = format!("attachment; filename=\"RadonMCA-{}.{extension}\"", run.id);
    let headers = [(header::CONTENT_TYPE, mime.to_owned()), (header::CONTENT_DISPOSITION, disposition)];
    Ok((headers, write(&run)?).into_response())
}

#[derive(Deserialize)]
struct HistoryQuery {
    /// Inclusive channel ranges, such as `451-529,586-676`.
    #[serde(default)]
    ranges: String,
    #[serde(default = "default_points")]
    points: usize,
}
fn default_points() -> usize {
    300
}

fn parse_ranges(text: &str) -> Option<Vec<RangeInclusive<u16>>> {
    let parse = |part: &str| {
        let (a, b) = part.split_once('-')?;
        let range = a.parse().ok()?..=b.parse().ok()?;
        (!range.is_empty() && usize::from(*range.end()) < CHANNELS).then_some(range)
    };
    let ranges: Vec<_> = text.split(',').filter(|p| !p.is_empty()).map(parse).collect::<Option<_>>()?;
    (ranges.len() <= 100).then_some(ranges)
}

fn bad_ranges() -> Failure {
    Failure(StatusCode::BAD_REQUEST, "Ranges look like 451-529,586-676".into())
}

async fn history(
    State(hub): Shared,
    Path(id): Path<String>,
    Query(q): Query<HistoryQuery>,
) -> Result<Json<Vec<Point>>, Failure> {
    let ranges = parse_ranges(&q.ranges).ok_or_else(bad_ranges)?;
    let limit = q.points.clamp(1, 2000);
    Ok(Json(blocking(hub, move |h| h.history(&id, &ranges, limit)).await?))
}

async fn label(
    State(hub): Shared,
    Path(id): Path<String>,
    Json(labels): Json<Labels>,
) -> Result<StatusCode, Failure> {
    blocking(hub, move |h| h.label(&id, labels)).await?;
    Ok(StatusCode::NO_CONTENT)
}

async fn bench(State(hub): Shared) -> Result<Json<Records>, Failure> {
    Ok(Json(blocking(hub, |h| h.bench()).await?))
}

async fn log_bench(State(hub): Shared, Json(record): Json<serde_json::Value>) -> Result<StatusCode, Failure> {
    let new = blocking(hub, move |h| h.log_bench(record)).await?;
    Ok(if new { StatusCode::CREATED } else { StatusCode::OK })
}

async fn remove_bench(State(hub): Shared, Path(id): Path<String>) -> Result<StatusCode, Failure> {
    blocking(hub, move |h| h.remove_bench(&id)).await?;
    Ok(StatusCode::NO_CONTENT)
}

async fn set_peaks(State(hub): Shared, Json(list): Json<Vec<Peak>>) -> Result<StatusCode, Failure> {
    blocking(hub, move |h| h.set_peaks(list)).await?;
    Ok(StatusCode::NO_CONTENT)
}

async fn calibrations(State(hub): Shared) -> Result<Json<Calibrations>, Failure> {
    Ok(Json(blocking(hub, |h| Ok(h.calibrations())).await?))
}

async fn forget_calibration(State(hub): Shared, Path(gain): Path<u32>) -> Result<StatusCode, Failure> {
    blocking(hub, move |h| h.forget_calibration(gain)).await?;
    Ok(StatusCode::NO_CONTENT)
}

#[derive(Deserialize)]
struct Calibrate {
    points: Vec<Reference>,
    /// Also calibrate new runs at this gain.
    #[serde(default)]
    keep: bool,
}

async fn calibrate(
    State(hub): Shared,
    Path(id): Path<String>,
    Json(c): Json<Calibrate>,
) -> Result<StatusCode, Failure> {
    blocking(hub, move |h| h.calibrate(&id, c.points, c.keep)).await?;
    Ok(StatusCode::NO_CONTENT)
}

async fn delete(State(hub): Shared, Path(id): Path<String>) -> Result<StatusCode, Failure> {
    blocking(hub, move |h| h.delete(&id)).await?;
    Ok(StatusCode::NO_CONTENT)
}

async fn files(State(hub): Shared, Path(id): Path<String>) -> Result<Json<Vec<Attached>>, Failure> {
    Ok(Json(blocking(hub, move |h| h.files(&id)).await?))
}

#[derive(Deserialize)]
struct Named {
    name: String,
}

async fn attach(
    State(hub): Shared,
    Path(id): Path<String>,
    Query(q): Query<Named>,
    contents: Bytes,
) -> Result<StatusCode, Failure> {
    if contents.is_empty() {
        return Err(Failure(StatusCode::BAD_REQUEST, "This file is empty".into()));
    }
    blocking(hub, move |h| h.attach(&id, &q.name, &contents)).await?;
    Ok(StatusCode::CREATED)
}

async fn attached(State(hub): Shared, Path((id, file)): Path<(String, String)>) -> Result<Response, Failure> {
    let mime = mime_guess::from_path(&file).first_or_octet_stream();
    // Anything else could run as a page with full access to the detector.
    let photo = ["image/jpeg", "image/png", "image/webp", "image/gif"].contains(&mime.essence_str());
    let (mime, show) =
        if photo { (mime.to_string(), "inline") } else { ("application/octet-stream".into(), "attachment") };
    let contents = blocking(hub, move |h| h.attached(&id, &file)).await?;
    let headers = [
        (header::CONTENT_TYPE, mime),
        (header::CONTENT_DISPOSITION, show.to_owned()),
        (header::X_CONTENT_TYPE_OPTIONS, "nosniff".to_owned()),
        // A file never changes under its name.
        (header::CACHE_CONTROL, "private, max-age=31536000, immutable".to_owned()),
    ];
    Ok((headers, contents).into_response())
}

async fn detach(State(hub): Shared, Path((id, file)): Path<(String, String)>) -> Result<StatusCode, Failure> {
    blocking(hub, move |h| h.detach(&id, &file)).await?;
    Ok(StatusCode::NO_CONTENT)
}

async fn asset(uri: Uri) -> Response {
    let path = match uri.path().trim_start_matches('/') {
        "" => "index.html",
        p => p,
    };
    let Some(file) = Assets::get(path) else {
        return StatusCode::NOT_FOUND.into_response();
    };
    // Vite puts a content hash in every name under assets/.
    let cache = if path.starts_with("assets/") { "max-age=31536000, immutable" } else { "no-cache" };
    let mime = mime_guess::from_path(path).first_or_octet_stream().to_string();
    let headers = [(header::CONTENT_TYPE, mime), (header::CACHE_CONTROL, cache.to_owned())];
    (headers, file.data).into_response()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::hub::tests::Fixture;
    use crate::protocol::tests::snapshot;
    use axum::body::{Body, to_bytes};
    use std::sync::Mutex;
    use tower::ServiceExt;

    async fn send(
        hub: &Arc<Hub>,
        method: &str,
        path: &str,
        host: &str,
        origin: &str,
        body: &str,
    ) -> (u16, String) {
        let mut request = Request::builder()
            .method(method)
            .uri(path)
            .header("host", host)
            .header("content-type", "application/json");
        if !origin.is_empty() {
            request = request.header("origin", origin);
        }
        let request = request.body(Body::from(body.to_owned())).unwrap();
        let response = router(hub.clone(), ([127, 0, 0, 1], 80).into()).oneshot(request).await.unwrap();
        let status = response.status().as_u16();
        let body = to_bytes(response.into_body(), usize::MAX).await.unwrap();
        (status, String::from_utf8(body.to_vec()).unwrap())
    }

    #[derive(Clone, Default)]
    struct Port(Arc<Mutex<Vec<u8>>>);
    impl io::Write for Port {
        fn write(&mut self, b: &[u8]) -> io::Result<usize> {
            self.0.lock().unwrap().write(b)
        }
        fn flush(&mut self) -> io::Result<()> {
            Ok(())
        }
    }

    #[tokio::test]
    async fn commands_reach_the_device() {
        let f = Fixture::new();
        let start = r#"{"gain":64,"repeats":1}"#;
        assert_eq!(send(&f.0, "POST", "/api/start", "localhost", "", start).await.0, 503);
        let port = Port::default();
        *f.0.writer.lock().unwrap() = Some(Box::new(port.clone()));
        for (body, status) in [
            (start, 202),
            (r#"{"gain":2,"preset":"live","target":3600,"repeats":null}"#, 202),
            (r#"{"gain":3,"repeats":1}"#, 400),
            (r#"{"gain":0,"repeats":1}"#, 400),
            (r#"{"gain":256,"repeats":1}"#, 400),
            (r#"{"gain":1,"repeats":2}"#, 400),
            (r#"{"gain":1,"preset":"counts","repeats":1}"#, 400),
            (r#"{"gain":1,"preset":"counts","target":9,"repeats":0}"#, 400),
        ] {
            assert_eq!(send(&f.0, "POST", "/api/start", "localhost", "", body).await.0, status, "{body}");
        }
        assert_eq!(send(&f.0, "POST", "/api/stop", "localhost", "", "").await.0, 202);
        assert_eq!(*port.0.lock().unwrap(), b"start 64\nstart 2 live 3600\nstop\n");
        assert!(f.0.live.borrow().series.is_none());
    }

    #[tokio::test]
    async fn only_local_pages_are_served() {
        let f = Fixture::new();
        for (host, origin, status) in [
            ("localhost:8080", "", 200),
            ("192.168.1.20:8080", "http://192.168.1.20:8080", 200),
            ("[::1]:8080", "", 200),
            ("radon.local:8080", "http://radon.local:8080", 200),
            ("localhost:8080", "https://example.com", 403),
            ("example.com:8080", "http://example.com:8080", 403),
            ("", "", 403),
        ] {
            assert_eq!(send(&f.0, "GET", "/api/runs", host, origin, "").await.0, status, "{host} {origin}");
        }
    }

    #[tokio::test]
    async fn peaks_can_be_set() {
        let f = Fixture::new();
        let put = async |body| send(&f.0, "PUT", "/api/peaks", "localhost", "", body).await.0;
        assert_eq!(put(r#"[{"number":1,"first":451,"last":529}]"#).await, 204);
        assert_eq!(put(r#"[{"number":1,"first":2,"last":529}]"#).await, 400);
        let live = serde_json::to_string(&*f.0.live.borrow()).unwrap();
        let peaks = r#""peaks":{"revision":1,"list":[{"number":1,"first":451,"last":529}]}"#;
        assert!(live.contains(peaks), "{live}");
    }

    #[tokio::test]
    async fn the_bench_journal_is_shared() {
        use crate::journal::tests::{pulse, reading};
        let f = Fixture::new();
        let post = async |body: serde_json::Value| {
            send(&f.0, "POST", "/api/bench", "localhost", "", &body.to_string()).await.0
        };
        assert_eq!(post(pulse("0a-1", "A")).await, 201);
        assert_eq!(post(pulse("0a-1", "A")).await, 200);
        assert_eq!(post(pulse("0a-1", "B")).await, 409);
        assert_eq!(post(reading(3.3)).await, 201);
        assert_eq!(post(serde_json::json!({"rig": "A"})).await, 400);
        assert_eq!(f.0.live.borrow().bench, 2, "only real changes are announced");
        let (_, list) = send(&f.0, "GET", "/api/bench", "localhost", "", "").await;
        assert!(list.contains(r#""id":"pulse-0a-1""#) && list.contains(r#""damaged":[]"#), "{list}");
        assert_eq!(send(&f.0, "DELETE", "/api/bench/pulse-0a-1", "localhost", "", "").await.0, 204);
        assert_eq!(send(&f.0, "DELETE", "/api/bench/pulse-0a-1", "localhost", "", "").await.0, 404);
        assert_eq!(f.0.live.borrow().bench, 3);
    }

    #[tokio::test]
    async fn files_belong_to_a_run() {
        let f = Fixture::new();
        f.0.snapshot(snapshot(1, 1, 1, 4), "Pico");
        let path = "/api/runs/00000001-1/files";
        let ask =
            async |method, path: &str, body: &str| send(&f.0, method, path, "localhost", "", body).await;
        assert_eq!(ask("GET", path, "").await, (200, "[]".into()));
        for name in ["a%20b.jpg", "a%20b.jpg", "..%2F..%2Fx.html"] {
            assert_eq!(ask("POST", &format!("{path}?name={name}"), "photo").await.0, 201);
        }
        assert_eq!(ask("POST", &format!("{path}?name=a"), "").await.0, 400);
        assert_eq!(ask("POST", &format!("{path}?name=a"), &"x".repeat(MAX_SIZE + 1)).await.0, 413);
        assert_eq!(ask("POST", "/api/runs/00000001-9/files?name=a", "x").await.0, 404);
        let list = f.0.files("00000001-1").unwrap();
        let names: Vec<_> = list.iter().map(|f| (f.name.as_str(), f.size)).collect();
        assert_eq!(names, [("a b.jpg", 5), ("a b.jpg", 5), ("_.._x.html", 5)]);
        assert_eq!(f.0.live.borrow().files, 3, "other browsers are told");

        let get = async |id: &str| {
            let uri = format!("{path}/{}", id.replace(' ', "%20"));
            let request =
                Request::builder().uri(uri).header("host", "localhost").body(Body::empty()).unwrap();
            router(f.0.clone(), ([127, 0, 0, 1], 80).into()).oneshot(request).await.unwrap()
        };
        let (photo, page) = (get(&list[0].id).await, get(&list[2].id).await);
        assert_eq!(
            (&photo.headers()["content-type"], &photo.headers()["content-disposition"]),
            (&"image/jpeg".parse().unwrap(), &"inline".parse().unwrap())
        );
        assert_eq!(
            (&page.headers()["content-type"], &page.headers()["content-disposition"]),
            (&"application/octet-stream".parse().unwrap(), &"attachment".parse().unwrap())
        );
        for outside in ["..%2F..%2F00000001-1.json", "..", "%2Fetc%2Fpasswd"] {
            assert_eq!(get(outside).await.status(), 404, "{outside}");
        }
        assert_eq!(ask("GET", "/api/runs/..%2Fbench/files", "").await.0, 404);

        let one = format!("{path}/{}", list[1].id.replace(' ', "%20"));
        assert_eq!(ask("DELETE", &one, "").await.0, 204);
        assert_eq!(ask("DELETE", &one, "").await.0, 404);
        assert_eq!(f.0.store.summaries().unwrap().len(), 1, "files are never listed as runs");
        // They go with the run.
        f.0.snapshot(snapshot(1, 2, 2, 6), "Pico");
        assert_eq!(ask("DELETE", "/api/runs/00000001-1", "").await.0, 204);
        assert!(!f.0.store.dir.join("files/00000001-1").exists());
        assert_eq!(
            std::fs::read_dir(f.0.store.dir.join("files")).unwrap().count(),
            0,
            "nothing is left behind"
        );
    }

    #[tokio::test]
    async fn runs_can_be_managed() {
        let f = Fixture::new();
        f.0.snapshot(snapshot(1, 1, 1, 4), "Pico");
        f.0.snapshot(snapshot(1, 2, 2, 6), "Pico");
        let (_, list) = send(&f.0, "GET", "/api/runs", "localhost", "", "").await;
        assert!(list.contains("00000001-1") && list.contains("00000001-2") && !list.contains("bins"));
        let (_, list) = send(&f.0, "GET", "/api/runs?ranges=490-490,0-489", "localhost", "", "").await;
        assert!(list.contains(r#""ranges":[6,0]"#) && list.contains(r#""ranges":[4,0]"#), "{list}");
        assert_eq!(send(&f.0, "GET", "/api/runs?ranges=5-1024", "localhost", "", "").await.0, 400);
        let path = "/api/runs/00000001-1";
        let rename = r#"{"name":" Basement "}"#;
        assert_eq!(send(&f.0, "PATCH", path, "localhost", "", rename).await.0, 204);
        assert!(send(&f.0, "GET", path, "localhost", "", "").await.1.contains(r#""name":"Basement""#));
        let (_, csv) = send(&f.0, "GET", "/api/runs/00000001-1/csv", "localhost", "", "").await;
        let counts: Vec<u32> =
            csv.split_once("\n\n").unwrap().1.lines().map(|l| l.parse().unwrap()).collect();
        assert_eq!((counts.len(), counts[490]), (1024, 4));
        assert_eq!(send(&f.0, "GET", &format!("{path}/n42"), "localhost", "", "").await.0, 400);
        let put = async |body| send(&f.0, "PUT", &format!("{path}/calibration"), "localhost", "", body).await;
        assert_eq!(put(r#"{"points":[{"channel":490,"energy_kev":-1}]}"#).await.0, 400);
        assert_eq!(put(r#"{"points":[{"channel":500,"energy_kev":6000}],"keep":true}"#).await.0, 204);
        let (_, csv) = send(&f.0, "GET", &format!("{path}/csv"), "localhost", "", "").await;
        assert!(csv.contains("\nEnergy per channel (keV): 12.000000\n\n0\n"), "{csv}");
        let tricky = r#"{"name":"$DATA: <A&B>","notes":"$DATA:\nsecond\u0001 line","location":"Porto <2>","sample":"Water\n$DATA:"}"#;
        assert_eq!(send(&f.0, "PATCH", path, "localhost", "", tricky).await.0, 204);
        let (_, spe) = send(&f.0, "GET", &format!("{path}/spe"), "localhost", "", "").await;
        assert_eq!(spe.matches("\r\n$DATA:\r\n0 1023\r\n       0\r\n").count(), 1, "{spe}");
        assert_eq!(spe.lines().filter(|l| l.starts_with("$DATA")).count(), 1);
        assert!(spe.contains("\r\n$ENER_FIT:\r\n0.000000 12.000000\r\n"), "{spe}");
        let (_, n42) = send(&f.0, "GET", &format!("{path}/n42"), "localhost", "", "").await;
        assert!(n42.contains("<Remark>$DATA: &lt;A&amp;B&gt;</Remark>"), "{n42}");
        assert!(n42.contains("<Remark>Notes: second line</Remark>"), "{n42}");
        assert!(n42.contains("<Remark>Location: Porto &lt;2&gt;</Remark>"), "{n42}");
        assert!(n42.contains("<Remark>Sample: Water $DATA:</Remark>") && !n42.contains("Detector setup"));
        let (_, list) = send(&f.0, "GET", "/api/runs", "localhost", "", "").await;
        assert!(list.contains(r#""location":"Porto <2>","sample":"Water $DATA:","setup":"""#), "{list}");
        assert!(n42.contains("<CoefficientValues>0.000000 12.000000 0</CoefficientValues>"));
        let (_, list) = send(&f.0, "GET", "/api/calibrations", "localhost", "", "").await;
        assert!(list.starts_with(r#"{"1":{"#), "{list}");
        assert_eq!(send(&f.0, "DELETE", "/api/calibrations/1", "localhost", "", "").await.0, 204);
        assert_eq!(send(&f.0, "DELETE", "/api/runs/00000001-2", "localhost", "", "").await.0, 409);
        assert_eq!(send(&f.0, "DELETE", path, "localhost", "", "").await.0, 204);
        assert_eq!(send(&f.0, "GET", path, "localhost", "", "").await.0, 404);
    }
}
