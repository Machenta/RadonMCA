"""Simulate power and bias transitions separately with the reduced rail model."""
from pathlib import Path
import numpy as np,csv
from spice_run import waveform
from concurrent.futures import ThreadPoolExecutor
from itertools import product
w=Path('build')
def run(args):
 mode,cap,edge,ordered=args
 name=f'edge_{mode}_{cap}_{edge}_{ordered}'
 s=(w/f'seq{mode}_{cap}_2_0.cir').read_text().split('.control')[0]
 start=600 if ordered else 0
 stop=1000 if ordered else 500
 if ordered:
  s=s.replace('500m 15 510m 0','1700m 15 1710m 0').replace('505m 5 509m 0','1705m 5 1709m 0')
 old='PWL(0 0 10m 10 500m 10 510m 0)'
 assert s.count(old)==1
 s=s.replace(old,'PWL(0 0 '+('600m 0 ' if ordered else '')+f'{start+edge}m 10 {stop}m 10 {stop+edge}m 0)')
 s+=f""".control
set wr_singlescale
tran 20u 2
wrdata {name}.dat v(port) v(auxq) v(csa) v(dk,da)
quit
.endc
.end
"""
 (w/(name+'.cir')).write_text(s)
 t,p,q,c,d=waveform(w,name).T
 assert t[-1]>=1.999
 return [*args,min(p),max(p),min(q),max(q),min(d),max(d),np.interp(stop*.001-.01,t,c)]
with open('results/sequencing.csv','w') as f,ThreadPoolExecutor(4) as pool:
 out=csv.writer(f);out.writerow('assembly pF bias_edge_ms ordered PORT_min PORT_max AUXQ_min AUXQ_max reverse_min reverse_max CSA_before_off'.split())
 for row in pool.map(run,product(['Coupled','Filtered'],[95,500],[1,10,100],[0,1])):
  out.writerow(row);f.flush()
