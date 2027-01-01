"""Simulate the first powered bench check with no shunt, links, sensor or F5."""
from pathlib import Path
import csv,os
from spice_run import waveform
os.chdir(Path(__file__).parent)
w=Path('build')
base=(w/'cal.cir').read_text().split('.control')[0]
base='\n'.join(l for l in base.splitlines() if not l.startswith(('Rwire','Cpair ','Cenv ','Rselect ','RJP','Cdet ','Ileak ','Dphoto ','Ihit ','Cac ','Rload ','Vf ','Rin ','Cload ','.nodeset')))
base+='''
Copen ANODE 0 3p
.nodeset v(mid)=2.5 v(div)=2.5 v(csa)=2.5 v(sum)=2.5 v(on)=12.5 v(set)=2.495
Rprobe SCAN 0 10meg
Cprobe SCAN 0 12p
Rscope OUT 0 10meg
Cscope OUT 0 12p
.control
set wr_singlescale
tran 40n 160u
wrdata bench.dat v(scan) v(shape) v(out) v(pulse)
quit
.endc
.end
'''
(w/'bench.cir').write_text(base)
t,c,s,o,j=waveform(w,'bench').T
assert t[-1]>159e-6 and max(abs(j))<.001 and .4<max(o)-o[0]<.7
with open('results/bench.csv','w') as f:
 out=csv.writer(f)
 out.writerow(['point','rest_V','excursion_mV','delay_us'])
 for label,y in [('TP6',c),('TP7',s),('TP8',o),('J4',j)]:
    i=abs(y-y[0]).argmax()
    out.writerow([label,y[0],1000*(y[i]-y[0]),t[i]*1e6-20 if label!='J4' else ''])
