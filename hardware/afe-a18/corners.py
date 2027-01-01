"""Run after simulate.py. Do not infer sensor temperature coefficients from these scenarios."""
from pathlib import Path
import numpy as np, csv,os,re
from spice_run import waveform
os.chdir(Path(__file__).parent)
w=Path('build')
base=(w/'6MeV.cir').read_text()
with open('results/corners.csv','w') as f:
 out=csv.writer(f)
 out.writerow('temp_C leak_nA extra_feedback_pF R11_k supply_V bias_V CSA_V peak_mV delay_us tail_mV'.split())
 for j,(temp,leak,cf,r11,vin) in enumerate([(27,2,0,12.7,15),(10,2,0,12.7,15),(45,2,0,12.7,15),(45,20,0,12.7,15),(27,2,.2,12.7,15),(27,2,.4,12.7,15),(27,2,.4,14.3,15),(27,2,0,12.7,14.25),(27,2,0,12.7,15.75)]):
    name=f'corner{j}'
    deck=base.replace('.options',f'.temp {temp}\n.options').replace('6MeV.dat',name+'.dat').replace('DA 2n',f'DA {leak}n').replace('CSA 3.3p',f'CSA {3.3+cf}p').replace('PZ 12.7k',f'PZ {r11}k').replace('VIN 0 15',f'VIN 0 {vin}')
    (w/(name+'.cir')).write_text(deck)
    t,y,c,m,b,a,*_=waveform(w,name).T
    assert t[-1]>159e-6 and 9.8<b[0]-a[0]<10.3 and 0.4<y.max()-y[0]<.65
    out.writerow([temp,leak,cf,r11,vin,b[0]-a[0],c[0],1000*(y.max()-y[0]),t[y.argmax()]*1e6-20,1000*(y[-1]-y[0])])
with open('results/amplifiers.csv','w') as f:
 out=csv.writer(f)
 out.writerow('U3_proxy voltage_noise_nV_sqrtHz GBW_MHz extra_SUM_pF guard_pF rms_mV'.split())
 for j,(en,gbw,extra) in enumerate([(11,10,0),(2.7,28,0),(2.7,28,10),(2.7,28,25)]):
    name=f'amp{j}'
    deck=(w/'noise2.cir').read_text()
    sub=re.search(r'\.subckt OPA316.*?\.ends',deck,re.S)[0]
    alt=sub.replace('OPA316','U3model').replace('7350',str(7350*(en/11)**2)).replace('1.59155u',f'{15.9155/gbw}u')
    deck=re.sub(r'^(XU3[AB] .*)OPA316',r'\1U3model',deck,flags=re.M)
    deck=deck.replace('.control',alt+'\n'+(f'Cadd SUM 0 {extra}p\n' if extra else '')+'.control').replace('noise2.dat',name+'.dat')
    (w/(name+'.cir')).write_text(deck)
    x,y=waveform(w,name).T
    out.writerow(['OPA2316' if j==0 else 'AD8656',en,gbw,extra,55,1e3*np.sqrt(np.trapezoid(y*y,x))])
