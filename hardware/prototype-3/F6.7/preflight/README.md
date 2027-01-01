# Prototype order review · 30 December 2026

All three candidates passed fresh KiCad 9 ERC, all-track DRC and schematic parity checks. The matching reports and ZIP hashes are in this directory. The connectivity scripts reconstructed copper from the archived Gerbers and plated drills against freshly exported schematic netlists. No opens, shorts or unassigned copper islands were detected. Gerbonara warned about the KiCad G90 header position. Check drill locations in the fabricator preview and require electrical test.

| Design | Copper pads excluding NPTH | Nets | PTH / NPTH | Status |
|---|---:|---:|---:|---|
| A19.3 H |157|32|68 / 4|Quote for one bench assembly|
| F6.7 Full Active |227|44|137 / 4|Quote, power sequencing still open|
| C3.1 |4|2|2 / 4|Dummy carrier trial only|

The component list covers all 61 AFE and 85 MCA fit references once each. JP4 is additional and left open initially. C3.1 J1 shares the PH header with the AFE. The front pad routes to pin 1, the rear to pin 2. Verify the actual cable end to end. The carrier route is 7 mm square with 1 mm corner radii. Confirm finished PH holes 0.75–0.80 mm and the BNC, guard and stack requirements in the two FAB files.

## Electrical decisions

- Each PGA pin 3 connects directly to its reference bank. R12 and R15 isolate the buffer outputs, not the PGA pins. The [Microchip absolute limit](https://ww1.microchip.com/downloads/en/DeviceDoc/21117B.pdf) is VDD + 0.3 V. A nominal 400.1 µF bank starting at 1.655 V would have to lose 542 µC to reach 0.3 V. In 5 ms this requires 108 mA average per bank. At +20% capacitance the figure rises to 130 mA. These are endpoint requirements, not predicted IC currents. Neither a guaranteed discharge path nor tracking throughout a brownout has been demonstrated. A rapid collapse cannot be signed off. Before a full build, qualify shutdown on a representative fixture or provide controlled sequencing. Check both references against the instantaneous VDD with PGAs absent first.
- The [Murata part](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM32ER61A107ME20-01A.pdf) needs at least 50 µF effective per part on average in each four-part bank for the tested 200 µF design screen. At −20% initial tolerance, the remaining combined retention factor must be at least 62.5% relative to 80 µF. Obtain exact bias data at 1.65 V, allow for temperature and aging, and measure. See reference.csv in the parent directory for the failing 35% case. No measured margin claimed.
- [SLCD-61N5](https://www.advancedphotonix.com/wp-content/uploads/2015/07/DS-SLCD-61N5.pdf) is described as solderable. The generic lead instructions do not define reliable joints to the front strip and rear die contact. Verify materials and attachment with the supplier and trial the rear loop, support, insulation and retention on a dummy first. Detector excluded from the import. Use charge injection for initial tests.

No production release or purchase. The quoted boards are low-voltage only.
