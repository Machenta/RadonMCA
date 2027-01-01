# F6.7 shutdown fixture S1 · bench candidate only

The unchanged F6.7 board cannot guarantee reference tracking on supply loss. Use this external fixture when evaluating the prototype. It deliberately brings both banks down **while U3/U4 are powered**. The design covers loss or sag of J4 with quiescent inputs. A short after D3, a failed regulator, externally driven inputs and arbitrary supply sequences remain outside this screen. The fixture is not part of the PCB Gerbers. Do not release a production run on this evidence.

## Connections

Use two SOT-23 breakouts, short leads and a common ground. Leave R9 off the board and move the specified 5.11 kΩ resistor onto the fixture. The two R9 lands are accessible and no trace cut is required.

| Device | Wiring |
|---|---|
| MAX809MEUR+T, SOT-23-3 | 1 GND, 2 active-low RESET to switch pin 6, 3 PROT |
| TS5A3159DBVR, SOT-23-6 | 1 NO to VREF (R9 pad 1), 2 GND, 3 NC to GND, 4 COM through relocated R9 to DIV (R9 pad 2), 5 PROT, 6 RESET |
| Both ICs | One local 100 nF ceramic each from supply to ground, from existing stock |
| UVK1A223MHD or equivalent | 22,000 µF 10 V radial, positive at D3 cathode (PROT, R20 pad 1), negative to J4 ground. Mount mechanically off-board and insulate. Require ≥17,600 µF effective and ≤0.1 Ω ESR at test conditions. |

[ADI supervisor](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX803-MAX810Z.pdf) · [TI switch](https://www.ti.com/lit/ds/symlink/ts5a3159.pdf) · [PGA limits](https://ww1.microchip.com/downloads/en/DeviceDoc/21117B.pdf). Use the M threshold and active-low push-pull part. The DBV switch is the 0.95 mm pitch option. The DCK package is excluded. Confirm adapters are available before ordering.

D3 isolates the reservoir from J4. Normal RESET high routes VREF through the switch to R9. A falling PROT trips the supervisor at 4.25–4.50 V over −40 to +85 °C. RESET low grounds the feed to R9, so C3 decays through R9 in parallel with R10. No direct short of U6 or the two low impedance reference outputs. With 2 Ω switch resistance the nominal midpoint shift is about −0.22 mV. Recalibrate. After recovery the supervisor holds reset for at least 140 ms in the stated temperature range. Wait for settled MID, MID2 and SPI reinitialization before recording.

## Evidence and bounds

Run python3 shutdown/test.py then python3 shutdown/hold.py from F6.7. The first uses ngspice with the local TI OPAx320-Q1 model as a proxy for each OPA2320 channel, the existing copper model and an ideal switched 2.5 V source with 2 Ω series resistance. VDD is fixed at 3.3 V. Each stage is simulated separately with a conservative extra 47 kΩ and 220 nF grounded-source input path. No PGA clamp or MCU model. The selected C3 range is 5–12 µF. The 12 runs cover bank fractions 0.5–1.2, shutdown, return after 160 ms and a second failure 20 ms later. The slowest last crossing of 150 mV for DIV, MID or the modeled SIG is 109.38 ms. The restart row at 230 ms is already recharging.

The separate charge bound assumes all power disappears upstream of D3, including in the brownout case. A partial input contribution can only help while RESET remains asserted. Budget 1 ms assertion delay (assumption, verify on scope), 25 mA total including leakage, 10.1 Ω for R20 and 0.1 Ω reservoir ESR. At 4.25 V and 17.6 mF, RAW stays above the chosen 3.70 V screening floor for 206.68 ms after assertion. At 150 ms it is 3.78 V. This is not an LDO guarantee. Negative controls at 3.76 mF or 45 mA fail. The model excludes the final unpowered behavior of the ICs, switch charge injection, VREF decay, oscillatory brownouts and other board currents. No protection claim without measurement.

## Acceptance before fitting PGAs

1. Inspect fixture polarity and R9 isolation with power removed. Disconnect Pico, AFE and generator. Use a current-limited 5 V bench source from zero, initially 100 mA. Avoid hot plugging a charged supply. At 100 mA a 22 mF reservoir needs at least 1 s to charge to 4.55 V. Check PROT above 4.55 V under load and allow reset delay and settling. Verify discharge with a meter before handling.
2. With U1/U2 absent, observe PROT, RESET, TP2 and TP4, repeating for C19 pad 1 and SIG. Use board ground only. Record disconnect, slow ramp, brownout, bounce and early restart. Verify reset timing and current budget, including a representative missing-load allowance. Require regulated VDD through the first 150 ms after sustained reset, MID and MID2 below 150 mV by then and no rebound. Check the entire decay including loss of regulation. Require every PGA input within −0.3 to VDD + 0.3 V throughout, with margin. Stop on any overshoot, ringing or overcurrent.
3. Only after passing, repeat measurements with PGAs fitted and check actual loading. Verify GPIO high impedance and analog source isolation separately before integrating Pico and AFE. Never assume a powered Pico or an AC-coupled AFE is inert during power loss. For a permanent design integrate the verified circuit and repeat PCB checks.
