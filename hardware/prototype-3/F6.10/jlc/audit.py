from pathlib import Path
import tempfile,subprocess,shutil,json,collections,zipfile,math,os
import pcbnew as k
from shapely import Point,LineString,Polygon,box,union_all,get_parts
from gerbonara import GerberFile
os.chdir(Path(__file__).resolve().parent.parent)
mm=k.ToMM
def masks(file):
 shapes=[]
 for o in GerberFile.open(file).objects:
  for p in o.to_primitives():
   assert p.polarity_dark
   match type(p).__name__:
    case 'Circle':s=Point(p.x,p.y).buffer(p.r,quad_segs=48)
    case 'Rectangle':
     w,h=(p.h,p.w) if round(p.rotation/(math.pi/2))%2 else (p.w,p.h)
     s=box(p.x-w/2,p.y-h/2,p.x+w/2,p.y+h/2)
    case 'ArcPoly':s=Polygon(p.outline).buffer(0)
    case 'Line':s=LineString([(p.x1,p.y1),(p.x2,p.y2)]).buffer(p.width/2)
    case _:raise ValueError(type(p))
   shapes.append(s)
 return list(get_parts(union_all(shapes)))
for name,d,stem,z in [('A19.4','../A19.4','MCA','../A19.4/A19.4-candidate.zip'),('F6.10','.','MCA','F6.10-candidate.zip'),('C3.2','../../slcd-c3.2','Carrier','../../slcd-c3.2/C3.2-candidate.zip')]:
 d=Path(d)
 print(name,flush=True)
 with zipfile.ZipFile(z) as archive:
  for n in archive.namelist():assert archive.read(n)==(d/'fab'/n).read_bytes()
 with tempfile.TemporaryDirectory() as t:
  p=Path(t)
  for n in [stem+'.kicad_pcb',stem+'.kicad_pro','fp-lib-table']:shutil.copy(d/n,p/n)
  shutil.copytree(d/'Local.pretty',p/'Local.pretty')
  pro=p/(stem+'.kicad_pro')
  data=json.loads(pro.read_text());rules=data['board']['design_settings']['rules']
  print('existing minima', {a:rules.get('min_'+a) for a in ('clearance','copper_edge_clearance','track_width')})
  rules.update(min_silk_clearance=.15,min_text_height=1,min_text_thickness=.15,min_hole_clearance=.3,min_hole_to_hole=.45,solder_mask_to_copper_clearance=.09)
  pro.write_text(json.dumps(data))
  report=Path('jlc')/(name+'.txt')
  subprocess.run(['kicad-cli','pcb','drc','--all-track-errors','-o',report,p/(stem+'.kicad_pcb')],check=True,stdout=subprocess.DEVNULL)
  print('conservative screen',collections.Counter(l.split(']')[0][1:] for l in report.read_text().splitlines() if l.startswith('[')))
 b=k.LoadBoard(str(d/(stem+'.kicad_pcb')))
 holes=[];rings=[];tracks=[];vias=[]
 for f in b.GetFootprints():
  for a in f.Pads():
   dia=mm(a.GetDrillSize().x)
   if not dia:continue
   if a.GetAttribute()!=k.PAD_ATTRIB_NPTH:
    rings.append(((min(mm(a.GetSize()))-dia)/2,f.GetReference(),a.GetNumber()))
    holes.append((Point(mm(a.GetPosition())),dia,f.GetReference()))
 for tr in b.GetTracks():
  if isinstance(tr,k.PCB_VIA):vias.append((mm(tr.GetDrillValue()),mm(tr.GetWidth(k.F_Cu))))
  else:tracks.append(mm(tr.GetWidth()))
 print('track',min(tracks),'vias',set(vias),'min PTH ring',min(rings),'PTH gap',min((x.distance(y)-(a+b)/2,r,u) for i,(x,a,r) in enumerate(holes) for y,b,u in holes[:i]))
 print('connectors',sorted(set((r,a) for x,a,r in holes if r.startswith('J'))))
 for side in ['F','B']:
  openings=masks(d/'fab'/f'{stem}-{side}_Mask.gbr')
  print(side,'minimum mask web',min((x.distance(y) for i,x in enumerate(openings) for y in openings[:i]),default=None))
 # Screen separated, parallel same-net tracks with overlapping projected length.
 pairs=[]
 tracks2=[tr for tr in b.GetTracks() if not isinstance(tr,k.PCB_VIA)]
 for i,a in enumerate(tracks2):
  x=LineString([mm(a.GetStart()),mm(a.GetEnd())])
  for c in tracks2[:i]:
   if a.GetLayer()!=c.GetLayer() or a.GetNetCode()!=c.GetNetCode():continue
   y=LineString([mm(c.GetStart()),mm(c.GetEnd())])
   gap=x.distance(y)-(mm(a.GetWidth())+mm(c.GetWidth()))/2
   # Compare direction vectors independently of clipping at segment ends.
   dx,dy=(v-u for u,v in zip(*x.coords))
   ux,uy=(v-u for u,v in zip(*y.coords))
   if 1e-5<gap<.24999 and abs(x.project(Point(y.coords[0]))-x.project(Point(y.coords[1])))>.01 and abs(dx*uy-dy*ux)<1e-7*x.length*y.length:
    pairs.append((round(gap,4),a.GetNetname(),x.bounds,y.bounds))
 print('parallel close candidates (subset)',len(pairs),sorted(pairs)[:3])
