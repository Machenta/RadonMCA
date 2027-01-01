# MCA-01 F6.7 • Full Active prototype

**Bench candidate only.** Use this directory's [schematic](MCA.pdf), [board](MCA.kicad_pcb), [fit map](fit.csv), [bare-board quote](FAB.md) and [wiring](WIRING.md) together. The AFE stays at A19.3 H and the carrier at C3.1 dummy. No HV. The previous directory's shopping list is for F6.6. No Lite, reset or other filter configuration is validated here.

## What changed

* U3 and U4 are [OPA2320AIDR](https://www.ti.com/product/OPA2320/part-details/OPA2320AIDR) dual SOIC-8 devices. The second channels still drive the active filter and midpoint monitor. A19.3 retains OPA2316IDR. Both MCA reference drivers retain slow feedback and 220 nF local compensation. R12 and R15 are 33 mΩ each. R13 remains 1 Ω.
* Each PGA reference has four [100 µF, 10 V, 1210 X5R parts](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM32ER61A107ME20-01A.pdf) plus 100 nF. The first stage uses a wide 1.6 mm bottom feed to the local bank. The new C30 and C31 connect to the second bank via the C22 branch. C28 goes from U6 pin 5 to ground. C29 bypasses pin 6 directly to ground in parallel with R13 and C11, following [TI §9.4.1.1](https://www.ti.com/lit/ds/symlink/ref50.pdf). U9 was moved for clearance. Leave U9 and R26 empty.
* [Gerber reconstruction](connectivity.txt) matched 227 pads, 44 nets including isolated pins and 137 plated holes against the schematic. No shorts, opens or orphan copper groups. [ERC](erc.txt) and [DRC](drc.txt) passed with parity. Gerbonara accepts the KiCad drill files with a G90 placement warning. Check the supplier's drill preview and require electrical test. U6.5 is the only pre-existing pad whose net changed. All existing connector functions and mounting locations are preserved.

## Reference and filter evidence

[Microchip §6.1](https://ww1.microchip.com/downloads/en/DeviceDoc/21117B.pdf) recommends at most 0.1 Ω at each PGA reference for gain accuracy. Our 1 Hz to 200 kHz evaluation band and additional 1 MHz check are engineering screens.

| Model at 25 °C | MID peak Ω | MID2 peak Ω | MID / MID2 phase margin |
|---|---:|---:|---:|
| F6.6 nominal | 1.0700 | 1.0502 | 88° / 86° |
| F6.7 nominal | 0.0794 | 0.0780 | 74° / 73° |
| F6.7 at half capacitance | 0.0918 | 0.0870 | 61° / 62° |
| F6.7 at 35% | 0.1118 | 0.1055 | 54° / 55° |

* [Reference sweep](reference.csv) includes approximate distributed trace resistance, inductance, estimated ESR and ESL, two separate C30/C31 branches in series along the stub and a small-signal return-ratio injection. The model approximates each bank's geometry. It omits ground-plane and package coupling, actual clamp paths, manufacturing spread and the PGA load in the impedance measurement. The numerical 35% stress case fails the impedance target. Confirm at least 200 µF effective per bank at working voltage over intended conditions, then measure impedance and stability. No exact derating curve has been verified.
* [Load step](step.csv) uses 1 mA, 25 µs, 100 ns edges. The simulated peak excursions are 101 and 61 µV. [Startup](startup.csv) takes about 227 ms to reach ±2 mV of the divider target with the 3.3 V rail already stable and a prescribed 100 µs reference ramp into R9/R10 and C3. This excludes U6 NR startup and regulator current limiting. It cannot certify power sequencing.
* [Active filter](filter.csv) covers 10–250 pF loads and two source impedances. Nominal cutoff is approximately 157 kHz. [Pulse screen](pulse.csv) uses complex ngspice responses with a linear one-pole model for each PGA, a 4.9 kΩ ladder approximation and eight gain codes at 1 and 10 kHz repetition. Pulses peak at 2, 10 or 20 µs. The largest modeled departure from an ideal reference drops from 0.123% to 0.030%. This isolates the reference contribution. It excludes slew, saturation, noise, offset, ADC sampling and absolute calibration error.

## First article and order gates

1. Confirm the standard stack and finished holes in [FAB](FAB.md). Check [bare-board continuity](continuity.csv) before fitting components. Require electrical test. Use one assembly first.
2. Start with the AFE, generator, Pico and PGAs disconnected. Check 5 V input polarity and use current limiting. Observe RAW, VDD, VREF, DIV and reference buffers during startup and turn-off. Use TP4 and C19 pad 1 for MID and MID2 respectively, with a short ground spring at a ground pad. J6 monitors only MID. Verify steady operation before fitting the PGAs. Confirm the actual pin voltages again at both PGA pin 3 locations with the devices fitted.
3. **Power-down requires bench validation.** See the [S1 shutdown fixture](shutdown/README.md) and its [alternative 78-line quote import](shutdown/Mouser-S1.csv). The unchanged board alone has no guaranteed shutdown path. [Charge bounds](sequencing.csv) give about 662 µC per nominal bank. Dropping from 1.655 V to 0.3 V in 5 ms would require an average 108 mA sink per bank. This is a charge balance, not a clamp-current prediction. Check for backfeeding and reference or input excursions outside the device limits on ramp, disconnect and brownout. Do not rely on internal diodes. If tracking fails, provide controlled discharge or sequencing before fitting the remaining ICs or connecting external equipment.
4. Check for ringing, DC drift and rail droop with actual bank values. Measure reference response with a small known AC current at each PGA reference using baseline subtraction and a low-noise differential measurement. Check pulse heights at all intended gains, both polarities and different repetition rates. Verify the complete J2 swing before attaching the Pico. F6.6 parts can be trialled as a complete fallback set on these footprints, omitting C30/C31. The changed copper and U6 bypass still require revalidation.

## Current purchasing plan

Use [Components.xlsx](Components.xlsx) for the delivered estimate and [Mouser-with-spare.csv](Mouser-with-spare.csv) for the recommended parts order with three OPA2320s. [Mouser-components.csv](Mouser-components.csv) omits the spare. [Mouser-one-set.csv](Mouser-one-set.csv) gives exact placement quantities plus the J5 shunt. Use only one import. All exclude the held photodiode, which is included in the budget pending mounting tests. The [inventory by value](Inventory-by-value.xlsx) includes only Mouser stock. Satkit has been dropped. The older project plan below is retained for comparison.

## Purchasing and reproduction

[Portugal workbook](Portugal.xlsx) and [combined materials](Materials.csv) include five bare boards per design, a single assembly, spare stock, held detector, optional parts and allowances. [Changes](Changes.csv) compares a fresh purchase with the previous plan. [Mouser review import](Mouser-review.csv) excludes the held die but includes the optional pair and spares. [MCA parts](parts.csv) covers only fitted quantities. Pricing is indicative. Do not order from both lists. Confirm rates, stock and [open items](Open-items.csv) at checkout.

Run `bash check.sh` here with KiCad 9 and its libraries, pcbnew, Gerbonara, Shapely, ngspice and NumPy. The checks use locally cached [TI SBOM437](https://www.ti.com/lit/zip/SBOM437) and [SBOM885](https://www.ti.com/lit/zip/SBOM885) files in the afe-a5 build directory. The OPAx320-Q1 macro is TI's single-channel family model. The script checks model hashes, retries operating points using numerical aids and rejects implausible DC results. Use `python3 basket.py` with XlsxWriter after the audit to regenerate the purchase files. Run `/usr/bin/python3 build.py` only to regenerate KiCad and Gerbers from F6.6. Recheck the new archive and its hash after regeneration.

## Parts explorer

Open [index.html](index.html) locally in a browser. The page embeds the parts, package examples, CSV downloads and placement data. Rebuild with `/usr/bin/python3 catalog.py` after regenerating the basket. Package illustrations are representative. The optional spare changes the review import only and adds €4.39 gross at the indexed rate. The default basket still buys five dual op-amp packages across the two boards.

## Earlier inventory plan (superseded)

The [inventory changes](Inventory.csv) add 80 × 100 nF, 40 × 1 µF, 20 × 10 µF and 20 × 10 nF to the original F6.7 basket. The 100 nF and 1 µF purchase quantities include board use. All four inventory lines are 1206 X7R. Keep the existing 1210 capacitors and AFE C6. The [Satkit list](Satkit.csv) covers a 680-piece kit, two prototype boards and two metres of heat-shrink for €7.28 incl VAT. These replace the old kit, adapter allowance and part of the shield allowance. Keep all specified PCB resistors. [Shipping](https://satkit.pt/envios-y-devoluciones) is calculated at checkout. Enter it in the Satkit tab of Portugal.xlsx. The combined estimate is €264.09 before Satkit shipping. Optional tools are excluded. Supplier-level VAT rounding can differ by one cent. No orders placed.
