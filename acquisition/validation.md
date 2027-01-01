# RadonMCA • first bench session

Extract the entire Windows archive. Run radon-host.exe and open http://localhost:8472/#/bench in any browser. The manual log also works without a Pico. For USB acquisition use an original RP2040 Pico and radon_acquisition.uf2. See bench-windows.md for BOOTSEL, USB and signal generator details. The optional self-test firmware has different wiring. Remove it and its resistors before external injection.

Give each setup a unique rig ID including the board serial, load and instrument. Use the note for supply, temperature and waveform details. Export JSON after each session. The host saves the journal next to its runs, in the `bench` folder of %LOCALAPPDATA%\RadonMCA, and every browser shows the same records. Records from an earlier version that were kept in a browser move over the first time that browser opens the app. Any that cannot move stay there and are listed with the reason. Export includes recorded spectra, readings, limits and the selected fit. There is no automatic restore from JSON.

## Guided validation and gain sweeps

Open Bench, identify the rig and follow the numbered steps. The wizard guides measurements and records scope readings you type. It does not control the generator, scope or power supply. Steps can be revisited independently. Moving to the next step does not certify the preceding checks. Stop on any abnormal reading. With direct injection, enter each measured height separately and acquire a 60-second point at 1 kHz. Leave the manual test controls below the wizard for other procedures such as Mega bursts.

For F6.10 Full Active only, complete the isolated checks below first. Disconnect the AFE. Use acquisition firmware, turn off the generator and start then stop a unity-gain run after power-up. Confirm the output stays inside the Pico input range across each group with the scope before automation. Keep one browser tab open, foreground and in control. Choose 100 Hz, 10 µs positive pulses above zero and 1 µs edges at J7.

| Group | Measured input target | Sequence | Nominal peak channels |
|---|---|---|---|
| Low | 100 mV | ×1, ×2, ×4, ×8 | 62, 124, 248, 496 |
| High | 6.25 mV | ×16, ×32, ×64, ×128 | 62, 124, 248, 496 |

Confirm the actual loaded step in each group. Each gain uses a separate 10-second real-time acquisition. The wizard checks for 1000 ±3 pulses, ±5% nominal peak error and the spectrum checks below. These are engineering screens. The first failed run is logged and halts progression. Check timing, noise, clipping, generator impedance, offset and filter overshoot before interpreting a failed peak as a gain fault. Compare with the scope. Commanded gain is not hardware readback.

Turn the generator off between groups. Reduce and verify the input before arming High. Cancel sequence prevents further steps and leaves the timed acquisition to finish. Stop current run interrupts it immediately. On exit, failure or disconnect, verify the current gain. It may still be ×128. Disable the generator and run ×1 before raising the amplitude. Results are in the shared journal even after leaving the wizard, provided the host confirmed the saves.

## 1 • Pico alone

Disconnect the boards. Use the scope to confirm the full waveform including transitions stays within 0–3.3 V at GP26. Never connect raw 5 V logic. Start with a generator set to High-Z, 1.65 V baseline, positive 300 mV step, 10 µs flat top, 1 µs edges, 1 kHz. Follow part 2A in bench-windows.md.

Choose Pico direct and ×1. For a burst start a fresh manual acquisition, wait for a stable baseline with zero counts, send one 10,000-cycle burst, then stop. Select 10k burst and enter measured height above baseline. For continuous trains use real time and the matching limit button. The buttons do not start a run. Record failures too. Inspect any discrepancy before continuing. Repeat at 600 and 900 mV, keeping gain and rig unchanged. Use Analysis to inspect the full spectrum.

The centroid and population standard deviation use the mode ±8 channels. Screening requires at least 95% of events there, zero rejected pulses and interruptions, no endpoint events, matching counts and a peak within the selected tolerance. A noisy or asymmetric peak may bias this local centroid. A count preset cannot test counting efficiency. The direct nominal scale is 2048 channels per 3300 mV. A fit uses ordinary least squares of input mV against channel from passing runs only. Inspect residuals and repeat at an independent intermediate height. The fit does not qualify linearity by itself or establish keV or radon concentration.

## Optional Mega 2560 fixture

