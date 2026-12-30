mod calibration;
mod device;
mod export;
mod history;
mod hub;
mod peaks;
mod protocol;
mod series;
mod store;
mod web;

use clap::Parser;
use std::error::Error;
use std::net::SocketAddr;
use std::path::PathBuf;
use std::sync::Arc;

/// `eprintln!` panics when the log cannot be written, such as on a full disk. That must not end a recording.
fn log(message: std::fmt::Arguments) {
    use std::io::Write;
    let _ = writeln!(std::io::stderr(), "{message}");
}

/// Records radon detector runs and serves the live spectrum to a browser.
#[derive(Parser)]
#[command(version)]
struct Args {
    /// Serial port of the detector. By default the first Pico found on USB.
    #[arg(long, conflicts_with = "simulator")]
    port: Option<String>,
    /// Use this simulator program instead of a detector.
    #[arg(long, value_name = "PATH")]
    simulator: Option<PathBuf>,
    #[arg(long, default_value_t = 1.0, requires = "simulator")]
    speed: f64,
    /// Use 0.0.0.0:8472 to let phones and other computers on the network connect.
    #[arg(long, default_value = "127.0.0.1:8472")]
    listen: SocketAddr,
    /// Where runs are saved.
    #[arg(long, value_name = "DIR")]
    data: Option<PathBuf>,
}

fn default_data() -> Option<PathBuf> {
    let var = |name| std::env::var_os(name).filter(|v| !v.is_empty()).map(PathBuf::from);
    if cfg!(windows) {
        return Some(var("LOCALAPPDATA")?.join("RadonMCA"));
    }
    if cfg!(target_os = "macos") {
        return Some(var("HOME")?.join("Library/Application Support/RadonMCA"));
    }
    Some(var("XDG_DATA_HOME").or_else(|| Some(var("HOME")?.join(".local/share")))?.join("radonmca"))
}

async fn shutdown() {
    #[cfg(unix)]
    {
        use tokio::signal::unix::{SignalKind, signal};
        if let Ok(mut terminate) = signal(SignalKind::terminate()) {
            tokio::select! {
                _ = tokio::signal::ctrl_c() => {}
                _ = terminate.recv() => {}
            }
            return;
        }
    }
    let _ = tokio::signal::ctrl_c().await;
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn Error>> {
    let args = Args::parse();
    let data = args.data.or_else(default_data).ok_or("No home directory. Use --data")?;
    let store = store::Store::open(data.clone()).map_err(|e| format!("{}: {e}", data.display()))?;
    let hub = Arc::new(hub::Hub::new(store));
    let listener =
        tokio::net::TcpListener::bind(args.listen).await.map_err(|e| format!("{}: {e}", args.listen))?;
    let address = listener.local_addr()?;
    log(format_args!("Runs are saved in {}", data.display()));
    log(format_args!("Open http://localhost:{}", address.port()));
    if !args.listen.ip().is_loopback() {
        log(format_args!("Anyone on this network can view and control the detector."));
    }
    let source = match args.simulator {
        Some(path) => device::Source::Simulator { path, speed: args.speed },
        None => device::Source::Serial(args.port),
    };
    let shared = hub.clone();
    std::thread::spawn(move || device::run(shared, source));
    tokio::select! {
        result = async { axum::serve(listener, web::router(hub.clone(), address)).await } => result?,
        () = shutdown() => {}
    }
    hub.save_current();
    Ok(())
}
