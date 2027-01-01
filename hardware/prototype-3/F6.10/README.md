# A19.4, F6.10 and C3.2 • low-voltage bench set

**Quote candidates only.** [Combined schematics](Schematics.pdf) · [fabrication instructions](FAB.md) · [carrier instructions](../../slcd-c3.2/README.md)

## Purchasing

Choose **one** import. [One set](Import-minimum.csv) contains 71 lines at design quantities, subject to packaging minima. [Stock and spares](Import-inventory.csv) contains 79 lines including the same build. Both include one SLCD-61N5. PCBs and mounting supplies are separate. Check the [per-part comparison](Order-check.csv) and [planning prices with evidence](Components.csv). Prices include estimates and other distributors' pricing. No confirmed Portugal cart or order. Use both identifier columns when importing. Require a unique match for every row, quantities at least as requested and no backorders or automatic substitutions. Prices are planning estimates only. Confirm the effective biased capacitance of the MCA banks before substituting ceramics.

- [AFE](../A19.4/fit.csv) uses the H pair 511 kΩ and 357 Ω. Leave J5 open initially. The 62 placements include the JP4 output link fitted only after checks. One additional J5 shunt is included.
- [MCA](fit.csv) uses 94 placements for Full Active. See [OPA2322 comparison and test limits](opamp/README.md). The [previous shutdown analysis and staged tests](../F6.9/README.md) apply as the starting point. Verify shutdown with dummy loads before connecting the Pico. See the [U10 TI simulation](supervisor/README.md) and [results](supervisor/results.csv). U10 is now TLV809EA43DBZR. The older MAX809 timing is superseded.
- [Carrier materials](../../slcd-c3.2/BOM.csv) include one J1 per board. X1 and X2 are PCB lands. Provide two insulated fine leads, low-stress insulating adhesive for four supports and three wire anchors, four insulating M2 mounting sets and a straight PH cable. Test with a dummy first. Keep the SLCD-61N5 packaged until its attachment method is confirmed. No HV. Assumes existing cables, Pico and bench tools.

## Fabrication and checks

The main boards use the [four-layer stack](https://jlcpcb.com/features/4-layer-pcb). F6.10 reroutes a MID branch. All three revisions revise connector drills and legend rules. Obtain written confirmation of finished hole tolerances or test connector fit on a sample before committing to a batch. See [standard capabilities](https://jlcpcb.com/capabilities/pcb-capabilities/).

Run python3 check_order.py here with KiCad 9 pcbnew. It compares old and new pad positions and net names, checks placement coverage and quantities, and rebuilds both comparison and minimum order files. It cannot verify supplier substitutions or physical fit. Review [geometry](jlc/results.txt) and the copper reconstructed from the [AFE](../A19.4/connectivity.txt), [MCA](connectivity.txt) and [carrier](../../slcd-c3.2/connectivity.txt) archives. Local checks do not replace fabricator review or bench tests.

## Current prototype candidate

Use only the archives in quote-files.sha256. Older downloads with the same revision names are superseded. The MID and SCK fixes remain. Both U3 traces now meet their pads directly. The PH solder pads are 1.35 × 1.75 mm with 0.85 mm drills. No post-change independent review or physical testing.

[JLCPCB standard finished-hole tolerance](https://jlcpcb.com/capabilities/pcb-capabilities/) of −0.08/+0.13 mm implies PH 0.77–0.98, XH 0.97–1.18, VH 1.67–1.88 mm. This prototype choice avoids undersizing relative to the recommended minima but may exceed the [PH](https://www.jst-mfg.com/product/pdf/eng/ePH.pdf), [XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) and [VH](https://www.jst-mfg.com/product/pdf/eng/eVH.pdf) nominal upper limits. No guarantee of vendor land-pattern compliance. Check actual fit on one bare board of each kind. Confirm seating without force, alignment with mating plugs, wetting and fillets on both sides, then check continuity under gentle movement. Include BNC seating and U1 formed lead pitch. J8 stays empty. Verify existing two-pin cables match XH (15 V), VH (5 V) and PH (sensor, straight through). Check polarity before energizing.

[Panasonic EEU-HD1A103](https://industrial.panasonic.com/ww/products/pt/aluminum-cap-lead/models/EEUHD1A103) replaces the Nichicon allowance for C32. Same nominal 10,000 µF ±20%, 10 V, 16 mm diameter, 7.5 mm pitch, now 25 mm tall. Maximum specified leakage 1 mA under datasheet conditions. Confirm ESR and total hold current in the previous shutdown test. The generic 3D model is illustrative. For AFE U1 use [TI LP TO-92](https://www.ti.com/lit/ds/symlink/lm78l.pdf) with formed leads on 2.54 mm centers. No straight-lead drop-in assumption.

The detector is included once as carrier DUT. Ask Advanced Photonix whether both faces of SLCD-61N5 support direct attachment of 0.08 mm insulated copper leads, and request contact metallurgy, approved process, thermal limits and strain relief guidance. Generic dip soldering instructions are insufficient. Qualify on dummies first.
