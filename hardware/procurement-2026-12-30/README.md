# Prototype procurement • Portugal • 30 December 2026

[JLCPCB calculator](https://jlcpcb.com/quote) and [PCBWay calculator](https://www.pcbway.com/orderonline.aspx) • USD • five bare PCBs per design. Instant public calculator estimates only. No account quote IDs, Gerber uploads, fabrication review, combined freight or checkout. Two identical-size main jobs are priced by multiplying the single-job result. Promotional prices may have order limits. See calculator-results.json for selected options and displayed results.

| Five each | JLCPCB | PCBWay |
|---|---:|---:|
| A19.3 98 × 76 mm | $13.20 | $33.70 |
| F6.6 98 × 76 mm | $13.20 | $33.70 |
| Two main designs | $26.40 | $67.40 |
| Optional C3.1 coupon 24 × 24 mm | $18.80 | $50.32 |
| Three designs before shipping and tax | $45.20 | $117.72 |

Four layers, 1.6 mm FR4, green mask, white legend, lead-free HASL, 1 oz outer layers. JLCPCB showed 3–4 days, plugged vias, flying probe and no order mark. The JLC04161H-7628 option retained the $13.20 price. The stack viewer showed 0.2104 mm outer dielectrics, 1.065 mm core, 35 µm outer and 15.2 µm inner copper. Compare with nominal 0.200 mm, 1.094 mm and 35/18 µm. Confirm equivalence and finished holes using ../prototype-3/FAB.md. PCBWay showed 4–5 days with 1 oz inner copper as the lowest option, tented vias and product number removal. Obtain confirmation before treating that as equivalent.

Carrier estimate only, two layers, 1.6 mm, ENIG 1 microinch gold. JLCPCB included edge deburring and tented vias. Confirm the inner opening is deburred and finished PH hole tolerance per ../slcd-c3.1/FAB.md. This coupon is unnecessary for initial pulser testing.

Portugal delivery for one main job only, no postal code. JLCPCB Global Standard Direct Line displayed $1.50 promotional alongside $7.56, 12–16 business days. DHL Express $21.84. PCBWay Global Direct Shipping $5.98, 6–10 business days. No claim that these rates apply to combined jobs. VAT, import charges and dimensional review excluded. Keep Gerber ZIPs separate.

## Mouser import

Use either Mouser-import.csv or the tab-separated Mouser-paste.txt once. Map manufacturer part number and quantity. These reproduce the frozen board, harness, stock and optional A pair quantities. Both alternate pairs are for substitutions only. Cost from prior planning prices is €107.64 net, €132.40 at 23% VAT. No live price, match, MOQ or stock confirmation. Review all matches, especially Review-before-checkout.csv. Match 5000 to Keystone and 1N4148 to onsemi DO-35. Verify the KEMET C16 suffix. Check both boards' D3 parts separately.

Two Würth connectors are in the import. For a spare, increase 60712002241502 to three or add Optional-spare-only.csv once. Held-detector.csv is excluded pending die attachment qualification. The €27 net bench allowance is separate. Old board and freight allowances in the project workbook are superseded by this estimate. Rebuild the import files with python3 prepare.py from this repository.
