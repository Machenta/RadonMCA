# AFE A18 • ground-referenced charge amplifier

**Bare-board prototype reviewed. Assemble Direct first.** One 98 × 76 mm four-layer PCB and three mutually exclusive assembly lists. Start with Direct for the [A12 carrier](../afe-a12/carrier/Carrier.kicad_pro). Master KiCad files show Direct. Variants retain through-hole BNC calibration, SOIC amplifiers and hand-solder 1206 networks.

| Build | Fit | Omit | Documents |
|---|---|---|---|
| Direct | J6, R24, J5, J2 | J8, R25–R27, C22, D1, D2 | [Sheet](Direct/MCA.pdf) · [Fit list](Direct/fit.csv) |
| Filtered | J8, R25–R27, C22, D1, D2, J2, J5, J6 | R24 | [Sheet](Filtered/MCA.pdf) · [Fit list](Filtered/fit.csv) |
| Coupled | J8, R25–R27, C22, D1, D2 | J6, R24, J5, J2 | [Sheet](Coupled/MCA.pdf) · [Fit list](Coupled/fit.csv) |

Leave JP4 open for commissioning. Never fit R24 and R25 together. Assembly checks enforce this in the files. There is no physical interlock. J8.1 and J8.3 share ground with the BNC, computer ground when connected and supply return. J8.2 is a high-impedance charge input with a provisional ±2 V design envelope including transients. This is a screening target, never a voltage drive specification or validated rating. No generator, hot plugging or high voltage at J8. Use J7 for calibration.

**Low voltage only.** A18 excludes the HV study. C22 and the input clamps provide no safety isolation. Never connect a floating or high-voltage detector. Use the Direct assembly for first validation. Reserve J8 for ground-referenced low-voltage dummy experiments.

## Manufacturing review

[Fabrication notes](FAB.md) · [Layout measurements](results/layout.txt) · [Continuity](connectivity.txt) · [1:1 fit sheet](fit.pdf). One four-layer PCB, hand assembled. The [reviewed 11-file fabrication archive](A18-prototype-Gerbers.zip) passed independent artwork review. Request board-house DFM and electrical testing. Physical fit and performance remain unverified. No order has been placed.

## A18 changes and evidence

J7 is the only calibration input. J8 moved clear of the BNC. R27 feeds antiparallel through-hole D1 and D2 ahead of C22. This adds capacitance and noise. Two vias connect the exposed guard region. The 1 mm front-layer contour is 91.9% guarded around BLOCK and 73.5% around SUM. Check continuity from TP5 to each exposed strip with power off. Calibration pickup and humidity sensitivity require measurement.

