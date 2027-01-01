import validate as v
import numpy as np,csv
with open(v.base/'noise.csv','w') as stream:
 w=csv.writer(stream);w.writerow('part gain filter_uVrms ref1_at_ADC_uVrms ref2_at_ADC_uVrms combined_uVrms max_DC_offset_mV'.split())
 for rev in v.models:
  def noise(d,out,source):
   a,=v.execute(rev,d,f'noise v({out}) {source} dec 80 1 1meg\nsetplot noise1\nwrdata n onoise_spectrum',['n'])
   assert a[-1,0]>999999 and np.all(a[:,1]>=0)
   return a.T
  f,b=noise(v.filt(rev,50,.001,'deck'),'adc','Vs')
  z=[]
  for i in (1,2):
   d=v.reference(rev,i,1,trans='deck').replace('div 0 1.655','div 0 1.655 ac 1')
   z.append(noise(d,'mid','Vdiv')[1])
  H=np.interp(f,*v.filt(rev,50,.001,True))
  s=2j*np.pi*f
  rms=lambda a:1e6*np.sqrt(np.trapezoid(abs(a)**2,f))
  for g,j in [(1,1),(2,1),(4,1),(8,1),(16,1),(32,1),(16,4),(32,4)]:
   k=1/(1+s*1500*15e-12)
   tracking=k/(1+47000*(1/(270+1/(s*220e-9))+s*15e-12*k))
   vals=[rms(b),rms(H*z[0]*j*(g*tracking+1-g)),rms(H*z[1]*(1-j))]
   w.writerow([rev,g*j,*[round(x,4) for x in vals],round(np.linalg.norm(vals),4),2*j*(2 if rev=='OPA322' else .15)])
