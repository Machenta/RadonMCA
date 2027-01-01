from pathlib import Path
import tempfile,shutil,csv,os,sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
os.chdir(Path(__file__).parent)
sys.path.insert(0,'../afe-a19')
from spice_run import waveform
src=Path('../afe-a19')
def run(job):
 r,c,cap,leak,r21,r22,temp,sign,stray=job
 bench=leak==0
 s=(src/'decks'/('cal.cir' if bench else '6MeV.cir')).read_text()
 assert 'R1 VIN ON 680' in s
 s=s.replace('R1 VIN ON 680','R1 VIN ON 470')
 s=s.replace('R8 SUM CSA 18meg',('R8 SUM CSA '+r if r!='open' else '')+f'\nR21 SUM CSA {r21}k\nR22 CSA PZ {r22}').replace('C9 SUM CSA 3.3p',f'C9 SUM CSA {c}p')
 s=s.replace('Copen ANODE 0 3p',f'Copen ANODE 0 3p\nCdummy ANODE BIAS {cap}p').replace('DA 95p',f'DA {cap}p').replace('DA 2n',f'DA {leak}n')
 # Generic diode approximation, fixed leakage and independent temperature stress.
 assert 'Vs VIN 0 15' in s and 'R21 SUM CSA' in s
 s=s.replace('Vs VIN 0 15',f"""Vs INPUT15 0 15
D3 INPUT15 VIN series
.model series D(Is=1u N=1.1 Rs=0.1 BV=40)
.temp {temp}
Rmon SCAN adc1 10k
Rbottom adc1 0 10k
Cmon adc1 0 1u
Cx SUM CSA {stray}p""")
 for old,num,tol in [('18meg',18e6,.01),(f'{r21}k',r21*1000,.01),(f'{r22}',r22,.001 if r22==357 else .01),('12.7k',12700,.01)]:
  if sign:
   net='SUM CSA' if num>100000 else 'CSA PZ'
   assert f'{net} {old}\n' in s
   s=s.replace(f'{net} {old}\n',f'{net} {num*(1+sign*tol*(1 if net=="SUM CSA" else -1))}\n')
 s=s.split('wrdata ')[0]+'wrdata pulse.dat v(scan) v(out) v(csa) v(pulse) v(adc1) v(vin) v(bias)\nquit\n.endc\n.end\n'
 with tempfile.TemporaryDirectory() as td:
  w=Path(td)
  for n in ('.spiceinit','quiet_opa316.lib'):shutil.copy(src/'build'/n,w)
  (w/'pulse.cir').write_text(s)
  t,scan,out,v,pulse,adc,vin,bias=waveform(w,'pulse').T
  assert t[-1]>159e-6
  y=out if bench else pulse
  return [*job,'J7' if bench else 'J6',*np.round([adc[0],vin[0],bias[0],v.min(),1000*(scan.min()-scan[0]),1000*(y.max()-y[0]),1000*(y.min()-y[0])],5)]
jobs=[(r,c,d,i,a,b,27,0,0) for r,a,b in [('18meg',511,357),('10meg',511,357),('open',511,357),('18meg',390,274)] for c in (3.05,3.3,3.55) for d in (470,2000) for i in (0,3300,4000,5000)]
jobs += [("18meg",3.3,d,i,a,b,t,z,.4) for a,b in [(511,357),(390,274)] for d in (470,2000) for i in (3300,5000) for t in (5,45) for z in (-1,1)]
with ThreadPoolExecutor(5) as pool,open('corners.csv','w') as f:
 out=csv.writer(f);out.writerow('R8 C9_pF dummy_pF nA R21_k R22_ohm temp_C Rcorner extra_pF source ADC1_V VIN_V BIAS_V minCSA_V TP6_mV peak_mV undershoot_mV'.split())
 for row in pool.map(run,jobs):out.writerow(row);f.flush()
