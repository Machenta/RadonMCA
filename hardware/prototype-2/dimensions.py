"""Check pad dimensions after audit.py matches drill positions to KiCad."""
from pathlib import Path
import math,csv
assert __debug__
for board in ('A19.2','F6.5','C3.1'):
 rows=list(csv.reader(open(Path(__file__).parent/'checks'/board/'pads.csv')))[1:]
 def pads(ref,drill,count,pitch=None):
  p=sorted([r for r in rows if r[0]==ref],key=lambda r:r[1])
  assert len(p)==count and all(float(r[6])==drill for r in p),ref
  pts=[tuple(map(float,r[4:6])) for r in p]
  if pitch:assert all(math.isclose(math.dist(a,b),pitch) for a,b in zip(pts,pts[1:])),ref
  return pts,[r[2].strip('/') for r in p]
 if board!='C3.1':
  bnc=sorted(r for r in rows if r[0]=='J7')
  assert [float(r[6]) for r in bnc]==[1.3]+[1.5]*4
  assert [r[2] for r in bnc]==['TEST' if board=='A19.2' else 'IN']+['0']*4
  x,y=map(float,bnc[0][4:6])
  assert {(round(float(r[4])-x,3),round(float(r[5])-y,3)) for r in bnc[1:]}=={(a,b) for a in (-3.175,3.175) for b in (-3.175,3.175)}
  for i in range(1,11):pads('TP'+str(i),1.02,1)
  for ref in (['U1','U2'] if board=='A19.2' else ['U5','U8']):pads(ref,.8,3,2.54)
 if board=='F6.5':
  assert pads('J4',1.7,2,3.96)[1]==['PWR','0']
  pads('C1',.8,2,5)
 else:
  j='J6' if board=='A19.2' else 'J1'
  assert pads(j,.75,2,2)[1]==['ANODE','BIAS']
  assert all(r[3]=='B.Cu' for r in rows if r[0]==j)
  if board=='A19.2':
   assert pads('D3',0,2,4)[1]==['VIN','INPUT15']
   assert pads('J1',1,2,2.5)[1]==['INPUT15','0']
   for ref,pitch,w,h in [('R8',3.1,1.3,2.65),('C9',3.125,1.325,1.8)]:
    assert pads(ref,0,2,pitch)[1]==['SUM','CSA']
    assert all(tuple(map(float,r[7:9]))==(w,h) for r in rows if r[0]==ref)
  else:
   assert {pads('H'+str(i),2.3,1)[0][0] for i in range(1,5)}=={(x,y) for x in (3,21) for y in (3,21)}
 print(board,'dimensions passed')
