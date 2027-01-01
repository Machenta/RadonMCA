"""Replay the loaded A18 waveform into a private copy of each F5 model at unity."""
from pathlib import Path
import csv, numpy as np, os, re
from spice_run import waveform
os.chdir(Path(__file__).parent)
work=Path('build')
with open('results/f5.csv','w') as f:
 w=csv.writer(f)
 w.writerow(['variant','MeV','J4_height_V','ADC_height_V','ADC_max_V','ADC_delay_us'])
 for version in ('Full','Lite'):
    deck=(Path('../mca-01f5')/(version+'.cir')).read_text().replace('build/quiet_', 'quiet_')
    assert deck.count('8.0*(V(CH)')==1 and 'Rsource SRC IN 50' in deck
    deck=deck.replace('8.0*(V(CH)','1.0*(V(CH)').replace('PGA 1, G=8','PGA 1, G=1')
    deck=re.sub('Bdrv1 .*','Bdrv1 0 pole1 I=min(0.004,max(-0.004,0.07539822368615504*(V(cmd1)-V(pole1))))',deck)
    deck=deck.replace('Rsource SRC IN 50','Rsource SRC IN 0.01')
    for energy in (3,6,7.69,9):
        name=version+str(energy)
        t,y=np.loadtxt(work/f'{energy}MeV.dat',usecols=(0,1)).T
        wave='Vsig SRC 0 PWL(\n'+''.join(f'+ {i} {j}\n' for i,j in zip(t,y))+'+ )'
        raw=re.sub(r'Vsig SRC .*?\n\+ \)',wave,deck,flags=re.S).split('.control')[0]
        (work/(name+'.cir')).write_text(raw+f'.control\nset wr_singlescale\ntran 25n 150u\nwrdata {name}.dat v(adc)\nquit\n.endc\n.end\n')
        tt,adc=waveform(work,name).T
        assert tt[-1]>=149e-6 and 0.15<adc.min()<adc.max()<3.15 and abs((adc.max()-adc[0])/(y.max()-y[0])-1)<.03
        w.writerow([version,energy,y.max()-y[0],adc.max()-adc[0],adc.max(),tt[adc.argmax()]*1e6-20])
