use crate::calibration::{Calibration, Reference};
use crate::files::{Attached, Files};
use crate::history::{self, Point, Tracker};
use crate::journal::{Journal, Records};
use crate::peaks::{self, Peak, Peaks};
use crate::protocol::{Preset, Snapshot};
use crate::series::{Series, Step};
use crate::store::{Part, Run, Store};
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::collections::BTreeMap;
use std::io::{self, Write};
use std::ops::RangeInclusive;
use std::sync::{Arc, Mutex};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};
use tokio::sync::watch;

const SAVE_EVERY: Duration = Duration::from_secs(10);

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Link {
    #[default]
    Disconnected,
    /// The port is open but no snapshot has arrived recently.
    Waiting,
    /// Data arrives, but it is not this protocol.
    Incompatible,
    Receiving,
}

/// Everything a browser needs to draw the live view.
#[derive(Clone, Default, Serialize)]
pub struct Live {
    pub link: Link,
    pub storage_error: Option<String>,
    pub run: Option<Arc<Run>>,
    pub series: Option<Series>,
    /// None until someone changes the peaks for the first time.
    pub peaks: Option<Peaks>,
    /// Goes up whenever the bench journal changes, so browsers know when to read it again.
    pub bench: u64,
    /// The same for the files attached to runs.
    pub files: u64,
}

/// Changes to a run's labels. Missing fields stay as they are.
#[derive(Default, Deserialize)]
pub struct Labels {
    name: Option<String>,
    notes: Option<String>,
    tags: Option<Vec<String>>,
    location: Option<String>,
    sample: Option<String>,
    setup: Option<String>,
}

impl Labels {
    fn apply(self, run: &mut Run) {
        let clean = |s: String, n: usize| s.trim().chars().take(n).collect::<String>();
        if let Some(name) = self.name {
            run.name = clean(name, 100);
        }
        if let Some(notes) = self.notes {
            run.notes = clean(notes, 10_000);
        }
        for (field, text) in
            [(&mut run.location, self.location), (&mut run.sample, self.sample), (&mut run.setup, self.setup)]
        {
            if let Some(text) = text {
                // One line, because exports give each a line of its own.
                *field = clean(text.replace(char::is_control, " "), 200);
            }
        }
        if let Some(tags) = self.tags {
            run.tags.clear();
            for tag in tags.into_iter().map(|t| clean(t, 30)).take(20) {
                if !tag.is_empty() && !run.tags.contains(&tag) {
                    run.tags.push(tag);
                }
            }
        }
    }
}

// Single-shot bench commands must never replay on reconnect or host restart.
struct PendingBench {
    id: String,
    name: String,
    gain: u32,
    seconds: u32,
    sent: Instant,
}

#[derive(Default)]
struct Recording {
    bench: Option<PendingBench>,
    saved: Option<Instant>,
    tracker: Tracker,
    series: Option<Series>,
    calibrations: Calibrations,
}

/// The calibration that new runs receive, by gain.
pub type Calibrations = BTreeMap<u32, Calibration>;

/// Joins the device thread, storage and web clients.
pub struct Hub {
    pub store: Store,
    pub live: watch::Sender<Live>,
    pub writer: Mutex<Option<Box<dyn Write + Send>>>,
    journal: Mutex<Journal>,
    files: Files,
    recording: Mutex<Recording>, // also serializes changes to the current run
}

impl Hub {
    pub fn new(store: Store) -> io::Result<Self> {
        let series: Option<Series> = store.load_state("series").flatten();
        let calibrations = store.load_state("calibrations").unwrap_or_default();
        let peaks = store.load_state("peaks").filter(|p: &Peaks| peaks::valid(&p.list));
        Ok(Self {
            files: Files(store.dir.join("files")),
            journal: Mutex::new(Journal::open(&store.dir)?),
            store,
            live: watch::Sender::new(Live { series: series.clone(), peaks, ..Live::default() }),
            writer: Mutex::new(None),
            recording: Mutex::new(Recording { series, calibrations, ..Recording::default() }),
        })
    }

