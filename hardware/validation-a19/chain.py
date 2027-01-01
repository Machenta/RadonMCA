"""One simultaneous electrical solve for A19, the interconnect and F6.3."""
from pathlib import Path
import numpy as np, os, sys, re, csv, shutil
from concurrent.futures import ThreadPoolExecutor
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,'../mca-01f6.3')
from spice_run import waveform
w=Path('build');w.mkdir(exist_ok=True)
results=Path('results');results.mkdir(exist_ok=True)
a=Path('../afe-a19/build'); m=Path('build/mca/build')
(w/'.spiceinit').write_text('set ngbehavior=ps\n')
assert (a/'quiet_opa316.lib').read_bytes()==(m/'quiet_opa316.lib').read_bytes()
shutil.copy(a/'quiet_opa316.lib',w)
# assembly, gain, AFE option, pF, nA, stray Cf pF, J4 cable pF
cases={f'{c}p_{l}n_g{g}':('Full',g,'H',c,l,0,50) for c,l in [(470,1000),(470,3300),(2000,3300)] for g in (1,2,4,8)}
cases.update(overload=('Full',1,'H',470,5000,0,50),stray=('Full',2,'H',470,3300,.4,250))
def circuit(case,kind,ev=6):
 v,g,opt,cap,leak,cf,cable=cases[case]
 noise=kind=='psd'
 afe=(a.parent/"decks"/('noise2.cir' if noise else '6MeV.cir')).read_text().split('.control')[0]
 f6=(m/(f'{v}_noise{g}.cir' if noise else f'{v}_shape_{g}_1_5_0.cir')).read_text().split('Vsig SRC')[0]
 assert 'R17 OUT OP 330' in afe and 'R23 MID GUARD 1k' in afe and 'R31 DUMP KSH 10' in f6
 assert 'R4 BUF ADC 220\n' in f6 and 'C2 ADC 0 470p' in f6 and 'Cac PULSE' in afe
 # Expose sensor pins for independent stimulation. Remove the old dummy input
 # impedance and generator, keep both boards' real coupling networks.
 head,body=afe.split('C1 VIN',1)
 body='C1 VIN'+body
 body=re.sub('^(Cac |Rload |Vf |Rin |Cload |Ihit |Vtest |.nodeset ).*\n','',body,flags=re.M)
 body=body.replace('DA 95p',f'DA {cap}p').replace('DA 2n',f'DA {leak}n')
 if opt!='base':body+='R21 SUM CSA 511k\nR22 CSA PZ 357\n'
 if opt=='AC':body+='C19 INV SHAPE 560p\nC20 FILT 0 15n\nC21 NEG OUT 680p\n'
 if cf:body+=f'Cpar SUM CSA {cf}p\n'
 gm=np.sqrt(2*1.602176634e-19*leak*1e-9/(4*1.380649e-23*298.15*1000))
 body=re.sub('Gshot DK DA ns 0 .*',f'Gshot DK DA ns 0 {gm}',body)
 f6=re.sub(r'^(.include |Rsource |Cload ).*\n','',f6,flags=re.M)
 deck='A19 plus F6.3 '+case+' '+kind+'\n'+head.split('\n',1)[1]+'.subckt front PULSE DK DA TEST CSA\n'+body+'.ends front\n'+f6.split('\n',1)[1]
 deck+=f"""Xafe J4 K A CAL CSA front
Rw J4 cable 0.2
Lw cable IN 200n
Cw IN 0 {cable}p
Cload ADC 0 50p
Vtest CAL 0 0 AC 1
.nodeset v(xafe.mid)=2.5 v(xafe.div)=2.5 v(csa)=2.46 v(a)=2.5 v(xafe.on)=12.5 v(xafe.set)=2.495 v(k)=12.5
.nodeset v(mid)=1.65 v(p1)=1.65 v(p2)=1.65 v(buf)=1.65 v(sig)=1.65 v(div)=1.65 v(fb)=1.65 v(mid2)=1.65 v(fb2)=1.65
"""
 if noise:
    return deck+""".control
set wr_singlescale
set numdgt=12
noise v(adc) Vtest dec 80 10 100meg
setplot noise1
wrdata FILE onoise_spectrum
quit
.endc
.end
"""
 width=ev if kind=='drift' else 100
 if kind=='drift':ev=6
 if kind!='empty':deck+=f'Ihit K A PULSE(0 {ev*44.5/width}u 20u 1n 1n {width-1}n 2m)\n'
 if kind=='pair':deck+=f'Isecond K A PULSE(0 2.67u {20+ev}u 1n 1n 99n 2m)\n';deck=deck.replace(f'Ihit K A PULSE(0 {ev*44.5/width}u','Ihit K A PULSE(0 2.67u')
 if kind in ('empty','pickup'):
    deck+='Vedge edge 0 PULSE(0 3.3 20u 10n 10n 60u 1m)\nCpickup edge A 10f\n'
 if kind=='sample':
    deck+='Vclk clk 0 PULSE(0 1 1u 1n 1n 120n 2u)\nSadc ADC hold clk 0 samp\n.model samp SW(Ron=100 Roff=1e12 Vt=.5 Vh=.1)\nChold hold 0 5p\nRhold hold 0 1T\n.nodeset v(hold)=1.65\n'
 return deck+""".control
set wr_singlescale
set numdgt=12
tran 50n 200u 0 50n
wrdata FILE v(j4) v(adc) v(csa) v(k,a) v(p1) v(p2)"""+(' v(hold)' if kind=='sample' else '')+'\nquit\n.endc\n.end\n'
def solve(job):
 case,kind,e=job
 name=f'{case}_{kind}_{e}'
 deck=circuit(*job).replace('FILE',name+'.dat')
 (w/(name+'.cir')).write_text(deck)
 x=waveform(w,name)
 assert x[-1,0]>=(99e6 if kind=='psd' else 199.99e-6)
 if kind=='psd':return
 t,y,z,c,b,p,q=x.T[:7]
 peak=1000*(max(z)-z[0])
 return [case,kind,e,1000*(z.min()-z[0]),1000*(z[-1]-z[0]),b[0],min(c),1000*(max(y)-y[0]),peak,max(z),1e6*t[z.argmax()]-20,int(min(c)<.1 or max(p.max(),q.max(),z.max())>=3.15)]
if __name__=='__main__':
 jobs=[(s,k,6) for s in cases for k in ['psd','hit']]
 jobs+=[(s,'hit',7.69) for s in cases]
 for s in ('470p_3300n_g2','2000p_3300n_g1','470p_3300n_g4'):
    jobs+=[(s,'pair',d) for d in (10,20,50,100)]+[(s,'drift',d) for d in (2000,5000,10000)]+[(s,'sample',6),(s,'empty',6)]
 with ThreadPoolExecutor(5) as pool, open(results/'analog.csv','w') as f:
    out=csv.writer(f);out.writerow('case test argument min_delta_mV final_delta_mV reverse_V CSA_min_V J4_mV ADC_mV ADC_max_V peak_us rail_risk'.split())
    for row in pool.map(solve,jobs):
        if row:out.writerow(row);print(row,flush=True)
