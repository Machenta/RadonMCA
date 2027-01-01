import sys,math
import pcbnew as k
from shapely import Point,LineString,Polygon,union_all
from shapely.ops import nearest_points
from collections import defaultdict
def load(file,layer):
    b=k.LoadBoard(file);cu=defaultdict(list);ly=b.GetLayerID(layer)
    def P(v):return (k.ToMM(v.x)-50,k.ToMM(v.y)-50)
    def poly(ps):
        out=[]
        for i in range(ps.OutlineCount()):
            o=ps.Outline(i);pts=[P(o.CPoint(j)) for j in range(o.PointCount())]
            holes=[[P(ps.Hole(i,h).CPoint(j)) for j in range(ps.Hole(i,h).PointCount())] for h in range(ps.HoleCount(i))]
            out.append(Polygon(pts,holes).buffer(0))
        return out
    for p in b.GetPads():
        if p.IsOnLayer(ly) and p.GetAttribute()!=k.PAD_ATTRIB_NPTH:
            cu[p.GetNetname()]+=poly(p.GetEffectivePolygon(ly,k.ERROR_INSIDE))
    for t in b.GetTracks():
        if isinstance(t,k.PCB_VIA):cu[t.GetNetname()].append(Point(P(t.GetPosition())).buffer(k.ToMM(t.GetWidth(ly))/2))
        elif t.GetLayer()==ly:cu[t.GetNetname()].append(LineString([P(t.GetStart()),P(t.GetEnd())]).buffer(k.ToMM(t.GetWidth())/2))
    for z in b.Zones():
        if z.GetLayer()==ly:cu[z.GetNetname()]+=poly(z.GetFilledPolysList(ly))
    return {n:union_all(v) for n,v in cu.items()}
from pathlib import Path
import csv
b=k.LoadBoard('MCA.kicad_pcb')
cu=load('MCA.kicad_pcb','F.Cu')
def pad(r,i):return b.FindFootprintByReference(r).FindPadByNumber(str(i))
def xy(p):return k.ToMM(p.GetPosition())
vias=[v for v in b.GetTracks() if isinstance(v,k.PCB_VIA)]
for r,value,a,z in [('C7','100n','VDD','0'),('C8','100n','VDD','0'),('C6','10u','DIV','0'),('C9','3.3p','SUM','CSA'),('C14','560p','INV','SHAPE'),('C15','15n','FILT','0'),('C16','680p','NEG','OUT')]:
 f=b.FindFootprintByReference(r)
 assert not f.IsDNP() and f.GetValue()==value and [pad(r,i).GetNetname() for i in [1,2]]==[a,z]
 print(r,value,a,z)
for u,c in [('U3','C7'),('U4','C8')]:
 d=math.dist(xy(pad(u,8)),xy(pad(c,1)))
 assert d<2.4
 print(u,c,'pin 8 to capacitor pad centres mm',round(d,3))
 for r,i,n in [(u,4,'0'),(u,8,'VDD'),(c,2,'0')]:
  assert pad(r,i).GetNetname()==n
  d=min(math.dist(xy(v),xy(pad(r,i))) for v in vias if v.GetNetname()==n)
  print(r,i,n,'nearest plane via mm',round(d,3))
  assert d<=1.55
for net,minratio in [('SUM',.70),('BLOCK',.90)]:
 ring=cu[net].buffer(1).boundary
 ratio=ring.intersection(cu['GUARD']).length/ring.length
 print(net,'guard at 1 mm',round(ratio*100,1),'%')
 assert ratio>minratio
for x,y in [(18,28.5),(22.8,34)]:
 assert any(v.GetNetname()=='GUARD' and math.dist(xy(v),(50+x,50+y))<.001 for v in vias)
 assert all(next(z for z in b.Zones() if z.GetLayer()==l and z.GetNetname()=='GUARD').GetFilledPolysList(l).Contains(k.VECTOR2I_MM(50+x,50+y)) for l in [k.F_Cu,k.B_Cu])
for net in ('PORT','AUXQ','BLOCK'):
 d=min(cu[net].distance(cu[n]) for n in ('TEST','CAL'))
 print(net,'front copper to TEST or CAL mm',round(d,3))
 assert d>=2
assert not b.FindFootprintByReference('J3')
for i in [1,2,3]:
 assert math.dist(xy(pad('J7',1)),xy(pad('J8',i)))>25
for r,nets in [('U1',['VDD','0','VIN']),('U2',['SET','0','ON'])]:
 pins=sorted(b.FindFootprintByReference(r).Pads(),key=lambda p:xy(p)[0])
 assert [p.GetNetname() for p in pins]==nets
 print(r,'flat towards bottom, left to right',*nets)
for pin in b.FindFootprintByReference('J7').Pads():
 d=k.ToMM(pin.GetDrillSize().x)
 delta=abs(math.dist(xy(pin),xy(pad('J7',1)))-(0 if pin.GetNumber()=='1' else 6.25/math.sqrt(2)))
 assert d-2*delta>=(1 if pin.GetNumber()=='1' else 1.2)
assert min(k.ToMM(t.GetWidth()) for t in b.GetTracks() if not isinstance(t,k.PCB_VIA))>=.20
assert min(k.ToMM(v.GetDrillValue()) for v in vias)>=.35
rows=list(csv.DictReader(open('results/sequencing.csv')))
assert len(rows)==24
for n in ['PORT','AUXQ']:
 peak=max(abs(float(r[n+'_'+s])) for s in ['min','max'] for r in rows)
 print(n,'absolute peak V',round(peak,4))
 assert peak<2
