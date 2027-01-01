use crate::store::Store;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use std::fs;
use std::io::{self, ErrorKind};
use std::path::Path;

/// What the interface relies on. Records may hold more, which is kept as it is.
#[allow(dead_code)]
mod shape {
    use super::Deserialize;
    #[derive(Deserialize)]
    pub struct Pulse {
        pub run: Run,
        pub settings: Settings,
        pub result: Outcome,
        pub note: String,
        pub date: String,
    }
    #[derive(Deserialize)]
    pub struct Run {
        pub id: String,
        pub source: String,
        pub gain: u32,
        pub accepted: u64,
        pub bins: Vec<u64>,
    }
    #[derive(Deserialize)]
    pub struct Settings {
        pub rig: String,
        pub path: String,
        pub mv: f64,
    }
    #[derive(Deserialize)]
    pub struct Outcome {
        pub pass: bool,
        pub channel: f64,
        pub issues: Vec<String>,
    }
    #[derive(Deserialize)]
    pub struct Reading {
        pub rig: String,
        pub point: String,
        pub value: f64,
        pub unit: String,
        pub limit: String,
        pub pass: bool,
        pub note: String,
        pub date: String,
    }
}

/// Newest first.
#[derive(Default, Serialize)]
pub struct Records {
    pub entries: Vec<Value>,
    pub readings: Vec<Value>,
    /// Files that could not be read. They are left alone.
    pub damaged: Vec<String>,
}

/// Bench tests, one file each. A pulse test keeps its own copy of the run.
pub struct Journal(Store);

/// A pulse test is named after its run, which can be logged once. A reading is
/// named after its contents, so sending it again does not repeat it.
fn identify(record: &Value) -> io::Result<String> {
    let invalid = |e: serde_json::Error| {
        io::Error::new(ErrorKind::InvalidInput, format!("This is not a bench record: {e}"))
    };
    if record.get("run").is_some() {
        let id = shape::Pulse::deserialize(record).map_err(invalid)?.run.id;
        return match id.is_empty() {
            true => Err(io::Error::new(ErrorKind::InvalidInput, "This run has no id")),
            false => Ok(format!("pulse-{id}")),
        };
    }
    shape::Reading::deserialize(record).map_err(invalid)?;
    // FNV-1a. Object keys are sorted, so the order they arrive in does not matter.
    let hash = record
        .to_string()
        .bytes()
        .fold(0xcbf29ce484222325, |h: u64, b| (h ^ u64::from(b)).wrapping_mul(0x100000001b3));
    Ok(format!("reading-{hash:016x}"))
}

fn read(path: &Path) -> io::Result<Value> {
    let record = serde_json::from_slice(&fs::read(path)?)?;
    identify(&record)?;
    Ok(record)
}

impl Journal {
    pub fn open(data: &Path) -> io::Result<Self> {
        Ok(Self(Store::open(data.join("bench"))?))
    }

    /// Returns whether the record is new. The caller prevents simultaneous changes.
    pub fn add(&self, mut record: Value) -> io::Result<bool> {
        if let Some(fields) = record.as_object_mut() {
            fields.remove("id");
        }
        let id = identify(&record)?;
        let path = self.0.path(&id).map_err(|_| io::Error::new(ErrorKind::InvalidInput, "Invalid run"))?;
        match read(&path) {
            Ok(existing) if existing == record => Ok(false),
            Ok(_) => Err(io::Error::new(ErrorKind::AlreadyExists, "This run is already in the journal")),
            Err(e) if e.kind() == ErrorKind::NotFound => {
                self.0.replace(&path, &serde_json::to_vec(&record)?).map(|()| true)
            }
            Err(e) => Err(io::Error::other(format!("{} is damaged: {e}", path.display()))),
        }
    }

    pub fn remove(&self, id: &str) -> io::Result<()> {
        fs::remove_file(self.0.path(id)?)
    }

