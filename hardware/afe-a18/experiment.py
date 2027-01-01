"""Populate parallel branches from KiCad XML. Compare leakage, loading and pulse shape."""
import csv, ctypes, os, re, subprocess
from pathlib import Path
from xml.etree import ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from spice_run import waveform
os.chdir(Path(__file__).parent)
w=Path('build')
tree=ET.parse('MCA.xml')
pads={(n.get('ref'),n.get('pin')):net.get('name') for net in tree.findall('nets/net') for n in net.findall('node')}
extra={x.get('ref'):x.findtext('value') for x in tree.findall('components/comp') if x.find('property[@name="dnp"]') is not None and x.get('ref')[0] in 'RC' and x.get('ref') not in ('C22','R25','R26','R27')}
groups={'A':['R21','R22'],'B':['C17','C18'],'C':['C19','C20','C21']}
assert set(extra)==set(sum(groups.values(),[]))
subprocess.run(['cc','-shared','-fPIC','-O2','replay.c','-o','build/sample.so'],check=True)
sample=ctypes.CDLL(str(w/'sample.so')).replay
sample.argtypes=[ctypes.c_void_p,ctypes.c_int]
def solve(name,deck):
 (w/(name+'.cir')).write_text(re.sub(r'wrdata \S+\.dat','wrdata '+name+'.dat',deck))
 return waveform(w,name).T
def branches(mode,cf):
 parts=[r for g in mode if g in groups for r in groups[g]]
 branch=''.join(f'{r} {pads[r,"1"]} {pads[r,"2"]} {extra[r]}\n' for r in parts)
 if cf:branch+=f'Cpar SUM CSA {cf}p\n'
 return branch
def trial(args):
 mode,cap,leak,cf=args
 tag=f'x{mode}_{cap}_{leak}_{cf}'
 branch=branches(mode,cf)
 def deck(src):
  s=(w/(src+'.cir')).read_text()
  assert not any('\n'+r+' ' in s for r in extra)
  assert 'Cdet DK DA 95p' in s and 'Ileak DK DA 2n' in s
  s=s.replace('Cdet DK DA 95p',branch+f'Cdet DK DA {cap}p').replace('Ileak DK DA 2n',f'Ileak DK DA {leak}n')
  gm=np.sqrt(2*1.602176634e-19*leak*1e-9/(4*1.380649e-23*300.15*1e3))
  return re.sub('Gshot DK DA ns 0 .*',f'Gshot DK DA ns 0 {gm}',s)
 t,y,c,m,k,a,*_=solve(tag,deck('6MeV'))
 assert t[-1]>159e-6
 peak=1000*(max(y)-y[0])
 if c.min()<.1 or peak<1:
  return [*args,k[0]-a[0],c[0],c.min(),'rail' if peak<1 else 'low margin']+['']*9
 f,n=solve(tag+'n',deck('noise2'))
 assert f[0]<=10 and f[-1]>=9.99e6
 rms=1000*np.sqrt(np.trapezoid(n*n,f))
 adc=['']*4
 if not cf and (leak==2 or (leak==500 and mode=='A')):
  # Established unity Full deck from replay.py, replace its reference waveform.
  s=(w/'Full6.cir').read_text()
  src='Vsig SRC 0 PWL(\n'+''.join(f'+ {i} {j}\n' for i,j in zip(t,y))+'+ )'
  s,count=re.subn(r'Vsig SRC .*?\n\+ \)',src,s,flags=re.S)
  assert count==1
  tt,v=solve(tag+'f',s)
  assert tt[-1]>=149e-6 and 0.15<v.min()<v.max()<3.15
  bins=[]
  for phase in np.arange(100)*.02:
   vals=np.interp(np.arange(-540,129,2)+phase,tt*1e6-20,v)
   code=np.rint(vals*4096/3.3).clip(0,4095).astype(np.uint16)
   bins.append(sample(code.ctypes.data,len(code)))
  assert min(bins)>0
  adc=[1000*(max(v)-v[0]),min(bins),max(bins),len(bins)]
 return [*args,k[0]-a[0],c[0],c.min(),'pulse',peak,t[y.argmax()]*1e6-20,1000*(y[-1]-y[0]),rms,20*np.log10(peak/rms),*adc]
modes=['base','A','B','C','AB','AC','BC','ABC']
jobs=[(g,c,l,p) for g in modes for c,l,p in [(95,2,0),(95,2,.4),(500,150,0),(500,500,0)]]
jobs += [('A',500,i,0) for i in [1000,1200,1500,3300]]
fields='mode detector_pF dark_nA extra_feedback_pF reverse_V idle_V CSA_min_V status peak_mV delay_us tail_140us_mV rms_mV snr_dB F5_mV bin_min bin_max phases'.split()
with ThreadPoolExecutor(5) as pool,open('results/options.csv','w') as f:
 out=csv.writer(f)
 out.writerow(fields)
 for row in pool.map(trial,jobs):
  out.writerow([round(x,6) if isinstance(x,float) else x for x in row]);f.flush()

def scope(job):
 mode,mv=job
 src=(w/'bench.cir').read_text()
 assert 'PULSE(0 .534 ' in src
 src=src.replace('PULSE(0 .534 ',f'PULSE(0 {mv/1000} ').replace('.control',branches(mode,0)+'.control')
 t,c,s,y,j=solve(f'scope_{mode}_{mv}',src)
 assert t[-1]>159e-6 and max(abs(j))<.001 and min(c)>.1 and max(y)<4.9
 return [mode,mv,mv/2,(c.min()-c[0])*1000,(s.max()-s[0])*1000,(y.max()-y[0])*1000,t[y.argmax()]*1e6-20,1000*(y[-1]-y[0])]
with ThreadPoolExecutor(5) as pool,open('results/scope.csv','w') as f:
 out=csv.writer(f)
 out.writerow('mode J7_mV nominal_fC TP6_mV TP7_mV TP8_mV delay_us tail_140us_mV'.split())
 for row in pool.map(scope,[(m,v) for m in modes for v in [133.5,267,534,1068]]):
  out.writerow([round(x,5) if isinstance(x,float) else x for x in row])
