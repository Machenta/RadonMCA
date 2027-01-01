import sys, pathlib; sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"supervisor"))
from coupled import run,cross,np
import csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
stress=dict(c32=.008,esr=.2,c3=12e-6,bank=480e-6,ron=45,iq_pga=.00135,iq_op=.00185,iq_ref=.0012,leak=5000,extra=.0075)
cases={'MAX_nom':dict(tmo=.24,hys=.0001,td=20e-6,iq=40e-6),
'TI_nom':dict(tmo=.20,iq_op=.0015),'TI_min':dict(stress,vth=4.38*.98,hys=.009,tmo=.13,td=50e-6,iq=1.2e-6),
'TI_max':dict(stress,vth=4.38*1.02,hys=.015,tmo=.27,td=50e-6,iq=1.2e-6,r34=1.05),
'TI_slow':dict(stress,vth=4.38*.98,hys=.015,tmo=.27,td=.001,iq=1.2e-6),
'TI_restart':dict(stress,tmo=.13,td=50e-6,iq=1.2e-6),
'TI_sag':dict(stress,tmo=.27,td=50e-6,iq=1.2e-6),
'TI_open':dict(c32fit=False)}
def test(label):
 restart=label in ('TI_restart','TI_sag')
 wave='0 1 1 1 1.00001 0'+(' 1.21 0 1.21001 1 2 1 2.00001 0' if restart else '')
 supply="5"
 if label=='TI_sag':
  wave='0 1 2 1 2.00001 0'
  supply='PWL(0 5 1 5 1.001 4.3 1.21 4.3 1.211 5)'
 src=f"""Vs s 0 {supply}
Vg g 0 PWL({wave})
S1 s pwr g 0 sw
.model sw sw(ron=.05 roff=1e9 vt=0.5 vh=0.01)
Rbleed pwr 0 1e6"""
 end=2.6 if label=="TI_open" else 6
 a=run(src,**cases[label],tend=end,step=1e-5 if label=='TI_open' else 5e-5)
 t=a['t'];assert t[-1]>=end-1e-6,label
 hi=np.maximum.reduce([a[n] for n in ('mid1','mid2','sig','div')])
 up=t[1:][np.diff((a['ready']>1.5).astype(int))==1]
 assert len(up)==1+restart,(label,up)
 if restart:assert up[1]>1.21+cases[label]["tmo"]-.001 and np.interp(1.2,t,a['ready'])<.1
 off=2 if restart else 1
 assert abs(np.interp(off-.01,t,a['mid1'])-1.655)<.01
 trip=cross(t,a['ready'],1,after=off)
 rail=cross(t,a['raw'],3.7,after=off)-trip
 last=t[(t>trip)&(hi>.15)][-1]-trip
 delta=max((np.maximum(a['mid1'],a['mid2'])-a['vdd'])[t>off])
 row=[label,*[round(float(x),5) for x in (1000*up[0],np.interp(off-.01,t,a['prot']),1000*(trip-off),last*1000,rail*1000,delta)]]
 print(row,flush=True)
 if label=='TI_open':
  assert delta>.3
  row[4]='not cleared'
 else:assert delta<0 and rail>.15 and last<.15 and np.min(a['vdd'][(t>=trip)&(t<=trip+.15)])>3.2,label
 return row
with ThreadPoolExecutor(4) as pool:
 rows=list(pool.map(test,cases))
with Path(__file__).with_name('power.csv').open('w') as f:
 w=csv.writer(f);w.writerow('case start_READY_ms PROT_V unplug_to_RESET_ms last_above_150mV_ms RAW_to_3.7V_ms peak_bank_minus_VDD_V'.split());w.writerows(rows)
