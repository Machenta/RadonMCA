"""Audit post-trip headroom from charge conservation. Zero incoming current is
the worst case for an unplug or brownout with D3 blocking. Do not assume a
working LDO or op-amp below the screening boundary."""
import csv
from pathlib import Path
p=Path(__file__).parent
rows=list(csv.DictReader((p/'buffer.csv').open()))
assert len(rows)==12
last=max(float(r['last_over_150mV_ms']) for r in rows)
assert last < 120
with (p/'hold.csv').open('w') as f:
 w=csv.writer(f)
 w.writerow('case effective_uF max_mA trip_V RAW_at_150ms_V ms_before_RAW_3.7V screen'.split())
 for label,c,i,trip in [('typical',22000,15,4.38),('low_trip',17600,25,4.25),('high_trip',17600,25,4.50),('under_sized',3760,25,4.25),('overload',17600,45,4.25)]:
  # Assume instantaneous 0.1 ohm ESR step, R20 at +1%, up to 1ms assertion delay.
  raw=trip-(10.1+.1)*i/1000
  stop=(raw-3.7)*c/i-1
  end=raw-151*i/c
  ok=stop>=150
  assert ok==(label in ('typical','low_trip','high_trip'))
  row=[label,c,i,trip,round(end,4),round(stop,2),'PASS' if ok else 'FAIL']
  print(row);w.writerow(row)
print('Worst last crossing in ms',last)
