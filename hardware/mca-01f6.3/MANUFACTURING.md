# F6.3 prototype release candidate

**Hold for physical fit and fabricator confirmation.** Print [fit.pdf](fit.pdf) at 100%, check both scale bars, then trial the real parts without forcing pins. This 98 × 76 mm four-layer board uses the same component values and pin map as F6.2. The layout and silkscreen changed. No hardware was tested.

## Purchase one population

| Filter | Full | Lite |
|---|---|---|
| Active, preferred first build | [81 positions](purchase/Full-Active.csv) | [69 positions](purchase/Lite-Active.csv) |
| Wide | [Full](purchase/Full-Wide.csv) | [Lite](purchase/Lite-Wide.csv) |
| Hybrid | [Full](purchase/Full-Hybrid.csv) | [Lite](purchase/Lite-Hybrid.csv) |
| Damped | [Full](purchase/Full-Damped.csv) | [Lite](purchase/Lite-Damped.csv) |

Counts include formed test loops and J7. Housing and contacts are extra. Each list covers one complete build and provides Portuguese distributor search links. No stock, price or delivery guarantee. Existing candidates come from the F5 catalogue after checking design value and footprint. Filter MPN references include [270 pF](https://www.newark.com/kemet/c1206c271j5gactu/cap-270pf-50v-5-c0g-np0-1206/dp/68AC4884), [200 pF](https://www.digikey.com/en/products/detail/kemet/C1206C201J5GACTU/2215403) and [680 pF](https://uk.farnell.com/kemet/c1206c681j5gactu/cap-680pf-50v-5-c0g-np0-1206/dp/1800830). Confirm suffix, package and tolerances before purchase.

## Checks before fabrication

- J4 uses [JST VH](https://www.jst.com/wp-content/uploads/2021/08/eVH.pdf), pin 1 +5 V. Check 3.96 mm pitch, 1.70 mm nominal holes, finished hole tolerance against the drawing, housing latch and M3 tooling clearance. Verify the crimp fits the chosen conductor and insulation.
- J7 is [TE 1-1478204-0](https://www.te.com/en/product-1-1478204-0.html). The PCB shield pattern is 6.35 mm square with 1.524 mm holes and a 1.27 mm centre drill. Resolve the previously flagged 6.25 versus 6.35 mm discrepancy with a real sample. Leave J7 off and use J1 if uncertain.
- TO-92 holes are 0.8 mm with 2.54 mm spacing. Check formed leads and flat-face orientation against the actual parts. From the front in increasing X, [U5](https://www.microchip.com/content/dam/mchp/documents/OTH/ProductDocuments/DataSheets/22008E.pdf) is ground, RAW, VDD. [U8](https://www.ti.com/lit/ds/symlink/tl431.pdf) is REF, anode, cathode with local pads 3, 2, 1. Lite [U9](https://www.ti.com/lit/ds/symlink/lm4040.pdf) has the cathode in the centre and both outer pads grounded.
- Confirm [stackup](fabrication.txt), mask registration, finished drills and electrical testing for opens and shorts with the supplier. Use the [continuity worksheet](continuity.csv) on the bare board. The CAD checks cannot verify plating or solder joints.

## Input restrictions

Use conditioned pulses only. Begin at 100 mV and unity. For gain tests stay at or below 1.2 V divided by gain, measured at the board. Do not apply a 5 V logic signal. The [MCP6S21](https://ww1.microchip.com/downloads/aemDocuments/documents/MSLD/ProductDocuments/DataSheets/21117B.pdf) absolute input bounds are VSS − 0.3 V and VDD + 0.3 V. They are stress limits.

[36 simulated cases](results/input_limits.csv) use the isolated clamp, a 1.655 V midpoint, 10 ns edges, 10 µs width, 1 or 50 Ω source and 3.2–3.4 V supplies. At 3.2 V with a 1 Ω source, +5 V reached 3.565 V and −5 V reached −0.488 V. Both exceed the bounds. The ±1.2 V cases had at least 0.65 V margin to those bounds. These results depend on assumed diode and source models. Do not reproduce overloads on hardware.
