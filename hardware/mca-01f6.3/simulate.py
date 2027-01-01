"""Generate decks from the KiCad sheet, then run ngspice in PSpice compatibility mode."""
import sys
from spice_run import waveform, run_deck
import csv, hashlib, os, re, subprocess, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np

os.chdir(Path(__file__).resolve().parent)
work=Path('build')
work.mkdir(exist_ok=True)
results=Path('results')
results.mkdir(exist_ok=True,parents=True)
def prepare():
    for code,lib,digest in [
        ('SBOM885','opa316.lib','7e2386c7511a86734e45c3bd4477ae9f8d2d0564109b995a20e363544262c130')]:
        z=work/(code+'.zip')
        if not z.exists():
            subprocess.run(['curl','-fsSL','https://www.ti.com/lit/zip/'+code,'-o',str(z)],check=True)
        if hashlib.sha256(z.read_bytes()).hexdigest()!=digest:
            raise ValueError('TI model archive changed. Review before updating hash.')
        path=Path(zipfile.ZipFile(z).extract(lib,work))
        # PSpice T_ABS=-273.15 does not silence these resistors in ngspice.
        raw=path.read_text()
        assert re.search(r'(?im)^\.model\s+R_NOISELESS.*T_ABS\s*=\s*-273.15',raw)
        patched,count=re.subn(r'(?im)^R[^\n]*?[ \t]R_NOISELESS\s+[^\n]+$',lambda m:m[0].rstrip()+' noisy=0',raw)
        assert count>0
        (work/('quiet_'+lib)).write_text(patched)
    (work/'.spiceinit').write_text('set ngbehavior=ps\n')
from concurrent.futures import ThreadPoolExecutor
from math import pi
mode=sys.argv[2] if len(sys.argv)>2 else 'Active'
assert mode in ('Wide','Active','Hybrid','Damped')
if mode!='Active':
    work=work/mode
    work.mkdir(exist_ok=True)
    import shutil
    shutil.copy('build/SBOM885.zip',work)
prepare()
subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml','-o',str(work/'MCA.xml'),'MCA.kicad_sch'],check=True)
tree=ET.parse(work/'MCA.xml')
parts={x.get('ref'):x.findtext('value') for x in tree.findall('components/comp')}
pins={k:{} for k in parts}
for net in tree.findall('nets/net'):
    for node in net.findall('node'):
        pins[node.get('ref')][int(node.get('pin'))]=net.get('name').lstrip('/')
from variants import fitted
import sys
variant=sys.argv[1]
parts={r:v for r,v in parts.items() if fitted(r,variant)}
if mode=='Wide':
    del parts['C25'],parts['C26'],parts['C27']
    parts['R32']=parts['R33']='30m'
if mode=='Hybrid':parts['C2']='4.7n'
if mode=='Damped':parts['C25']='680p'
results=results/variant if mode=='Active' else results/mode/variant
results.mkdir(exist_ok=True,parents=True)
stages={1:(1,1),2:(2,1),4:(4,1),8:(8,1),16:(16,1),32:(32,1),64:(16,4),128:(32,4)}
if variant=='Lite':
    stages={g:(g,None) for g in [1,2,4,5,8,10,16,32]}
codes=[1,2,4,5,8,10,16,32]
bw={5:2,10:2,1:12,2:6,4:10,8:2.4,16:5,32:2}
def save(file,rows):
    with open(file,'w') as f:
        w=csv.DictWriter(f,rows[0],lineterminator='\n')
        w.writeheader();w.writerows(rows)
