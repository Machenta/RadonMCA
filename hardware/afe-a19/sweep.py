from pathlib import Path
import tempfile,shutil,csv,re,os
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from spice_run import waveform
os.chdir(Path(__file__).parent)
from prepare import prepare,work
prepare()
source=Path('decks')
options={'Base':None,'A':('2.2meg','1.54k'),'H':('511k','357'),'X':('402k','287')}
def test(job):
 mode,c,l,q=job
 with tempfile.TemporaryDirectory() as tmp:
  w=Path(tmp)
  shutil.copy(work/".spiceinit",w)
  shutil.copy(work/'quiet_opa316.lib',w)
  def solve(n):
   s=(source/(n+'.cir')).read_text().replace('AFE A18','AFE A19')
   if options[mode]:
    r,p=options[mode];s=s.replace('Cdet DK',f'R21 SUM CSA {r}\nR22 CSA PZ {p}\nCdet DK')
   s=s.replace('DA 95p',f'DA {c}p').replace('DA 2n',f'DA {l}n').replace('0 2.67u',f'0 {q/100}u')
   s=re.sub('Gshot DK DA ns 0 .*',f'Gshot DK DA ns 0 {6.217909284791525e-6*np.sqrt(l/2)}',s)
   (w/(n+'.cir')).write_text(s)
   return waveform(w,n).T
  t,y,v,m,k,a,*_=solve('6MeV')
  assert t[-1]>159e-6
  peak=1000*(y.max()-y[0])
  ok=v.min()>.1 and peak>1 and y.max()<4.9
  noise=snr=''
  if ok:
   f,d=solve('noise2');assert f[-1]>=9.99e6
   noise=1000*np.sqrt(np.trapezoid(d*d,f));snr=peak/noise
  return [*job,'pass' if ok else 'reject',k[0]-a[0],v[0],v.min(),peak,1000*(y[-1]-y[0]),noise,snr]
if __name__=='__main__':
 jobs=[(m,c,l,267) for m in options for c in (470,1000,2000) for l in (2,150,500,1000,1500,3300,4000,5000)]+[('H',c,l,q) for c in (470,2000) for l in (3300,4000) for q in (100,350,534)]
 with open('sweep.csv','w') as f,ThreadPoolExecutor(5) as pool:
  out=csv.writer(f);out.writerow('mode pF nA fC status reverse_V idle_V minCSA_V peak_mV residual_mV rms_mV peak_over_rms'.split())
  for row in pool.map(test,jobs):out.writerow([round(x,6) if isinstance(x,float) else x for x in row]);f.flush()
