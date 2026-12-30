# Acquisition

The detector side of RadonMCA. The device builds the histogram itself and sends a complete snapshot every second, so a missed message or disconnected host loses no counts while the device stays powered.

**Status:** the portable core and simulator are tested on a PC. The Pico firmware has run in an RP2040 emulator but not yet on hardware.

| File | Purpose |
|---|---|
| `acquisition.h` | Portable core: histogram, live time, snapshots and commands. Reuses the A3 [pulse detector](../hardware/chamber-a3/pico/pulse.h). |
| `pico/` | RP2040 firmware. Core 1 samples, core 0 handles USB. Wiring is unchanged from the [A3 guide](../hardware/chamber-a3/pico/README.md). |
| `pico/selftest.h` | Pulse generator for the `radon_selftest` firmware, which tests a Pico with three resistors and no other equipment. |
| `simulator.c` | Synthetic ADC samples through the same core, using stdin/stdout as the port. |

The existing Qt application does not read this protocol. Keep using the A3 firmware with it.

## Protocol 1

ASCII lines ending in `\n`. The device sends:

    RMCA1 <crc32> <json>

`crc32` is the standard CRC-32 of the JSON text as eight hex digits. Discard any line that fails it. The next one replaces it.

| Field | Meaning |
|---|---|
| `type` | `snapshot` |
| `boot` | Random number chosen at power-up. A change means earlier counts are gone from the device. |
| `seq` | Snapshot number since boot |
| `run` | Run number since boot. A new run starts from zero. |
| `running`, `gain` | Current state |
| `preset`, `target` | What ends the run: `none`, `live` or `real` (seconds), or `counts` |
| `complete` | The preset ended the run, rather than a `stop` |
| `elapsed_us`, `live_us` | Run time, and the part during which a new pulse could trigger |
| `accepted`, `rejected` | Pulses in the histogram, and pulses discarded as clipped or too long |
| `restarts` | Times sampling fell behind and some samples were lost |
| `bins` | 1,024 cumulative counts. Their sum equals `accepted`. |

The host sends:

| Command | Effect |
|---|---|
| `start GAIN` | New run at gain 1, 2, 4 … 128 |
| `start GAIN live N`, `real N`, `counts N` | The same, ending by itself after N seconds of live or real time, or N counts |
| `stop` | End the run and keep its counts |

The detector enforces the preset, so a run ends on time without a host. Invalid commands are ignored. Confirm a command from the next snapshots. The device starts an endless run at gain 1 on power-up.

## Build

    cmake -S acquisition -B build/acquisition
    cmake --build build/acquisition
    ctest --test-dir build/acquisition --output-on-failure
    build/acquisition/simulator --speed 10

Add `--strength 0.05` for something like a blank sample.

Firmware, with Pico SDK 2.1.1 and `PICO_SDK_PATH` set:

    cmake -S acquisition/pico -B build/pico -DPICO_BOARD=pico
    cmake --build build/pico

This builds both `radon_acquisition.uf2` and `radon_selftest.uf2`.

## Bench checks still needed

For step-by-step instructions, see [Bench steps for Windows](bench-windows.md).

- Feed pulses at a known rate. Compare `accepted` with the pulses sent, and check that `restarts` stays at zero.
- Run for over 10 minutes. The DMA transfer counter renews about every 9 minutes and should not cause a restart.
- Unplug USB data while keeping the Pico powered, then reconnect. The same `boot` and `run` should continue with higher counts.
