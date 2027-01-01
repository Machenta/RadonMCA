"""Engineering trade studies with the same proxy, feedback and parasitics as the production candidate."""
from pathlib import Path
import csv
import numpy as np
import validate as v
base=Path(__file__).resolve().parent
with (base/'alternatives.csv').open('w') as f:
 w=csv.writer(f)
 w.writerow(['stage','case','peak_ohms_200k','phase_margin_deg','mA_at_30ms_from_supply','mid_at_30ms_V'])
 for i in [1,2]:
  for frac in [1,.5,.35,.25]:
   z=v.reference('F6.9',i,frac)
   w.writerow([i,f'{400*frac} uF effective',z[0],z[-1],'',''])
  for shunt in [False,True]:
   # Same switch transition in both cases. Add 47 ohms and an idealized MOSFET in one.
   deck=v.reference('F6.9',i,1,trans='deck').replace('1.655','0.001').replace('Vdiv div 0 0.001','''Vref ref 0 PWL(0 0 1m 0 1.01m 2.5 451m 2.5 451.01m 0)
R9 ref div 5112
R10 div 0 10k
C3 div 0 10u''').replace('pulse(0 1m 10u 100n 100n 25u 200u)','')
   if shunt:deck+='''
Vgate gate 0 PWL(0 0 451m 0 451.01m 3.3)
S1 mid drain gate 0 onoff
.model onoff sw(ron=.1 roff=1e10 vt=1.5 vh=.01)
Rdis drain 0 47
'''
   a,=v.execute('F6.9',deck,'tran 20u 620m 0 50u\nwrdata wave v(mid) i(vdd)',['wave'])
   t,mid,current=a.T
   assert abs(np.interp(.45,t,mid)-1.654)<.002 and t[-1]>.619
   w.writerow([i,'47 ohm shunt' if shunt else 'switch alone','','',round(-1000*np.interp(.481,t,current),3),round(np.interp(.481,t,mid),5)])
