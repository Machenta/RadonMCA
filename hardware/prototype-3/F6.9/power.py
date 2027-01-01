"""F6.9 rail screen derived from the F6.8 independent review model."""
from coupled import run,cross,np
import csv
from pathlib import Path
trip_at=1.5
src="""Vs s 0 5
Vg g 0 PWL(0 1 1.5 1 1.50001 0)
S1 s pwr g 0 sw
.model sw sw(ron=.05 roff=1e9 vt=0.5 vh=0.01)
Rbleed pwr 0 1e6"""
stress=dict(c32=.008,esr=.2,vth=4.25,c3=12e-6,bank=480e-6,ron=45,iq_pga=.00135,iq_op=.00175,iq_ref=.0012,leak=5000,extra=.0075)
with Path(__file__).with_name('power.csv').open('w') as f:
 w=csv.writer(f)
 w.writerow('case peak_A first_200ms_R34_J idle_mA settled_PROT_V last_above_150mV_ms RAW_3.7V_ms peak_bank_minus_VDD_V'.split())
 for label,params in [('baseline',dict(r34=1e-6,pulldown=1e12)),('nominal',{}),('max_charge',dict(c32=.012,esr=.02,r34=.95)),('low_trip',stress),('high_trip',dict(stress,vth=4.5,r34=1.05)),('C32_open',dict(c32fit=False,step=1e-5,tend=2.2))]:
  params.setdefault("tend",6.0);a=run(src,**params);t=a['t'];assert t[-1]>=params.get('tend',3)-1e-5
  pre=(t>1.49)&(t<1.5)
  assert min(a['ready'][pre])>4 and abs(a['mid1'][pre].mean()-1.655)<.01
  trip=cross(t,a['ready'],1,after=trip_at);hi=np.maximum.reduce([a[n] for n in ('mid1','mid2','sig','div')])
  last=t[(t>trip)&(hi>.15)][-1]-trip
  rail=cross(t,a['raw'],3.7,after=trip_at)-trip
  delta=max((np.maximum(a['mid1'],a['mid2'])-a['vdd'])[t>trip_at])
  start=t<.2;i=-a['isrc'];energy=np.trapezoid(i[start]**2,t[start])*params.get('r34',1)
  row=[label,*[round(x,5) for x in (max(i),energy,1000*i[pre].mean(),a['prot'][pre].mean(),last*1000,rail*1000,delta)]]
  print(row,flush=True);w.writerow(row);f.flush()
  if label=='C32_open':assert delta>.3
  elif label!='baseline':assert max(i)<5.3 and last<.15 and rail>.15 and delta<0