save(results/'gain.csv',[dict(gain=g,U1=a,U2=b,CS1_hex=f'40 {codes.index(a):02X}',CS2_hex=f'40 {codes.index(b):02X}' if b else '',design_peak_mV=1200/g) for g,(a,b) in stages.items()])
def pga(k,n,g,corner,linear):
    out,inp,ref,zero,cs,si,clk,vdd=n
    assert (zero,cs,si,clk,vdd)==('0','CS'+k,'MOSI','SCK','VDD')
    # One pole, bounded capacitor current, voltage-limited command.
    sr={5:4,10:4,1:4,2:4,4:11,8:11,16:22,32:22}[g]*1e-3
    gm=2*pi*bw[g]*.001
    gain=g*(1+corner*(.001 if g==1 else .01))
    # Independent input-referred white source, approximate 10 nV/sqrt(Hz).
    cmd=f"Bcmd{k} cmd{k} 0 V=V({ref})+{gain}*(V({inp})-V({ref})+V(n{k}))"
    drv=f"Gdrv{k} 0 pole{k} cmd{k} pole{k} {gm}"
    if not linear:
        cmd,drv=f"""Bcmd{k} cmd{k} 0 V=min(V({vdd})-0.1,max(0.10,V({ref})+{gain}*(V({inp})-V({ref})+V(n{k})+({corner*275e-6}))))
Bdrv{k} 0 pole{k} I=min({sr},max(-{sr},{gm}*(V(cmd{k})-V(pole{k}))))""".splitlines()
    return f"""* PGA {k}, G={g}
Cin{k} {inp} 0 15p
Rin{k} {inp} 0 10T
Rn{k} n{k} 0 6073
{cmd}
{drv}
Cp{k} pole{k} 0 1n
Ebuf{k} {out} 0 pole{k} 0 1
Rlad{k} {out} {ref} 4.9k noisy=0"""
def make(g,sign,tau,full,kind,corner,linear=False):
    a,b=stages[g]
    lines=['MCA-01 Rev F6.3 '+variant+'','.temp 25','.include quiet_opa316.lib','.model axial D(IS=2.5n N=1.75 RS=0.6 CJO=4p TT=4n)']
    for r,val in parts.items():
        n=[pins[r].get(i+1,'NC') for i in range({'U6':8}.get(r,len(pins[r])))]
        if r in ['U1','U2']:lines.append(pga(r[-1],n,a if r=='U1' else b,corner,linear))
        elif r=='U3':
            oa,ma,pa,lo,pb,mb,ob,hi=n
            lines.extend([f'XA {pa} {ma} {hi} {lo} {oa} OPA316',f'XB {pb} {mb} {hi} {lo} {ob} OPA316'])
        elif r=='U4':
            oa,ma,pa,lo,pb,mb,ob,hi=n
            lines.extend([f'XC {pa} {ma} {hi} {lo} {oa} OPA316',f'XD {pb} {mb} {hi} {lo} {ob} OPA316'])
        elif r=='U5':
            assert n==['0','RAW','VDD']
            lines+=['Vraw PWR 0 5','Iraw RAW 0 6m','.model schottky D(IS=2u N=1.1 RS=0.1 CJO=100p)','Vs VDD 0 3.3']
        elif r=='U9':
            assert n==['0','VREF','0']
            lines+=['B4040 VREF 0 I=max(0,(V(VREF)-2.5)/0.5)']
        elif r=='U6':
            assert n[1]=='RAW' and n[3]=='0' and n[5]=='VREF'
            lines+=['Vprecision VREF 0 2.5']
        elif r=='U7':
            assert n==['RST','MID']+['0']*10+['CLEAR','VDD']
            lines+=['Vclear CLEAR 0 0','Srestore RST MID CLEAR 0 restore','.model restore SW(Ron=120 Roff=1e11 Vt=1.6 Vh=0.1)','Cswitch RST 0 10p']
        elif r=='U8':
            assert n==['KSH','0','SENSE']
            lines+=['Bsh KSH 0 I=min(0.1,max(0,0.5*(V(SENSE)-2.495)))']
        elif r=='D3':
            assert n==['PROT','PWR']
            lines.append('D3 PWR PROT schottky')
        elif r[0]=='D':lines.append(f'{r} {n[1]} {n[0]} axial')
        elif r=='R25':
            assert n==['P1','P2'] and val=='0'
            lines.append('R25 P1 P2 30m')
        elif r[0] in 'RC':lines.append(f'{r} {" ".join(n)} {val}')
        else:assert r.startswith(('J','TP'))
    lines+=['Ridle SEL2 0 1T','Rsource SRC IN 50','Cload ADC 0 10p']
    amp=full/g
    if kind.startswith('A9'):
        x=np.loadtxt('inputs/'+kind[-1]+'_nominal.csv',delimiter=',',skiprows=1)
        amp=max(x[:,3])-x[0,3]
        wave=x[:,3]
        time=x[:,0]
        lines[-2]='Rsource SRC IN 2780'
        stop=90
    else:
        stop=max(18,10+tau*4)
        time=np.unique(np.r_[0,np.linspace(10,stop,401),10+tau])
        z=np.maximum(0,(time-10)/tau)
        wave=amp*sign*z*z*np.exp(2*(1-z))
    lines+=['Vsig SRC 0 AC 1 PWL(']+[f'+ {t:.10g}u {v:.11g}' for t,v in zip(time,wave)]+['+ )']
    if kind=='sample':
        lines+=['.options method=gear','.nodeset v(fb)=1.65 v(hold)=1.65 v(pole1)=1.65 v(pole2)=1.65 v(cmd1)=1.65 v(cmd2)=1.65','Vclk clk 0 PULSE(0 1 1u 1n 1n 120n 500n)','Sadc ADC hold clk 0 samp','.model samp SW(Ron=100 Roff=1e12 Vt=.5 Vh=.1)','Chold hold 0 5p','Rhold hold 0 1T']
    step=min(25,tau*20)
    lines+=['.nodeset v(fb2)=1.65 v(mid2)=1.65 v(drv2)=1.65 v(rest)=1.65 v(pole1)=1.65 v(pole2)=1.65 v(ch)=1.65 v(mid)=1.65 v(p1)=1.65 v(p2)=1.65 v(div)=1.65 v(sig)=1.65 v(refbuf)=1.65 v(buf)=1.65','.control','set wr_singlescale','set numdgt=10',f'tran {step}n {stop}u 0 {step}n','wrdata @FILE@ v(src) v(sig) v(p1) v(p2) v(adc) v(mid)'+(' v(hold)' if kind=='sample' else ''),'quit','.endc','.end']
    if variant=='Lite':
        lines=[re.sub(r' v\((fb2|mid2|drv2|rest|pole2|cmd2)\)=1.65','',line) if line.startswith('.nodeset') else line for line in lines]
    return '\n'.join(lines)+'\n',amp,stop
