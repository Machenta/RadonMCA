# F6.3 engineering checks

**Prototype hold.** The [schematic](MCA.pdf), [copper](copper.txt) and [wiring](wiring.txt) checks cover the shared board and both Active assemblies. The front-layer pulse path remains free of vias. DIV is now routed away from the top-layer gaps between the pads of R32, R33 and C25. It uses four vias and 63.4 mm of routed segments. The DC reference is filtered by C3. Check pickup with SPI idle and switching at the bench. No extracted layout parasitics were simulated.

The [independent copper reconstruction](connectivity.txt) checks four Gerbers and plated drills from the fabrication ZIP against a fresh schematic export. Test the real boards with the [worksheet](continuity.csv). Assembly variants use identical copper.

J4 now uses [JST VH](https://www.jst-mfg.com/product/pdf/eng/eVH.pdf) with 3.96 mm pitch and 1.70 mm nominal holes. Confirm finished hole tolerance against the 1.65–1.75 mm drawing range. Check the [1:1 fit sheet](fit.pdf), mating clearance, BNC J7 and TO-92 lead order against physical parts. Confirm stackup, solder mask and drill tolerances with the fabricator. Gerber and drill readback found 132 plated and four mounting holes. Gerbonara warned about the position of G90 in both KiCad drill headers. Readback matched the board.

[Filter sweeps](results/filters.csv) use the fitted U3B section with the TI OPA316 macro. Each population includes a nominal 50 pF load, followed by 16 combinations of 10 or 250 pF, source resistance near zero or 100 Ω and ±5% C25 and a joint ±5% change in C26 and C27. Wide omits all three capacitors so those corners repeat. C2 and R values are nominal. Predicted active cutoff spans 145–166 kHz and hybrid 108–125 kHz. Attenuation starts at P2. Pickup on the cable or the ADC bypasses some or all of it.

[Loop estimates](results/loop.csv) use a small voltage source in the follower feedback and the differential response including C25. One nominal point per mode and four additional load/source pairs with all filter capacitors except C2 at −5% were screened. The lowest estimated phase margin was 69.6°. This is a local check with a resistive source, typical macro and ideal rails. Verify the PGA driving the filter and check ringing at TP9 and TP7 on real boards.

[Regression results](results/regression.csv) cover 142 cases for each of eight builds. The checks compare filter parts in every transient deck to the corresponding BOM, check overload flags and compare shaped responses to rounded simulation baselines. Wide at 0.5 µs varies with PGA gain from about 94% to 96%. These checks detect changes in the model. They cannot establish accuracy on hardware.

[Generator tests](results/generator.csv) use 100 mV pulses at unity. Full Active peaks 4.35% above the actual input, Damped 0.27% above. These percentages compare peak to input. Settled gain is reported separately. Damped reduces mean Full 5 µs shaped height from 100.03% to 96.86% of ideal and drops 1 MHz rejection from 33.45 to 30.71 dB. Keep Active as the default for [A14 replay](results/a14-f6.2-modes.csv). Calibrate per mode and gain.

## Assembly faults

F6.1 could oscillate when C26 was missing. F6.3 divides its 470 pF into 270 pF and 200 pF on separate 1206 footprints. A single open leaves some shunt capacitance. A broken shared trace or two opens can still remove both. Fit both before C25. Remove C25 first when converting to Wide and omit all three capacitors before installing either zero-ohm link. Never run with mixed populations.

The [fault matrix](results/faults.csv) tests 100 mV pulses with 100 ns edges at unity. The zero column setting for extra buffer MHz uses the ordinary ideal output of the behavioral PGA. Settings 2 and 12 insert an illustrative dominant-pole follower with 300 Ω open-loop output resistance. These brackets are exploratory. They cannot qualify the MCP6S21. Idle covers 15–29 µs and late covers 70–90 µs. A quiet late interval does not establish correct gain or unconditional stability.

Across 36 individual shunt-open simulations the late BUF swing was below 1 mV peak-to-peak. With both open all 18 cases exceeded 2.5 V peak-to-peak. With links and capacitors incorrectly fitted, the exploratory source produced up to 875 mV peak-to-peak. The [bench-edge comparison](results/bench_faults.csv) repeats nominal and individual opens at 1 µs edges. A single open can corrupt pulse height even if the late output is quiet.

Each mode has a corners.csv and ripple.csv under results, with Active at the root. The sampled-load differences between HOLD and BUF include filter lag. The input clamp is common and the alternative R4/C2 comparison is Lite Active only.

Conditioned inputs only. Simulated ±10 V abuse crosses the PGA absolute voltage limits despite small estimated protection current. Never repeat those tests on hardware. The [bench sequence](bench.md) requires controlled power and removable signals. No hardware measurements or independent supply-fault qualification.


## F6.3 evidence

The schematic values and pin map were compared to F6.2 before reusing its model-only sweeps, sampled load, ripple, A14 replay and transient summaries. The 1,136 transient results were rechecked against all eight BOMs. The generator, fault cases, input-limit sweep and manufacturing checks were rerun. Layout changes have no representation in the lumped simulation.

MID now goes around R32 using two vias. DIV avoids the R33 rework area. The total plated hole count increased by two. KiCad and Gerber connectivity checks passed. The [assembly viewer](assembly.html) and silk carry fit-order guidance.

With both Wide links and only C25 left fitted, the exploratory 2 MHz buffer produced 581 mV peak-to-peak at idle in Full Active. The other two source assumptions did not reproduce that oscillation. The matrix includes the opposite mistake, leaving only the shunt pair. All mixed populations remain forbidden. See [manufacturing checks](MANUFACTURING.md).
