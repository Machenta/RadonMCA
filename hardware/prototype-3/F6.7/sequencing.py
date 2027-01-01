"""Bounds on the charge that must move during power sequencing. No IC clamp model."""
import csv
from pathlib import Path
div=2.5*10000/15110
tau=5110*10000/15110*10e-6
with Path(__file__).with_name('sequencing.csv').open('w') as stream:
 w=csv.writer(stream)
 w.writerow(['revision','stage','nominal_uF','initial_ramp_mA','stored_uC','fall_ms','mean_sink_mA_to_reach_0.3V','residual_if_10mA_sink_V'])
 for rev,banks in [('F6.6',[88.1,44.1]),('F6.7',[400.1,400.1])]:
  for stage,c in enumerate(banks,1):
   for t in (1,5,10,50,100):
    w.writerow([rev,stage,c,round(c*div/tau/1000,3),round(c*div,2),t,round(c*(div-.3)/t,3),round(max(0,div-10*t/c),3)])
