# Host

Reads the detector, saves every run and serves the live spectrum to any browser. It is a single program with the interface built in, and it works without internet.

**Status:** tested with the simulator and a virtual serial port. Not yet tested with a real Pico or on a Raspberry Pi.

## Build and run

Needs Rust and Node.js to build, neither to run.

    (cd ui && npm ci && npm run build)
    cargo build --release
    target/release/radon-host

Open http://localhost:8472. The first Pico on USB is used automatically, or name one with `--port`. On Linux your user must be in the `dialout` group.

Without a detector, build the [simulator](../acquisition/README.md) and add `--simulator ../build/acquisition/simulator --speed 60`.

To install it for your user, run `cargo install --path .`.

## Low-resource mode

On Windows run `Start-low-resource.cmd` from the extracted bundle, or use `radon-host.exe --low-resource`. On Linux use `radon-host --low-resource`. Stop any previous instance first. The default listen address is still localhost. The flag combines with the same port, data, simulator and listen options as normal mode.

This runs the web event loop on the main thread and keeps the separate detector thread. Blocking API operations share one on-demand worker, retired after two idle seconds. Concurrent disk requests may queue. The mode does not pin a CPU, impose a memory limit or change sampling, USB, snapshot frequency or save intervals. Detector-side saving still happens on the serial reader thread, so slow storage can delay reads. The Pico supplies cumulative histograms while powered.

To run the Linux benchmark, build the release host first. Install psutil and websocket-client in your Python environment and run `python3 benchmarks/host.py` and `python3 benchmarks/host.py --pause` from this directory. The script uses taskset, Linux process statistics, a virtual serial port, loopback clients and isolated temporary data. `python3 benchmarks/scale.py` needs only Python and measures 2,000 saved runs and a 30-day history. See [measurements](benchmarks/README.md).

## Phones and other computers

Start with `--listen 0.0.0.0:8472`, then open `http://<this computer's IP address>:8472` on the same network. There is no login: anyone on that network can view, control and delete runs. Do not expose it to the internet. Addresses other than IPs, `localhost`, single-word names and `.local` names are refused.

## Raspberry Pi

For a 64-bit Raspberry Pi OS, build on your computer:

    rustup target add aarch64-unknown-linux-musl
    cargo build --release --target aarch64-unknown-linux-musl

Copy `target/aarch64-unknown-linux-musl/release/radon-host` and `radon-host.service` to the Pi. Then, on the Pi:

    sudo install radon-host /usr/local/bin/
    sudo install -m 644 radon-host.service /etc/systemd/system/
    sudo systemctl enable --now radon-host

Run start times use the Pi's clock, which needs a network connection to be correct after a power cut.

## Saved runs

Each run has a `.json` file with its totals and labels, and a `.history` file with the counts gained in each minute. They are in `~/.local/share/radonmca` on Linux unless `--data` says otherwise. Totals are replaced atomically every 10 seconds, and when a run stops or is replaced. A power cut to the host and detector together loses at most about the last 10 seconds. If only the host stops, the detector keeps counting and the run catches up. Runs without counts are not saved. A failed save is tried again with the next snapshot. If the file of the run on the detector cannot be read, it is renamed to `.damaged` and the run starts a new file.

The detector only reports totals. If the host is away, no counts are lost, but that period becomes one long step in the graphs over time. Runs recorded before histories were added have no detail over time.

## Details

Edit details holds a name, location, sample or source, detector setup, tags and notes for each run. Location, sample and setup suggest what earlier runs used, so that spellings stay the same. The search in Runs covers all of them, and with Trend it selects which runs to compare. They appear in Analysis and the report, and as remarks in SPE and N42 exports. Later runs of a series take over the details of the run before.

## Photos and files

Edit details also takes photos and other files, such as a picture of the setup or a PDF, up to 20 MB each. They appear under the run in Analysis, and photos also in its report. They are saved as soon as they are added, in the `files` folder next to the runs, and deleted with the run.

