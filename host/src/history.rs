use crate::protocol::{CHANNELS, Snapshot};
use crate::store::Run;
use serde::{Deserialize, Serialize};
use std::ops::RangeInclusive;

/// Short enough to follow Po-218, whose half-life is about three minutes.
const SLICE_US: u64 = 60_000_000;

/// Counts gained since the previous slice. Times are totals since the run began.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Slice {
    pub end_us: u64,
    pub live_us: u64,
    pub counts: Vec<(u16, u32)>,
}

/// Where the stored history of a run ends.
pub struct Tracker {
    end_us: u64,
    live_us: u64,
    bins: Vec<u32>,
}

impl Default for Tracker {
    fn default() -> Self {
        Self { end_us: 0, live_us: 0, bins: vec![0; CHANNELS] }
    }
}

impl Tracker {
    pub fn after(slices: &[Slice]) -> Self {
        let mut tracker = Self::default();
        slices.iter().for_each(|s| tracker.advance(s));
        tracker
    }

    pub fn advance(&mut self, slice: &Slice) {
        self.end_us = slice.end_us;
        self.live_us = slice.live_us;
        for &(channel, n) in &slice.counts {
            if let Some(bin) = self.bins.get_mut(usize::from(channel)) {
                *bin += n;
            }
        }
    }

    /// Everything after the stored history. After a gap in the connection this
    /// is one long slice, because the detector only reports totals.
    fn rest(&self, data: &Snapshot) -> Slice {
        let counts = (0u16..)
            .zip(data.bins.iter().zip(&self.bins))
            .filter_map(|(i, (now, before))| Some((i, now.saturating_sub(*before))).filter(|c| c.1 > 0))
            .collect();
        Slice { end_us: data.elapsed_us, live_us: data.live_us, counts }
    }

    pub fn due(&self, data: &Snapshot) -> Option<Slice> {
        (data.elapsed_us >= self.end_us + SLICE_US).then(|| self.rest(data))
    }
}

/// Counts between two moments, in total and within each requested channel range.
#[derive(Debug, PartialEq, Serialize)]
pub struct Point {
    pub start_us: u64,
    pub end_us: u64,
    pub live_us: u64,
    pub total: u64,
    pub ranges: Vec<u64>,
}

/// Merges neighbouring slices so that at most `limit` points remain.
pub fn points(mut slices: Vec<Slice>, run: &Run, ranges: &[RangeInclusive<u16>], limit: usize) -> Vec<Point> {
    // The last partial slice is not on disk. It follows from the run's totals.
    let rest = Tracker::after(&slices).rest(&run.data);
    let stored_us = slices.last().map_or(0, |s| s.end_us);
    match slices.last_mut() {
        // Too short for a meaningful rate of its own.
        Some(last) if rest.end_us < stored_us + SLICE_US / 2 => {
            last.end_us = last.end_us.max(rest.end_us);
            last.live_us = last.live_us.max(rest.live_us);
            last.counts.extend(rest.counts);
        }
        _ => slices.push(rest),
    }
    let (mut start_us, mut live_before) = (0, 0);
    let size = slices.len().div_ceil(limit.max(1)).max(1);
    let merge = |group: &[Slice]| {
        let last = group.last().expect("chunks are never empty");
        let counts = || group.iter().flat_map(|s| &s.counts);
        let point = Point {
            start_us,
            end_us: last.end_us,
            live_us: last.live_us.saturating_sub(live_before),
            total: counts().map(|c| u64::from(c.1)).sum(),
            ranges: ranges
                .iter()
                .map(|r| counts().filter(|c| r.contains(&c.0)).map(|c| u64::from(c.1)).sum())
                .collect(),
        };
        (start_us, live_before) = (last.end_us, last.live_us);
        point
    };
    slices.chunks(size).map(merge).collect()
}
