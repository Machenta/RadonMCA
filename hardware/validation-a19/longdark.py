import replay as p
from chain import *
with open(results/'quiet60.csv','w') as f:
 out=csv.writer(f);out.writerow('case seconds events bin100plus highest'.split())
 for s in ('470p_3300n_g1','470p_3300n_g2','2000p_3300n_g1'):
  total=high=top=0
  for _ in range(6):
   y=p.detect(p.noise(s,5000000,1,1.5)+p.wave(s,'hit',6)[1][0])
   total+=np.count_nonzero(y);high+=np.count_nonzero(y>=100);top=max(top,y.max())
  out.writerow([s,60-6*256/p.fs,total,high,top]);f.flush()
