use serde::{Deserialize, Serialize};

pub const CHANNELS: usize = 1024;

#[derive(Clone, Copy, Debug, Default, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum Preset {
    #[default]
    None,
    Live,
    Real,
    Counts,
}

/// One complete copy of the device's run. See acquisition/README.md.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Snapshot {
    pub boot: u32,
    pub seq: u32,
    pub run: u32,
    pub running: bool,
    /// The preset ended the run, rather than a stop command.
    #[serde(default)]
    pub complete: bool,
    #[serde(default)]
    pub preset: Preset,
    #[serde(default)]
    pub target: u32,
    pub gain: u32,
    pub elapsed_us: u64,
    pub live_us: u64,
    pub accepted: u32,
    pub rejected: u32,
    pub restarts: u32,
    pub bins: Vec<u32>,
}

/// Returns None for anything damaged or foreign. The next snapshot replaces it.
pub fn parse(line: &[u8]) -> Option<Snapshot> {
    let line = std::str::from_utf8(line).ok()?.trim_end();
    let (crc, json) = line.strip_prefix("RMCA1 ")?.split_once(' ')?;
    if u32::from_str_radix(crc, 16).ok()? != crc32fast::hash(json.as_bytes()) {
        return None;
    }
    let snapshot: Snapshot = serde_json::from_str(json).ok()?;
    let sum: u64 = snapshot.bins.iter().map(|&n| u64::from(n)).sum();
    (snapshot.bins.len() == CHANNELS && sum == u64::from(snapshot.accepted)).then_some(snapshot)
}

#[cfg(test)]
pub mod tests {
    use super::*;

    pub fn snapshot(boot: u32, run: u32, seq: u32, counts: u32) -> Snapshot {
        let mut bins = vec![0; CHANNELS];
        bins[490] = counts;
        Snapshot {
            boot,
            seq,
            run,
            running: true,
            complete: false,
            preset: Preset::None,
            target: 0,
            gain: 1,
            elapsed_us: u64::from(seq) * 1_000_000,
            live_us: u64::from(seq) * 999_000,
            accepted: counts,
            rejected: 0,
            restarts: 0,
            bins,
        }
    }

    fn encode(s: &Snapshot) -> Vec<u8> {
        let json = serde_json::to_string(s).unwrap();
        format!("RMCA1 {:08x} {json}\n", crc32fast::hash(json.as_bytes())).into_bytes()
    }

    #[test]
    fn accepts_only_intact_snapshots() {
        let s = snapshot(1, 1, 1, 7);
        let line = encode(&s);
        assert_eq!(parse(&line), Some(s.clone()));
        let mut damaged = line.clone();
        damaged[40] ^= 1;
        assert_eq!(parse(&damaged), None);
        assert_eq!(parse(&line[..line.len() / 2]), None);
        assert_eq!(parse(b"512\n"), None);
        assert_eq!(parse(&encode(&Snapshot { accepted: 8, ..s.clone() })), None);
        assert_eq!(parse(&encode(&Snapshot { bins: vec![7], ..s })), None);
    }
}
