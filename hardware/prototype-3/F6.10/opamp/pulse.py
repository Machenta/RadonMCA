"""Linear periodic pulse calculation with ngspice reference and active-filter responses."""
import csv
import numpy as np
from validate import reference,filt,models,base
bw={1:12,2:6,4:10,8:2.4,16:5,32:2}
with open(base/'pulse.csv','w') as stream:
 w=csv.writer(stream)
 w.writerow(['revision','U1','U2','repetition_Hz','peaking_us','peak_mV','ideal_reference_mV','reference_effect_pct'])
 for rev in models:
  z1,z2=[reference(rev,n,1,complex_z=True) for n in (1,2)]
  h=filt(rev,50,.001,True)
  for rate in [1000,10000]:
   t=np.arange(50000000//rate)/50e6
   f=np.fft.rfftfreq(len(t),1/50e6)
   f[0]=1
   s=2j*np.pi*f
   def curve(a):return np.interp(f,*a)
   for g,j in [(1,1),(2,1),(4,1),(8,1),(16,1),(32,1),(16,4),(32,4)]:
    def channel(z,k,gain):
     p=1/(1+s/(2*np.pi*bw[gain]*1e6))
     # Reference ladder to output, plus the 47k bias path on stage one.
     y=1/47000 if isinstance(k,np.ndarray) else 0
     mid=z*(p*gain*k+4900*y)/(4900+z*(1+4900*y-p*(1-gain)))
     return p*(gain*k+(1-gain)*mid),mid
    def response(a,b):
     k=1/(1+s*1500*15e-12)
     p1,mid=channel(a,k,g)
     p2,_=channel(b,1,j)
     sig=1/(1+(270+1/(s*220e-9))*((1-mid)/47000+s*15e-12*k))
     h=sig*p1*p2*curve(filter_curve)
     h[0]=0
     return h
    filter_curve=h
    actual=response(curve(z1),curve(z2))
    ideal=response(0,0)
    for tau in [2,10,20]:
     u=t/(tau*1e-6)
     spectrum=np.fft.rfft(u*np.exp(1-u)*500/(g*j))
     def height(a):
      v=np.fft.irfft(spectrum*a)
      return v.max()-v[-1]
     x,y=height(actual),height(ideal)
     w.writerow([rev,g,j,rate,tau,round(x,5),round(y,5),round(100*(x/y-1),6)])