    pub fn set_link(&self, link: Link) {
        self.live.send_if_modified(|l| std::mem::replace(&mut l.link, link) != link);
    }

    pub fn current(&self) -> Option<Arc<Run>> {
        self.live.borrow().run.clone()
    }

    fn report(&self, result: io::Result<()>) {
        let error = result.err().map(|e| e.to_string());
        self.live.send_if_modified(|l| {
            let changed = l.storage_error != error;
            if let Some(e) = error.as_ref().filter(|_| changed) {
                crate::log(format_args!("Could not save: {e}"));
            }
            l.storage_error = error;
            changed
        });
    }

    /// Returns whether nothing is left to save.
    fn save(&self, run: &Run) -> bool {
        if run.data.accepted == 0 {
            return true; // an empty run is not worth keeping
        }
        let result = self.store.save(run);
        let saved = result.is_ok();
        self.report(result);
        saved
    }

    pub fn snapshot(&self, data: Snapshot, source: &str) {
        let mut recording = self.recording.lock().unwrap();
        // Boot and run numbers come from the device, so a run keeps its identity
        // when this program or the connection restarts.
        let id = format!("{:08x}-{}", data.boot, data.run);
        let previous = self.current();
        let same = previous.as_ref().filter(|p| p.id == id);
        if same.is_some_and(|p| data.seq <= p.data.seq) {
            return;
        }
        let stopped = same.is_none_or(|p| p.data.running) && !data.running;
        let step = recording.series.as_mut().map_or(Step::Nothing, |s| s.advance(&id, &data));
        let mut run = match same {
            Some(p) => Run { data, ..(**p).clone() },
            None => {
                if let Some(p) = &previous {
                    self.save(p);
                }
                recording.saved = None;
                recording.tracker = self.store.resume_history(&id).map(|h| h.end()).unwrap_or_default();
                match self.store.load(&id) {
                    Ok(stored) => Run { data, ..stored },
                    Err(e) => {
                        if e.kind() != io::ErrorKind::NotFound {
                            crate::log(format_args!("Setting aside {id}: {e}"));
                            let _ = self.store.set_aside(&id);
                        }
                        Run {
                            name: String::new(),
                            notes: String::new(),
                            tags: Vec::new(),
                            location: String::new(),
                            sample: String::new(),
                            setup: String::new(),
                            series: None,
                            calibration: recording.calibrations.get(&data.gain).cloned(),
                            source: String::new(),
                            started_ms: now_ms() - (data.elapsed_us / 1000) as i64,
                            id,
                            data,
                        }
                    }
                }
            }
        };
        run.source = source.into();
        if same.is_none()
            && let Some(b) = recording.bench.take()
            && b.id == run.id
            && b.gain == run.data.gain
            && run.data.preset == Preset::Real
            && b.seconds == run.data.target
            && b.sent.elapsed() < Duration::from_secs(8)
        {
            run.name = b.name;
        }
        if let (Step::Begun, Some(s)) = (&step, &recording.series) {
            run.name = s.name.clone();
            run.series =
                (s.total != Some(1)).then(|| Part { id: s.id.clone(), index: s.index, total: s.total });
            // Later runs of a series keep what was filled in for earlier ones.
            let sibling = |p: &&Arc<Run>| p.series.as_ref().is_some_and(|q| q.id == s.id);
            if let Some(p) = previous.as_ref().filter(sibling) {
                run.tags = p.tags.clone();
                run.location = p.location.clone();
                run.sample = p.sample.clone();
                run.setup = p.setup.clone();
            }
        }
        let run = Arc::new(run);
        self.live.send_modify(|l| {
            l.link = Link::Receiving;
            l.run = Some(run.clone());
        });

        let slice = recording.tracker.due(&run.data).filter(|_| run.data.accepted > 0);
        let due = recording.saved.is_none_or(|t| run.data.running && t.elapsed() >= SAVE_EVERY);
        if run.data.accepted > 0 && (due || stopped || slice.is_some() || step == Step::Begun) {
            // After a failure the next snapshot tries again, even when the run has stopped.
            recording.saved = self.save(&run).then(Instant::now);
        }
        // Totals first: a history must never be ahead of them.
        if let Some(slice) = slice.filter(|_| recording.saved.is_some()) {
            let result = self.store.append_history(&run.id, &slice);
            if result.is_ok() {
                recording.tracker.advance(&slice);
            }
            self.report(result);
        }

        match step {
            Step::Nothing => return,
            Step::Send => {
                if let Some(s) = &mut recording.series {
                    // A failure means the device is gone. The series waits for it.
                    let _ = self.command(&s.command());
                    s.sent();
                }
            }
            Step::Begun if run.data.preset != Preset::None => {}
            Step::Begun | Step::Finished => recording.series = None,
        }
        self.share_series(&recording);
    }

