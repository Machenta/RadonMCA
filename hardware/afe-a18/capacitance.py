"""Run after simulate.py. Vary only the sensor capacitance in each leakage case."""
import csv,os
from pathlib import Path
import numpy as np
from spice_run import waveform
os.chdir(Path(__file__).parent)
w=Path('build')
with open('results/capacitance.csv','w') as f:
 out=csv.writer(f)
 out.writerow(['sensor_pF','output_mVrms_2nA','output_mVrms_100nA'])
 for cap in [0,5,10,15,20,25,30,40,50,60,70,80,90,95,100,110,120,130,140,150,160,180,200,220,240,250,300,400,500,1000,2000]:
    row=[cap]
    for leak in (2,100):
        name=f'noise{leak}'
        deck=(w/(name+'.cir')).read_text()
        assert deck.count('Cdet DK DA 95p')==1
        deck=deck.replace('Cdet DK DA 95p',f'Cdet DK DA {cap}p' if cap else '').replace(name+'.dat','cap_test.dat')
        (w/'cap_test.cir').write_text(deck)
        x,y=waveform(w,'cap_test').T
        assert x[0]<=10 and x[-1]>=9.99e6
        row.append(1000*np.sqrt(np.trapezoid(y*y,x)))
    if cap==95:assert np.allclose(row[1:],np.loadtxt('results/noise.csv',delimiter=',',skiprows=1)[:,1]*1000)
    out.writerow(row)
