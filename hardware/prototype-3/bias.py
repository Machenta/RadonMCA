"""Steady-state current budget, conditional on assumed shunt set point and D3 drop."""
from pathlib import Path
import csv,itertools,os
os.chdir(Path(__file__).parent)
parts={r['Ref']:r['Value'] for r in csv.DictReader(open('A19.3/fit.csv'))}
assert [parts[x] for x in ('R1','R2','R3')]==['470','10k','2.49k']
with open('bias.csv','w') as f:
 out=csv.writer(f)
 out.writerow('R1_nom supply_V drop_V R1 R2 R3 Vref Iref_uA detector_uA ON_V Ika_mA R1_mW TL431_mW'.split())
 for r in [680,470]:
  rows=[]
  for vs,drop,a,b,c,ref,ir,load in itertools.product([14.25,15,15.75],[.25,.5],[-1,1],[-1,1],[-1,1],[2.467,2.523],[0,5.2],[0,6.5]):
   r1,r2,r3=r*(1+.01*a),10000*(1+.001*b),2490*(1+.001*c)
   on=ref*(1+r2/r3)+ir*1e-6*r2
   feed=(vs-drop-on)/r1
   ika=1000*(feed-ref/r3-(ir+load)*1e-6)
   rows.append([r,vs,drop,r1,r2,r3,ref,ir,load,on,ika,feed**2*r1*1000,ika*on])
  out.writerows(rows)
  print(r,'min Ika, max R1 dissipation, max shunt dissipation',min(x[10] for x in rows),max(x[11] for x in rows),max(x[12] for x in rows))
  if r==470:assert min(x[10] for x in rows)>1