    fn share_series(&self, recording: &Recording) {
        self.report(self.store.save_state("series", &recording.series));
        self.live.send_modify(|l| l.series = recording.series.clone());
    }

    // Compare and start under the snapshot lock so a stale tab cannot replace another run.
    pub fn bench_start(&self, previous: &str, name: &str, gain: u32, seconds: u32) -> io::Result<()> {
        let mut recording = self.recording.lock().unwrap();
        let run = self.current().ok_or(io::ErrorKind::NotConnected)?;
        if previous != run.id
            || run.data.running
            || recording.series.is_some()
            || self.live.borrow().link != Link::Receiving
            || recording.bench.as_ref().is_some_and(|b| b.sent.elapsed() < Duration::from_secs(8))
        {
            return Err(io::Error::new(
                io::ErrorKind::ResourceBusy,
                "Detector changed or busy. Check the current run.",
            ));
        }
        self.command(&format!("start {gain} real {seconds}"))?;
        recording.bench = Some(PendingBench {
            id: format!("{:08x}-{}", run.data.boot, run.data.run.wrapping_add(1)),
            name: name.chars().take(100).collect(),
            gain,
            seconds,
            sent: Instant::now(),
        });
        Ok(())
    }

    pub fn start(
        &self,
        name: &str,
        gain: u32,
        preset: Preset,
        target: u32,
        total: Option<u32>,
    ) -> io::Result<()> {
        let mut recording = self.recording.lock().unwrap();
        recording.bench = None;
        let previous = self.current().map(|r| r.id.clone());
        let name = name.trim().chars().take(100).collect();
        let mut series = Series::new(format!("{:x}", now_ms()), name, gain, preset, target, total, previous);
        self.command(&series.command())?;
        series.sent();
        recording.series = Some(series);
        self.share_series(&recording);
        Ok(())
    }

    /// Also ends a series that is waiting for a disconnected detector.
    pub fn stop(&self) -> io::Result<()> {
        let mut recording = self.recording.lock().unwrap();
        recording.bench = None;
        let waiting = recording.series.take().is_some();
        self.share_series(&recording);
        self.command("stop").or_else(|e| if waiting { Ok(()) } else { Err(e) })
    }

    /// Prefers memory, which can be a few seconds ahead of the disk.
    pub fn find(&self, id: &str) -> io::Result<Arc<Run>> {
        match self.current().filter(|r| r.id == id) {
            Some(run) => Ok(run),
            None => self.store.load(id).map(Arc::new),
        }
    }

    pub fn history(&self, id: &str, ranges: &[RangeInclusive<u16>], limit: usize) -> io::Result<Vec<Point>> {
        // Slices first, so the totals read next always include them.
        let history = self.store.history(id)?;
        Ok(history::points(&history, &*self.find(id)?, ranges, limit))
    }

    pub fn save_current(&self) {
        let _guard = self.recording.lock().unwrap();
        if let Some(run) = self.current() {
            self.save(&run);
        }
    }

    pub fn label(&self, id: &str, labels: Labels) -> io::Result<()> {
        let _guard = self.recording.lock().unwrap();
        self.change(id, |run| labels.apply(run))
    }

    pub fn bench(&self) -> io::Result<Records> {
        self.journal.lock().unwrap().list()
    }

