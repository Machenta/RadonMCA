use crate::calibration::Calibration;
use crate::history::{History, Slice};
use crate::protocol::Snapshot;
use serde::de::DeserializeOwned;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::ffi::OsString;
use std::fmt::Write as _;
use std::fs::{self, File};
use std::io::{self, Read as _, Seek as _, Write as _};
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};
use std::time::SystemTime;
use time::{OffsetDateTime, format_description::well_known::Rfc3339};

/// Position of a run among repeated runs. No total means "until stopped".
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Part {
    pub id: String,
    pub index: u32,
    pub total: Option<u32>,
}

#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Run {
    pub id: String,
    pub name: String,
    #[serde(default)]
    pub notes: String,
    #[serde(default)]
    pub tags: Vec<String>,
    /// Where it was measured, what was measured and how the detector was arranged.
    #[serde(default)]
    pub location: String,
    #[serde(default)]
    pub sample: String,
    #[serde(default)]
    pub setup: String,
    #[serde(default)]
    pub series: Option<Part>,
    /// Kept with the run, so a later calibration does not change old results.
    #[serde(default)]
    pub calibration: Option<Calibration>,
    pub source: String,
    pub started_ms: i64,
    #[serde(flatten)]
    pub data: Snapshot,
}

impl Run {
    pub fn started(&self) -> String {
        OffsetDateTime::from_unix_timestamp(self.started_ms / 1000)
            .ok()
            .and_then(|t| t.format(&Rfc3339).ok())
            .unwrap_or_default()
    }

    /// Same layout as the Qt application, which skips header lines it does not know.
    pub fn csv(&self) -> String {
        let seconds = |us: u64| us as f64 / 1e6;
        let mut out = format!(
            "Preset time (s): 0\nNumber of channels: {}\nTotal counts of samples: {}\n\
             Start time: {}\nSource: {}\nElapsed time: {:.3}\nLive time: {:.3}\nGain: {}\n",
            self.data.bins.len(),
            self.data.accepted,
            self.started(),
            self.source,
            seconds(self.data.elapsed_us),
            seconds(self.data.live_us),
            self.data.gain
        );
        if let Some(c) = &self.calibration {
            let _ = writeln!(out, "Energy at channel 0 (keV): {:.4}", c.offset_kev);
            let _ = writeln!(out, "Energy per channel (keV): {:.6}", c.kev_per_channel);
        }
        out.push('\n');
        for n in &self.data.bins {
            let _ = writeln!(out, "{n}");
        }
        out
    }
}

/// Two files per run: totals and labels in `.json`, replaced atomically, and
/// counts over time in `.history`, one appended line per slice.
pub struct Store {
    pub dir: PathBuf,
    /// Runs without their bins, as last read from the files with this time and size.
    known: Mutex<Known>,
    /// The history shown last. A growing one is asked for every few seconds.
    shown: Mutex<Option<Arc<History>>>,
}
type Known = HashMap<OsString, (SystemTime, u64, Arc<Run>)>;

/// Longer histories are read again each time rather than kept in memory.
const KEEP_HISTORY: u64 = 32 * 1024 * 1024;

impl Store {
    pub fn open(dir: PathBuf) -> io::Result<Self> {
        fs::create_dir_all(&dir)?;
        Ok(Self { dir, known: Mutex::default(), shown: Mutex::default() })
    }