The browser shrinks JPEG photos, and HEIC ones where it can read them, to 2560 pixels on the longer side before sending. That also removes the location and other data that phones store in them. Everything else is kept as it is.

## Timed and repeated runs

The detector ends timed runs itself, with or without the host. The host starts the next run of a series once it has the previous totals, so a series pauses while the host is off and then continues, even after a restart. If the detector loses power, what the host had saved is kept and that run is repeated.

## Peaks

Up to six peaks can be marked. In Analysis, choose Add peak and drag across one. On any spectrum, drag an edge to resize a peak or its label to move it, or focus either and use the arrow keys (with Shift for steps of 10). The host keeps one set of peaks for all runs and all browsers, so a change on a phone also appears on the computer. If two people change them at once, the last change wins.

Net counts are what is above the baseline, a straight line through the 16 channels on each side. Peaks less than 16 channels apart share one baseline, taken outside the whole group, so marking or moving a peak can change the net counts of its neighbors. Overlap between the peaks themselves is not separated: the low-energy tail of a peak counts towards the peak below it.

## Bench

Bench checks pulse tests and scope readings against limits and keeps a journal of them. The host saves one file per record in the `bench` folder next to the runs, and every browser shows the same journal. A pulse test holds its own copy of the spectrum, so deleting the run does not change it. Each run can be logged once. If the host cannot save a record, the page says so and keeps what you entered.

Earlier versions kept the journal in the browser. Opening the app in that browser hands those records to the host. A record leaves the browser only after the host has saved it, and any that is refused stays there with the reason.

The fit of millivolts against channel uses passing tests with the same rig, signal path, source and gain. It is separate from the energy calibration.

## Comparing runs

In Analysis, choose another run under Compare with, such as a blank measured with an empty chamber. Its counts are scaled to the live time of the run being analyzed. Overlay draws it on the spectrum and Subtract takes it away channel by channel. Either way, a table lists the difference for each peak, with the uncertainties of both runs. Only runs at the same gain are offered, because their channels line up. Nothing is changed in the saved runs or CSV exports.

The browser keeps the chosen run while you look at others, so one blank can serve them all.

## Trends

In Runs, choose Trend to follow the net counts per second of each peak from run to run, for example across a repeated series. Search and tags select which runs are included. Runs at different gains are shown separately.

## Energy calibration

In Analysis, choose Calibrate and match one or more peaks to known energies. The fit is a straight line. Each run keeps its own copy, so a later calibration never changes old results. New runs take the calibration saved for their gain.

Calibrated spectra can mark where the main alphas of the radon chain, the thoron chain and Am-241 belong. Names without room are left out until you zoom in. The peak table names the marked isotopes within 0.1 MeV of a peak. That is a hint from the energy alone, not an identification.

The isotope energies come from the IAEA LiveChart of Nuclides and are those emitted by the source. Alphas lose energy in air and in the detector window, so calibrate with peaks measured in the same geometry as your samples.

## Reports and exports

In Analysis, Report makes a page to print or save as PDF, with the spectrum, the peaks and the comparison as they are set in that browser.

Export saves the spectrum for other programs:

- CSV lists the counts per channel. It opens in the Qt application's Analysis window.
- SPE is the ASCII format of Ortec and the IAEA, which most spectrum software opens. Its start time is in UTC.
- N42 is the ANSI/IEEE N42.42 standard, in the 2011 XML schema. It requires an energy calibration.

Exports always hold the original counts, without scaling or subtraction. Energies refer to the lower edge of each channel, so programs that place them at the middle show peaks half a channel lower.

## Checks

    cargo test
    cargo clippy --all-targets -- -D warnings
    (cd ui && npm run check && npm test)

The interface uses Svelte, Tailwind CSS, shadcn-svelte components (in `ui/src/lib/components/ui`) and uPlot charts. For interface work, keep the host running and use `npm run dev` in `ui`.