    pub fn list(&self) -> io::Result<Records> {
        let mut records = Records::default();
        for file in fs::read_dir(&self.0.dir)? {
            let path = file?.path();
            if path.extension().is_none_or(|e| e != "json") {
                continue;
            }
            match read(&path) {
                Ok(mut record) => {
                    record["id"] = path.file_stem().unwrap_or_default().to_string_lossy().into();
                    let pulse = record.get("run").is_some();
                    if pulse { &mut records.entries } else { &mut records.readings }.push(record);
                }
                Err(e) if e.kind() == ErrorKind::NotFound => {} // removed just now
                Err(_) => records.damaged.push(path.display().to_string()),
            }
        }
        for list in [&mut records.entries, &mut records.readings] {
            list.sort_by(|a, b| b["date"].as_str().cmp(&a["date"].as_str()));
        }
        Ok(records)
    }
}

#[cfg(test)]
pub mod tests {
    use super::*;
    use crate::hub::tests::Fixture;
    use serde_json::json;

    pub fn pulse(run: &str, rig: &str) -> Value {
        json!({"run": {"id": run, "source": "COM5", "gain": 1, "accepted": 3, "bins": [1, 2], "name": "burst"},
            "settings": {"rig": rig, "path": "Pico direct", "mv": 300.1}, "note": "", "date": "2026-12-31T10:00:00.000Z",
            "result": {"pass": true, "channel": 186.12345678901234, "issues": []}})
    }
    pub fn reading(value: f64) -> Value {
        json!({"rig": "A", "point": "TP2", "value": value, "unit": "V", "limit": "3.3", "pass": true,
            "note": "", "date": "2026-12-31T11:00:00.000Z"})
    }

    #[test]
    fn records_are_kept_once() {
        let f = Fixture::new();
        let journal = Journal::open(&f.0.store.dir).unwrap();
        assert!(journal.add(pulse("0a-1", "A")).unwrap());
        assert!(!journal.add(pulse("0a-1", "A")).unwrap(), "sent again");
        assert_eq!(journal.add(pulse("0a-1", "B")).unwrap_err().kind(), ErrorKind::AlreadyExists);
        assert!(journal.add(reading(3.3)).unwrap());
        assert!(!journal.add(reading(3.3)).unwrap());
        assert!(journal.add(reading(3.31)).unwrap());

        // What comes back can be sent again, and extra fields survive.
        let list = Journal::open(&f.0.store.dir).unwrap().list().unwrap();
        assert_eq!((list.entries.len(), list.readings.len(), list.damaged.len()), (1, 2, 0));
        assert_eq!(
            (&list.entries[0]["id"], &list.entries[0]["run"]["name"]),
            (&json!("pulse-0a-1"), &json!("burst"))
        );
        for record in list.entries.into_iter().chain(list.readings) {
            assert!(!journal.add(record).unwrap());
        }
        journal.remove("pulse-0a-1").unwrap();
        assert_eq!(journal.remove("pulse-0a-1").unwrap_err().kind(), ErrorKind::NotFound);
        assert!(f.0.store.list().unwrap().is_empty(), "never listed as runs");
    }

    #[test]
    fn bad_records_and_damaged_files_are_reported() {
        let f = Fixture::new();
        let journal = Journal::open(&f.0.store.dir).unwrap();
        let mut missing = reading(1.0);
        missing.as_object_mut().unwrap().remove("rig");
        for bad in
            [json!(null), json!([]), json!({"run": {"id": "1"}}), missing, pulse("../x", "A"), pulse("", "A")]
        {
            assert!(journal.add(bad.clone()).is_err_and(|e| e.kind() == ErrorKind::InvalidInput), "{bad}");
        }
        fs::write(f.0.store.dir.join("bench/pulse-1.json"), "{\"run\":").unwrap();
        let list = journal.list().unwrap();
        assert_eq!((list.entries.len(), list.damaged.len()), (0, 1));
        assert!(journal.add(pulse("1", "A")).is_err(), "a damaged record is not overwritten");
    }
}