Use one pulse source at a time. This fixture is for direct Pico counting only. Upload mega_burst/mega_burst.ino with Arduino Mega 2560 selected. Open Serial Monitor at 115200 baud. D11 idles low. Sending lowercase b commands 10,000 pulses about 10 µs wide at 1 kHz. Verify pulse timing on the scope. Software completion cannot verify the output electrically.

With power off, join Mega GND and Pico AGND (33). Build one summing node with three separate 1% resistors.

- Pico 3V3 OUT (36) through 3.3 kΩ to the node
- Pico AGND (33) through 4.7 kΩ to the node
- Mega D11 through 10 kΩ to the node

Leave GP26 disconnected. Power both boards, run one burst and scope the node relative to AGND. Expect about 1.624 V idle and 2.436 V high. Check for overshoot and correct any discrepancy. Disconnect the Mega signal before removing Pico power. With both boards powered and idle, connect the verified node to GP26 (31). Repeat the manual burst test above, using the actual step (about 812 mV or channel 504). Disconnect GP26 and the Mega signal before resetting or powering down either board. Do not join the supply rails. This is a fixed-height count check. Use the generator for variable heights.

Pin references are the [Arduino Mega pinout](https://docs.arduino.cc/resources/pinouts/A000067-full-pinout.pdf) and [Pico board documentation](https://www.raspberrypi.com/documentation/microcontrollers/pico-series.html).

## 2 • Bare boards and isolated tests

Use the three continuity sheets before assembly. Check isolation between adjacent nets and supplies as well. Inspect polarity, solder joints and footprints before power. Keep the detector and any chamber high voltage out of these tests. Stop for excess current, heating, unstable rails or unexpected waveforms. The scope log tests individual readings against engineering screens, including provisional ±5% DC and ±15% AFE pulse windows. They are not manufacturer acceptance specifications.

- F6.10 Full Active with TI U10. Fit C32 and initially omit both PGAs. Disconnect Pico, generator and AFE. Ramp a current-limited regulated 5 V supply at J4. Verify startup and reservoir charging. Check TP11, TP12, TP2, TP4 and C19 pad 1. Trigger on TP12 falling through 1 V on shutdown. Verify VDD above 3.2 V for 150 ms, both midpoint banks and SIG below 150 mV by then without rebound, RAW above 3.7 V for at least 150 ms and post-trip load within 25 mA. Record extra observations in notes. Repeat for slow decay, brownout and rapid restart. Check input excursions against instantaneous rails. Verify discharge before handling. Repeat with PGAs only after passing. Check J2 on the scope before connecting GP26. Follow bench-windows.md part 3 for Pico wiring and initial gain sweep. Use F6.10 input and measured J7 pulse height. Gain prediction assumes settled nominal gain. Compare J2 against the direct Pico fit to distinguish analog errors from digitization.
- A19.4 H alone. Verify R21 and R22 together, J5 and JP4 open, isolated 470 pF dummy across J6. Use current-limited 15 V at the AFE supply. Never ground a J6 pin. Check TP2 and TP8 baseline. Apply a positive step from zero at J7, 100 ns rise, 1 ms high, 2 ms period, initially 267 mV measured at the connector. Inspect both edges at TP6 and TP8. At 534 mV the simulated TP8 rise is about 219 mV at 9.2 µs. Inspect baseline recovery, ringing and the falling edge. Power down and verify discharge before fitting JP4. Check the output again with the dummy before combining boards at unity gain.
- C3.2. Verify X1 to J1.1 to AFE J6.1 and X2 to J1.2 to J6.2 with power off. Check cable orientation and strain relief with a dummy first. Follow carrier.md. Keep the real die off until the attachment process is confirmed.

## 3 • Combined chain

Disconnect the MCA generator before attaching the AFE. Scope the J2 waveform before adding the Pico. Use A19.4 injection and enter the measured J7 step and an independently predicted channel for each load and gain. For example, 219 mV measured above baseline at MCA J2 corresponds to roughly channel 136 on a nominal Pico. A J2-based prediction checks the digitizer only. To assess the full chain, use a separate reference model or prior calibration. Nominal charge assumes the 2:1 divider and 1 pF injection capacitor. Measure the installed response before claiming absolute accuracy. Compare quiet runs with dummy and sensor separately in Analysis.
