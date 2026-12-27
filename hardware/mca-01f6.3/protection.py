"""Recheck bipolar pulse envelope with the isolated input model from stress.py."""
import csv,itertools
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from spice_run import waveform
w=Path('build')
def run(job):
    voltage,rail,source=job
    name=f'limit_{voltage}_{rail}_{source}'
    deck=Path('inputs/clamp.cir').read_text().replace('Vdd VDD 0 3.2',f'Vdd VDD 0 {rail}').replace('Rsource SRC IN 1\n',f'Rsource SRC IN {source}\n')
    assert f'Vdd VDD 0 {rail}\n' in deck and f'Rsource SRC IN {source}\n' in deck
    (w/(name+'.cir')).write_text(deck+f'''Vsig SRC 0 PULSE(0 {voltage} 5u 10n 10n 10u 5m)
.options method=gear reltol=0.003 abstol=1n vntol=10u
.control
set wr_singlescale
set numdgt=10
tran 5n 80u 0 5n
wrdata {name}.dat v(ch)
quit
.endc
.end
''')
    t,x=waveform(w,name).T
    assert t[-1]>=79.99e-6
    margin=min(min(x)+.3,rail+.3-max(x))
    if abs(voltage)<=1.2:assert margin>0
    return [*job,min(x),max(x),margin]
with ThreadPoolExecutor(4) as pool,open('results/input_limits.csv','w') as f:
    out=csv.writer(f)
    out.writerow('input_V VDD_V source_ohm CH_min_V CH_max_V absolute_margin_V'.split())
    out.writerows(pool.map(run,itertools.product([-5,-3,-1.2,1.2,3,5],[3.2,3.3,3.4],[1,50])))
