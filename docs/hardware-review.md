# RadonMCA electronics review

**Decision for the next prototype** — Keep the three OPA810 stages as a reference. Resolve the supply and bias discrepancies below before powering the affected assemblies. Then compare a buffered digitizer at the amplifier output with the original peak detector using the same injected pulses. This separates front-end noise from errors introduced while capturing the peak.

## Evidence and limits

This review uses *Final_Dissertation-1-Corrigido.pdf* (2023), especially PDF pages 31–43, 57–62, 63–71 and 77–80. Page numbers below count PDF pages including the cover. The appendix contains two schematic exports, a photograph marked **AMPLIFIER V3** and two bill-of-materials tables. The repository has no editable Fusion 360 board files, layout plots, Gerbers, assembled netlist, firmware or original scope traces. Observations about connectivity refer to the drawings. Actual population, copper, spacing, return paths and modifications remain unverified.

### Resolve before retesting

| Priority | Evidence | Required check |
|---|---|---|
| 1 · High-voltage test fixture | Figure 2.8, p. 31 shows C1 directly across the bias input. Table 4.6, p. 60 reports up to −800 V applied. The amplifier BOM, p. 80 names [Samsung CL10B472KB8NFN](https://product.samsungsem.com/mlcc/CL10B472KB8NFN.do) for C1/C2 and [CL10B103KB8NNN](https://product.samsungsem.com/mlcc/CL10B103KB8NNN.do) for C3. Both families are 50 V X7R. | **Keep this configuration unpowered.** If the table describes that fixture, C1 alone would see 16 times its rating at the largest setting. C2, C3 and R3 can also experience substantial voltage relative to ground. Have a qualified reviewer establish which assembly was used, its insulation, individual working voltages, stored energy, discharge path, enclosure and fault protection. Do not select parts on capacitance or nominal power alone. See [HSE isolation and competence guidance](https://www.hse.gov.uk/pubns/priced/hsr25.pdf). |
| 2 · Sample-and-hold supply | On p. 78, IC2 pin 4 appears connected only to C18 (470 nF to ground). Pin 2 is drawn grounded. The BOM names LF398AN. [TI LF398, pin table and sections 9.1.1–2](https://www.ti.com/lit/ds/symlink/lf398-n.pdf) identifies pin 4 as the negative supply and pin 2 as offset adjust. | A bypass capacitor alone cannot provide a DC supply. Check the original netlist and unpowered continuity, including the actual negative rail, offset wiring and logic reference. The working prototype suggests a missing connection in the export or a different assembly is possible. |
| 3 · Timer and Arduino levels | Page 78 labels the monostable supply and pull-ups D6V. Page 79 specifies CD74HCT123M96, while the drawing says 74123D. [TI specifies 4.5–5.5 V for HCT](https://www.ti.com/lit/ds/symlink/cd74hct123.pdf). The [Uno R3](https://docs.arduino.cc/resources/datasheets/A000066-datasheet.pdf) uses 5 V logic. | Read the package markings and resolve the actual rail. If HCT is fitted, use a regulated in-spec logic domain. Verify the comparator pull-ups, switch drive, hold logic, ADC input and interrupt levels, including overshoot and power sequencing. Changing only the logic supply can leave incompatible pull-ups. |

**Bias arithmetic needs reconciliation.** With the high-impedance diode assumption in §2.2, Figure 2.8 gives a junction fraction of 1 MΩ / (0.5 + 1 + 10) MΩ ≈ 8.70%. Table 4.6 gives 9.06/800 ≈ 1.13%. That factor of 7.7 is too large to explain by the BOM's 470 kΩ versus 500 kΩ R1 entry. Reconcile R2, loading, meter input resistance and measurement points. The chamber collection potential and the differential junction voltage are different quantities. Keep the low-voltage complete-system configuration (§5.1) separate from the high-voltage characterization fixture (§4.6).

## Reconstruct the assembled revision

| Item | Conflict or open question | Why it matters |
|---|---|---|
| Amplifier, p. 77 vs p. 80 | The drawing has U1–U3, 100 kΩ / 10 pF feedback at U1, 220 kΩ and 100 kΩ downstream. The BOM has IC1–IC3, CF, 330 kΩ and 2.7 MΩ values. The photo includes bias components absent from the drawing. | Do not fabricate from these as a matched set. Reconcile by net and function before assigning designators. In particular, STAGE_1_OUT and STAGE_2_OUT appear on the following inverting summing nodes in the drawing. Verify the pads before probing. |
| Comparator IC6 | The diagram says TLC393D. The BOM and text say TLC372. [TI TLC393](https://www.ti.com/product/TLC393) and [TLC372](https://www.ti.com/product/TLC372) list different typical delays. | Compare delay under the same overdrive and loading. Include pull-up rise time and threshold walk in the timing budget. |
| Peak storage vs final hold | Figure 2.16 depicts 100 nF. The timer drawing shows C_HOLD = **10 pF** and a separate C19 = 10 nF at IC2. The BOM lists C_HOLD = 10 nF and C19 = 100 nF. | Identify both physical capacitors separately. At a hypothetical 1 V/µs slew, I = C × dV/dt gives 10 µA, 10 mA and 100 mA for 10 pF, 10 nF and 100 nF. The three values imply radically different drive and leakage requirements. Verify diode population too. The BOM offers both 1N4148 and BAS70. |
| One-shots | Equation 2.10 gives approximately 0.45 RC. The two 15 kΩ / 10 nF pairs (R11/C21 and R13/C22) and 25 kΩ / 10 nF (R24/C7) drawn on p. 78 imply roughly 67.5, 67.5 and 112.5 µs. The text mentions 10–15 µs sampling and roughly 100 µs conversion. | These are estimates for individual pulses. Match the actual edges, polarity, overlap, retriggering and reset order using the fitted logic family and [timing curves](https://www.ti.com/product/CD74HCT123). Do not add pulse widths to infer dead time. |

Two additional schematic details deserve a targeted check before buying new components.

- On p. 78 the input blanking switch appears to shunt the output of the U4 voltage follower directly to ground during inhibit. That differs from disconnecting the incoming signal as described on p. 39. Check U4 output current and post-inhibit recovery against the [TS12A4514 ratings](https://www.ti.com/product/TS12A4514). Evaluate gating the comparator logic instead of loading the amplifier if the shunt is confirmed.
- C23, C24 and C48 appear as 10 nF loads on logic outputs. Verify population and purpose. A 5 V transition across 10 nF transfers 50 nC. Test whether those edges coincide with supply perturbations, delayed thresholds or a pedestal at the hold node. If the intent was pulse shaping, compare a defined timing network with a buffered output against the loaded gate.

## Where to improve spectral quality

### 1. Measure the input stage before changing op-amps

Table 4.5 on p. 58 gives 116.9 mV RMS on the custom board versus 29.42 mV on the reference. The conclusion instead says 20.42 mV. The custom peak-to-peak value is 240 mV. Check whether the RMS includes a DC offset, how bandwidth was limited and whether the same gain and shaping were used. The output RMS ratio alone cannot establish input noise or energy resolution.

- Use the existing test points once their nets are identified. With the high-voltage fixture excluded, characterize the electronics first with a dummy detector capacitance and a repeatable, known-charge pulser. Compare baseline mean, mean-subtracted RMS, frequency spectrum and peak width for identical pulses. Repeat with acquisition logic quiet, clocking and transferring over USB. Record bandwidth, termination and probe capacitance.
- Table 2.1 gives 2 nF at zero bias. Measure effective input capacitance at the actual operating point, including cable and coupling network. In the p. 77 circuit, 100 kΩ × 10 pF gives a 1 µs feedback time constant and a 159 kHz feedback pole. With 2 nF directly at the input, the simplified high-frequency noise gain approaches 1 + 2000/10 = 201. This is a sensitivity illustration. The coupling network, bias, detector impedance and parasitics change the result. See [TI OPA810 transimpedance design](https://www.ti.com/lit/ds/symlink/opa810.pdf#page=30).
- Preserve the short feedback loop, local input-plane cutout and close reference plane described in §2.2.7. Check whether the detector lead or test pad dominates input capacitance. Keep digital return currents outside this loop. In simulation sweep measured input capacitance, feedback capacitance and parasitic capacitance. Compare overshoot, settling, integrated noise and pulse-height bias before choosing any new feedback values.
- The drawn second and third stages have nominal inverting midband gains of 22 and 10. Each 10 nF / 10 kΩ input pair implies a high-pass corner near 1.59 kHz. Check undershoot and baseline recovery using pulse pairs. For short pulses, compare peak height with integrated charge over several shaping times. Optimize the measured peak width and separation rather than maximum amplitude.

### 2. Isolate peak capture errors

Use alternating small and large test pulses. Measure the error between the amplifier peak, buffered peak detector output, LF398 output at the ADC sampling instant and final code. Plot error versus previous amplitude and inter-pulse spacing. This distinguishes hold memory, incomplete reset and settling from input noise.

- For the two storage nodes evaluate C0G or low-absorption film parts at equal measured capacitance. The listed 10 nF Samsung is X7R. [TI's hold capacitor discussion](https://www.ti.com/lit/ds/symlink/lf398-n.pdf#page=15) explains the acquisition-time, hold-step, droop and dielectric-absorption tradeoffs. Avoid a blanket replacement of supply bypass capacitors.
- Check negative undershoot where the bipolar OPA810 chain meets each single-supply [TS12A4514](https://www.ti.com/lit/ds/symlink/ts12a4514.pdf). Its specified analog range is ground to the positive supply. Check charge injection and the first valid event after reset.
- Correlate supply disturbances with comparator and reset edges. Keep local bypass loops small, route the comparator and ADC reference returns away from the summing node, and test with and without USB connected under otherwise equivalent conditions. The original board already has bulk capacitance and a ground plane. Extra bulk alone is a poor first experiment.

### 3. Compare a simpler digitizer

Keep a reference path through the original timer. In parallel, evaluate a buffered capture at the final amplifier output, with known loading, input protection, anti-alias filtering and a stable reference. Start with recorded waveforms. Determine the shortest useful pulse and required bandwidth before choosing an ADC. Replay at multiple sample rates and resolutions, varying sample phase. Compare baseline-corrected peak finding, charge integration and trapezoidal shaping on identical records.

Chapter 6 reports a usable range of about 4 V. Assuming a 5 V, 10-bit ADC, one code is about 4.88 mV and 4 V spans about 819 codes. If the reported 116.9 mV were entirely AC noise at that same node it would correspond to about 24 codes RMS. It was measured upstream, so this is a scale comparison only. Increasing ADC resolution alone has no demonstrated benefit yet.

For the next digital interface, count triggers, accepted samples, clipped pulses, rejected pile-up and transport drops separately. At 115200 baud with 8N1, 11,520 payload bytes/s is the ceiling. A three-digit ADC value plus LF uses four bytes, at most 2,880 events/s before other overhead. The dissertation's 30,000/s figure cannot describe this text protocol. The 164-hour run's two peak totals (Table 5.2) average about 0.040 selected counts/s. These exclude noise and other triggers. Prioritize baseline stability and measured live time over link speed until the full trigger rate is known.

## Bench decision record

Use synthetic electrical pulses first. For each configuration retain raw traces, firmware revision, board photos, fitted BOM, measurement settings and the matching spectra. Change one variable at a time.

| Test | Compare | Decision |
|---|---|---|
| Quiet input and dummy capacitance | AC RMS and equivalent input charge noise at matched gain and bandwidth | If the first stage dominates, prioritize capacitance, compensation and shaping. |
| Fixed-charge amplitude sweep | Centroid, FWHM/centroid, residual from linearity, clipped fraction | Choose gain and converter range with headroom across the measured pulse distribution. |
| Pulse pairs and alternating amplitude | Missed events, baseline shift and second-pulse error vs delay | Set the measured recovery interval and validate the busy counter. |
| Original timer vs waveform replay | Identical pulse set, peak width, bias, false triggers, power and event losses | Replace the hold chain only if repeatable improvement justifies the cost and complexity. |
| Long baseline run | Temperature, supply, background and centroid drift | Separate electronics drift from chamber geometry, surface contamination and detector history. |

For a layout-level review, obtain the Fusion 360 schematic and board pair for each assembled revision, BOM with fitted substitutions, stackup and layer plots, both board faces and Arduino sketch. The most useful measurement files would be the Table 4.5 traces and synchronized amplifier, trigger, hold and ADC records. The limited CR39 comparison in Chapter 5 remains insufficient for a concentration calibration.
