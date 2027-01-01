"""OPA320 reference and filter studies. Run with Python, numpy, ngspice."""
from pathlib import Path
import numpy as np,subprocess,tempfile,csv,hashlib
base=Path(__file__).resolve().parent
seeds={}
models={'OPA322':('OPAx322','OPAx322.LIB'),'OPA320':('OPAx320-Q1','OPAx320-Q1.LIB')}
def execute(rev,body,control,files,trial=0):
 op,lib=models[rev]
 model=Path('/tmp')/lib if rev=='OPA322' else base.parents[2]/'afe-a5/build'/lib
 hashes={'OPA322':'1d7360b8eede00378f1992ece400d38c844219e4f7ba25b92b154d7dcb2fc95a',
         'OPA320':'a272838427e8988bdc662887238d2698d23feb0d39400a2c4c4a929f10c29460'}
 assert hashlib.sha256(model.read_bytes()).hexdigest()==hashes[rev]
 with tempfile.TemporaryDirectory() as d:
  p=Path(d)
  if 'noise ' in control:
   # ngspice does not implement the TI PSpice T_ABS=-273.15 resistor model.
   lines=model.read_text(encoding="latin1").splitlines()
   model=p/'noise.lib'
   model.write_text('\n'.join(l+' noisy=0' if l.upper().startswith('R') and 'R_NOISELESS' in l.upper() else l for l in lines)+'\n')
  (p/'.spiceinit').write_text('set ngbehavior=ps\n')
  (p/'ac.cir').write_text(f"""MCA reference and filter
.include "{model}"
.temp 25
.options reltol=0.0001 itl1=300 rshunt={10**(11+trial%4)} gmin={10**(-12+trial//4)}
Vdd vdd 0 3.3
{body.replace('OPMODEL',op)}
.control
set wr_singlescale
op
wrdata operating v(out)
set filetype=ascii
write dc.raw all
{control}
quit
.endc
.end
""")
  if trial and rev in seeds and "Xbuffer" in body:
   path=p/"ac.cir"
   path.write_text(path.read_text().replace(".control",seeds[rev]+"\n.control"))
  r=subprocess.run(['ngspice','-b','ac.cir'],cwd=d,timeout=30,capture_output=True,text=True)
  startup='Vref ref' in body
  target,tolerance=(0,.15) if startup else (1.655,.01)
  ok=(p/'operating').exists() and abs(np.loadtxt(p/'operating')[-1]-target)<tolerance
  if trial<3 and not ok:return execute(rev,body,control,files,trial+1)
  assert r.returncode==0 and ok,(r.stderr[-600:],r.stdout[-300:])
  if rev not in seeds and "Xbuffer" in body:
   raw=(p/"dc.raw").read_text();names=[l.split()[1] for l in raw.split("Variables:")[-1].split("Values:")[0].strip().splitlines()]
   vals=raw.split("Values:")[1].split()[1:]
   assert len(vals)==len(names)
   seeds[rev]="\n".join(".nodeset "+n+"="+v for n,v in zip(names,vals) if n.startswith("v(xbuffer."))
  data=[np.loadtxt(p/f) for f in files]
  assert all(np.isfinite(a).all() for a in data)
  return data
def margin(a):
 f,x,y=a.T
 t=x+1j*y
 i,=np.where(np.diff(np.sign(abs(t)-1)))[0]
 assert abs(t[0])>100 and abs(t[-1])<1
 d=np.log(abs(t))
 m=180+np.unwrap(np.angle(t))*180/np.pi
 return round(f[i]),round(m[i]+(m[i+1]-m[i])*d[i]/(d[i]-d[i+1]),2)
