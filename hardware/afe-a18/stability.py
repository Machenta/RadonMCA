"""One TI OPA316 per loop. Neighbouring stages held at AC ground."""
import numpy as np,csv,subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
w=Path('build')
def test(args):
 op,mode,cap,cf,load=args
 ra=mode in ('A','AC')
 slow=mode=='AC'
 deck={'3A':f"""Rf sum out {1/(1/18+int(ra)/2.2)}meg
Cf sum out {3.3+cf}p
Cs sum 0 20p
Rin sum an 1.5k
Cdet an 0 {cap+5}p
Cc sum 0 1p
Rz out z {1/(1/12700+int(ra)/1540)}
Cz z hp 1u
Ch out hp 4.7n
Rh hp ref 1k""",
 '3B':f"""Rfb sum out 0.001
Riso out guard 1k
Cg guard 0 {load}p
Cmid out 0 15p
Rl out ref 1k""",
 '4A':f"""Rf sum out 8.66k
Cf sum out {560*(1+slow)}p
Rin sum hp 1k
Ch hp ref 4.7n
Cz hp z 1u
Rz z ref {1/(1/12700+int(ra)/1540)}
Rl out f 330
Cl f 0 {15*(1+slow)}n""",
 '4B':f"""Rf sum out 2.2k
Cf sum out {680*(1+slow)}p
Rg sum ref 1k
Rl out adc 330
Cl adc 0 {load}p
Rload adc ref 32k"""}[op]
 if mode=='Coupled':
    deck=deck.replace('Rin sum an 1.5k','Rin sum block 1.5k\nC22 block q 10n\nR26 q 0 10meg\nR27 q an 1k\nCdiodes q 0 8p\nRdiodes q 0 9meg')
 name='margin'+'_'.join(map(str,args))
 for shunt in ['1e12','1e13','1e11','5e12','2e12']:
    text=f"""A18 loop {name}
.options rshunt={shunt} method=gear {'noopiter' if mode=='Coupled' else ''}
.include quiet_opa316.lib
Vs vdd 0 5
Vr ref 0 2.5
Xamp ref minus vdd 0 out OPA316
Vinj minus sum 0 AC 1
{deck}
.nodeset v(out)=2.5 v(minus)=2.5 v(sum)=2.5
.control
set wr_singlescale
op
wrdata {name}.op v(out) v(sum)
ac dec 100 1 1G
let ret=-v(sum)/v(minus)
wrdata {name}.dat ret
quit
.endc
.end
"""
    (w/(name+'.cir')).write_text(text)
    for ext in ['.dat','.op']:(w/(name+ext)).unlink(missing_ok=True)
    try:job=subprocess.run(['ngspice','-b',name+'.cir'],cwd=w,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=5)
    except subprocess.TimeoutExpired:continue
    (w/(name+'.log')).write_bytes(job.stdout)
    if job.returncode or b'Error:' in job.stdout or not (w/(name+'.dat')).exists():continue
    bias=np.loadtxt(w/(name+'.op'))[-2:]
    f,r,i=np.loadtxt(w/(name+'.dat')).T
    if not np.all(abs(bias-2.5)<.02) or r[0]<1000:continue
    db=20*np.log10(abs(r+1j*i));phase=np.unwrap(np.angle(r+1j*i))*180/np.pi
    def cross(x,y):
        return [y[j]+(y[j+1]-y[j])*x[j]/(x[j]-x[j+1]) for j in np.where((x[:-1]>=0)&(x[1:]<0))[0]]
    pm=cross(db,180+phase);gm=cross(180+phase,-db)
    if pm:return [*args,shunt,*bias,10**cross(db,np.log10(f))[0],min(pm),min(gm) if gm else 'no crossing']
 return [*args,'failed']
if __name__=='__main__':
 jobs=[('3A',m,c,x,0) for m in ['base','A'] for c in [20,95,500,1000] for x in [0,.4,1]]
 jobs+=[('3B','base',0,0,l) for l in [20,55,100,150,250]]
 jobs+=[('4A',m,0,0,0) for m in ['base','A','AC']]
 jobs+=[('4B',m,0,0,l) for m in ['base','AC'] for l in [15,30,50,75,100,250,500]]
 with open('results/stability.csv','w') as f,ThreadPoolExecutor(4) as pool:
  out=csv.writer(f);out.writerow('loop mode pF stray_pF load_pF shunt_ohm output_V minus_V crossover_Hz phase_margin_deg gain_margin_dB'.split())
  for row in pool.map(test,jobs):out.writerow(row);f.flush()
