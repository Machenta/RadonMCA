use crate::protocol::CHANNELS;
use serde::{Deserialize, Serialize};

const MOST: usize = 6;
/// Channels on each side of a peak that its baseline is taken from.
const SIDEBAND: usize = 16;

/// A marked part of the spectrum. The interface applies the same limits in `core.ts`.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Peak {
    pub number: usize,
    pub first: usize,
    pub last: usize,
}

/// The peaks that every browser shows. A higher revision is a later change.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Peaks {
    pub revision: u64,
    pub list: Vec<Peak>,
}

pub fn valid(list: &[Peak]) -> bool {
    list.len() <= MOST
        && list.iter().enumerate().all(|(i, p)| {
            (1..=MOST).contains(&p.number)
                && SIDEBAND <= p.first
                && p.first <= p.last
                && p.last < CHANNELS - SIDEBAND
                && list[..i].iter().all(|q| q.number != p.number)
        })
}