The single-supply [OPA2316 layout guidance](https://www.ti.com/lit/ds/symlink/opa2316.pdf) calls for one local 100 nF low-ESR ceramic per package. C7 and C8 are X7R 1206 with 0.5 mm front copper to pin 8 on U3 and U4. Pad centres are 2.364 mm apart and the capacitor ground vias are 1.438 mm from pad centres. Pin 4 goes to the ground plane. C3 provides bulk storage. C6 filters DIV, C9 sets charge gain, C14 and C16 shape feedback, and C15 filters the U4B input. All five were moved closer to their stages. An extra capacitor on SUM would increase detector loading.

[36 pulse cases](results/coupling.csv) use 267 fC, 95 or 500 pF, 2/100/150 nA, and 0/50 pF added lead capacitance. At 95 pF, 2 nA and no added lead capacitance TP8 peaks are 553 mV Direct, 545 mV Filtered and 546 mV Coupled. Direct still saturates at 150 nA in base. [Reduced noise estimates](results/input-checks.csv) at 95 pF give 0.871, 0.967 and 0.968 mV RMS respectively. D1/D2 use a generic 4 pF silicon model. Real leakage, matching, cable pickup and temperature need validation. [U3A loop screens](results/input-loop.csv) approximate the clamps as 8 pF and 9 MΩ in parallel. The TI model uses source stepping after a failed direct operating-point attempt. This excludes whole-board interaction.

[24 sequencing cases](results/sequencing.csv) cover 1, 10 and 100 ms bias edges, two detector capacitances, two power sequences and both AC assemblies. The reduced model predicts peak absolute J8 voltage 0.352 V or less. This clears the ±2 V target in those cases only. Ordered startup can transiently forward-bias the dummy by 0.21 V. No hot plug or fault rating is established.

## AC dummy validation after Direct

Use the relevant fit list with R24 and JP4 open. **Both D1 and D2 bands face left** with the front lettering upright. Match both bands to pad 1 and the K marks. The copper connects D1 cathode to AUXQ and D2 cathode to ground. Fit neither diode on Direct. Validate Direct before powering an AC assembly. Shield glass diodes from light during noise tests and record temperature. Start unpowered. Filtered uses a split low-voltage harness with anode at J8.2, cathode at J6.2 and J6.1 unused. Use J5 2–3 with a ground-referenced external 10 V bias at J2. Coupled uses a separately biased dummy at J8.2 and J8 ground. Leave J6, J2 and J5 absent. J8 supplies no bias.

Start with a dummy capacitor and zero bias. Check the Direct rail and guard tests below, omitting unused bias nodes. Allow at least 0.6 s for settling and confirm TP6 is stable. Ramp dummy bias over at least 100 ms while monitoring J8.2, TP6 and TP8. Stop on excursions beyond ±2 V at J8, sustained clipping or oscillation. Remove bias before board power. Measure leakage and recovery before any sensor trial. J7 tests the common amplifier downstream of the input protection. It cannot calibrate upstream charge loss. Subsequent tables and the bench card cover Direct.

[KiCad](MCA.kicad_pro) · [Complete single-sheet schematic](MCA.pdf) · [Layers](layers.pdf) · [BOM](bom.csv) · [Bench card](Bench.pdf) · [Lab workbook](Lab-template.xlsx) · [ERC](erc.txt) · [DRC](drc.txt)

Follow the signal from J6 through U3A, the pole-zero network and both U4 stages to J4 on the A2 sheet. J7 injects calibration charge at SUM. The long lower return wire feeds detector bias to J6.2. Only VIN, VDD and ground use repeated labels. Red crosses mark positions omitted in the initial population.

## Direct calibration and bias

J7 is a vertical through-hole BNC. Use only one generator. The centre pin goes to TEST and all four shell pins go to board ground. Measure the input at the J7 BNC tee with a high-impedance probe. There is no 50 Ω termination. Check the actual BNC shield pin spacing against the [printable fit sheet](fit.pdf) before ordering. The footprint uses a 6.35 mm square pattern. Provide mechanical support. [Gerber connectivity](connectivity.txt) and [bare-board checks](continuity.csv) cover the exported artwork.

R24 replaces JP3 and is a fitted 1.5 kΩ 1206 resistor. With power off, detach the detector cable at J6 before generator calibration. The [12 BNC simulations](results/bnc.csv) use 50 Ω source resistance, 50 or 150 pF lumped cable loading and 1–10 pF at the empty J6. A 667.5 mV open-circuit step gives 534 mV on the board and approximately 549 mV above baseline at TP8. Set levels using a scope. The 32 injection targets assume the stated voltage at TEST and 3 pF at the open connector.

With J5 on 1–2, the 15 V input feeds R1 and the U2 TL431 shunt set by R2/R3. R4/C4 and R5/C5 filter the cathode supply. U1 provides 5 V and R6/R7 set U3A's non-inverting input near 2.5 V. Feedback holds SUM near that level, with R24 connecting the anode. The nominal 95 pF, 2 nA simulation gives +12.561 V cathode and +2.500 V anode relative to ground, or 10.060 V reverse bias. With J5 open the cathode supply is disconnected. J2 is for external positive low-voltage bias only.

The dissertation's Figure 2.8 and Table 4.6 used a negative supply, a divider and capacitive signal coupling. The reported −400 V applied and −4.53 V junction reading were different quantities. A18 Direct uses a direct low-voltage input. It has no high-voltage isolation or field supply. Never connect chamber HV to this board.

The A18 Direct detector, calibration and option simulations were rerun. The historical F5 replay, cable, corners, capacitance, alternate amplifier, loop and tolerance tables below are inherited model references. They do not measure layout effects or qualify F6.3.

## A14 design background

U3 and U4 now have direct 0.5 mm wide front copper from pin 8 to C7 and C8 respectively. R16 moved. R23 isolates the guard copper from the MID buffer by 1 kΩ. TP5 measures GUARD after R23. The shaper takes MID directly. R17 is now 330 Ω for cable drive. Check the installed C9 and C10 values, including stray capacitance. Confirm ±0.1 pF C0G availability in the chosen footprint before procurement.

[Verification](results/verification.txt) includes the four exposed guard strip centerlines, the two power bridges and C17.1 guard coverage. The front GUARD zone occupies 259.3 mm² and covers 84.2% of the contour 1 mm outside C17.1. SUM has no vias. The main guard region has two stitching vias. TP5 alone cannot verify continuity to that pour. Inspect cleanliness and measure leakage in humidity. Guarding is partial.

[Loop estimates](results/stability.csv) use isolated TI macro stages with ideal references. The 55 pF guard case gives 65° including 15 pF local MID loading. Fable independently estimated 63° with double injection and about 40° without isolation. The final 330 Ω driver gives 63° at 50 pF in AC mode. These numbers come from separate tests. Fable's driver check preceded the final R17 change. All 46 rows clear 60° in our typical model. Some operating points needed numerical shunts. A coupled whole-board loop test did not converge reliably. Check loaded step response, ringing and rail interaction in hardware.

[600 sensitivity trials](results/tolerance.csv) use a single-pole approximation, independent uniform signal resistor ±1% and capacitor ±5% spreads, C9 ±0.1 pF, C13 ±20% and 0–0.4 pF extra feedback. For 267 fC, the 5th to 95th percentile height spans 480–542 mV in base at 95 pF and 2 nA. At 500 pF and 150 nA the intervals are 369–399 mV for A and 213–226 mV for AC. These ranges describe assumed variation only. Calibrate each assembly.

## Population plan

All additions are parallel 1206 hand-solder positions marked DNP in KiCad. Use 1% resistors and C0G capacitors. Leave the fixed parts fitted. Power down, unplug the sensor assembly at J6, discharge, rework, clean, dry and inspect before reconnecting. Avoid headers or toggle switches at SUM. Their added capacitance and surface leakage are particularly difficult to characterize. For frequent comparison use multiple board populations to reduce pad wear.

| Group | Populate together | What changes |
|---|---|---|
| Base | None | R8 = 18 MΩ, C9 = 3.3 pF. A12 nominal values. |
| A | R21 2.2 MΩ and R22 1.54 kΩ | R8 effective 1.960 MΩ, R11 effective 1.374 kΩ. Trade conversion gain for DC headroom. |
| B | C17 3.3 pF and C18 4.7 nF | Feedback 6.6 pF and coupling 9.4 nF. Lower CSA excursion for a given charge. |
| C | C19 560 pF, C20 15 nF and C21 680 pF | Double the three U4 capacitors. Longer peaking time, reduced white noise and increased overlap risk. |

Use the sum of letter groups for AB, AC, BC and ABC. R24 is fitted by default. JP4 remains an output commissioning link. Recalibrate after each change. Retain SOIC-8 OPA2316ID for both dual amplifiers. The earlier AD8656ARZ U3 comparison is a linear noise sensitivity study only. No validated drop-in alternative, digitally switched feedback, extra ADC or onboard environmental monitor is claimed.

### Design rationale

The idle output is approximately 2.5 V minus the total DC input current times effective feedback resistance. The slope changes from 18 to 1.96 mV/nA with A. For a fast pulse, the ideal CSA step is −Q/Cf. At 267 fC, the ideal magnitudes are 80.9 and 40.5 mV. The shaped J4 peak also depends on the charge collection time, amplifier bandwidth and filter response.

The pole-zero network has a zero time constant of R11 × C12 × C13 / (C12 + C13). This should track R8 × C9. At nominal values these are about 59.4 and 59.4 µs. A moves them to about 6.42 and 6.47 µs. B approximately doubles both. Actual C13 capacitance, C9 tolerance and stray feedback require tail measurements. C changes the first U4 pole from 4.85 to 9.70 µs and the passive pole from 4.95 to 9.90 µs. The final non-inverting stage also has a zero. The complete response is not a single RC.

## Simulated detector path

[36 operating points](results/options.csv) · [Full and Lite base replay](results/f5.csv) · [Baseline overload](results/pulses.csv) · [Lead capacitance](results/cable.csv) · [Feedback corners](results/corners.csv) · [Ramp](results/ramp.csv)

Nominal 95 pF, 2 nA, internal bias and 267 fC deposited in 100 ns. The ranges are channel numbers from the F5 Full unity-gain replay with the Pico algorithm at 100 phases.

| Mode | J4 peak mV | Time µs | RMS mV | Peak/RMS dB | Pico |
|---|---:|---:|---:|---:|---|
| base | 546.9 | 11.68 | 0.862 | 56.05 | 334–338 |
| A | 395.0 | 10.13 | 0.729 | 54.68 | 240–244 |
| B | 420.1 | 13.80 | 0.625 | 56.55 | 257–259 |
| C | 317.1 | 18.44 | 0.412 | 57.73 | 195–195 |
| AB | 319.2 | 12.01 | 0.575 | 54.88 | 195–197 |
| AC | 212.1 | 16.16 | 0.362 | 55.36 | 130–130 |
| BC | 270.9 | 21.92 | 0.340 | 58.03 | 166–167 |
| ABC | 190.7 | 19.12 | 0.326 | 55.34 | 117–117 |

Start with base as the reference. Try C on a quiet detector, then BC if the longer pulse is acceptable. A is the first choice when the board and detector together draw hundreds of nA. Compare the same physical detector and record temperature, RH, cable position and probe bandwidth. The 0.30 dB difference between C and BC is too small to choose hardware from this model alone.

At 500 pF and 500 nA the base CSA rails. A idles at 1.520 V and produces 402.7 mV at J4, 3.073 mV RMS and bins 245–248. It still produces a pulse at 1 µA in the model. At 1.2 µA minimum CSA voltage falls below the 100 mV screening margin. At 1.5 and 3.3 µA it rails. Treat 500 nA as a candidate test case. No SLCD sample has been measured. A does not guarantee operation at the N5 data-sheet maximum.

### Evidence limits

The default simulation preserves A12's electrical model. A18 copper and empty pads change parasitics. Adding 0.4 pF across feedback drops base from 546.9 to 492.1 mV. This is a sensitivity test. Parasitics have not been extracted. The TI OPA316 macro represents each OPA2316 section. The rail is ideal and TL431 behavioral. Guard loading, lead and contact terms are lumped. The reduced startup simulation reaches approximately 11.51 V differential and briefly reverses polarity by a few mV. Check actual insertion, startup, brownout, shutdown and disconnected states on a dummy before authorizing a sensor. External bias requires a common return and qualified current-limited source. R19 alone cannot protect against wrong polarity or overvoltage.

The separate single-pole linear model integrates white voltage, resistor and shot noise over 10 Hz–10 MHz. No flicker, vibration, ambient pickup, real PCB leakage or ADC noise. F5 replay uses an approximate load during AFE simulation and drives a separate behavioral F5 deck with the resulting voltage. Sampling assumes 500 kS/s, ideal 3.3 V 12-bit conversion and one isolated positive pulse. All 900 phase trials returned one event. The results cannot establish resolution, stability, count-rate capability or alpha transmission. 

## First experiment

1. Inspect U1/U2 pin numbering, connector orientation, guard clearances and socket fit against real parts. Follow the [A12 mounting instructions](../afe-a12/README.md). Fit R24. Leave J5, JP4, the option groups, detector, external bias, F5 and Pico disconnected. Verify resistance between rails and ground. Inspect the J6 guard gap for solder bridges and check TP5 continuity to each exposed guard strip. With power and instruments disconnected and R9 and R10 fitted, measure about 200 Ω between J7 centre and shell. A near-zero reading requires inspection of the flange and TEST trace before calibration.
2. With current-limited regulated 15 V on J1.1 and ground on J1.2, check TP1 through TP3 for 15, 5 and approximately 12.55 V, then TP5 and TP6 near 2.5 V. TP4 floats with J5 open. Stop on abnormal current, heating or oscillation.
3. Ground probes at TP9/10. Use J7 centre referenced to its shell and measure the actual voltage under its 200 Ω DC load. Start at 133.5 mV, 100 ns rise time, 1 ms high and 2 ms period. The 100 Ω divider and 1 pF C10 give nominal Q = C10 × ΔV/2. Never probe SUM. Compare the first positive input edge with [32 modeled targets](results/scope.csv). The 534 mV input should yield approximately −80 mV at TP6 and +549 mV at TP8 for base with J4 isolated. Check falling-edge recovery separately. Record measurements in a copy of the workbook.
4. Isolate all supplies before every change. Verify TP4 and TP5 discharge. Leave R24 installed. Disconnect the generator. Start with a dummy capacitor on the cable. J5 takes one shunt, 1–2 internal or 2–3 external. J2.1 is nominally +12.5 V to J2.2 for external operation. Check differential reverse bias and power transients. J6.1 anode, J6.2 cathode. Remove power and unplug the harness before soldering. Avoid heating the photodiode.
5. Check TP6 idle with and without a dark sensor, along with baseline drift. Stop if the CSA approaches a rail. After validating output and power sequencing, fit JP4 with 0 Ω and use the MCA J1 at unity with its BNC empty. Do not feed TP8 directly to the Pico. Repeat the pulser sweep and compare count, centroid and width while varying phase. Test background separately.

## Reproduce from this directory

Use KiCad 9 with pcbnew, g++, cc, pdfunite, curl, ngspice 44, Python with NumPy 2, openpyxl, matplotlib, Gerbonara, Shapely and reportlab. Set KICAD9_FOOTPRINT_DIR to the standard libraries. Keep the sibling A12 carrier, F5 decks and Pico pulse.h. The simulator downloads a digest-checked TI model. Regeneration overwrites generated outputs including the blank workbook.

```sh
python3 generate.py
sh check.sh
python3 assemblies.py
python3 simulate.py
python3 coupling.py
python3 inputs.py
python3 sequencing.py
python3 capacitance.py
python3 bench.py
python3 bnc.py
python3 corners.py
python3 cable.py
python3 replay.py
python3 experiment.py
python3 stability.py
python3 tolerance.py
python3 ../preflight-a18/check.py
python3 connectivity.py > connectivity.txt
python3 verify.py > results/verification.txt
python3 layout_checks.py > results/layout.txt
cp ../preflight-a18/A18/fit.pdf .
python3 lab.py
python3 package.py
```
