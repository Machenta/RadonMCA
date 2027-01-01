use crate::protocol::{Preset, Snapshot};
use serde::{Deserialize, Serialize};
use std::time::{Duration, Instant};

const RETRY: Duration = Duration::from_secs(5);

/// Requested runs that share the same settings. The detector ends each run and
/// this starts the next, so no run is replaced before its totals were received.
#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct Series {
    pub id: String,
    pub name: String,
    pub gain: u32,
    pub preset: Preset,
    pub target: u32,
    /// None repeats until stopped.
    pub total: Option<u32>,
    /// Runs begun so far.
    pub index: u32,
    /// The run in progress, or None while waiting for the detector to begin one.
    run: Option<String>,
    /// The run on the detector before the one being waited for.
    previous: Option<String>,
    #[serde(skip)]
    sent: Option<Instant>,
}

#[derive(Debug, PartialEq)]
pub enum Step {
    Nothing,
    /// Send the start command.
    Send,
    /// The run just reported belongs to this series.
    Begun,
    Finished,
}

impl Series {
    pub fn new(
        id: String,
        name: String,
        gain: u32,
        preset: Preset,
        target: u32,
        total: Option<u32>,
        previous: Option<String>,
    ) -> Self {
        Self { id, name, gain, preset, target, total, index: 0, run: None, previous, sent: None }
    }

    pub fn command(&self) -> String {
        let kind = match self.preset {
            Preset::None => return format!("start {}", self.gain),
            Preset::Live => "live",
            Preset::Real => "real",
            Preset::Counts => "counts",
        };
        format!("start {} {kind} {}", self.gain, self.target)
    }

    pub fn sent(&mut self) {
        self.sent = Some(Instant::now());
    }

    pub fn advance(&mut self, id: &str, data: &Snapshot) -> Step {
        if let Some(run) = &self.run {
            if run != id {
                // The detector lost power. Repeat the interrupted run.
                self.index -= 1;
            } else if !data.complete {
                return if data.running { Step::Nothing } else { Step::Finished };
            } else if self.total == Some(self.index) {
                return Step::Finished;
            }
            self.run = None;
            self.previous = Some(id.into());
            self.sent = None;
        }
        let requested = data.gain == self.gain && data.preset == self.preset && data.target == self.target;
        if requested && self.previous.as_deref() != Some(id) {
            self.index += 1;
            self.run = Some(id.into());
            return Step::Begun;
        }
        if self.sent.is_none_or(|t| t.elapsed() >= RETRY) { Step::Send } else { Step::Nothing }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::protocol::tests::snapshot;

    fn timed(gain: u32, complete: bool) -> Snapshot {
        let s = snapshot(1, 1, 1, 1);
        Snapshot { gain, preset: Preset::Live, target: 60, complete, running: !complete, ..s }
    }

    #[test]
    fn repeats_and_recovers() {
        let mut s = Series::new("s".into(), String::new(), 2, Preset::Live, 60, Some(2), Some("a-1".into()));
        assert_eq!(s.command(), "start 2 live 60");
        assert_eq!(s.advance("a-1", &timed(2, true)), Step::Send, "an identical earlier run is not ours");
        s.sent();
        assert_eq!(s.advance("a-1", &timed(2, true)), Step::Nothing);
        assert_eq!(s.advance("a-2", &timed(2, false)), Step::Begun);
        assert_eq!(s.advance("a-2", &timed(2, false)), Step::Nothing);
        assert_eq!(s.advance("a-2", &timed(2, true)), Step::Send);
        s.sent();
        assert_eq!((s.advance("a-3", &timed(2, false)), s.index), (Step::Begun, 2));
        // Power loss: the detector returns with its default run.
        assert_eq!(s.advance("b-1", &snapshot(2, 1, 1, 0)), Step::Send);
        s.sent();
        assert_eq!((s.advance("b-2", &timed(2, false)), s.index), (Step::Begun, 2));
        // A program restart in between keeps its place.
        let mut s: Series = serde_json::from_str(&serde_json::to_string(&s).unwrap()).unwrap();
        assert_eq!(s.advance("b-2", &timed(2, true)), Step::Finished);
    }

    #[test]
    fn a_stop_ends_the_series() {
        let mut s = Series::new("s".into(), String::new(), 1, Preset::Live, 60, None, None);
        assert_eq!(s.advance("a-1", &timed(1, false)), Step::Begun);
        assert_eq!(s.advance("a-1", &Snapshot { running: false, ..timed(1, false) }), Step::Finished);
    }
}
