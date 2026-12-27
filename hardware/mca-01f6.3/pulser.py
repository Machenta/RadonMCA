"""Simulate the first isolated bench pulse after simulate.py, including two probes."""
import numpy as np
from pathlib import Path
import re,csv
from spice_run import waveform
work=Path('build')
with open('results/generator.csv','w') as f:
    out=csv.writer(f)
    out.writerow(['assembly','mode','gain','input_mV','baseline_V','peak_V','height_mV','peak_ratio','settled_gain'])
    for variant in ('Lite','Full'):
      for mode in ("Wide","Active","Hybrid","Damped"):
        for gain in (1,2,4,8):
            src=f'{variant}_shape_{gain}_1_5_0'
            dst=f'{variant}_generator_{mode}_{gain}'
            d=(work/(src+'.cir')).read_text().replace(src+'.dat',dst+'.dat')
            d=re.sub(r'Vsig SRC.*?\n\+ \)',"""Vsig SRC 0 PULSE(0 100m 10u 1u 1u 10u 10m)
Rprobe1 IN 0 10meg
Cprobe1 IN 0 12p
Rprobe2 ADC 0 10meg
Cprobe2 ADC 0 12p""",d,flags=re.S).replace('v(src)','v(in)')
            if mode=='Wide':
                d=d.replace('P2 SKJ 1.5k','P2 SKJ 30m').replace('SKJ SKIN 1.5k','SKJ SKIN 30m').replace('C25 SKJ BUF 1n\n','').replace('C26 SKIN 0 270p\n','')
            if mode=='Wide':d=d.replace('C27 SKIN 0 200p\n','')
            if mode=='Hybrid':d=d.replace('C2 ADC 0 470p','C2 ADC 0 4.7n')
            if mode=='Damped':d=d.replace('C25 SKJ BUF 1n','C25 SKJ BUF 680p')
            assert 'PULSE(' in d
            (work/(dst+'.cir')).write_text(d)
            a=waveform(work,dst)
            assert a[-1,0]>29e-6
            peak=max(a[:,5])
            base=a[a[:,0]<9e-6,5].mean()
            height=peak-base
            inp=max(a[:,1])
            settled=(np.interp(20e-6,a[:,0],a[:,5])-base)/inp
            assert abs(settled/gain-1)<.02 and height/inp/gain<1.08 and abs(base-1.655)<.01
            out.writerow([variant,mode,gain,inp*1000,base,peak,height*1000,height/inp,settled])
