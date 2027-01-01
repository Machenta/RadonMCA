# Chamber A3 • passive sample prototype

[Assembly views](gallery.html) · [Mounting list](mounting.csv) · [Fit model](fit.scad)

[Pico setup and test](pico/README.md) · [RP2040 firmware](pico/radon_pico.uf2) · [Budget](Portugal-A3.xlsx)

Use this revision for the passive bench build. No field supply, electrode, HV cable, bay or HV connection is included. The A12 photodiode still uses its own approximately 10 V reverse bias. The low-voltage lead seal in the lid is a placeholder for the carrier connection only. A2 collection simulations do not predict passive counts.

The Hammond 1550WF vessel and carrier are centred on the lid. The A12 board centre is offset +28 mm along the long axis and −8 mm across it to bring J6 over the carrier. Its four nominal standoff centres are x = −17 and +73 mm, y = −42 and +26 mm. Use bonded mounts in the fit trial. Confirm J6 clearance, wire bend, connector access and seal fit with a dummy detector before machining. Keep case and lid grounding provisions.

## Future interface

Keep a 40 × 40 mm patch clear on the right short end, centred across the wall and 49 mm above the inside floor. This is a planning allowance only. The OpenSCAD assembly preview includes a right-wall proxy and an optional port diameter, default zero. Leave the casting and insert undrilled. A future external supply requires a selected feedthrough drawing, polarity and detector interface review, protection and insulation validation. The reserved space does not establish an 800 V rating.

## Fit check

The Ø90 mm cup, collar and Ø68 mm tray retain A2 dimensions. Reuse existing fit prints. The cup and collar stack to 100 mm in a nominal 101.1 mm cavity. Check the lid gasket, actual casting, shims, vessel retention, tray removal and carrier cable before ordering hardware. Check dark stability with light around the seams and test gas leakage separately. These prints are fit gauges only.

Open fit.scad in OpenSCAD and select cup, tray or collar to export each gauge. Blender 4.3 can regenerate the views with `blender -b -t 8 -P render.py`. The archive contains the support STL and cached placement data. Regenerating positions.json with extract.py requires the repository and KiCad pcbnew.