    /// Returns whether the record is new.
    pub fn log_bench(&self, record: Value) -> io::Result<bool> {
        let journal = self.journal.lock().unwrap();
        let new = journal.add(record)?;
        if new {
            self.live.send_modify(|l| l.bench += 1);
        }
        Ok(new)
    }

    pub fn remove_bench(&self, id: &str) -> io::Result<()> {
        let journal = self.journal.lock().unwrap();
        journal.remove(id)?;
        self.live.send_modify(|l| l.bench += 1);
        Ok(())
    }

    pub fn set_peaks(&self, list: Vec<Peak>) -> io::Result<()> {
        if !peaks::valid(&list) {
            return Err(io::Error::new(io::ErrorKind::InvalidInput, "These peaks are not valid"));
        }
        let _guard = self.recording.lock().unwrap();
        let revision = self.live.borrow().peaks.as_ref().map_or(1, |p| p.revision + 1);
        let peaks = Peaks { revision, list };
        self.store.save_state("peaks", &peaks)?;
        self.live.send_modify(|l| l.peaks = Some(peaks));
        Ok(())
    }

    pub fn calibrations(&self) -> Calibrations {
        self.recording.lock().unwrap().calibrations.clone()
    }

    /// Calibrates one run, or removes its calibration when there are no points.
    /// With `keep`, new runs at the same gain are calibrated the same way.
    pub fn calibrate(&self, id: &str, points: Vec<Reference>, keep: bool) -> io::Result<()> {
        let mut recording = self.recording.lock().unwrap();
        let invalid =
            |e: crate::calibration::Invalid| io::Error::new(io::ErrorKind::InvalidInput, e.to_string());
        let calibration = match points.is_empty() {
            true => None,
            false => Some(Calibration::fit(points, now_ms()).map_err(invalid)?),
        };
        let gain = self.find(id)?.data.gain;
        self.change(id, |run| run.calibration = calibration.clone())?;
        if let Some(c) = calibration.filter(|_| keep) {
            let mut next = recording.calibrations.clone();
            next.insert(gain, c);
            self.store.save_state("calibrations", &next)?;
            recording.calibrations = next;
        }
        Ok(())
    }

    /// Runs that already have this calibration keep it.
    pub fn forget_calibration(&self, gain: u32) -> io::Result<()> {
        let mut recording = self.recording.lock().unwrap();
        let mut next = recording.calibrations.clone();
        next.remove(&gain).ok_or(io::ErrorKind::NotFound)?;
        self.store.save_state("calibrations", &next)?;
        recording.calibrations = next;
        Ok(())
    }

    /// The caller holds the recording lock.
    fn change(&self, id: &str, f: impl FnOnce(&mut Run)) -> io::Result<()> {
        let mut run = (*self.find(id)?).clone();
        f(&mut run);
        self.store.save(&run)?;
        if self.current().is_some_and(|r| r.id == id) {
            self.live.send_modify(|l| l.run = Some(Arc::new(run)));
        }
        Ok(())
    }

    /// The current run would be written again within seconds, so it cannot be deleted.
    pub fn delete(&self, id: &str) -> io::Result<()> {
        let _guard = self.recording.lock().unwrap();
        if self.current().is_some_and(|r| r.id == id) {
            return Err(io::ErrorKind::ResourceBusy.into());
        }
        self.store.delete(id)?;
        self.files.remove_all(id)
    }

    pub fn files(&self, run: &str) -> io::Result<Vec<Attached>> {
        self.store.path(run)?; // rejects ids that are not file names
        self.files.list(run)
    }

    pub fn attach(&self, run: &str, name: &str, contents: &[u8]) -> io::Result<()> {
        self.find(run)?;
        let received = self.files.receive(now_ms(), contents)?;
        // Writing a large file must not hold up the detector, but the run could be deleted meanwhile.
        let _guard = self.recording.lock().unwrap();
        let result = self.find(run).and_then(|_| self.files.attach(run, now_ms(), name, &received));
        match result {
            Ok(()) => self.live.send_modify(|l| l.files += 1),
            Err(_) => drop(std::fs::remove_file(&received)),
        }
        result
    }