def run(job):
    g,sign,tau,full,kind,corner=job
    tag=f'{variant}_{kind}_{g}_{sign}_{tau}_{corner}'
    deck,amp,stop=make(*job)
    deck=deck.replace('@FILE@',tag+'.dat')
    (work/(tag+'.cir')).write_text(deck)
    if mode=='Active' and kind=='shape' and g==8 and sign==1 and tau==5:
        Path(variant+'.cir').write_text(deck.replace('.include quiet','.include build/quiet'))
    a=waveform(work, tag)
    t=a[:,0]*1e6
    assert t[-1]>=stop-.001 and np.isfinite(a).all()
    v=a[:,5]
    base=np.mean(v[(t>5)&(t<9)])
    assert abs(base-1.65)<.07 and abs(a[0,6]-2.5/1.511)<.005,(tag,base,a[0,6])
    h=sign*(v-base)
    height=h.max()
    noise=noises.get(g,'') if kind=='shape' else ''
    sampled=[np.interp(np.arange(10+p,stop,.5),t,h).max() for p in np.arange(16)/32]
    if kind=='sample':
        # Last voltage on the sampling capacitor before each new track.
        sampled=[max(np.interp(np.arange(10.49,stop,.5),t,a[:,7])-base)]
    if kind=='shape' or kind.startswith('A9'):
        ts=np.arange(0,stop,.025)
        np.savetxt(results/(tag+'.csv'),np.c_[ts,np.interp(ts,t,a[:,1]),np.interp(ts,t,v)],delimiter=',',fmt='%.9g',header='us,input_V,output_V',comments='')
    return dict(case=tag,gain=g,polarity=sign,input_peak_us=tau if not kind.startswith('A9') else '',input_v=amp,baseline_v=base,height_v=height,peak_us=t[h.argmax()]-10,ratio=height/(amp*g),phase_min_v=min(sampled),phase_max_v=max(sampled),noise_uv=noise,headroom_v=min(a[:,3:6].min(),3.3-a[:,3:6].max()),overrange=int(a[:,3:6].min()<.15 or a[:,3:6].max()>3.15))
