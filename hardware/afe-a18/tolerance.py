"""Seeded sensitivity study using the linear A18 noise-model amplifier."""
from pathlib import Path
import numpy as np,re,csv
from spice_run import waveform
from concurrent.futures import ThreadPoolExecutor
w=Path('build')
src=(w/'noise2.cir').read_text().split('.control')[0]
assert 'R17 OUT OP 330' in src and 'R23 MID GUARD 1k' in src
def trial(index):
 mode=['base','A','AC'][index%3]
 rng=np.random.default_rng(14000+index)
 s=src
 if mode!='base':
    s=s.replace('95p','500p').replace('DA 2n','DA 150n')+'R21 SUM CSA 2.2meg\nR22 CSA PZ 1.54k\n'
 if mode=='AC':s+='C19 INV SHAPE 560p\nC20 FILT 0 15n\nC21 NEG OUT 680p\n'
 def vary(m):
    ref,num,unit=m.groups()
    tol=.01 if ref.startswith('R') else .05
    if ref=='C13':tol=.20
    if ref=='C9':tol=.1/3.3
    return ref+' '+m[0].split(' ',1)[1].rsplit(' ',1)[0]+f' {float(num)*(1+rng.uniform(-tol,tol)):.9g}'+unit
 s=re.sub(r'^(R(?:8|11|12|13|14|15|16|17|21|22)|C(?:9|12|13|14|15|16|19|20|21)) \S+ \S+ ([.0-9]+)([a-z]*)$',vary,s,flags=re.M)
 cf=rng.uniform(0,.4)
 name=f'mc{index}'
 s+=f"""CstrayFB SUM CSA {cf}p
.control
set wr_singlescale
tran 100n 120u 0 100n
wrdata {name}.dat v(pulse) v(csa)
quit
.endc
.end
"""
 (w/(name+'.cir')).write_text(s)
 t,y,c=waveform(w,name).T
 assert t[-1]>119e-6 and min(c)>.1 and .1<max(y)-y[0]<.8
 return [mode,index,cf,1000*(max(y)-y[0]),t[y.argmax()]*1e6-20]
with open('results/tolerance.csv','w') as f,ThreadPoolExecutor(3) as pool:
 out=csv.writer(f);out.writerow(['mode','index','extra_pF','height_mV','peak_us'])
 for row in pool.map(trial,range(600)):out.writerow(row)
