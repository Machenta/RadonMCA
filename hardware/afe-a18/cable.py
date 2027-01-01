"""Lumped sensitivity tests. Run after simulate.py."""
import os,csv
from pathlib import Path
import numpy as np
from spice_run import waveform
os.chdir(Path(__file__).parent)
w=Path('build')
with open('results/cable.csv','w') as f:
 out=csv.writer(f)
 out.writerow(['pair_pF','anode_to_ground_pF','series_ohm_each','height_mV','peak_delay_us','noise_mVrms'])
 for idx,(cp,ce,res) in enumerate([(0,0,.001),(1,.5,.1),(3,2,.1),(6,4,.1),(12,8,.1),(3,2,1)]):
    waves=[]
    for src in ['6MeV','noise2']:
        name='lead'+str(idx)+src
        deck=(w/(src+'.cir')).read_text().replace('DA DK 3p',f'DA DK {max(cp,.0001)}p').replace('DA 0 2p',f'DA 0 {max(ce,.0001)}p').replace(' DA 100m',f' DA {res}').replace(' DK 100m',f' DK {res}').replace(src+'.dat',name+'.dat')
        assert 'RwireA ANODE DA '+str(res) in deck and f'Cpair DA DK {max(cp,.0001)}p' in deck
        (w/(name+'.cir')).write_text(deck)
        waves.append(waveform(w,name).T)
    (t,y,*_),(freq,density)=waves
    assert t[-1]>159e-6 and freq[-1]>9.99e6 and .45<y.max()-y[0]<.65
    out.writerow([cp,ce,res,1000*(y.max()-y[0]),t[y.argmax()]*1e6-20,1e3*np.sqrt(np.trapezoid(density**2,freq))])
