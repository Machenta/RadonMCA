"""Generate filter populations and sweep the U3B stage extracted from both assembly decks."""
from pathlib import Path
import numpy as np,csv,itertools
from concurrent.futures import ThreadPoolExecutor
from spice_run import waveform
w=Path('build')
modes=['Wide','Active','Hybrid','Damped']
jobs=[]
for v in ('Full','Lite'):
 rows=[r[:5] for i,r in enumerate(csv.reader(open('bom.csv'))) if i==0 or r[5 if v=='Lite' else 6]=='fit']
 src=Path(v+'.cir').read_text().splitlines()
 for mode in modes:
  alt=[]
  for row in rows:
   r=row[0]
   if mode=='Wide' and r in ['C25','C26','C27']:continue
   if mode=='Wide' and r in ['R32','R33']:row=[r,'0',*row[2:4],'0 ohm 1206 link']
   if mode=='Hybrid' and r=='C2':row=[r,'4.7n',*row[2:4],'C0G 5% 50 V']
   if mode=='Damped' and r=='C25':row=[r,'680p',*row[2:4],'C0G 5% 50 V experimental']
   alt.append(row)
  with open(v+'-'+mode+'-BOM.csv','w') as f:csv.writer(f).writerows(alt)
  values={r[0]:r[1] for r in alt}
  stage=[]
  for ref in ['R32','R33','C25','C26','C27','C2','R4','XB']:
   line,=[l for l in src if l.startswith(ref+' ')]
   if ref=='XB':stage.append(line);continue
   if ref not in values:continue
   val=values[ref]
   stage.append(line.rsplit(' ',1)[0]+' '+('30m' if val=='0' else val))
  params=[(50,0,0,0)]+list(itertools.product([10,250],[0,100],[-1,1],[-1,1]))
  for i,p in enumerate(params):jobs.append((v,mode,i,stage,*p))
def test(args):
 v,mode,i,stage,load,source,a,b=args
 key=f'{v}_{mode}_check{i}'
 lines=[]
 for l in stage:
  r=l.split()[0]
  if r=='C25':l=f'C25 SKJ BUF {(680 if mode=="Damped" else 1000)*(1+.05*a)}p'
  if r=='C26':l=f'C26 SKIN 0 {270*(1+.05*b)}p'
  if r=='C27':l=f'C27 SKIN 0 {200*(1+.05*b)}p'
  lines.append(l)
 net='\n'.join(lines)
 deck=f"""F6.3 {key}
.include quiet_opa316.lib
Vs VDD 0 3.3
Vin in 0 1.655 AC 1
Rp in P2 {max(.001,source)}
Cload ADC 0 {load}p
{net}
.nodeset v(adc)=1.655 v(buf)=1.655 v(skin)=1.655
.control
set wr_singlescale
ac dec 100 100 20meg
wrdata {key}.dat vdb(adc)
quit
.endc
.end
"""
 (w/(key+'.cir')).write_text(deck)
 f,d=waveform(w,key).T
 assert abs(d[0])<.05 and f[-1]>19e6
 j=np.flatnonzero(d<=-3.0103)[0]
 fc=np.interp(3.0103,-d[j-1:j+1],f[j-1:j+1])
 return [v,mode,load,source,a,b,fc/1e3,max(d),*-np.interp([250e3,1e6,7e6],f,d)]
with ThreadPoolExecutor(4) as pool,open('results/filters.csv','w') as f:
 out=csv.writer(f);out.writerow('assembly mode load_pF source_ohm C25_corner C26_corner corner_kHz peak_dB loss250k_dB loss1M_dB loss7M_dB'.split())
 out.writerows(pool.map(test,jobs))
