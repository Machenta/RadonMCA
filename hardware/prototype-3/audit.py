"""KiCad 9 pcbnew, Gerbonara 1.6.3, reportlab. Run with assertions enabled."""
from pathlib import Path
import pcbnew as k,subprocess as sp,os,csv,math,zipfile,hashlib
from collections import Counter
from gerbonara import GerberFile,ExcellonFile
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.pagesizes import A4
assert __debug__
os.chdir(Path(__file__).parent)
def run(*a):sp.run(['kicad-cli',*a],check=True,stdout=sp.DEVNULL)
def pos(p):return tuple(round(v,5) for v in k.ToMM(p))
def pt(p):
 x,y=pos(p);return x,-y
def coord(t):return round(t.x,5),round(t.y,5)
def check(name,path,width,height,layers):
 src=Path(path)
 pcb=str(src)+'.kicad_pcb'
 b=k.LoadBoard(pcb)
 assert b.GetCopperLayerCount()==layers
 d=Path('checks')/name;d.parent.mkdir(exist_ok=True);d.mkdir(exist_ok=True)
 run('sch','erc','--exit-code-violations','-o',d/'erc.txt',str(src)+'.kicad_sch')
 run('pcb','drc','--schematic-parity','--all-track-errors','--severity-all','--exit-code-violations','-o',d/'drc.txt',pcb)
 copper=['F.Cu']+(['In1.Cu','In2.Cu'] if layers==4 else [])+['B.Cu']
 layerset=copper+['F.Mask','B.Mask','F.Silkscreen','B.Silkscreen','Edge.Cuts']
 if name=='F6.6':layerset.remove('B.Silkscreen')
 run('pcb','export','gerbers','--no-protel-ext','--layers',','.join(layerset),'-o',str(d)+'/',pcb)
 run('pcb','export','drill','--excellon-separate-th','--excellon-units','mm','-o',str(d)+'/',pcb)
 (d/(src.name+'-job.gbrjob')).unlink(missing_ok=True)
 files=sorted(d.glob('*.gbr'));assert len(files)==len(layerset)
 pads=list(b.GetPads())
 for f in files:
  g=GerberFile.open(f)
  assert f.read_text().strip().endswith('M02*')
  layer=f.stem.split('-')[-1].replace('_','.')
  if layer=='Edge.Cuts':
   assert len(g.objects)==(12 if name=="C3.1" else 4)
   corners=Counter((round(x,4),round(y,4)) for t in g.objects for x,y in [(t.x1,t.y1),(t.x2,t.y2)])
   x0=min(x for x,y in corners);y0=max(y for x,y in corners)
   if name=='C3.1':
    assert all(v==2 for v in corners.values())
    inner={(x-x0,y0-y) for x,y in corners if x0<x<x0+width}
    assert inner=={p for x in (8.5,15.5) for y in (9.5,14.5) for p in [(x,y),(y,x)]}
    corners=Counter({p:v for p,v in corners.items() if p[0] in (x0,x0+width)})
   assert corners==Counter({(x,y):2 for x in (x0,x0+width) for y in (y0,y0-height)})
  if layer in copper:
   assert 'TF.FileFunction,Copper,L'+str(copper.index(layer)+1)+',' in f.read_text()
   assert g.objects
  if layer in ('F.Cu','B.Cu','F.Mask','B.Mask'):
   flashes={coord(t) for t in g.objects if type(t).__name__=='Flash' and t.polarity_dark}
   for p in pads:
    if p.IsOnLayer(b.GetLayerID(layer)) and p.GetAttribute()!=k.PAD_ATTRIB_NPTH:
     assert pt(p.GetPosition()) in flashes,(layer,p.GetParentFootprint().GetReference(),pt(p.GetPosition()))
 summary=[]
 for kind in ['PTH','NPTH']:
  expected=Counter()
  for p in pads:
   hole=p.GetDrillSize()
   if hole.x and (p.GetAttribute()==k.PAD_ATTRIB_NPTH)==(kind=='NPTH'):
    assert hole.x==hole.y
    expected[(*pt(p.GetPosition()),k.ToMM(hole.x))]+=1
  if kind=='PTH':
   for t in b.GetTracks():
    if isinstance(t,k.PCB_VIA):expected[(*pt(t.GetPosition()),k.ToMM(t.GetDrillValue()))]+=1
  dr=d/(src.name+'-'+kind+'.drl')
  actual=Counter((*coord(t),round(t.tool.diameter,5)) for t in ExcellonFile.open(dr).objects)
  assert actual==expected,(actual-expected,expected-actual)
  files.append(dr);summary.append(len(list(actual.elements())))
 assert summary[1]==4
 print(name,width,height,layers,summary,'pads',len(pads),flush=True)
 with open(d/'pads.csv','w') as f:
  w=csv.writer(f);w.writerow(['Ref','Pin','Net','Side','x_from_left_mm','y_from_top_mm','drill_mm','width_mm','height_mm'])
  for p in pads:
   x,y=pos(p.GetPosition());fp=p.GetParentFootprint()
   w.writerow([fp.GetReference(),p.GetNumber(),p.GetNetname(),b.GetLayerName(fp.GetLayer()),round(x-x0,5),round(y+y0,5),k.ToMM(p.GetDrillSize().x),*pos(p.GetSize())])
 c=Canvas(str(d/'fit.pdf'),pagesize=A4)
 for reverse in [False,True]:
  c.setFont('Helvetica-Bold',15);c.drawString(22*mm,272*mm,name+'   /   '+('Rear' if reverse else 'Front')+'   /   1:1 drill and pad check')
  c.setFont('Helvetica',10);c.drawString(22*mm,262*mm,'Print at actual size. Verify both 50 mm bars before checking parts. Dimensions in mm.')
  c.drawString(22*mm,255*mm,f'{width} x {height}     {layers} copper layers     {summary[0]} plated holes     4 mounting holes')
  c.saveState();c.scale(mm,mm);c.translate((210-width)/2,150);c.setLineWidth(.12);c.rect(0,0,width,height)
  if name=="C3.1":c.roundRect(8.5,-15.5,7,7,1)
  for p in pads:
   if not p.IsOnLayer(k.B_Cu if reverse else k.F_Cu) and not p.GetDrillSize().x:continue
   x,y=pt(p.GetPosition());x-=x0;y+=height-y0
   if reverse:x=width-x
   box=p.GetBoundingBox();a=k.ToMM(box.GetWidth());h=k.ToMM(box.GetHeight())
   c.setFillGray(.75 if p.GetNumber()!='1' else .42)
   c.rect(x-a/2,y-h/2,a,h,fill=1)
   if p.GetDrillSize().x:
    c.setFillGray(1);c.circle(x,y,k.ToMM(p.GetDrillSize().x)/2,fill=1)
  c.line(0,-12,50,-12);c.line(0,-12,0,-62)
  for n in range(0,51,5):
   c.line(n,-12,n,-14);c.line(0,-12-n,2,-12-n)
  c.restoreState();c.drawString(22*mm,64*mm,'Dark pad marks pin 1. Pad rectangles show bounding boxes. Use the drill circles to test lead fit.')
  c.drawString(22*mm,57*mm,'See pads.csv for exact hole centers viewed from the front. Prototype review only.')
  c.showPage()
 c.save()
 def geom(f):
  return [l for l in f.read_text().splitlines() if not any(k in l for k in ('CreationDate','Created by','DRILL file'))]
 for f in files:assert geom(f)==geom(src.parent/'fab'/f.name),f
 with zipfile.ZipFile(d/(name+'-HOLD.zip'),'w' ,zipfile.ZIP_DEFLATED) as z:
  for f in files:z.write(f,f.name)
 with zipfile.ZipFile(d/(name+'-HOLD.zip')) as z:assert z.testzip() is None
 (d/'sha256.txt').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+str(f)+'\n' for f in [Path(pcb),Path(str(src)+'.kicad_sch'),*files]))
check('F6.6','F6.6/MCA',98,76,4)
check('A19.3','A19.3/MCA',98,76,4)
check('C3.1','../slcd-c3.1/Carrier',24,24,2)
