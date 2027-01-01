"""Generator and cable sensitivity with J6 unplugged. Run after bench.py."""
from pathlib import Path
import numpy as np,csv,itertools
from spice_run import waveform
w=Path('build')
base=(w/'bench.cir').read_text().split('.control')[0]
assert 'R24 ANODE SUM 1.5k' in base and 'Rselect' not in base and 'RJP4' not in base
with open('results/bnc.csv','w') as f:
 out=csv.writer(f)
 out.writerow('source_open_mV cable_pF open_J6_pF input_plateau_mV TP8_peak_mV'.split())
 for mv,c,p in itertools.product((534,667.5),(50,150),(1,3,10)):
  name=f'bnc_{mv}_{c}_{p}'
  deck=base.replace('Vtest TEST 0 PULSE(0 .534',f'Vtest SRC 0 PULSE(0 {mv}m').replace('Copen ANODE 0 3p',f'Copen ANODE 0 {p}p')
  deck+=f'''Rgen SRC TEST 50
Ccable TEST 0 {c}p
.control
set wr_singlescale
tran 10n 60u
wrdata {name}.dat v(test) v(out)
quit
.endc
.end
'''
  (w/(name+'.cir')).write_text(deck)
  t,x,y=waveform(w,name).T
  assert t[-1]>59.99e-6 and abs(x[-1]*1000-.8*mv)<.1
  out.writerow([mv,c,p,x[-1]*1000,(max(y)-y[0])*1000])
