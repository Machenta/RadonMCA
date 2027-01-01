# A3 bench acquisition • original Raspberry Pi Pico (RP2040) and F2 Full

This experimental build replaces the separate gain-only MicroPython program on the Pico. Back up files first. With the Pico disconnected from the analyzer, hold BOOTSEL while plugging in USB, then copy radon_pico.uf2 to RPI-RP2. Use USB data, not a charging-only cable. Do not use this UF2 for Pico 2.

## Wiring after standalone checks

Follow the [F2 bench procedure](../../mca-01f2/bench.md) first. Use the [Pico pinout](https://datasheets.raspberrypi.com/pico/Pico-R3-A4-Pinout.pdf). Verify J2 on a scope with the Pico disconnected, including power transitions and overshoot. Its idle voltage should be about 1.65 V. Keep the ADC signal within ground and the actual Pico ADC reference and supply limits. Never drive an unpowered board. Verify ground and power sequencing before joining signal leads. Power the Pico over USB and F2 separately with 5 V at J4. Never connect J4 to a Pico pin.

| F2 Full | Pico | Physical pin |
|---|---|---|
| J3.1 ground | GND | 3 |
| J3.2 clock | GP2 | 4 |
| J3.3 data | GP3 | 5 |
| J3.4 CS1 | GP4 | 6 |
| J3.5 CS2 | GP5 | 7 |
| J2.1 ADC output | GP26 / ADC0 | 31 |
| J2.2 return | AGND | 33 |

Use short leads and a dedicated analog return. Only one SPI master is allowed. No strap or buttons are used. Leave the sensor and A12 disconnected during generator testing.

## First spectrum

1. Stop pulses. Open the USB serial port at 115200 8N1 with no flow control in a terminal. Send 1 followed by Enter to reapply unity after connecting. The Pico also requests unity on boot. A gain message confirms the command only. Verify actual gain on the scope. Other accepted total gains are 2, 4, 8, 16, 32, 64 and 128. Recalibration needs quiet input for at least 101 ms after the SPI writes.
2. Close the terminal. In Qt choose the serial detector and the Pico port under Device setup and start a fresh run. The Pico streams positive peak heights as decimal channels 1–1023, one per line. Qt builds the histogram. Qt ignores status lines starting with #. Change gain between runs via the terminal, then clear the spectrum. Keep the Pico powered between sessions.
3. Start with low-rate positive 100 mV pulses peaking at 10 µs at F2 J7, J1 empty. Verify the actual height above baseline at J2. At 3.30 V reference, 100 mV at J2 corresponds to about channel 62. Repeat at 200 mV for about 124. Compare sent and received counts, spread and peak location. Repeat at unity and ×2 with fixed input. Keep input below 1.2 V divided by gain. Calibrate per gain before using physical energy units.

## Limitations and reproduction

Single ADC, nominal 500 kS/s, 8192-sample DMA ring. The first 256 samples establish baseline. Trigger at +32 ADC codes, rearm after four samples below +12. Map half the peak excursion in ADC codes to a channel. Reject near-rail or prolonged pulses. Close pulses can merge and narrow peaks can be underestimated. A stalled USB host can lose events. A ring overrun, FIFO overflow or exhausted DMA count (about 2 h 23 min) restarts capture with a gap. There is no live-time correction. No quantitative radon measurement or hardware validation is claimed.

Build with Pico SDK 2.1.1 including TinyUSB, Arm GCC and picotool 2.1.1. Set PICO_SDK_PATH to the SDK root. Run these commands in this directory.

    cmake -S . -B build -DPICO_BOARD=pico
    cmake --build build
    cc -std=c11 -Wall -Wextra -Werror test.c -o /tmp/a3pulse && /tmp/a3pulse

### F5 timing update

The original RP2040 Pico build now waits 300 ms before the first gain command, with 5 µs between chip selection and SPI and another 5 µs before release. The existing 100 ms settling interval after gain changes remains. This only handles startup if the MCA is powered and ready. Reissue gain after connecting signals or recovering power. No hardware acknowledgment is available. The optional link still needs independent validation.
