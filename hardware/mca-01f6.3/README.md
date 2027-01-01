# MCA-01 F6.3 · selectable analog output filter

**Engineering prototype. Fabrication on hold.** Lite and Full share a 98 × 76 mm four-layer PCB. Keep the A14 amplifier and Pico separate. F6.3 keeps the F6 filter topology and adds rework instructions on the silkscreen. J4 now takes a 3.96 mm JST VH plug for 5 V. A14 retains its 2.50 mm XH plug for 15 V. Choose one BOM from the table. The master circuit and both KiCad assembly projects show Active. Component changes require power off and recalibration. SPI still controls PGA gain only.

| Build | R32 and R33 each | C25 / C26 / C27 | C2 | Full | Lite |
|---|---|---|---|---|---|
| Wide | 0 Ω | omit all three | 470 pF | [BOM](Full-Wide-BOM.csv) | [BOM](Lite-Wide-BOM.csv) |
| Active | 1.50 kΩ | 1 nF / 270 pF / 200 pF | 470 pF | [BOM](Full-Active-BOM.csv) | [BOM](Lite-Active-BOM.csv) |
| Hybrid | 1.50 kΩ | 1 nF / 270 pF / 200 pF | 4.7 nF | [BOM](Full-Hybrid-BOM.csv) | [BOM](Lite-Hybrid-BOM.csv) |
| Damped (experimental) | 1.50 kΩ | 680 pF / 270 pF / 200 pF | 470 pF | [BOM](Full-Damped-BOM.csv) | [BOM](Lite-Damped-BOM.csv) |

Install C26 and C27 before C25. Remove C25 first. Always fit both resistors or both zero-ohm links. Use 1% 1206 resistors and 5% C0G 1206 capacitors. Partial candidate MPNs are Yageo RC1206FR-071K5L and RC1206JR-070RL, and KEMET C1206C102J5GACTU, C1206C471J5GACTU and C1206C472J5GACTU. Leave R4 at 220 Ω. Start A14 plus Pico at unity with Active. Try Hybrid for stronger RF attenuation. Compare Damped for step-like signals. For short pulses start with Wide.

P2 drives R32, SKJ, R33 and U3 pin 5 in sequence. C25 returns from SKJ to BUF at pin 7 before R4. C26 in parallel with C27 goes from pin 5 to ground. Pins 6 and 7 remain tied. R4 drives the ADC node at C2, TP7 and J2. TP9 measures BUF. The guard buffer on A14 is separate.

[Pico link](../mca-01f5/link/README.md) · [Wiring review](REVIEW.md) · [KiCad](MCA.kicad_pro) · [Single-sheet circuit](MCA.pdf) · [Layers](layers.pdf) · [Full assembly](Full-assembly.pdf) · [Lite assembly](Lite-assembly.pdf) · [Full BOM](Full-BOM.csv) · [Lite BOM](Lite-BOM.csv) · [Bench](bench.md)

- U1 and Full U2 use [MCP6S21-I/SN](https://ww1.microchip.com/downloads/aemDocuments/documents/MSLD/ProductDocuments/DataSheets/21117B.pdf) in SOIC-8. Full U4 and U6 and common U3 already used SOIC-8. The optional [CD74HC4066M96](https://www.ti.com/product/CD74HC4066/part-details/CD74HC4066M96) at U7 is SOIC-14. All have 1.27 mm lead pitch. Leave U7, R17, R18, J5 and C21 empty for both initial assemblies.
- Solder ICs directly. The BNC, header strips, power inlet and ten test loops remain plated through-hole. Give the BNC mechanical support in the enclosure. U5, U8 and Lite U9 retain TO-92 footprints. Check the flat face and actual lead order for each. The photodiode sockets are on the separate carrier.
- Full uses U2, U4 and U6. Omit R25, R26 and U9. Lite uses R25, R26 and U9. Never fit U2 with R25. Refer to the selected BOM for every other position.
- Full uses the existing Pico wiring and gain codes. J4 is 5 V. Verify J2 with a scope before attaching the Pico. The AFE uses a different supply. Keep SPI idle during acquisition.
- [Copper audit](copper.txt) checks the continuous front-layer pulse path and projected SPI clearances. The router reuses a bottom-layer connection for each clock and data fanout. Board-level parasitic coupling and bypass effectiveness require bench measurements. The 142 cases per assembly and mode use the same behavioral PGA and reference models as F2 and historical A9 input fixtures. They do not model package noise or establish A14 integration. See the [separate joint simulation](results/a14-f6.2-modes.csv).

[Purchase lists, fit and input restrictions](MANUFACTURING.md) · [Connectivity](connectivity.txt)

## Rebuild

Use KiCad 9 with pcbnew, KICAD9_FOOTPRINT_DIR, Python and NumPy, Gerbonara 1.6.3 and Shapely 2.2 for connectivity, ngspice 44, g++, curl and pdfunite. The simulator obtains a digest-checked TI model. Run inside a working copy as generated files are overwritten.

```sh
python3 generate.py
sh check.sh
python3 assemblies.py
python3 wiring.py > wiring.txt
for mode in Active Wide Hybrid Damped; do
  python3 simulate.py Lite "$mode"
  python3 simulate.py Full "$mode"
done
python3 validate.py
python3 pulser.py
python3 view.py
python3 stress.py
python3 compare.py
python3 release.py
python3 filters.py
python3 loop.py
python3 regression.py
python3 faults.py
python3 verify.py
python3 connectivity.py > connectivity.txt
python3 protection.py
python3 purchasing.py
python3 package.py
```
