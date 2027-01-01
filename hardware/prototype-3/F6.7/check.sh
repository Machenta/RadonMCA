#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
kicad-cli sch erc --exit-code-violations -o erc.txt MCA.kicad_sch
kicad-cli pcb drc --all-track-errors --schematic-parity --exit-code-violations -o drc.txt MCA.kicad_pcb
/usr/bin/python3 audit.py
/usr/bin/python3 connectivity.py >connectivity.txt
python3 validate.py
python3 startup.py
python3 sequencing.py
python3 pulse.py
python3 - <<'PY'
import csv
for name,count in [('reference',20),('filter',10),('step',4),('startup',4),('sequencing',20),('pulse',96)]:
 rows=list(csv.DictReader(open(name+'.csv')))
 assert len(rows)==count,name
 if name=='reference':
  for row in rows:
   if row['revision']=='F6.7':
    z=float(row['max_ohm_200k'])
    if z>.1:print('Reference exceeds target',row)
    if float(row['bank_fraction'])>=.5:assert z<=.1
    assert float(row['PM_deg'])>45
PY
python3 basket.py
python3 inventory_values.py
/usr/bin/python3 catalog.py
