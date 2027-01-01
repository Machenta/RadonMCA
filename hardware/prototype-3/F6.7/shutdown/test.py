"""Supply-loss engineering screen. ngspice + local TI model, no clamp credit."""
import csv, sys
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent))
import validate as v
# Use the same interconnect, bank and feedback model as the reference sweep.
def pulse(stage, frac, c3, mode):
 deck=v.reference('F6.7',stage,frac,trans='deck')
 deck=deck.replace('Vdiv div 0 1.655','''Vsel sel 0 PWL(0 0 1m 0 1.01m 2.5 451m 2.5 451.01m 0 '''+
    {'off':'','restart':'611m 0 611.01m 2.5','retry':'611m 0 611.01m 2.5 631m 2.5 631.01m 0'}[mode]+f''')
R9 sel div 5112
R10 div 0 10k
C3 div 0 {c3}u
R2 mid sig 47k
R1 sig acin 220
C1 acin 0 220n''').replace('pulse(0 1m 10u 100n 100n 25u 200u)','')
 deck=deck.replace('1.655','0.001').replace('Vsel sel','Vref ref').replace('R9 sel','R9 ref')
 end=.45+{'off':.241,'restart':.511,'retry':.421}[mode]
 a,=v.execute('F6.7',deck,f'tran 20u {end} 0 50u\nwrdata wave v(mid) v(div) v(sig) i(vdd)',['wave'])
 t,mid,div,sig,current=a.T
 assert t[-1]>end-.0001
 t=t-.45
 assert abs(np.interp(0,t,mid)-1.654)<.002
 t0=.181 if mode=='retry' else .001
 high=np.maximum.reduce([mid,div,sig])
 sel=(t>=t0)&(t<=t0+(.15 if mode=='restart' else .2399))
 last=t[sel & (high>.15)]
 if mode!='restart':assert high[sel][-1]<.15 and mid.min()>-.1
 else:assert abs(mid[-1]-1.654)<.005
 return [stage,mode,frac,c3,round(1000*(last[-1]-t0),2),round(np.interp(t0+.23,t,mid),5),round(mid[sel].min(),6),round(mid[sel].max(),6),round(1000*current[sel].min()*-1,2)]
if __name__=='__main__':
 with (root/'buffer.csv').open('w') as f:
  w=csv.writer(f);w.writerow('stage mode bank_fraction C3_uF last_over_150mV_ms MID_230ms_V min_V max_V peak_model_supply_mA'.split())
  for mode,frac,c3 in [('off',1,10),('off',1.2,12),('off',1.2,5),('off',.5,12),('restart',1.2,12),('retry',1.2,5)]:
   for stage in (1,2):
    row=pulse(stage,frac,c3,mode);print(row,flush=True);w.writerow(row);f.flush()
