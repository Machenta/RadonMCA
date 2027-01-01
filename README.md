# RadonMCA

RadonMCA is a Qt 6 multichannel analyzer for a radon detector developed as part of a master's dissertation.

## New host and acquisition software

The replacement for the Qt application is in development. The [acquisition firmware](acquisition/README.md) builds the histogram on the detector, and the [host](host/README.md) records runs and shows them in a browser on a computer or phone. The two need each other: the Qt application works only with the older A3 firmware.

## Native Qt dashboard

Build with CMake 3.21+, a C++17 compiler and Qt 6 Widgets, Charts, Serial Port, Serial Bus and Test. On Debian 13 the development packages are `qt6-base-dev qt6-charts-dev qt6-serialport-dev qt6-serialbus-dev`.

```sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 4
ctest --test-dir build --output-on-failure
./build/RadonMCA --mock
```

The Windows Visual Studio solution also includes the dashboard. Use Qt VS Tools and pass `--mock` as a command argument.

- **Mock detector** starts with 120 simulated seconds of rock sample data at 10×. Use 1× for real time or accelerate up to 600×. Reset clears the histogram and clock. Switching sources starts a fresh run. The mock uses Poisson event counts and illustrative channel distributions.
- **Serial detector** is the idle default without arguments. Select Device setup, apply serial parameters, then Start. The detector must send one decimal channel number per line (1–1023). Serial acquisition always runs at real speed. Export before changing device settings or sources.
- **Peak analysis** reports gross and net counts for two fixed channel ranges. Only the simulator assigns isotope labels. Neither source gives calibrated activity or concentration. Export CSV saves the source, elapsed seconds and 1,024 counts for offline analysis.
- **Analysis** opens a frozen copy of the current run. Open folder replaces the snapshot with valid 1,024-bin CSV files. Individual and Accumulated share adjustable regions, a logarithmic view and channel limits. The legacy activity formula is uncalibrated.
- **Timed runs** opens the separate serial acquisition window (`./build/RadonMCA --classic`). Setup contains the device and acquisition dialogs. The classic count display retains the original endpoint baseline, while dashboard and offline analysis use sidebands. Use one window per serial port.

## Hardware

The [hardware guide](hardware/README.md) links the current universal MCA, detector front end and chamber bias studies. MCA-01 D1 includes the host-tested pulse analyzer and KiCad/ngspice project. Its gain control and acquisition logic are separate from the Qt serial protocol. CTest runs the fast analyzer regression alongside the Qt tests.

See the [electronics review](docs/hardware-review.md) for schematic and BOM discrepancies, including the high-voltage fixture warning, and a proposed measurement plan.

## Interactive mock detector

Open [preview/index.html](preview/index.html) directly in a modern browser. It works offline and runs independently of the Qt application. No detector or installation is required.

The preview starts with 120 simulated seconds at 10× speed. Select 1× for real time or up to 600× for accelerated acquisition. Pause preserves the histogram. Reset and source changes clear it. Time stops while the tab is hidden. Export CSV before clearing to keep a run.

The simulated event rates and peak positions are illustrative. Net counts subtract a linear baseline estimated from 16 channels on either side of each peak region. Statistical fluctuations can produce negative net counts. No concentration or activity calibration is applied.

Run the optional model checks with `node --test preview/detector.test.mjs`.

## Contributing

If you have any suggestions, improvements, or bug reports, feel free to open an issue or submit a pull request on this repository. Your contributions are welcome!

