"""Small-signal noise and approximate slow sequencing of the low-voltage assemblies."""
from pathlib import Path
import csv,numpy as np
from spice_run import waveform
from stability import test
w=Path('build')
def macro(stem):
 return (w/(stem+'.cir')).read_text().split('\n',1)[1].split('.options')[0]
def solve(name,s,cmd,vec):
 (w/(name+'.cir')).write_text(s+f'\n.control\nset wr_singlescale\n{cmd}\nwrdata {name}.dat {vec}\nquit\n.endc\n.end\n')
 return waveform(w,name).T
with open('results/input-checks.csv','w') as f:
 out=csv.writer(f)
 out.writerow('mode pF TP8_white_mVrms AUXQ_or_anode_min_V max_V reverse_min_V reverse_max_V CSA_idle_at_490ms_V'.split())
 for mode in ['Direct','Filtered','Coupled']:
  for cap in [95,500]:
   tag=f'{mode}_{cap}_2_0'
   base=(w/(tag+'.cir')).read_text().split('.control')[0]
   src=base.replace('.include quiet_opa316.lib',macro('noise2')).replace('Vtest TEST 0 0','Vtest TEST 0 0 AC 1')+'Rshot ns 0 1k\nGshot DK DA ns 0 6.217909284791525e-06\n'
   freq,n=solve('white'+tag,src,'noise v(out) Vtest dec 50 10 10meg\nsetplot noise1','onoise_spectrum')
   assert freq[-1]>9.99e6
   src='\n'.join(l for l in base.splitlines() if not l.startswith(('Ihit','.nodeset'))).replace('.include quiet_opa316.lib',macro('ramp')).replace('VIN 0 15','VIN 0 PWL(0 0 10m 15 500m 15 510m 0)').replace('VDD 0 5','VDD 0 PWL(0 0 1m 0 5m 5 505m 5 509m 0)')
   for net in ['EXT','DK']:src=src.replace(net+' 0 10\n',net+' 0 PWL(0 0 10m 10 500m 10 510m 0)\n')
   t,a,d,c=solve('seq'+tag,src,'tran 50u 800m','v(da) v(dk,da) v(csa)')
   assert t[-1]>.799
   out.writerow([mode,cap,1000*np.sqrt(np.trapezoid(n*n,freq)),min(a),max(a),min(d),max(d),np.interp(.49,t,c)])
with open('results/input-loop.csv','w') as f:
 out=csv.writer(f);out.writerow('loop mode pF stray_pF load_pF shunt_ohm output_V minus_V crossover_Hz phase_margin_deg gain_margin_dB'.split())
 for cap in [95,500]:
  row=test(('3A','Coupled',cap,0,0));out.writerow(row)
  assert 'failed' not in row
