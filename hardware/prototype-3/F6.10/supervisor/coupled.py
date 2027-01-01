"""Independent coupled power model of F6.10 (reviewer's own behavioural deck, ngspice)."""
import subprocess,sys,tempfile,numpy as np
from pathlib import Path
def deck(src,c32=10000e-6,esr=0.1,vth=4.38,tmo=0.24,c3=10e-6,bank=400e-6,ron=30,iq_pga=1.0e-3,iq_op=1.45e-3,iq_ref=0.8e-3,extra=0.0,leak=10e3,tend=3.0,c32fit=True,r34=1,pulldown=100000,step=100e-6,hys=.012,td=30e-6,iq=0.4e-6):
    u=lambda x,w:f'(0.5*(1+tanh(({x})/{w})))'
    en_op=u('V(vdd)-1.5',0.08)
    en_cm=u('V(vdd)-1.0',0.15)
    d=f"""F6.10 coupled review model
.model D5817 D(IS=31.7u RS=.051 N=1.373 BV=20 IBV=1m CJO=190p VJ=.3 M=.3 EG=.69 XTI=2)
.model DESD D(IS=2.5n RS=5 N=1.75 CJO=3p)
{src}
D3 pwr rect D5817
R34 rect prot {r34}
{'Rc32 prot c32p %g'%(esr+0.027) if c32fit else '*'}
{'C32 c32p 0 %g ic=0'%c32 if c32fit else '*'}
{'Rleak c32p 0 %g'%leak if c32fit else '*'}
C33 prot 0 200n
R20 prot raw 1.01
C12 raw 0 8u
R23 raw 0 10k
* clamp rail
R24 raw dump 470
C24 dump 0 1u
R31 dump ksh 10
R21 ksh sense 1k
R22 sense 0 10k
Btl ksh 0 I=max(0,(V(ksh)-2.745)/0.5)
* LDO MCP1702-3.3 behavioural, 2.5 ohm dropout path, body diode
Bldo raw vdd I=max(0,min((3.3-V(vdd))*50,(V(raw)-V(vdd))/2.5))
Dldo vdd raw DESD
C4 vdd 0 10.6u
* REF5025 behavioural
Bref raw vref I=max(-10m,min(25m,(min(2.5,max(0,V(raw)-0.25))-V(vref))/0.2))*{u('V(raw)-1.2',0.1)}
Biqr raw 0 I={iq_ref}*{u('V(raw)-1.0',0.15)}
C29 vref 0 1u
R13 vref cl 1
C11 cl 0 10u
* Schmitt detector, RC delay to half scale, retriggerable timer
Vone one 0 1
.model sense sw(ron=1 roff=1e12 vt={vth*(1+hys/2)} vh={vth*hys/2})
Sgood one good prot 0 sense off
Rgood good 0 1Meg
Ebuf buf 0 good 0 1
Rlag buf slow 1k
Clag slow 0 {td/693.147}
Bcnt 0 cnt I={u('V(slow)-0.5',0.01)}
Bcrs cnt 0 I=V(cnt)*1e5*(1-{u('V(slow)-0.5',0.01)})+max(0,V(cnt)-{tmo}-0.05)*1e3
Ccnt cnt 0 1
Rcnt cnt 0 1e9
Brdy rdyi 0 V=V(prot)*{u(f'V(cnt)-{tmo}',0.00002)}*{u('V(slow)-0.5',0.01)}
Brdyo rdyi ready I=(V(rdyi)-V(ready))/100*{u('V(prot)-1.0',0.03)}
Crdy ready 0 20p
Rpd ready 0 {pulldown}
Biqs prot 0 I={iq}*{u('V(prot)-1.0',0.15)}
* TS5A3159 behavioural, functional above ~1.5 V
Bno vref swref I=(V(vref)-V(swref))*(1e-9+{u('V(ready)-1.5',0.1)}*{u('V(prot)-1.5',0.1)}/1.0)
Bnc swref 0 I=V(swref)*(1e-9+(1-{u('V(ready)-1.5',0.1)})*{u('V(prot)-1.5',0.1)}/1.0)
Csw swref 0 100p
R9 swref div 5110
R10 div 0 10k
C3 div 0 {c3}
* quiescent loads on VDD: 2 PGA + 2 spare op-amp channels + extra
Biq vdd 0 I=(2*{iq_pga}+2*{iq_op}+{extra})*{en_cm}
"""
    for n in ('1','2'):
        d+=f"""* buffer {n}
Bctl{n} ctl{n} 0 V={en_op}*max(-min(0.065,max(V(out{n}),0)/({ron}*2.6/max(V(vdd)-0.7,0.3))),min(min(0.065,max(V(vdd)-V(out{n}),0)/({ron}*2.6/max(V(vdd)-0.7,0.3))),10*(V(div)-V(fb{n}))))
Bo{n} 0 out{n} I=V(ctl{n})
Bs{n} vdd 0 I=max(V(ctl{n}),0)+{iq_op}*{en_cm}
Ro{n} out{n} 0 1e7
Riso{n} out{n} mid{n} 0.033
Rsn{n} mid{n} fb{n} 10k
Cfb{n} fb{n} out{n} 220n
Rbk{n} mid{n} bk{n} 0.003
Cbk{n} bk{n} 0 {bank}
Desd{n} mid{n} vdd DESD
Dout{n} out{n} vdd DESD
"""
    d+=f"""R2 mid1 sig 47k
R1 sig ac 220
C1 ac 0 220n
R11 sig ch 1.5k
Dch ch vdd DESD
.options reltol=1e-4 abstol=1e-10 vntol=1e-7 method=gear maxord=2
.ic v(div)=0 v(mid1)=0 v(mid2)=0 v(cnt)=0 v(vdd)=0 v(raw)=0 v(prot)=0
.control
tran {step} {tend} 0 {step} uic
wrdata w v(pwr) v(prot) v(raw) v(vdd) v(vref) v(ready) v(div) v(mid1) v(mid2) v(sig) i(vs) v(cnt) v(swref)
quit
.endc
.end
"""
    return d
def run(src,**kw):
    with tempfile.TemporaryDirectory() as t:
        p=Path(t);(p/'a.cir').write_text(deck(src,**kw));(p/'.spiceinit').write_text('set wr_singlescale\n')
        r=subprocess.run(['ngspice','-b','a.cir'],cwd=t,capture_output=True,text=True,timeout=900)
        if not (p/'w').exists() or "aborted" in r.stderr:
            print(r.stdout[-1500:],r.stderr[-1500:]);raise SystemExit(1)
        a=np.loadtxt(p/'w')
    names='t pwr prot raw vdd vref ready div mid1 mid2 sig isrc cnt swref'.split()
    return {n:a[:,i] for i,n in enumerate(names)}
def cross(t,y,level,after=0,rising=False):
    m=(t>=after)
    idx=np.where((y[m][:-1]>level)&(y[m][1:]<=level))[0] if not rising else np.where((y[m][:-1]<level)&(y[m][1:]>=level))[0]
    return None if len(idx)==0 else t[m][idx[0]+1]
