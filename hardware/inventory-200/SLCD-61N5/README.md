# A18.1 Direct + F6.4 Full Active + one SLCD-61N5

Use this basket instead of the parent inventory. The same 139 PCB positions are covered. The separate detector is Advanced Photonix SLCD-61N5, Mouser 846-SLCD-61N5, as used in the dissertation (Table 2.1, p. 21). Stock and EUR price are indexed [Mouser Europe](https://eu.mouser.com/en/ProductDetail/Advanced-Photonix/SLCD-61N5?qs=tlsG%2FOw5FFi0Js323tyj%2FA%3D%3D) estimates. Confirm Portuguese pricing and availability. This is a plan only.

The full parent inventory plus one detector would cost about €208.60 before extra shipping. Here we retain the LCSC stock and all PCB parts. We defer two spare op amps, the two spare breakaway strips and the general-purpose 10 nF, red/green LED and NPN/PNP packs. Enter additional gross delivery charges in Budget B7. Zero assumes shared delivery. Avoid a separate order if it takes the total over €200.

## First detector check

The [manufacturer sheet](https://www.advancedphotonix.com/wp-content/uploads/2015/07/DS-SLCD-61N5.pdf) describes bare die. The S3590 socket carrier does not fit. Budget excludes a removable contact fixture, JST PH cable, light-tight chamber and any chamber bias. Keep the die protected until the contact orientation and mechanical support are confirmed. Keep the active face clear. No direct soldering to the die is assumed.

Use the low-voltage Direct build. Test the board first with no sensor, J5 open and JP4 open. Verify the baseline at TP6 and inject calibration pulses at J7. J6 pin 1 is the anode via R24 and pin 2 is the filtered cathode bias. Disconnect power and discharge bias before changing anything. Do not apply chamber voltage. The dissertation reports 9.06 V magnitude across the sensor for its −800 V setting (Table 4.6). This board generates about 10 V differential locally.

Before full bias, characterize dark current in a light-tight fixture at the intended bias. The 3.3 µA datasheet maximum at 5 V and 2 nF typical at zero bias cannot predict a particular die at 10 V. The prior base simulation saturates at 150 nA with 500 pF. Inspect TP6 for clipping and ringing and repeat a known J7 injection after connection. A clipped baseline invalidates a counting test. The optional A18 leakage pair is outside this basket and requires separate validation.