    pub fn attached(&self, run: &str, id: &str) -> io::Result<Vec<u8>> {
        self.store.path(run)?;
        std::fs::read(self.files.path(run, id)?)
    }

    pub fn detach(&self, run: &str, id: &str) -> io::Result<()> {
        self.store.path(run)?;
        std::fs::remove_file(self.files.path(run, id)?)?;
        self.live.send_modify(|l| l.files += 1);
        Ok(())
    }

    fn command(&self, text: &str) -> io::Result<()> {
        let mut writer = self.writer.lock().unwrap();
        let w = writer.as_mut().ok_or(io::ErrorKind::NotConnected)?;
        w.write_all(format!("{text}\n").as_bytes())?;
        w.flush()
    }
}

fn now_ms() -> i64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |d| d.as_millis() as i64)
}

#[cfg(test)]
pub mod tests {
    use super::*;
    use crate::protocol::tests::snapshot;
    use std::sync::atomic::{AtomicU32, Ordering};

    /// A hub in a fresh directory that is removed afterwards.
    pub struct Fixture(pub Arc<Hub>, std::path::PathBuf);
    impl Fixture {
        pub fn new() -> Self {
            static NEXT: AtomicU32 = AtomicU32::new(0);
            let n = NEXT.fetch_add(1, Ordering::Relaxed);
            let dir = std::env::temp_dir().join(format!("radon-host-{}-{n}", std::process::id()));
            Self(Arc::new(Hub::new(Store::open(dir.clone()).unwrap()).unwrap()), dir)
        }
    }
    impl Drop for Fixture {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.1);
        }
    }

    fn name(name: &str) -> Labels {
        Labels { name: Some(name.into()), ..Labels::default() }
    }

    #[test]
    fn history_adds_up_to_the_run() {
        let f = Fixture::new();
        for minute in 0..=5 {
            // Two counts every ten seconds, plus a final partial minute.
            for seq in [minute * 60 + 10, minute * 60 + 30] {
                f.0.snapshot(snapshot(9, 1, seq, seq / 5), "Pico");
            }
        }
        let id = "00000009-1";
        assert_eq!(f.0.store.history(id).unwrap().slices.len(), 5);
        let check = |hub: &Hub, limit, expected| {
            let points = hub.history(id, &[480..=500, 501..=600], limit).unwrap();
            assert_eq!(points.len(), expected);
            assert_eq!(points.iter().map(|p| p.total).sum::<u64>(), 66);
            assert_eq!(points.iter().map(|p| p.ranges[0]).sum::<u64>(), 66);
            assert!(points.iter().all(|p| p.ranges[1] == 0));
            assert_eq!(points.iter().map(|p| p.live_us).sum::<u64>(), 330 * 999_000);
            assert!(points.windows(2).all(|w| w[0].end_us == w[1].start_us));
        };
        check(&f.0, 100, 5);
        check(&f.0, 2, 2);

        // A torn line from a power cut is dropped, and its counts move to the next slice.
        let path = f.1.join(format!("{id}.history"));
        let bytes = std::fs::read(&path).unwrap();
        std::fs::write(&path, &bytes[..bytes.len() - 7]).unwrap();
        let again = Hub::new(Store::open(f.1.clone()).unwrap()).unwrap();
        again.snapshot(snapshot(9, 1, 330, 66), "Pico");
        check(&again, 100, 5);
        assert_eq!(again.store.history(id).unwrap().slices.len(), 5);

        again.snapshot(snapshot(9, 2, 331, 1), "Pico");
        again.delete(id).unwrap();
        assert!(!path.exists());
    }

    #[test]
    fn a_failed_save_is_tried_again() {
        let f = Fixture::new();
        f.0.snapshot(snapshot(9, 1, 1, 1), "Pico");
        // A folder in the place of the temporary file makes saving fail.
        let blocked = f.1.join("00000009-1.tmp");
        std::fs::create_dir(&blocked).unwrap();
        let stopped = |seq| Snapshot { running: false, ..snapshot(9, 1, seq, 60) };
        f.0.snapshot(stopped(60), "Pico");
        assert!(f.0.live.borrow().storage_error.is_some());
        assert!(f.0.store.history("00000009-1").unwrap().slices.is_empty(), "never ahead of the totals");
        std::fs::remove_dir(&blocked).unwrap();
        f.0.snapshot(stopped(61), "Pico");
        assert!(f.0.live.borrow().storage_error.is_none());
        assert_eq!(f.0.store.load("00000009-1").unwrap().data.accepted, 60);
        assert_eq!(f.0.store.history("00000009-1").unwrap().slices.len(), 1);
    }

    #[test]
    fn a_damaged_run_is_set_aside() {
        let f = Fixture::new();
        std::fs::write(f.1.join("00000009-1.json"), "{\"name\":\"Cellar").unwrap();
        f.0.snapshot(snapshot(9, 1, 1, 1), "Pico");
        assert_eq!(f.0.store.load("00000009-1").unwrap().data.accepted, 1);
        assert!(std::fs::read_to_string(f.1.join("00000009-1.damaged")).unwrap().contains("Cellar"));
    }

    #[test]
    fn summaries_follow_every_change() {
        let f = Fixture::new();
        let names = || f.0.store.summaries().unwrap().iter().map(|r| r.name.clone()).collect::<Vec<_>>();
        f.0.snapshot(snapshot(9, 1, 1, 1), "Pico");
        f.0.snapshot(snapshot(9, 2, 2, 1), "Pico");
        // Same size and nearly the same time.
        for n in ["A", "B", "C"] {
            f.0.label("00000009-1", name(n)).unwrap();
            assert!(names().contains(&n.to_string()));
        }
        assert!(f.0.store.summaries().unwrap().iter().all(|r| r.data.bins.is_empty()));
        assert_eq!(f.0.find("00000009-1").unwrap().data.bins.len(), 1024);
        // Files can also change from outside.
        let path = f.1.join("00000009-1.json");
        let text = std::fs::read_to_string(&path).unwrap().replace("\"C\"", "\"Outside\"");
        std::fs::write(&path, text).unwrap();
        assert!(names().contains(&"Outside".to_string()));
        f.0.delete("00000009-1").unwrap();
        assert_eq!(names().len(), 1);
    }

    #[test]
    fn a_kept_history_matches_the_file() {
        let f = Fixture::new();
        let id = "00000009-1";
        for minute in 1..=3 {
            f.0.snapshot(snapshot(9, 1, minute * 60, minute), "Pico");
            f.0.history(id, &[], 100).unwrap();
        }
        let fresh = || Store::open(f.1.clone()).unwrap().history(id).unwrap();
        assert_eq!(f.0.store.history(id).unwrap().slices, fresh().slices);
        // Another browser may still hold the old one while it grows.
        let held = f.0.store.history(id).unwrap();
        f.0.snapshot(snapshot(9, 1, 240, 9), "Pico");
        assert_eq!((held.slices.len(), f.0.store.history(id).unwrap().slices.len()), (3, 4));
        // A shorter file is a different one.
        let path = f.1.join(format!("{id}.history"));
        let text = std::fs::read_to_string(&path).unwrap();
        std::fs::write(&path, text.split_inclusive('\n').next().unwrap()).unwrap();
        assert_eq!(f.0.store.history(id).unwrap().slices, fresh().slices);
        std::fs::remove_file(&path).unwrap();
        assert!(f.0.store.history(id).unwrap().slices.is_empty());
    }

    #[test]
    fn a_short_end_joins_the_last_point() {
        let f = Fixture::new();
        for seq in [60, 120, 125] {
            f.0.snapshot(snapshot(9, 1, seq, seq), "Pico");
        }
        let points = f.0.history("00000009-1", &[], 100).unwrap();
        assert_eq!(points.iter().map(|p| p.total).collect::<Vec<_>>(), [60, 65]);
        assert_eq!((points[1].end_us, points[1].live_us), (125_000_000, 65 * 999_000));
    }

    #[test]
    fn guarded_bench_run_is_exclusive_and_never_replayed() {
        let f = Fixture::new();
        *f.0.writer.lock().unwrap() = Some(Box::new(io::sink()));
        let mut data = snapshot(1, 1, 1, 0);
        data.running = true;
        f.0.snapshot(data.clone(), "Pico");
        let start = || f.0.bench_start("00000001-1", "test", 8, 10);
        assert!(start().is_err());
        data.running = false;
        data.seq += 1;
        f.0.snapshot(data.clone(), "Pico");
        start().unwrap();
        assert!(start().is_err());
        data.run += 1;
        data.gain = 8;
        data.preset = Preset::Real;
        data.target = 10;
        f.0.snapshot(data, "Pico");
        assert_eq!(f.0.current().unwrap().name, "test");
        assert!(start().is_err());
        assert!(f.0.live.borrow().series.is_none());
    }

    #[test]
    fn a_series_shares_its_details() {
        let f = Fixture::new();
        *f.0.writer.lock().unwrap() = Some(Box::new(io::sink()));
        let timed = |run, seq, complete| Snapshot {
            preset: Preset::Live,
            target: 60,
            complete,
            running: !complete,
            ..snapshot(1, run, seq, 5)
        };
        f.0.snapshot(snapshot(1, 1, 1, 5), "Pico");
        f.0.start("Rock", 1, Preset::Live, 60, Some(2)).unwrap();
        f.0.snapshot(timed(2, 2, false), "Pico");
        let details = Labels {
            tags: Some(vec!["wet".into()]),
            location: Some(" Cellar\nnorth ".into()),
            sample: Some("Granite".into()),
            setup: Some("5 mm from the source".into()),
            ..Labels::default()
        };
        f.0.label("00000001-2", details).unwrap();
        f.0.snapshot(timed(2, 3, true), "Pico");
        f.0.snapshot(timed(3, 4, false), "Pico");
        let run = f.0.store.load("00000001-3").unwrap();
        assert_eq!(
            (run.name.as_str(), run.tags, run.series.unwrap().index),
            ("Rock", vec!["wet".to_string()], 2)
        );
        assert_eq!(
            (run.location.as_str(), run.sample.as_str(), run.setup.as_str()),
            ("Cellar north", "Granite", "5 mm from the source")
        );
        f.0.snapshot(timed(3, 5, true), "Pico");
        assert!(f.0.live.borrow().series.is_none());
    }

    #[test]
    fn peaks_are_checked_and_kept() {
        let f = Fixture::new();
        let peak = |number, first, last| Peak { number, first, last };
        assert_eq!(f.0.live.borrow().peaks, None);
        f.0.set_peaks(vec![peak(1, 16, 16), peak(6, 900, 1007)]).unwrap();
        for bad in [
            vec![peak(0, 100, 200)],
            vec![peak(7, 100, 200)],
            vec![peak(1, 15, 200)],
            vec![peak(1, 100, 1008)],
            vec![peak(1, 200, 100)],
            vec![peak(1, 100, 200), peak(1, 300, 400)],
        ] {
            assert!(f.0.set_peaks(bad).is_err());
        }
        f.0.set_peaks(vec![]).unwrap();
        let again = Hub::new(Store::open(f.1.clone()).unwrap()).unwrap();
        assert_eq!(again.live.borrow().peaks, Some(Peaks { revision: 2, list: vec![] }));
    }

    #[test]
    fn calibrations_follow_the_gain() {
        let f = Fixture::new();
        let at = |run, seq, gain| Snapshot { gain, ..snapshot(1, run, seq, 5) };
        let points = |kev| vec![Reference { channel: 500.0, energy_kev: kev }];
        let slope = |id: &str| f.0.find(id).unwrap().calibration.as_ref().map(|c| c.kev_per_channel);
        f.0.snapshot(at(1, 1, 2), "Pico");
        f.0.calibrate("00000001-1", points(6000.0), true).unwrap();
        f.0.snapshot(at(1, 2, 2), "Pico");
        assert_eq!(slope("00000001-1"), Some(12.0), "survives new data");
        f.0.snapshot(at(2, 3, 4), "Pico");
        assert_eq!(slope("00000001-2"), None, "another gain");
        f.0.snapshot(at(3, 4, 2), "Pico");
        assert_eq!(slope("00000001-3"), Some(12.0));

        // Changing one run affects neither others nor later runs.
        f.0.calibrate("00000001-3", points(5000.0), false).unwrap();
        assert_eq!((slope("00000001-1"), slope("00000001-3")), (Some(12.0), Some(10.0)));
        assert!(f.0.calibrate("00000001-1", points(0.0), true).is_err());
        f.0.calibrate("00000001-3", vec![], true).unwrap();
        assert_eq!(slope("00000001-3"), None);

        let again = Hub::new(Store::open(f.1.clone()).unwrap()).unwrap();
        assert_eq!(again.calibrations()[&2].kev_per_channel, 12.0);
        again.forget_calibration(2).unwrap();
        assert!(again.forget_calibration(2).is_err());
        assert!(again.store.list().unwrap().iter().any(|r| r.calibration.is_some()));
    }

    #[test]
    fn labels_are_cleaned_and_partial() {
        let f = Fixture::new();
        f.0.snapshot(snapshot(1, 1, 1, 1), "Pico");
        let tags = ["rock", " rock ", "", "blank"].map(String::from).to_vec();
        f.0.label("00000001-1", Labels { tags: Some(tags), ..Labels::default() }).unwrap();
        f.0.label("00000001-1", name(" A ")).unwrap();
        let run = f.0.store.load("00000001-1").unwrap();
        assert_eq!((run.name.as_str(), run.tags), ("A", vec!["rock".to_string(), "blank".into()]));
    }

    #[test]
    fn records_runs() {
        let f = Fixture::new();
        let hub = &f.0;
        hub.snapshot(snapshot(0xab, 1, 1, 0), "Pico");
        assert!(hub.store.list().unwrap().is_empty(), "empty runs are not kept");
        hub.snapshot(snapshot(0xab, 1, 2, 5), "Pico");
        assert_eq!(hub.store.load("000000ab-1").unwrap().data.accepted, 5);

        // Within the save interval only memory changes, and stale data is ignored.
        hub.snapshot(snapshot(0xab, 1, 4, 9), "Pico");
        hub.snapshot(snapshot(0xab, 1, 3, 7), "Pico");
        assert_eq!(hub.store.load("000000ab-1").unwrap().data.accepted, 5);
        assert_eq!(hub.current().unwrap().data.accepted, 9);

        // The previous run is completed when a new one begins.
        hub.label("000000ab-1", name("Granite")).unwrap();
        hub.snapshot(snapshot(0xab, 1, 5, 11), "Pico");
        hub.snapshot(snapshot(0xab, 2, 6, 1), "Pico");
        let first = hub.store.load("000000ab-1").unwrap();
        assert_eq!((first.name.as_str(), first.data.accepted), ("Granite", 11));

        // Stopping saves at once.
        let mut s = snapshot(0xab, 2, 7, 3);
        s.running = false;
        hub.snapshot(s, "Pico");
        assert_eq!(hub.store.load("000000ab-2").unwrap().data.accepted, 3);

        assert!(hub.delete("000000ab-2").is_err());
        hub.delete("000000ab-1").unwrap();
        assert_eq!(hub.store.list().unwrap().len(), 1);
        assert!(hub.store.load("../secret").is_err());
    }

    #[test]
    fn host_restart_continues_the_same_run() {
        let f = Fixture::new();
        f.0.snapshot(snapshot(7, 1, 100, 50), "Pico");
        f.0.label("00000007-1", name("Overnight")).unwrap();
        let started = f.0.current().unwrap().started_ms;
        let again = Hub::new(Store::open(f.1.clone()).unwrap()).unwrap();
        again.snapshot(snapshot(7, 1, 900, 400), "Pico");
        let run = again.store.list().unwrap().remove(0);
        assert_eq!((run.name.as_str(), run.started_ms), ("Overnight", started));
        assert_eq!(run.data.accepted, 400);
    }
}