    pub fn path(&self, id: &str) -> io::Result<PathBuf> {
        if id.is_empty() || !id.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-') {
            return Err(io::ErrorKind::NotFound.into());
        }
        Ok(self.dir.join(format!("{id}.json")))
    }

    pub fn load(&self, id: &str) -> io::Result<Run> {
        Ok(serde_json::from_slice(&fs::read(self.path(id)?)?)?)
    }

    pub fn save(&self, run: &Run) -> io::Result<()> {
        let path = self.path(&run.id)?;
        self.replace(&path, &serde_json::to_vec(run)?)?;
        // Two saves can be too close together for the file time to tell them apart.
        self.known.lock().unwrap().remove(path.file_name().unwrap_or_default());
        Ok(())
    }

    /// Moves a file that cannot be read out of the way, so it is not overwritten.
    pub fn set_aside(&self, id: &str) -> io::Result<()> {
        let path = self.path(id)?;
        fs::rename(&path, path.with_extension("damaged"))
    }

    pub fn replace(&self, path: &Path, contents: &[u8]) -> io::Result<()> {
        let temporary = path.with_extension("tmp");
        let mut file = File::create(&temporary)?;
        file.write_all(contents)?;
        file.sync_all()?;
        fs::rename(&temporary, path)?;
        // Make the rename itself survive a power cut.
        #[cfg(unix)]
        File::open(&self.dir)?.sync_all()?;
        Ok(())
    }

    /// Small program state that must outlive a restart.
    pub fn load_state<T: DeserializeOwned>(&self, name: &str) -> Option<T> {
        serde_json::from_slice(&fs::read(self.dir.join(name).with_extension("state")).ok()?).ok()
    }

    pub fn save_state<T: Serialize>(&self, name: &str, state: &T) -> io::Result<()> {
        self.replace(&self.dir.join(name).with_extension("state"), &serde_json::to_vec(state)?)
    }

    /// Histories only grow at the end, so only what was added since the last time is read.
    pub fn history(&self, id: &str) -> io::Result<Arc<History>> {
        let shown = self.shown.lock().unwrap().take().filter(|h| h.id == id);
        // Not locked while reading, because that can take long.
        let mut history = shown.unwrap_or_else(|| Arc::new(History::new(id)));
        self.read_history(&mut history)?;
        if history.length <= KEEP_HISTORY {
            *self.shown.lock().unwrap() = Some(history.clone());
        }
        Ok(history)
    }

    /// Adds what the file has beyond the known part, up to a line that a power cut left incomplete.
    fn read_history(&self, history: &mut Arc<History>) -> io::Result<()> {
        let mut file = match File::open(self.path(&history.id)?.with_extension("history")) {
            Err(e) if e.kind() == io::ErrorKind::NotFound => {
                *history = Arc::new(History::new(&history.id));
                return Ok(());
            }
            other => other?,
        };
        let length = file.metadata()?.len();
        if length == history.length {
            return Ok(());
        }
        if length < history.length {
            *history = Arc::new(History::new(&history.id)); // not the file it was
        }
        let mut bytes = Vec::new();
        file.seek(io::SeekFrom::Start(history.length))?;
        file.read_to_end(&mut bytes)?;
        let history = Arc::make_mut(history);
        for line in bytes.split_inclusive(|&b| b == b'\n') {
            match serde_json::from_slice(line) {
                Ok(slice) if line.ends_with(b"\n") => history.push(slice),
                _ => break,
            }
            history.length += line.len() as u64;
        }
        Ok(())
    }

    /// Prepares a history for more slices by cutting off a damaged end.
    pub fn resume_history(&self, id: &str) -> io::Result<Arc<History>> {
        let mut history = Arc::new(History::new(id));
        self.read_history(&mut history)?;
        let path = self.path(id)?.with_extension("history");
        if fs::metadata(&path).is_ok_and(|m| m.len() > history.length) {
            File::options().write(true).open(path)?.set_len(history.length)?;
        }
        Ok(history)
    }

    pub fn append_history(&self, id: &str, slice: &Slice) -> io::Result<()> {
        let mut line = serde_json::to_vec(slice)?;
        line.push(b'\n');
        let path = self.path(id)?.with_extension("history");
        let mut file = File::options().create(true).append(true).open(path)?;
        file.write_all(&line)?;
        file.sync_data()
    }

    pub fn delete(&self, id: &str) -> io::Result<()> {
        let path = self.path(id)?;
        fs::remove_file(&path)?;
        match fs::remove_file(path.with_extension("history")) {
            Err(e) if e.kind() != io::ErrorKind::NotFound => Err(e),
            _ => Ok(()),
        }
    }

    /// Newest first. Unreadable files are reported and skipped.
    pub fn list(&self) -> io::Result<Vec<Run>> {
        let mut runs = Vec::new();
        for entry in fs::read_dir(&self.dir)? {
            let path = entry?.path();
            if path.extension().is_none_or(|e| e != "json") {
                continue;
            }
            let run = fs::read(&path).and_then(|b| Ok(serde_json::from_slice::<Run>(&b)?));
            match run {
                Ok(run) => runs.push(run),
                Err(e) => crate::log(format_args!("Skipping {}: {e}", path.display())),
            }
        }
        runs.sort_by_key(|r| std::cmp::Reverse(r.started_ms));
        Ok(runs)
    }

    /// The same without bins, reading only the files that changed since the last time.
    pub fn summaries(&self) -> io::Result<Vec<Arc<Run>>> {
        let before = self.known.lock().unwrap().clone();
        let mut known = Known::new();
        for entry in fs::read_dir(&self.dir)? {
            let entry = entry?;
            let (name, path) = (entry.file_name(), entry.path());
            if path.extension().is_none_or(|e| e != "json") {
                continue;
            }
            // The time comes before the contents, so a change in between is noticed next time.
            let read = || -> io::Result<_> {
                let file = entry.metadata()?;
                let (time, size) = (file.modified()?, file.len());
                if let Some(same) = before.get(&name).filter(|k| (k.0, k.1) == (time, size)) {
                    return Ok(same.clone());
                }
                let mut run: Run = serde_json::from_slice(&fs::read(&path)?)?;
                run.data.bins = Vec::new();
                Ok((time, size, Arc::new(run)))
            };
            match read() {
                Ok(run) => drop(known.insert(name, run)),
                Err(e) => crate::log(format_args!("Skipping {}: {e}", path.display())),
            }
        }
        let mut runs: Vec<_> = known.values().map(|k| k.2.clone()).collect();
        *self.known.lock().unwrap() = known;
        runs.sort_by_key(|r| std::cmp::Reverse(r.started_ms));
        Ok(runs)
    }
}
