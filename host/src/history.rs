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
#[derive(Clone)]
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

/// The stored slices of a run, and how much of the file they take up.
#[derive(Clone)]
pub struct History {
    pub id: String,
    pub length: u64,
    pub slices: Vec<Slice>,
    end: Tracker,
}

impl History {
    pub fn new(id: &str) -> Self {
        Self { id: id.into(), length: 0, slices: Vec::new(), end: Tracker::default() }
    }

    pub fn push(&mut self, slice: Slice) {
        self.end.advance(&slice);
        self.slices.push(slice);
    }

    /// Where the next slice begins.
    pub fn end(&self) -> Tracker {
        self.end.clone()
    }
}

/// Merges neighbouring slices so that at most `limit` points remain.
pub fn points(history: &History, run: &Run, ranges: &[RangeInclusive<u16>], limit: usize) -> Vec<Point> {
    // The last partial slice is not on disk. It follows from the run's totals.
    let mut rest = history.end.rest(&run.data);
    let mut slices: Vec<&Slice> = history.slices.iter().collect();
    // Too short for a meaningful rate of its own.
    if let Some(last) = slices.pop_if(|last| rest.end_us < last.end_us + SLICE_US / 2) {
        rest.end_us = rest.end_us.max(last.end_us);
        rest.live_us = rest.live_us.max(last.live_us);
        rest.counts.extend(&last.counts);
    }
    slices.push(&rest);
    let (mut start_us, mut live_before) = (0, 0);
    let size = slices.len().div_ceil(limit.max(1)).max(1);
    let merge = |group: &[&Slice]| {
        let last = group.last().expect("chunks are never empty");
        let (mut total, mut bins) = (0, [0u64; CHANNELS]);
        for &(channel, n) in group.iter().flat_map(|s| &s.counts) {
            total += u64::from(n);
            if let Some(bin) = bins.get_mut(usize::from(channel)) {
                *bin += u64::from(n);
            }
        }
        let point = Point {
            start_us,
            end_us: last.end_us,
            live_us: last.live_us.saturating_sub(live_before),
            total,
            ranges: ranges
                .iter()
                .map(|r| bins.iter().take(usize::from(*r.end()) + 1).skip(usize::from(*r.start())).sum())
                .collect(),
        };
        (start_us, live_before) = (last.end_us, last.live_us);
        point
    };
    slices.chunks(size).map(merge).collect()
}
