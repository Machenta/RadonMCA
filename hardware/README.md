# Hardware guide

The latest prototype boards are in [prototype 3](prototype-3/README.md) and the [C3.2 carrier](slcd-c3.2/README.md). Revisions named below without a link are not in this repository.

[AFE A18 low-voltage prototype](afe-a18/README.md) · [Fabrication notes](afe-a18/FAB.md) · Bare-board prototype reviewed

AFE A17 · HV A1 simulation only · Fabrication hold

AFE A16 direct and AC-coupled inputs · Prototype hold

AFE A15 with BNC · [MCA F6.3](mca-01f6.3/README.md) · Prototype hold

Earlier F6.2 analyzer · Connectivity · A14 replay · Fit sheet · Prototype hold

Earlier F6.1 analyzer · A14 and F6.1 simulation · Fit sheet · Prototype hold

F6 shared analyzer and three output filter options · A14 and F6 simulations · Prototype hold

Pre-order review, fit sheets and candidate purchasing list


**Earlier F5 integration, fabrication on hold** • A14 photodiode front end · F5 universal MCA · Optional Pico adapter · Combined simulation. Use the A12 carrier. Earlier revisions below are historical.

**SOIC analyzer prototype** • F3 guide · Single-sheet schematic. Full uses the same Pico interface as F2. Use F3 assembly files only with F3 copper.

**Passive radon bench build** • [Chamber A3](chamber-a3/README.md) · [Mounting list](chamber-a3/mounting.csv). This configuration uses the A12 carrier and amplifier with the external F2 Full analyzer and [Pico acquisition firmware](chamber-a3/pico/README.md). The chamber bias study is excluded.

**Experimental AFE** • A13 configuration and bench guide · Scope targets. Uses the existing A12 carrier. Fabrication on hold.


The universal analyzer accepts conditioned voltage pulses. The radon detector is one possible source. The three projects below have separate power and validation requirements.

| Project | Start here | Status |
|---|---|---|
| Universal MCA | Revision D1 guide · Schematics · [Host tests](mca-01d1/stability.cpp) | Simulation and host code. Bench evaluation only after power and input checks. |
| Radon photodiode front end | A9 guide · Validation plan | Hold fabrication and ADC connection pending power sequencing checks. |
| Chamber electrode bias | A2 guide | Simulation only. Do not fabricate, energize or connect. |

**Power connectors changed.** C and D require 5 V at J4. A and B used 3.3 V. Verify each drawing and connector orientation before wiring. The three projects are not cleared for integration.

For new work, use the source directories above. Earlier numbered revisions and their ZIP exports are historical snapshots. Keep each project's local KiCad libraries with its schematic. [Assembly notes](ASSEMBLY.md) cover package choices and superseded parts.

## Checks

From the repository root, build and run CTest as described in the [application guide](../README.md). This includes a fast standalone acquisition test. The Qt application still uses its existing mock or serial input.

For the full D1 simulation run, use `hardware/mca-01d1/validate.sh`. The D1 guide describes dependencies, model limits and results. The script writes scratch files to the local build directory. Keep the downloaded vendor archive for offline reruns. The CSV results, HTML and PDF exports can be viewed without a simulator.