def linear_net(g):
    net=make(g,1,5,1.2,'shape',0,True)[0].split('.control')[0]
    # Small-signal only. Independent 11 nV/sqrt(Hz, approx.) voltage noise
    # and a unity-gain pole per buffer. Avoid nonlinear model DC fallback.
    for j,src,out in [('A','DIV','REFBUF'),('B','SKIN','BUF'),('D','MID','REST')]:
        if j=='A':
            net=re.sub('^XA .*','RopA enA 0 7350\nBopA opA 0 V=1e5*(V(div)-V(fb)+V(enA))\nRfA opA ufA 1k noisy=0\nCfA ufA 0 1.5915u\nEfA REFBUF 0 ufA 0 1',net,flags=re.M)
            continue
        net=re.sub('^X'+j+' .*',f'Rop{j} en{j} 0 7350\nBop{j} op{j} 0 V=V({src})+V(en{j})\nRf{j} op{j} uf{j} 1k noisy=0\nCf{j} uf{j} 0 15.915p\nEf{j} {out} 0 uf{j} 0 1',net,flags=re.M)
    net=re.sub('^XC .*','RopC enC 0 7350\nBopC opC 0 V=1e5*(V(div)-V(fb2)+V(enC))\nRfC opC ufC 1k noisy=0\nCfC ufC 0 1.5915u\nEfC DRV2 0 ufC 0 1',net,flags=re.M)
    net+='.options rshunt=1e10\n.nodeset v(mid)=1.65 v(p1)=1.65 v(p2)=1.65 v(buf)=1.65 v(sig)=1.65 v(div)=1.65\n'
    return net
def noise_pass(g):
    net=linear_net(g)
    net+=""".control
ac lin 1 10k 10k
print mag(v(adc))
noise v(adc) Vsig dec 40 10 100meg
print onoise_total
quit
.endc
.end
"""
    key=f'{variant}_noise{g}.cir'
    (work/key).write_text(net)
    log=run_deck(work, key, timeout=10)
    mag=float(re.search(r'mag\(v\(adc\)\) = ([-+.0-9eE]+)',log)[1])
    assert abs(mag/g-1)<.02,(g,mag)
    return 1e6*float(re.search('onoise_total = ([-+.0-9eE]+)',log)[1])
if __name__ != '__main__': noises={}
else:
 noises={g:noise_pass(g) for g in stages}
 print(noises,flush=True)
 jobs=[]
 for g in stages:
     for s in [1,-1]:
         jobs.extend((g,s,t,1.2,'shape',0) for t in [.5,1,2,5,10,20])
         jobs.append((g,s,5,2,'overload',0))
     jobs.append((g,1,5,1.2,'sample',0))
     jobs.extend((g,1,5,1.2,'corner',c) for c in [-1,1])
 jobs.extend((g,1,15,0,'A9'+m,0) for m in 'DA' for g in [1,2,4])
 with ThreadPoolExecutor(5) as pool:
     rows=list(pool.map(run,jobs))
 save(results/'summary.csv',rows)
 print(len(rows),'cases')
