use serde::Serialize;
use std::fs::{self, File};
use std::io::{self, Write};
use std::path::PathBuf;

/// Enough for a photo or a scanned document, and small enough to hold in memory on a Raspberry Pi.
pub const MAX_SIZE: usize = 20 * 1024 * 1024;

/// Photos and documents that belong to runs, in one folder per run.
pub struct Files(pub PathBuf);

#[derive(Debug, PartialEq, Serialize)]
pub struct Attached {
    /// The name on disk, which begins with the time it was added.
    pub id: String,
    pub name: String,
    pub size: u64,
}

/// Keeps a name readable, but safe on every system.
fn clean(name: &str) -> String {
    let safe = |c: char| if c.is_control() || r#"\/:*?"<>|"#.contains(c) { '_' } else { c };
    let name: String = name.chars().map(safe).collect();
    let name = name.trim_matches(|c: char| c == '.' || c.is_whitespace());
    let (stem, extension) = match name.rsplit_once('.') {
        Some((stem, e)) if e.len() <= 10 => (stem, format!(".{e}")),
        _ => (name, String::new()),
    };
    // File systems limit names to 255 bytes, and a character takes up to four.
    let stem: String = stem.chars().take(50).collect();
    if stem.is_empty() { format!("file{extension}") } else { format!("{stem}{extension}") }
}

impl Files {
    /// Oldest first.
    pub fn list(&self, run: &str) -> io::Result<Vec<Attached>> {
        let folder = match fs::read_dir(self.0.join(run)) {
            Err(e) if e.kind() == io::ErrorKind::NotFound => return Ok(Vec::new()),
            other => other?,
        };
        let mut files = Vec::new();
        for entry in folder {
            let entry = entry?;
            let Ok(id) = entry.file_name().into_string() else { continue };
            if let (Some((_, name)), true) = (id.split_once('-'), entry.file_type()?.is_file()) {
                files.push(Attached { name: name.into(), size: entry.metadata()?.len(), id });
            }
        }
        files.sort_by(|a, b| a.id.cmp(&b.id));
        Ok(files)
    }

    /// Writes the contents where no run shows them yet. This is the slow part.
    pub fn receive(&self, now_ms: i64, contents: &[u8]) -> io::Result<PathBuf> {
        fs::create_dir_all(&self.0)?;
        let (path, mut file) = (0..100)
            .map(|n| self.0.join(format!("{now_ms}-{n}.tmp")))
            .find_map(|path| File::create_new(&path).ok().map(|file| (path, file)))
            .ok_or_else(|| io::Error::other("Could not create a file for the upload"))?;
        if let Err(e) = file.write_all(contents).and_then(|()| file.sync_all()) {
            let _ = fs::remove_file(&path);
            return Err(e);
        }
        Ok(path)
    }

    /// Gives a received file to a run. The caller prevents simultaneous changes.
    pub fn attach(&self, run: &str, now_ms: i64, name: &str, received: &PathBuf) -> io::Result<()> {
        let (folder, name) = (self.0.join(run), clean(name));
        fs::create_dir_all(&folder)?;
        // Always after the files already there, even within a millisecond or after the clock was set back.
        let last = self.list(run)?.iter().filter_map(|f| f.id.split_once('-')?.0.parse::<i64>().ok()).max();
        let now_ms = last.map_or(now_ms, |last| now_ms.max(last + 1));
        fs::rename(received, folder.join(format!("{now_ms}-{name}")))?;
        #[cfg(unix)]
        File::open(&folder)?.sync_all()?;
        Ok(())
    }

    /// Only names that are in the list, so a request cannot reach other files.
    pub fn path(&self, run: &str, id: &str) -> io::Result<PathBuf> {
        let known = self.list(run)?.iter().any(|f| f.id == id);
        known.then(|| self.0.join(run).join(id)).ok_or(io::ErrorKind::NotFound.into())
    }

    pub fn remove_all(&self, run: &str) -> io::Result<()> {
        match fs::remove_dir_all(self.0.join(run)) {
            Err(e) if e.kind() != io::ErrorKind::NotFound => Err(e),
            _ => Ok(()),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::clean;

    #[test]
    fn names_are_safe_and_readable() {
        for (name, expected) in [
            ("Adega São João.jpg", "Adega São João.jpg"),
            ("../../etc/passwd", "_.._etc_passwd"),
            (r"C:\x\plan.pdf", "C__x_plan.pdf"),
            (" .jpg", "jpg"),
            ("", "file"),
            ("a\nb", "a_b"),
        ] {
            assert_eq!(clean(name), expected);
        }
        let long = clean(&format!("{}.jpeg", "é".repeat(400)));
        assert!(long.len() < 200 && long.ends_with(".jpeg"));
    }
}