def reference(rev,stage,fraction,rscale=1,esr=.006,ls=.5,trans=False,complex_z=False):
 old=rev=='legacy'
 iso=1 if old else .033
 c=(22 if old else 100)*fraction
 # Estimated branch lengths from F.Cu segments. R in mOhm/mm at 35um copper,
 # L in nH/mm. Feedback sense is a branch near the driver, not the PGA pin.
 def line(tag,start,end,length,width=.5):
  return f'R{tag} {start} n{tag} {rscale*.492*length/width}m\nL{tag} n{tag} {end} {ls*length}n\n'
 def bank(tag,node,qty):
  return f'Re{tag} {node} e{tag} {esr/qty}\nLe{tag} e{tag} l{tag} {2/qty}n\nCb{tag} l{tag} 0 {qty*c}u\n'
 deck=f"""Vdiv div 0 1.655
Vinj probe fb 0 ac 0
Xbuffer div probe vdd 0 out OPMODEL
Riso pre sense {iso}
Rsense tap fb 10k
Cfb fb comp 220n
Chf hf 0 100n
Itest 0 mid DC 0 AC 1 pulse(0 1m 10u 100n 100n 25u 200u)
.nodeset v(pre)=1.655 v(sense)=1.655 v(comp)=1.655 v(tap)=1.655 v(near)=1.655 v(far)=1.655 v(hf)=1.655 v(mid)=1.655 v(out)=1.655 v(fb)=1.655 v(probe)=1.655
"""
 deck+=line('drv','out','comp',2.8 if stage==1 else 4.9,.22)+line('pre','comp','pre',7 if stage==1 else 5.4,.22)
 if stage==1:
  deck+=line('trunk','sense','tap',6 if old else 11.5)+line('route','tap','near',35 if old else 29,.5 if old else 1.6)+line('pin','near','mid',10)+line('far','near','far',7)+line('hf','mid','hf',10)
  deck+=bank('a','near',2)+bank('b','far',2)
 else:
  deck+=line('trunk','sense','tap',11)+line('route','tap','near',9)+line('pin','near','mid',13)+line('far','near','far',9)+line('hf','mid','hf',11)
  deck+=bank('a','near',1)+bank('b','far',1)
  if not old:deck+=line('extra','hf','extra',6,.35)+bank('c','extra',1)+line('stub','extra','last',4.5,.35)+bank('d','last',1)
 if trans=='deck':return deck
 if trans=='startup':
  deck=deck.replace('Vdiv div 0 1.655','Vref ref 0 PWL(0 0 100u 0 200u 2.5)\nR9 ref div 5.11k\nR10 div 0 10k\nC3 div 0 10u').replace('pulse(0 1m 10u 100n 100n 25u 200u)','').replace('1.655','0.001')
  pts,=execute(rev,deck,'tran 10u 300m\nwrdata wave v(mid) v(div) v(out)',['wave'])
  t,v,d,o=pts.T
  assert t[-1]>=.299 and abs(v[-1]-1.655)<.01
  return [round(1e3*t[np.where(abs(v-2.5*10000/15110)>.002)[0][-1]+1],3),round(v.max(),6),round(max(abs(v-d)),5)]
 if trans:
  pts,=execute(rev,deck,'tran 50n 190u\nwrdata wave v(mid) v(out)',['wave'])
  t,v,o=pts.T
  assert t[-1]>=189e-6
  return [round(1e6*max(abs(v-v[0])),2),round(1e6*max(abs(v[t>150e-6]-v[0])),2)]
 z,ret=execute(rev,deck,"""ac dec 100 1 100meg
wrdata z v(mid)
alter @itest[acmag]=0
alter @vinj[acmag]=1
ac dec 100 1 100meg
let ret=-v(fb)/v(probe)
wrdata ret ret""",['z','ret'])
 f,x,y=z.T
 if complex_z:return f,x+1j*y
 v=abs(x+1j*y)
 assert len(f)==801
 return [*(round(max(v[f<=end]),5) for end in (200000,1e6)),round(f[np.argmax(v[f<=200000])]),*margin(ret)]
def filt(rev,load,r,transfer=False):
 deck=f"""Vs in 0 1.655 AC 1
Rp in p2 {r}
R32 p2 skj 1.5k
R33 skj skin 1.5k
C25 skj out 1n
C26 skin 0 270p
C27 skin 0 200p
R4 out adc 220
C2 adc 0 470p
Cload adc 0 {load}p
Vinj probe out 0 AC 0
XB skin probe vdd 0 out OPMODEL
.nodeset v(adc)=1.655 v(out)=1.655 v(skin)=1.655 v(probe)=1.655"""
 if transfer=="deck":return deck
 a,ret=execute(rev,deck,"""ac dec 300 100 100meg
wrdata a v(adc)
alter @vs[acmag]=0
alter @vinj[acmag]=1
ac dec 100 100 100meg
let ret=(v(out)-v(skin))/(v(skin)-v(probe))
wrdata ret ret""",['a','ret'])
 f,x,y=a.T
 if transfer:return f,x+1j*y
 v=20*np.log10(abs(x+1j*y))
 return [round(f[np.where(v<-3)[0][0]]),round(max(v),3),round(np.interp(250000,f,v),3),*margin(ret)]
def study():
 for name,header in [('reference','revision stage bank_fraction copper_multiplier ESR_ohm nH_mm max_ohm_200k max_ohm_1M peak_Hz crossover_lower_Hz PM_deg'),('filter','revision load_pF source_ohm cutoff_Hz peak_dB dB_250k crossover_lower_Hz PM_deg'),('step','revision stage peak_uV residual_after_150us_uV')]:
  with open(base/(name+'.csv'),'w') as stream:
   w=csv.writer(stream); w.writerow(header.split())
   for rev in models:
    if name=='filter':
     for load,r in [(50,.001),(10,.001),(250,.001),(10,100),(250,100)]:w.writerow([rev,load,r,*filt(rev,load,r)])
    else:
     for stage in (1,2):
      if name=='step':w.writerow([rev,stage,*reference(rev,stage,1,trans=True)])
      else:
       for args in [(1,1,.006,.5),(.5,1,.006,.5),(.5,1.3,.015,.8),(.5,.8,.002,.3),(.35,1,.006,.5)]:
        w.writerow([rev,stage,*args,*reference(rev,stage,*args)])
if __name__=='__main__':study()
