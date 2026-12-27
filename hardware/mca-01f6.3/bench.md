# F6.3 prototype validation

**Bare PCB** • Before fitting components, use the [continuity worksheet](continuity.csv) with power disconnected. Coordinates are in mm from the top left viewed from the component side. Each row joins two points on one net. Verify isolation between different nets, especially J4.1, VDD and ground. Request a bare-board electrical test for opens and shorts from the fabricator. Do not use the bare-board isolation criteria after assembly.

**Changing modes** • Disconnect power and discharge first. For Wide, remove C25 first, then C26 and C27 before installing either zero-ohm link. For Active, Damped or Hybrid, fit both 1.5 kΩ resistors before adding capacitors. Fit C26 and C27 before C25 and remove C25 first. Never power a mixed population. Both R32 and R33 must be links for Wide or both 1.5 kΩ for the other modes. Inspect R32, R33, C25, C26, C27 and C2 against the selected BOM. After power checks, use a low-capacitance probe at TP9 and a small input step with the Pico unplugged. Stop on sustained or unexpectedly long ringing. Recalibrate with the actual pulse shape.
Record board serial, variant, date, ambient temperature, instrument settings and waveforms at each step. Stop on any unexpected rail, oscillation, heating, excessive current or clipping. Do not connect bias, detector or controller during analog bring-up.

1. Before ordering, confirm the fab stack and inspect all four copper layers, drills and 1:1 paper fit. Check U5, U8 and U9 against actual package drawings. Check that the manufacturer sees L2 ground, L3 VDD, 98 × 76 mm and four non-plated mounting holes.
2. With power off, check J4 polarity and continuity to the input of D3. Check for shorts between RAW, VDD and ground. Verify C6, C17 and C23. Lite must have R25, R26 and U9 with U2, U4 and U6 absent. Full must have U2, U4 and U6 with R25, R26 and U9 absent. Leave the optional reset branch empty.
   For Active, Hybrid and Damped, inspect all four C26 and C27 solder joints under magnification. Verify the combined 470 pF with an LCR meter where practical before assembly. Check each capacitor’s ends to U3 pin 5 and ground respectively, then C25 to R32 pin 2 and TP9. Continuity to the terminals cannot prove the capacitor value or detect an internal open circuit.

3. Apply current-limited 5 V at J4 with a bench supply. Start at 25 mA limit and investigate any current limiting before increasing. Scope startup and steady state at C16 (RAW), C4 (3.3 V), R9 pin 1 (2.5 V), C3 and C8 (about 1.655 V), U8 cathode (about 2.75 V, with C24 near 2.79 V) and C19 on Full (about 1.655 V). These are nominal checkpoints. Check reference stability over 4.75–5.25 V and power cycling. Monitor U8 response with controlled small perturbations on an isolated test fixture before any overload work.
4. With A14, Pico and generator disconnected, short J1 signal to J1 ground and check TP9 and TP7 with a ×10 probe and short ground spring at TP10. Look for a steady midpoint and inspect for sustained oscillation, particularly around 440–560 kHz. Stop and disconnect power if either output oscillates. Check C26 and C27 first. Remove the short before attaching a generator. Verify controller pin mapping, independent supply sequencing, GPIO levels and ADC limits first. Avoid backfeeding J4. Verify J2 with a scope before attaching the ADC. Use a short dedicated return. Program unity with acquisition paused and allow the midpoint to settle. Use a conditioned 50 Ω source calibrated into high impedance. Begin with 100 mV pulses peaking at 10 µs. Compare both polarities and each gain using 1.2 V divided by gain as the maximum nominal test amplitude. Log baseline, peak, ringing and recovery at J2.
5. Check sampling kickback and ADC settling against the selected controller's acquisition time. Collect quiet baseline records with identical bandwidth and gain on F and F6.3. Compare RMS, peak-to-peak, spurious triggers and spectral lines with SPI idle and in a separate switching test. Repeat with USB and the intended ground arrangement. Keep SPI idle during actual acquisition.
6. Replay A9 waveforms from a generator before sensor integration. Check unity and ×2. The model predicts clipping at ×4. Detector hookup remains on hold pending protection, reference, sequencing and ADC verification. Never connect high voltage to the analyzer.

## F6.3 bench connections

J4.1 takes +5 V and J4.2 is the supply return. J7 is a vertical BNC wired directly in parallel with J1. Connect the generator to J7 and leave J1 empty. Use the generator's high-impedance display setting and check the actual amplitude with a high-impedance scope input. There is no 50 Ω termination on this board. Keep the generator off until the board is powered and stable. Verify common ground before connecting instrument leads. Scope ground clips go to TP8 or TP10 only. Never float protective earth.

