# A19.3 H, F6.7 Full Active and C3.1 first-article wiring

Test bare boards and disconnected harnesses with all supplies and USB removed. Use the per-board continuity.csv sheets only on bare copper. Request factory electrical testing against the design netlist. Inspect the first assembly for bridges and verify polarity before applying power. Test each harness by pin number, including the rear PH connectors. Never infer polarity from wire colour or mirrored views.

| Source | Destination | Function |
|---|---|---|
| 15 V supply + / return | A19.3 J1 pins 1 / 2 | Protected by AFE D3 after connector |
| 5 V supply + / return | F6.7 J4 pins 1 / 2 | Separate MCA input |
| C3.1 J1 pins 1 / 2 | A19.3 J6 pins 1 / 2 | Anode / biased cathode. Neither is ground |
| A19.3 J4 pins 1 / 2 | F6.7 J1 pins 1 / 2 | Pulse / ground |
| F6.7 J2 pins 1 / 2 | Pico GP26 / AGND | ADC0 / analog return |
| F6.7 J3 pin 1 | Pico GND | SPI ground |
| F6.7 J3 pin 2 | Pico GP2 | SPI0 clock via R27 |
| F6.7 J3 pin 3 | Pico GP3 | SPI0 TX to MOSI via R28 |
| F6.7 J3 pin 4 | Pico GP4 | U1 chip select via R29 |
| F6.7 J3 pin 5 | Pico GP5 | U2 chip select via R30 |

GP numbers are GPIO names. The SPI series resistors are 2.2 kΩ. Measure resistance across each resistor rather than expecting a continuity beep. With power off, verify every BNC shell leg reaches board ground. Bare centre pin must be isolated from shell. On populated A19.3 expect approximately 200 Ω via R9 and R10 with no external equipment attached.

1. First power each board separately with current limiting. Leave AFE J5 and JP4 open, sensor and Pico disconnected. Check AFE TP1 after D3, TP2 regulated rail and TP3 internal bias source. TP4 is downstream of the selector. Confirm MCA TP2 rail, TP4 midpoint and MID2 on C19 pad 1. Follow the F6.7 power checks in README.md before connecting any interface.
2. Test F6.7 alone through J7 at unity. J1 and J7 share the same input. Disconnect the generator before connecting the AFE. Verify the entire J2 waveform on the scope against the Pico ADC range before connecting GP26.
3. For AFE calibration use A19.3 J7 with bias off and a dummy across J6. Probe TP8. JP4 intentionally disconnects J4 pin 1 from the driver until the 0 Ω link is fitted with power off. R24 must remain 1.5 kΩ.
4. Only after these checks, connect the boards. J5 pins 1–2 select internal bias and pins 2–3 select external bias. Keep the live detector disconnected until leakage and attachment checks are complete.
