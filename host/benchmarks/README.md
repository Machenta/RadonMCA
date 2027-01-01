# Single-core host benchmark

The release executable ran on Linux x86-64 on an AMD EPYC 9645 VM with eight logical CPUs available. The two single-CPU configurations used taskset to restrict the host to CPU 0. The Python harness and clients remained outside the restriction. One CPU here does not model the speed or storage of a Raspberry Pi.

Run from the host directory after building the release executable. Dependencies are Python 3, psutil, websocket-client and taskset.

    python3 benchmarks/host.py
    python3 benchmarks/host.py --pause

Each configuration ran twice for 12 seconds, in reverse order on the second pass. A pseudo-terminal emulated the Pico protocol with a CRC and a cumulative 1,024-bin histogram. Each snapshot added 10,000 synthetic counts and one detector second. The accelerated case sends 20 such snapshots each wall second. This stresses snapshot processing independently of the physical ADC. Loopback WebSocket clients check every received bin. A separate client reads the saved runs list twice per second. The harness checks the completed histogram and totals on disk after graceful exit.

CPU is host process time divided by wall time, with 100% representing one CPU. Tick granularity limits precision to roughly 0.08 percentage point for these short trials. Peak resident memory is Linux VmHWM. Thread counts are sampled before connecting clients and after each packet. Latency starts before the serial write and ends after the client decodes JSON. Python scheduling and parsing affect this number. For the one-client trial the nearest-rank p95 is the maximum of only 12 updates. Small differences should not be treated as performance guarantees.

The separate pause check suspends the host after two updates, omits transmissions 3–5, resumes it for update 6 and ends at update 8. This simulates a gap in delivery while a powered detector continues accumulating. It does not characterize physical USB buffers, flash stalls, power use or multi-day operation.

## Trial averages

| Updates/s | Clients | Mode | Threads idle / peak | CPU | Peak MiB | p95 ms |
|---|---|---|---|---|---|---|
| 1 | 1 | default-all | 10 / 11 | 0.17% | 5.64 | 2.36 |
| 1 | 1 | default-one | 3 / 4 | 0.17% | 5.65 | 1.62 |
| 1 | 1 | low-one | 2 / 3 | 0.08% | 5.46 | 1.85 |
| 20 | 8 | default-all | 10 / 11 | 1.71% | 6.87 | 7.47 |
| 20 | 8 | default-one | 3 / 4 | 1.25% | 6.46 | 8.62 |
| 20 | 8 | low-one | 2 / 3 | 1.17% | 6.34 | 7.81 |

All 11,592 expected client updates arrived. Each completed run matched every injected bin on disk. The stall check retained 80,000 counts with five received snapshots. See [raw trials](trials.jsonl) and [pause check](pause.json).

The clearest benefit is a smaller thread count. On one CPU the memory difference was modest. The mode still permits a third thread for blocking API calls. It does not impose a hard memory cap or a two-thread ceiling.


## Many runs and long histories

The table above covers one short run. `scale.py` measures 2,000 saved runs and a 30-day history of ten counts a minute, in low-resource mode on the same machine without a CPU limit. Times are medians of ten requests after a first one. Bytes are what a browser receives.

| Request | Before | After |
|---|---|---|
| List of runs | 86 ms, 422 KB | 6 ms, 26 KB |
| List with counts per peak, for Trend | 87 ms, 474 KB | 69 ms, 44 KB |
| History, every 10 s while a chart is open | 31 ms, 31 KB | 1 ms, 3.6 KB |
| First visit, scripts and styles | 577 KB | 181 KB |

The first list after a start still reads every file (97 ms here), and so does every list for Trend. The answers of both versions were byte-identical in 59 requests, including short, long and torn histories.

In headless Chromium at phone size with 2,000 runs, opening Runs took 2,033 ms of main thread time before and 69 ms after. Keeping it open during a run took 159 ms per second before and 4 ms after.
