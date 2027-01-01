#!/bin/sh
set -eu
cd "$(dirname "$0")"
kicad-cli sch erc --exit-code-violations -o erc.txt MCA.kicad_sch
kicad-cli sch export netlist --format kicadxml -o MCA.xml MCA.kicad_sch
kicad-cli sch export pdf -o MCA.pdf MCA.kicad_sch
kicad-cli pcb drc --schematic-parity --exit-code-violations -o drc.txt MCA.kicad_pcb
kicad-cli pcb export gerbers --no-protel-ext --layers F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts -o fab/ MCA.kicad_pcb
kicad-cli pcb export drill --excellon-separate-th -o fab/ MCA.kicad_pcb
python3 verify.py
