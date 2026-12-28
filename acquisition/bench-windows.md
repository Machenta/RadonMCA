# Bench steps for Windows

For an original Raspberry Pi Pico (RP2040), not a Pico 2. You need Windows 10 or 11 and a USB cable that carries data. Stop at the first step that does not match and note what you saw.

## Part 1: the Pico alone

Nothing is wired to the Pico, so nothing can be damaged. Allow about 45 minutes, of which 30 are waiting.

1. **Disconnect everything** from the Pico, including the analyzer. If it holds a MicroPython program you want, copy that off first. To go back to the Qt setup later, flash `radon_pico.uf2` the same way.
2. **Flash it.** Hold BOOTSEL while plugging in USB. A drive named RPI-RP2 appears. Copy `radon_acquisition.uf2` onto it. The drive disappears by itself.
3. **Start the program.** Extract the zip and double-click `radon-host.exe`. Windows may warn that the publisher is unknown, because the file is not signed: choose More info, then Run anyway. Keep the black window open.
4. **Check the connection.** The window says `Connected to Pico (COM…)`. Open http://localhost:8472. The status says Acquiring.
   The open input picks up noise, so any number of counts is fine, including none. Live time may stay at zero.
5. **Check a timed run.** Choose New run, gain ×8, end the run After real time, 1 minute. It must end by itself, and the page must say it finished.
6. **Check that the Pico works alone.** Start a run with "When I stop it". Press Ctrl+C in the black window, wait one minute and start the program again. The same run must continue, and Analysis must show a real time that includes that minute: compare its start time with the clock.
7. **Check unplugging.** Pull the USB cable. The status changes to No detector. Plug it in again. A new run starts by itself, because the Pico lost power.
8. **Leave it for 30 minutes.** The Live page must not say "Sampling was interrupted".

## Part 2: with the analyzer and a pulse generator

First finish the validation of your board with the Pico unplugged, for F6.1 `hardware/mca-01f6.1/bench.md`. Its connection order and stop conditions come before anything here. Leave the sensor, its amplifier and the bias supply disconnected.

Before joining the signal wires, check with a scope:

- The analyzer output rests at about 1.65 V and stays between 0 and 3.3 V, also while switching on.
- The grounds are joined, the Pico runs from USB and the analyzer from its own 5 V at J4. Never connect J4 to the Pico.

| Analyzer | Pico | Pin |
|---|---|---|
| J3.1 ground | GND | 3 |
| J3.2 clock | GP2 | 4 |
| J3.3 data | GP3 | 5 |
| J3.4 CS1 | GP4 | 6 |
| J3.5 CS2 (not on Lite) | GP5 | 7 |
| J2.2 return | AGND | 33 |
| J2.1 ADC output, last | GP26 | 31 |

Before switching anything off, stop the generator and open the signal wires. Remove the grounds last.

1. **Set the gain.** With the generator off, start a new run at gain ×1. The Pico sends the gain at the start of every run, so do this whenever the analyzer was switched on or connected after the Pico. Counts should stay at or near zero. Many counts mean noise above about 25 mV.
2. **Check counting.** Send 100 mV pulses with 1 µs edges and a 10 µs flat top, 100 per second. Once they are steady, start a run of 1 minute of real time. Expect 6,000 counts, give or take a few for the generator's own clock.
3. **Check the height.** Mark the peak in Analysis and note its center, then repeat with the settings below. Compare with the voltage above rest that you measure on the scope: channel = millivolts × 0.62. If the center agrees with the scope but not with the table, look at the analyzer or generator rather than the Pico.

| Input | Gain | Expected channel | With F6.1 Active overshoot |
|---|---|---|---|
| 100 mV | ×1 | 62 | about 65 |
| 200 mV | ×1 | 124 | about 129 |
| 100 mV | ×2 | 124 | about 129 |
| 100 mV | ×4 | 248 | about 259 |
| 100 mV | ×8 | 496 | about 518 |

   Keep the input below 1.2 V divided by the gain. Above ×2 use Full, not Lite, unless its own guide allows it.
4. **Check a higher rate.** Send 1,000 pulses per second for 1 minute. Expect 60,000 counts.
5. **Check a long run.** Leave 100 per second going for 30 minutes. Expect 180,000 counts, no interruption message and a flat line under Count rate over time.

## What to note

Send back the text in the black window, a screenshot of the Live page and, for part 2, this table. A CSV export of each run helps too.

| Run | Sent | Counts | Rejected | Center | Scope mV |
|---|---|---|---|---|---|
| | | | | | |

## If something goes wrong

| What you see | What to do |
|---|---|
| `no Pico found on USB` | Try another cable, since many only charge. In Device Manager, look for a USB Serial Device under Ports. If it is there, name it: open a terminal in the folder and run `.\radon-host.exe --port COM5` with your number. |
| Access is denied | Another program has the port open. Close the Qt app or serial terminal. |
| Wrong firmware | The Pico still runs the old firmware. Repeat step 2 of part 1. |
| Address already in use | The program is already running, or add `--listen 127.0.0.1:8500` and open that port instead. |
| No RPI-RP2 drive | Hold BOOTSEL before plugging in, and try another cable or USB port. |

Runs are saved in `%LOCALAPPDATA%\RadonMCA`.
