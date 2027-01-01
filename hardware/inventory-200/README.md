# A18.1 Direct and F6.4 Full Active

Use these boards together with the adjacent purchasing workbook. These are prototype candidates derived from A18 Direct and F6.3 Full. The older fabrication archives remain unchanged. The earlier independent review applies to the earlier artwork only. No physical trial, new noise measurement or factory DFM is implied.

| Location | Selected component | Layout change |
|---|---|---|
| A18.1 R8 | Vishay Techno CRMV1210AF18M0FKEF, 18 MΩ ±1% | 1210 hand-solder lands |
| A18.1 C9 | [KEMET CBR08C339BAGAC](https://www.digikey.com/en/products/detail/kemet/CBR08C339BAGAC/2732331), 3.3 pF ±0.1 pF C0G, 250 V | 0805 hand-solder lands |
| Both J7 | [Amphenol RF 112404](https://www.amphenolrf.com/assets/file/4065785585) | 6.35 mm square, four 1.50 mm shell holes, 1.30 mm centre. Local footprint adapted from KiCad TE artwork. Body envelope updated and old STEP removed. |
| Both TP1–TP10 | [Keystone 5000](https://www.keyelco.com/product-pdf.cfm?p=1310) | 1.02 mm finished holes, 2 mm lands. Local version of KiCad miniature footprint. |

The resistor is listed under [18 MΩ chip resistors](https://www.digikey.com/en/products/filter/chip-resistor-surface-mount/18-mohms/52). Check the complete suffix. The 0805 capacitor is the only new smaller package. The 250 V component rating does not qualify the detector board for high voltage.

## Before assembly

1. Use only the individual candidate ZIP for each fabricator preview. The engineering bundle contains both designs. Confirm four layers in order F.Cu, In1.Cu, In2.Cu, B.Cu, 98 × 76 mm, nominal 1.6 mm and 35/18/18/35 µm copper. Confirm finished plated hole tolerances, electrical test, and the exposed guard on A18.1. Use each board's connectivity.txt to verify archive hashes. Gerbonara warns about KiCad's G90 header position and reads all drills.
2. Trial fit the BNC, test points and remaining connectors before soldering. Both BNC shells go to ground. All twenty eyelets are red regardless of net. Check net names before attaching a probe ground. On an unpowered A18.1 with R9/R10 installed and generator disconnected, check approximately 200 Ω from J7 centre to shell.
3. Follow each fit.csv. Keep the optional feedback branches unpopulated. Clean the summing area carefully. Check leakage, baseline noise, ringing and installed charge gain with a known injection. The nominal R8 × C9 time constant remains 59.4 µs. Stray capacitance and resistor excess noise can change with package and layout.
4. Recheck the eight Review lines, local pricing, minimums and freight before paying. Supplier counts are snapshots.

## Reproduction

Run boards.py with the original hardware tree present, KiCad 9.0.2 Python bindings and CLI, KICAD9_FOOTPRINT_DIR, Gerbonara 1.6.3 and Shapely 2.2. The script compares the original and revised pin maps, checks fitted references and revised drill coordinates, runs schematic parity, DRC and ERC, and reconstructs connectivity from the plotted copper. Each folder includes its own continuity worksheet.