| Loop | Node | Nominal |
|---|---|---|
| TP1 | J4 supply before D3 | 5 V |
| TP2 | VDD | 3.3 V |
| TP3 | VREF | 2.5 V |
| TP4 | MID | 1.655 V |
| TP5 | P1, U1 output | Near MID at rest |
| TP6 | P2, U2 output or Lite bypass | Near MID at rest |
| TP7 | ADC after R4 | Near MID at rest |
| TP8 | Input ground | 0 V |
| TP9 | BUF before R4 | Near MID at rest |
| TP10 | Output ground | 0 V |

Use TP7 for the first output check. TP9 is directly on the driver. Minimize probe capacitance and check for probe-induced ringing. Set 0 to +100 mV pulses with 1 µs edges, 10 µs flat top and 100 Hz repetition. Confirm unity first with J3 unplugged. For variable gain follow the connection sequence below. With this amplitude stop at ×8 for the initial sweep. At ×1, ×2, ×4 and ×8 expect approximately 104, 208, 417 and 834 mV peak above baseline in Active mode. These peaks include overshoot. For gain, measure 10 µs after the rising edge starts, expecting 99, 198, 396 and 793 mV. These are first-pulse ngspice estimates using a 50 Ω source and two 10 MΩ, 12 pF probes, not measured tolerances. The model omits connector and loop parasitics. For a full sweep lower the input to 5 mV and check generator accuracy first.

### Detecting an open shunt capacitor

With the Pico and A14 disconnected, compare the actual input and TP7 on the same acquisition. Use the specified 1 µs edges, a 100 mV pulse into high impedance and unity gain. Record both peak above baseline and the plateau. In Active the nominal simulated peak is 104.2 mV. With C26 open it is 118.1 mV and with C27 open it is 113.0 mV. Investigate unexpectedly high peaks before connecting the Pico, even with a quiet baseline. Check the probe compensation and generator settings, inspect both capacitors and verify their values. These figures are diagnostic examples. Hybrid can mask a missing part, so a peak check alone cannot certify assembly. See [all modes](results/bench_faults.csv).

### TP9 peak check before attaching the Pico

Use the same 100 mV, 1 µs edge, unity-gain pulse. Check TP9 with a low-capacitance probe. These Full model values are mV above baseline. The provisional investigation threshold is approximately halfway to the nearer open fault. Probe loading, component tolerances and real PGA response can shift these figures. An overshoot flag calls for inspection. Passing the screen cannot certify the capacitors.

| Mode | Expected | C26 open | C27 open | Investigate above |
|---|---:|---:|---:|---:|
| Active | 104.3 | 118.4 | 113.2 | 108 |
| Hybrid | 104.6 | 120.0 | 114.3 | 109 |
| Damped | 100.2 | 110.9 | 106.4 | 103 |
| Wide | 100.6 | omitted | omitted | inspect any sustained ringing |

In Hybrid, TP7 alone can hide a missing part. The model samples TP9 without a separate probe load there. Remove C25 first during conversion to Wide. Never fit links while C25 remains. See [input restrictions](MANUFACTURING.md).

## Direct Pico connection order

Use a breakout with independently removable signal links. Establish common ground first with power off. Connect J3.1 to Pico GND (pin 3) and J2.2 to AGND (pin 33). Leave all signal links open. Power the original RP2040 Pico by USB and F6.3 separately at J4. Verify both supplies and scope TP7 first. With both boards stable and the generator off, connect J3.2–5 to GP2–5 respectively (clock, data, CS1, CS2). Reissue unity gain since startup commands were missed. Verify TP7 again before connecting J2.1 to GP26 (pin 31). Use the Full gain table only with Full. Keep the Lite gain within U1's range and leave SEL2 disconnected.

Stop pulses and acquisition, open ADC and SPI links, then remove power. Keep ground connected until the signals are disconnected. The 2.2 kΩ SPI resistors and 220 Ω output resistor do not prevent backfeed if either supply disappears. Do not rely on USB power remaining available. The [shared firmware notes](../chamber-a3/pico/README.md) refer to F2 Full and use the same header mapping.

## Optional F5 link with F6.3

Follow the [separate header table](../mca-01f5/link/README.md). Never connect both direct and switched harnesses. Test the link with dummy loads before attaching the Pico. Keep the same power sequencing precautions. Never reproduce the simulated overload steps on the analyzer.

## Preflight update

Use R5 and Full R6 at 15 kΩ. Check CS at the PGA pins against 0.3 and 0.7 times measured VDD. Use the updated 100 kHz firmware with a 5 µs guard interval on either side of the transfer. Keep wiring short and start with direct removable links. Scope the last clock and CS release as well as the first edge. Verify total bus capacitance and startup before adding the optional link.

J4 is a JST B2P-VH header, pin 1 +5 V and pin 2 return. Use a VHR-2N housing with VH contacts matched to the wire. Label both ends and meter the unplugged harness before connecting. A14 J1 remains 15 V XH. The new plug cannot protect against a miswired supply.
