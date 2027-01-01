use crate::protocol::CHANNELS;
use serde::{Deserialize, Serialize};
use std::fmt;

/// A known energy at a position on the channel axis, where channel n covers n to n + 1.
#[derive(Clone, Copy, Debug, PartialEq, Serialize, Deserialize)]
pub struct Reference {
    pub channel: f64,
    pub energy_kev: f64,
}

/// Energy as a straight line over the channel axis.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
pub struct Calibration {
    pub points: Vec<Reference>,
    pub offset_kev: f64,
    pub kev_per_channel: f64,
    pub created_ms: i64,
}

#[derive(Debug, PartialEq)]
pub enum Invalid {
    Points,
    Channel,
    Energy,
    SameChannel,
    Falling,
}

impl fmt::Display for Invalid {
    fn fmt(&self, f: &mut fmt::Formatter) -> fmt::Result {
        f.write_str(match self {
            Self::Points => "Use 1 to 20 points",
            Self::Channel => "Channels must be between 0 and 1024",
            Self::Energy => "Energies must be between 0 and 20 MeV",
            Self::SameChannel => "Each point needs its own channel",
            Self::Falling => "Energy must increase with channel",
        })
    }
}

impl Calibration {
    /// Least squares. A single point assumes that channel 0 is zero energy, which
    /// holds as far as the detector measures pulse heights from their baseline.
    pub fn fit(points: Vec<Reference>, created_ms: i64) -> Result<Self, Invalid> {
        if points.is_empty() || points.len() > 20 {
            return Err(Invalid::Points);
        }
        for (i, p) in points.iter().enumerate() {
            if !(p.channel > 0.0 && p.channel < CHANNELS as f64) {
                return Err(Invalid::Channel);
            }
            if !(p.energy_kev > 0.0 && p.energy_kev <= 20_000.0) {
                return Err(Invalid::Energy);
            }
            if points[..i].iter().any(|q| (q.channel - p.channel).abs() < 1.0) {
                return Err(Invalid::SameChannel);
            }
        }
        let n = points.len() as f64;
        let (offset_kev, kev_per_channel) = if let [p] = points[..] {
            (0.0, p.energy_kev / p.channel)
        } else {
            let x = points.iter().map(|p| p.channel).sum::<f64>() / n;
            let y = points.iter().map(|p| p.energy_kev).sum::<f64>() / n;
            let xy: f64 = points.iter().map(|p| (p.channel - x) * (p.energy_kev - y)).sum();
            let xx: f64 = points.iter().map(|p| (p.channel - x).powi(2)).sum();
            (y - xy / xx * x, xy / xx)
        };
        if kev_per_channel <= 0.0 {
            return Err(Invalid::Falling);
        }
        Ok(Self { points, offset_kev, kev_per_channel, created_ms })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fit(points: &[(f64, f64)]) -> Result<Calibration, Invalid> {
        let reference = |&(channel, energy_kev)| Reference { channel, energy_kev };
        Calibration::fit(points.iter().map(reference).collect(), 0)
    }

    // The same numbers are used in ui/src/lib/core.test.ts.
    #[test]
    fn fits_a_line() {
        let check = |points: &[(f64, f64)], offset: f64, slope: f64| {
            let c = fit(points).unwrap();
            assert!(
                (c.offset_kev - offset).abs() < 1e-6 && (c.kev_per_channel - slope).abs() < 1e-9,
                "{c:?}"
            );
        };
        check(&[(500.0, 6000.0)], 0.0, 12.0);
        check(&[(490.0, 6000.0), (630.0, 7680.0)], 120.0, 12.0);
        check(&[(100.0, 1000.0), (200.0, 2060.0), (300.0, 3000.0)], 20.0, 10.0);
    }

    #[test]
    fn rejects_impossible_points() {
        assert_eq!(fit(&[]), Err(Invalid::Points));
        assert_eq!(fit(&[(0.0, 6000.0)]), Err(Invalid::Channel));
        assert_eq!(fit(&[(f64::NAN, 6000.0)]), Err(Invalid::Channel));
        assert_eq!(fit(&[(490.0, 0.0)]), Err(Invalid::Energy));
        assert_eq!(fit(&[(490.0, 6000.0), (490.5, 7000.0)]), Err(Invalid::SameChannel));
        assert_eq!(fit(&[(490.0, 6000.0), (630.0, 5000.0)]), Err(Invalid::Falling));
    }
}
