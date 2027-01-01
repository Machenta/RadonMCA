"""Generate decks from the KiCad sheet, then run ngspice in PSpice compatibility mode."""
import csv, hashlib, os, re, subprocess, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
import numpy as np

os.chdir(Path(__file__).resolve().parent)
work=Path('build')
work.mkdir(exist_ok=True)
results=Path('results')
results.mkdir(exist_ok=True)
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
from spice_run import waveform
prepare()
tree=ET.parse('MCA.xml')
nets={(p.get('ref'),int(p.get('pin'))):net.get('name') for net in tree.findall('nets/net') for p in net.findall('node')}
def run(name,energy=6,cap=95,leak=2,external=False,cal=False,ramp=False):
 lines=['AFE A18 '+name,'.include quiet_opa316.lib','.options rshunt=1e12 method=gear']
 for c in tree.findall('components/comp'):
    r=c.get('ref')
    if c.find('property[@name="dnp"]') is not None and r.startswith(('R','C')):continue
    if r.startswith(('R','C')):
        lines.append(f'{r} {nets[r,1]} {nets[r,2]} '+c.findtext('value'))
    if r=='J5':lines.append(f'Rselect {nets[r,3 if external else 1]} {nets[r,2]} 30m')
    if r=='JP4' and not ramp:lines.append(f'RJP4 {nets[r,1]} {nets[r,2]} 30m')
    if r in ['U3','U4']:
        a,m,p,g,q,l,b,v=[nets[r,i] for i in range(1,9)]
        lines.extend([f'X{r}A {p} {m} {v} {g} {a} OPA316',f'X{r}B {q} {l} {v} {g} {b} OPA316'])
 lines+=['Vext EXT 0 12.5','Bsh ON 0 I=max(0,0.5*(V(SET)-2.495))','Iset SET 0 2u',
         f'Cdet DK DA {cap}p',f'Ileak DK DA {leak}n','Dphoto DA DK PD','.model PD D(Is=1p N=1.5)',
         'RwireA ANODE DA 100m','RwireK BIAS DK 100m','Cpair DA DK 3p','Cenv DA 0 2p',
         'Cguard GUARD 0 55p','Cmidload MID 0 15p','Cstray SUM 0 20p','Cac PULSE acin 220n','Rload acin ref 47220','Vf ref 0 1.655','Rin PULSE 0 1meg','Cload PULSE 0 15p']
 if ramp:
    # Reduced model for slow RC sequencing only. No off-state clamp prediction.
    lines[1]='''.subckt OPA316 p m v g out
Bamp g driver I=0.01*tanh(100*(V(p)-V(m)))-0.1*(max(0,V(driver)-V(v))+min(0,V(driver)))
Cdom driver g 1n
Ridle driver g 1meg
Rdrive driver out 10
.ends'''
    lines+=['Vs VIN 0 PWL(0 0 10m 15 500m 15 510m 0)','Vl VDD 0 PWL(0 0 1m 0 5m 5 505m 5 509m 0)','Vtest TEST 0 0']
 else:
    lines+=['Vs VIN 0 15','Vl VDD 0 5',f'Ihit DK DA PULSE(0 {0 if cal else energy*.445}u 20u 1n 1n 99n 2m)',
            'Vtest TEST 0 '+('PULSE(0 .534 20u 100n 1n 1m 2m)' if cal else '0'),
            '.nodeset v(mid)=2.5 v(div)=2.5 v(csa)=2.46 v(sum)=2.5 v(on)=12.5 v(set)=2.495 v(bias)=12.5']
 lines+=['.control','set wr_singlescale','tran '+('50u 800m' if ramp else '40n 160u'),
         f'wrdata {name}.dat v(pulse) v(csa) v(mid) v(dk) v(da) v(out) v(vdd) v(shape)','quit','.endc','.end']
 (work/(name+'.cir')).write_text('\n'.join(lines)+'\n')
 t,y,c,m,b,a,o,v,s=waveform(work,name).T
 if ramp:
    assert t[-1]>=.799
    np.savetxt(results/'ramp.csv',np.c_[t,y,c,m,b,a,o,v,s][::15],delimiter=',',header='seconds,J4,CSA,MID,DK,DA,OUT,VDD,SHAPE',comments='',fmt='%.8g')
    print('ramp min reverse, max reverse, settled, final',min(b-a),max(b-a),(b-a)[np.searchsorted(t,.49)],(b-a)[-1])
    return
 assert t[-1]>159e-6
 i=y.argmax()
 row=[name,cap,leak,b[0]-a[0],c[0],y[0],(y[i]-y[0])*1000,t[i]*1e6-20,y.max(),(y[-1]-y[0])*1000]
 print(row,flush=True)
 return row
with (results/'pulses.csv').open('w') as f:
 w=csv.writer(f)
 w.writerow('case Cdet_pF leakage_nA reverse_V CSA_V baseline_V peak_mV delay_us peak_V residual_mV'.split())
 for e in [3,6,7.69,9]:w.writerow(run(str(e)+'MeV',e))
 for name,kw in [('cal',dict(cal=True)),('external',dict(external=True)),('highC',dict(cap=180)),('leak',dict(leak=100)),('overload',dict(leak=150))]:w.writerow(run(name,**kw))
run('ramp',ramp=True)
# Convert a resistor's thermal voltage noise into detector shot current.
for leak in [2,100]:
 stem='noise'+str(leak)
 deck=(work/('6MeV.cir' if leak==2 else 'leak.cir')).read_text().split('.control')[0]
 # A linear surrogate avoids nonlinear DC convergence failures in .noise.
 deck=deck.replace('.include quiet_opa316.lib','''.subckt OPA316 p m v g out
Ren en 0 7350
Bin op 0 V=1e5*(V(p)-V(m)+V(en))
Rf op filt 1k noisy=0
Cf filt 0 1.59155u
Edrive out 0 filt 0 1
.ends''')
 gm=np.sqrt(2*1.602176634e-19*leak*1e-9/(4*1.380649e-23*300.15*1e3))
 deck+=f'''Rshot ns 0 1k
Gshot DK DA ns 0 {gm}
.control
set wr_singlescale
noise v(pulse) Vtest dec 50 10 10meg
setplot noise1
wrdata {stem}.dat onoise_spectrum
quit
.endc
.end
'''
 deck=deck.replace('Vtest TEST 0 0','Vtest TEST 0 0 AC 1')
 (work/(stem+'.cir')).write_text(deck)
 freq,density=waveform(work,stem).T
 assert freq[-1]>9.99e6
 rms=np.sqrt(np.trapezoid(density**2,freq))
 print(stem,rms)
 np.savetxt(results/(stem+'.csv'),np.c_[freq,density],delimiter=',',header='Hz,V_per_sqrt_Hz',comments='')
 with (results/'noise.csv').open('w' if leak==2 else 'a') as f:
    if leak==2:f.write('leak_nA,rms_V\n')
    f.write(f'{leak},{rms}\n')
