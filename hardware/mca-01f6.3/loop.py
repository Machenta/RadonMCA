"""Approximate differential loop gain including the positive feedback branch, ideal P2 AC ground."""
import numpy as np,csv
from pathlib import Path
from spice_run import waveform
w=Path('build')
with open('results/loop.csv','w') as f:
 out=csv.writer(f);out.writerow(['assembly','mode','load_pF','source_ohm','crossover_MHz','phase_margin_deg'])
 for variant in ('Lite','Full'):
  for mode in ('Wide','Active','Hybrid','Damped'):
   for i in [0,1,5,9,13]:
    name=f'{variant}_{mode}_check{i}'
    deck=(w/(name+'.cir')).read_text().replace('1.655 AC 1','1.655 AC 0').replace('XB SKIN BUF','Vinj probe BUF 0 AC 1\nXB SKIN probe')
    key=f'loop_{variant}_{mode}_{i}'
    deck=deck.replace('100 100 20meg','200 100 100meg').replace(f'wrdata {name}.dat vdb(adc)',f'let ret=(v(buf)-v(skin))/(v(skin)-v(probe))\nwrdata {key}.dat ret')
    (w/(key+'.cir')).write_text(deck)
    x,r,j=waveform(w,key).T
    db=20*np.log10(abs(r+1j*j));pm=180+np.unwrap(np.angle(r+1j*j))*180/np.pi
    idx,=np.where(np.signbit(db[1:])!=np.signbit(db[:-1]))[0]
    assert db[0]>40
    def cross(y):return y[idx]+(y[idx+1]-y[idx])*db[idx]/(db[idx]-db[idx+1])
    out.writerow([variant,mode,[50,10,10,250,250][[0,1,5,9,13].index(i)],100 if i in (5,13) else 0,cross(x)/1e6,cross(pm)])
