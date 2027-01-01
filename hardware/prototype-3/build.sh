#!/bin/bash
set -eu
cd "$(dirname "$0")"
/usr/bin/python3 boards.py
/usr/bin/python3 audit.py >audit.txt
python3 dimensions.py
python3 budget.py
python3 filter.py
ngspice -b polarity.cir
for b in A19.3 F6.6;do
 origin=58.5x84mm
 if [ "$b" = F6.6 ];then origin=58x101mm;fi
 kicad-cli pcb export step --force --component-filter J7 --user-origin "$origin" -o "$b-J7.step" "$b/MCA.kicad_pcb"
done
python3 verify.py >measurements.txt
/usr/bin/python3 compare.py
python3 bias.py
python3 corners.py
python3 package.py
