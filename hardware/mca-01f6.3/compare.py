from pathlib import Path
from spice_run import waveform
from concurrent.futures import ThreadPoolExecutor
import numpy as np
def compare(job):
 r,c,cap=job
 name=f'cmp{r}_{cap}'
 s=Path(f'build/Litecorner0_{cap}.cir').read_text().replace('method=trap reltol=0.003 abstol=1n vntol=10u','method=gear').replace('R4 BUF ADC 220.0','R4 BUF ADC '+str(r)).replace('C2 ADC 0 470.0p','C2 ADC 0 '+str(c)+'p').replace(f'Litecorner0_{cap}.dat',name+'.dat')
 Path('build/'+name+'.cir').write_text(s)
 t,a,h,b=waveform(Path('build'),name).T
 return (r,c,cap,round((a.max()-a[0])*1000,2),round(max(abs(np.interp(np.arange(1.12,30,2)*1e-6,t,h-b)))*1000,2),round(max(abs(np.interp(np.arange(17.12,20,2)*1e-6,t,h-b)))*1000,2))
with ThreadPoolExecutor(5) as pool:rows=list(pool.map(compare,[(r,c,l) for r,c in [(100,1000),(220,470),(470,220)] for l in [10,100,250]]))
import csv
with open('results/filter.csv','w') as f:
 out=csv.writer(f)
 out.writerow(['R4_ohm','C2_pF','load_pF','pin_max_including_spikes_mV','max_edge_inclusive_difference_mV','max_hold_vs_BUF_17_19us_mV'])
 out.writerows(rows)
