//! Spectrum files that other programs can open.

use crate::store::Run;
use std::fmt::Write as _;
use std::io;
use time::{OffsetDateTime, macros::format_description};

fn seconds(us: u64) -> f64 {
    us as f64 / 1e6
}

/// Labels and settings that neither format has a field for, one per line.
fn remarks(run: &Run) -> Vec<String> {
    let mut out = vec![format!("Run {} from {} at gain {}", run.id, run.source, run.data.gain)];
    if let Some(s) = &run.series {
        out.push(match s.total {
            Some(total) => format!("Run {} of {total} in a series", s.index),
            None => format!("Run {} in a series", s.index),
        });
    }
    for (label, text) in
        [("Location", &run.location), ("Sample", &run.sample), ("Detector setup", &run.setup)]
    {
        if !text.is_empty() {
            out.push(format!("{label}: {text}"));
        }
    }
    if !run.tags.is_empty() {
        out.push(format!("Tags: {}", run.tags.join(", ")));
    }
    out.extend(run.notes.lines().filter(|l| !l.trim().is_empty()).map(|l| format!("Notes: {}", l.trim())));
    out
}

/// The ASCII format of Ortec and the IAEA. A line that starts with $ begins a section.
pub fn spe(run: &Run) -> String {
    let name = run.name.trim_start_matches(['$', ' ']);
    let mut out = format!("$SPEC_ID:\n{}\n$SPEC_REM:\n", if name.is_empty() { &run.id } else { name });
    for line in remarks(run) {
        let _ = writeln!(out, "{line}");
    }
    let started = OffsetDateTime::from_unix_timestamp(run.started_ms / 1000)
        .ok()
        .and_then(|t| t.format(format_description!("[month]/[day]/[year] [hour]:[minute]:[second]")).ok());
    if let Some(t) = started {
        let _ = write!(out, "Start time is in UTC\n$DATE_MEA:\n{t}\n");
    }
    let (live, real) = (seconds(run.data.live_us), seconds(run.data.elapsed_us));
    let _ = write!(out, "$MEAS_TIM:\n{live:.3} {real:.3}\n$DATA:\n0 {}\n", run.data.bins.len() - 1);
    for n in &run.data.bins {
        let _ = writeln!(out, "{n:8}");
    }
    if let Some(c) = &run.calibration {
        let (a, b) = (c.offset_kev, c.kev_per_channel);
        let _ = write!(out, "$ENER_FIT:\n{a:.6} {b:.6}\n$MCA_CAL:\n3\n{a:.6E} {b:.6E} 0.000000E+000 keV\n");
    }
    out.push_str("$ENDRECORD:\n");
    out.replace('\n', "\r\n")
}

/// Text for XML, without the control characters it forbids.
fn escape(text: &str) -> String {
    let mut out = String::with_capacity(text.len());
    for c in text.chars() {
        match c {
            '&' => out.push_str("&amp;"),
            '<' => out.push_str("&lt;"),
            '>' => out.push_str("&gt;"),
            '\t' | '\n' => out.push(c),
            '\u{fffe}' | '\u{ffff}' => {}
            c if c < ' ' => {}
            c => out.push(c),
        }
    }
    out
}

/// ANSI/IEEE N42.42 in its 2011 XML schema, which requires an energy calibration.
pub fn n42(run: &Run) -> io::Result<String> {
    let Some(c) = &run.calibration else {
        return Err(io::Error::new(io::ErrorKind::InvalidInput, "N42 files need an energy calibration"));
    };
    let mut notes = String::new();
    let name = (!run.name.is_empty()).then(|| run.name.clone());
    for line in name.into_iter().chain(remarks(run)) {
        let _ = write!(notes, "\n    <Remark>{}</Remark>", escape(&line));
    }
    let bins: Vec<_> = run.data.bins.iter().map(u32::to_string).collect();
    Ok(format!(
        r#"<?xml version="1.0" encoding="UTF-8"?>
<RadInstrumentData xmlns="http://physics.nist.gov/N42/2011/N42">
  <RadInstrumentDataCreatorName>RadonMCA</RadInstrumentDataCreatorName>
  <RadInstrumentInformation id="instrument">
    <RadInstrumentManufacturerName>RadonMCA</RadInstrumentManufacturerName>
    <RadInstrumentModelName>RadonMCA</RadInstrumentModelName>
    <RadInstrumentClassCode>Other</RadInstrumentClassCode>
    <RadInstrumentVersion>
      <RadInstrumentComponentName>Software</RadInstrumentComponentName>
      <RadInstrumentComponentVersion>{version}</RadInstrumentComponentVersion>
    </RadInstrumentVersion>
  </RadInstrumentInformation>
  <RadDetectorInformation id="detector">
    <RadDetectorCategoryCode>Alpha</RadDetectorCategoryCode>
    <RadDetectorKindCode>Other</RadDetectorKindCode>
  </RadDetectorInformation>
  <EnergyCalibration id="energy">
    <CoefficientValues>{offset:.6} {slope:.6} 0</CoefficientValues>
  </EnergyCalibration>
  <RadMeasurement id="measurement">{notes}
    <MeasurementClassCode>Foreground</MeasurementClassCode>
    <StartDateTime>{started}</StartDateTime>
    <RealTimeDuration>PT{real:.6}S</RealTimeDuration>
    <Spectrum id="spectrum" radDetectorInformationReference="detector" energyCalibrationReference="energy">
      <LiveTimeDuration>PT{live:.6}S</LiveTimeDuration>
      <ChannelData compressionCode="None">{bins}</ChannelData>
    </Spectrum>
  </RadMeasurement>
</RadInstrumentData>
"#,
        version = env!("CARGO_PKG_VERSION"),
        offset = c.offset_kev,
        slope = c.kev_per_channel,
        started = run.started(),
        real = seconds(run.data.elapsed_us),
        live = seconds(run.data.live_us),
        bins = bins.join(" "),
    ))
}
