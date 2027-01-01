"""Unity Sallen-Key filter corner screen. Ideal buffer, no ADC sampling."""
from pathlib import Path
import csv,math,itertools,os
os.chdir(Path(__file__).parent)
parts={r['Ref']:r['Value'] for r in csv.DictReader(open('F6.6/fit.csv'))}
assert [parts[r] for r in ['R32','R33','C25','C26','C27']]==['1.5k','1.5k','1n','270p','200p']
with open('filter.csv','w') as f:
 out=csv.writer(f)
 out.writerow(['R32_ohm','R33_ohm','C25_pF','C26_pF','C27_pF','f0_Hz','Q','f3dB_Hz'])
 for s in [(0,)*5,*itertools.product([-1,1],repeat=5)]:
  a,b,c,d,e=[v*(1+t*k) for v,t,k in zip([1500,1500,1000,270,200],[.01,.01,.05,.05,.05],s)]
  tau=math.sqrt(a*b*c*(d+e))*1e-12
  q=tau/((a+b)*(d+e)*1e-12)
  w=1/(2*math.pi*tau)
  h=1-0.5/q**2
  out.writerow([a,b,c,d,e,w,q,w*math.sqrt(h+math.sqrt(h*h+1))])
