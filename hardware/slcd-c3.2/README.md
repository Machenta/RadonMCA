# C3.2 · SLCD-61N5 trial carrier

**Hold for dummy assembly.** The design assumes leads attached to the detector before fitting. No hand-solder process has been established on this die. No high voltage connection. This is a carrier for the A19.4 H inputs. Never attach a grounded probe clip to either sensor lead.

## Mechanical and electrical layout

Front view coordinates in mm from upper left. Board 24 × 24 × 1.6, ENIG, 2 layers, 35 µm copper, no paste. Four 2.3 mm NPTH at 18 mm pitch. Central unplated route 7 × 7 with R1 corners, nominal straight support width 1.62 under the centred 10.24 mm chip. Fit four small electrically insulating, low stress, noncorrosive support dots near (±4.25, ±4.25) relative to centre, clear of the cutout. Do not rely on the wires for mechanical support. No copper contact under the sensor. Allow access behind the opening and keep conductive surfaces and cable away from the exposed cathode loop. Fit an opaque insulating clearance cover or use a dark enclosure. The aperture is not a seal.

* X1 front (7.37, 3.3) to J1.1 to A19.4 J6.1 ANODE. Front lead runs along the strip for about 1.2 mm. Anchor at (7.37, 5.25).
* X2 back (20.5, 12) to J1.2 to A19.4 J6.2 BIAS. Rear lead passes through the opening, loops away from the routed edge and lands on the rear. Anchor at (16.25, 12) and (17.6, 12). Rear drawing is mirrored for viewing from behind.
* The straight PH cable is neither a ground return nor a high voltage cable. Confirm both ends by continuity. Keep it short and clamp to the support. Use the existing A19.4 bring-up procedure with a dummy load first.

[Manufacturer drawing](https://www.advancedphotonix.com/wp-content/uploads/2015/07/DS-SLCD-61N5.pdf) gives strip width 0.38 mm. Its 0.30 mm inset, 0.40 mm die thickness, attach locations, finishes, 80 µm nominal enamelled lead, solder shapes and 0.115 mm adhesive height are model assumptions. Align optically. Verify rear metallization, solder alloy, flux, contact temperature, dwell, attachment area and allowable cleaning with supplier before attempting die joints. Generic lead solder instructions cannot qualify this process. No provision for a factory wire terminating under the support rim.

## Trial order

1. Use a dummy with two isolated metal faces and matching narrow strip. Solder J1 first and clean. Work unpowered with discharged bias, magnification and ESD controls.
2. Trial preattached fine leads. Inspect both joints before mounting. Keep lead ends long enough for handling. Feed the rear lead through the opening before seating the dummy. Support it during adhesive cure. Keep front lead clear of the die edge and rear lead free of rubbing, in particular at the rear lip.
3. Fixture the relaxed loops, terminate on X1 and X2, heat sink leads between pads and dummy and measure heat transfer. Soldering these pads can reheat die joints. If excessive, change the process. After cleaning, stake the wires on the mask at the Fab marks. Do not wick adhesive onto the sensor.
4. Check isolation, clearance and continuity under gentle movement on three coupons over several days. Compare quiet and cable-motion runs with a representative capacitor on A19.4. Check leakage at operating bias separately before connecting a real sensor. Check seal, ambient light leakage, vibration and humidity drift in the final enclosure. No physical tests have been made.

Rebuild the board using ../prototype-3/manufacture.py export on KiCad 9. For the previous mechanical model in ../slcd-c3.1/views run openscad -o board.stl board.scad then blender -b -P render.py. The model uses nominal dimensions, simplified connector envelope and illustrative joints. Confirm clearances on the actual assembly.

Run blender -b -P check.py in ../slcd-c3.1/views to sample the nominal wire paths. The 0.41 mm rear exit gap is measured at the routed edge only. The wire comes closer to the mask near the stake and solder pad. These figures assume the exact modeled bend, not an allowance for handling or tolerances. The model omits the mating plug and chassis.

## C3.2 assembly changes

Fit temporary insulated feet on both sides before handling the dummy. Use 10 mm or taller feet with room for J1 and its plug, a raised support with a cable opening and no metal washers. Verify no contact with the work surface in either orientation. Fit and check J1 first. The model shows nominal untrimmed 1.8 mm tails. Trim only if necessary, preserving the solder fillets. Remove debris before sensor work. Attach and strain relieve the cable before fitting the die.

Pre-tin X1 and X2 and clean before installing the dummy. Use enamelled copper, approximately 40 AWG, stripped and pre-tinned at the joint ends only. Keep enamel continuous across the silicon edge and aperture. The model approximates overall wire diameter as 80 µm. Form the elevated front anchor so the wire centre sits near 0.72 mm above the PCB at the stake. Never tension the loop. Add a second rear anchor at the lip mark, keeping the insulation off the routed wall. Verify clearance after cure. Protect the active face from flux and capillary contamination. Clean the unpopulated PCB separately. Do not wash a mounted die or apply heat to it without a supplier-approved procedure. A generic peak temperature does not define a safe hand solder process.

See FAB.md for order requirements. No HV. Prototype trial only.

## Post-review trial instructions (same C3.2 copper)

Use this revision's re-exported front and rear legends. The three short silk ticks align with the wire stakes. Move the front joint about 2.4 mm along the strip towards the middle. Preserve intact enamel over both edges, including after heating. Keep H1 stationary after the lead is installed. No washers. Verify mated connector clearance and cable strain relief on the bench before placing the dummy. Use ../slcd-c3.1/rear-gauge.pdf at 100% as a side-profile template for preforming the lead on a sacrificial sample. Hold the free wire with smooth tweezers and form it before attaching to a coupon. Thread through the aperture without applying a peel force. Never bend it against the joint. Check clearance under magnification before and after staking. The template is a dimensional aid, not a validated forming tool. No real die until the supplier confirms a bonding process and dummy trials pass.
