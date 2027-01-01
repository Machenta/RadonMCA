"""Generate JLC variants from immutable low voltage bench candidates, KiCad 9."""
import pcbnew as k,os,sys,shutil,subprocess,re,json,csv,zipfile
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
xy=k.VECTOR2I_MM
mm=k.ToMM
removed=[]
def generate(old,new,name,holes):
 s,d=Path(old),Path(new)
 before,rev=s.name.replace('slcd-','').upper(),d.name.replace('slcd-','').upper()
 d.mkdir(exist_ok=True)
 shutil.copytree(s/'Local.pretty',d/'Local.pretty',dirs_exist_ok=True)
 for f in [*s.glob('*.kicad_sym'),*s.glob('*-lib-table'),*s.glob('*.stp')]:shutil.copy(f,d/f.name)
 project=json.loads((s/(name+'.kicad_pro')).read_text())
 rules=project['board']['design_settings']['rules']
 rules.update(min_silk_clearance=.15,min_text_height=1,min_text_thickness=.15,min_hole_clearance=.3,min_hole_to_hole=.45,solder_mask_to_copper_clearance=.09)
 (d/(name+'.kicad_pro')).write_text(json.dumps(project,indent=2))
 def update(t):
  if rev=='F6.10':t=t.replace('MAX809MEUR+T','TLV809EA43DBZR').replace('OPA2320AIDR','OPA2322AID')
  return t.replace(before,rev).replace('A19.3','A19.4').replace('F6.9','F6.10').replace('C3.1','C3.2')
 sch=update((s/(name+'.kicad_sch')).read_text()).replace('A18 J6','A19.4 J6')
 pcb=d/(name+'.kicad_pcb')
 board=update((s/pcb.name).read_text())
 if name=='MCA':
  stack,rest=board.split('(copper_finish',1) if '(copper_finish' in board else board.split('(dielectric_constraints',1)
  mark='(copper_finish' if '(copper_finish' in board else '(dielectric_constraints'
  board=stack.replace('(thickness 0.018)','(thickness 0.0152)').replace('(thickness 0.2)','(thickness 0.2104)').replace('(thickness 1.094)','(thickness 1.065)')+mark+rest
 pcb.write_text(board)
 b=k.LoadBoard(str(pcb))
 # Terminate directly on U3 pads instead of routing beside their edges.
 tracks=list(b.GetTracks())
 seen=set()
 for t in tracks:
  if t.GetLayer()!=k.F_Cu:continue
  start,end=mm(t.GetStart()),mm(t.GetEnd())
  if rev=='A19.4' and t.GetNetname()=='CSA':
   if (start,end) in seen or start in [(86.4,80.6),(88.6,80.6)]:removed.append(t);b.Remove(t)
   elif start==(89.,81.):t.SetEnd(xy(88.,80.))
   seen.add((start,end))
  if rev=='F6.10' and t.GetNetname()=='DIV':
   if start==(124.,79.6):t.SetEnd(xy(126.,77.6))
   if start==(125.4,78.2):removed.append(t);b.Remove(t)
   if start==(126.,78.2):t.SetStart(xy(126.,77.6))
 if rev=='F6.10':
  tracks=list(b.GetTracks())
  for t in tracks:
   if t.GetNetname()=="SCK" and t.GetLayer()==k.B_Cu:
    if mm(t.GetStart())==(112.6,81.):t.SetStart(xy(112.8,81))
    if mm(t.GetStart())==(126.6,95.):t.SetStart(xy(126.8,95));t.SetEnd(xy(112.8,81))
    if mm(t.GetEnd())==(126.6,95.):t.SetEnd(xy(126.8,95))
   if t.GetNetname()!='MID':continue
   if mm(t.GetStart())==(87.4,73.) and mm(t.GetEnd())==(87.2,73.):t.SetStart(xy(80.4,79));t.SetEnd(xy(80.4,79.8))
   if mm(t.GetStart())==(87.2,73.):t.SetStart(xy(84.4,75));t.SetEnd(xy(80.4,79))
   # Join both MID branches at a single T on the feed to R12.
   start=mm(t.GetStart())
   if start==(114.,73.4):t.SetEnd(xy(118.4,69))
   elif start==(120.6,69.):t.SetEnd(xy(118.4,69))
   elif start==(117.8,69.6):t.SetStart(xy(118.4,69));t.SetEnd(xy(111.4,69))
   elif start in [(120.4,69.6),(121.8,71.)]:removed.append(t);b.Remove(t)
 rows=list(csv.reader(open(s/'fit.csv'))) if name=='MCA' else []
 if rev=='F6.10':
  for row in rows:
   if row[0] in ('U3','U4'):row[1]='OPA2322AID'
   if row[0]=='U10':
    row[1]='TLV809EA43DBZR'
    row[-1]='Active low, 4.38 V, 200 ms, DBZ pin 1 GND'
 for ref,dia in holes.items():
  f=b.FindFootprintByReference(ref);lib=f.GetFPID().GetUniStringLibId()
  family,part=lib.split(':')
  folder=s/'Local.pretty' if family=='Local' else Path(os.environ['KICAD9_FOOTPRINT_DIR'])/(family+'.pretty')
  dest=part+'_D'+str(int(dia*100))
  mod=(folder/(part+'.kicad_mod')).read_text().replace('footprint "'+part+'"','footprint "'+dest+'"')
  mod=re.sub(r'\(drill [0-9.]+\)',f'(drill {dia})',mod)
  if dia==.85:mod=mod.replace('(size 1.2 1.75)','(size 1.35 1.75)')
  (d/'Local.pretty'/(dest+'.kicad_mod')).write_text(mod)
  f.SetFPID(k.LIB_ID('Local',dest))
  for pad in f.Pads():
   pad.SetDrillSize(xy(dia,dia))
   if dia==.85:pad.SetSize(xy(1.35,1.75))
  sch=sch.replace('"'+lib+'"','"Local:'+dest+'"')
  for row in rows:
   if row[0]==ref:row[2]='Local:'+dest
 if rev=='A19.4':
  for row in rows:
   if row[0]=='U1':row[-1]=row[-1].replace('ACZ/NOPB','ACZ/LFT4')
 (d/(name+'.kicad_sch')).write_text(sch)
 if rows:
  with open(d/'fit.csv','w') as stream:csv.writer(stream).writerows(rows)
 def silk(obj):
  if obj.GetLayer() not in (k.F_SilkS,k.B_SilkS):return
  obj.SetTextSize(xy(max(.8,mm(obj.GetTextWidth())),max(1,mm(obj.GetTextHeight()))))
  obj.SetTextThickness(k.FromMM(max(.15,mm(obj.GetTextThickness()))))
 for obj in b.GetDrawings():
  if isinstance(obj,k.PCB_TEXT):
   obj.SetText(update(obj.GetText()));silk(obj)
 for f in b.GetFootprints():
  silk(f.Reference())
  for item in f.GraphicalItems():
   if isinstance(item,k.PCB_TEXT):silk(item)
 positions={'A19.4':dict(R19=(59.1,107.18),C16=(126.7,81.8),TP1=(135,104.5),J7=(58.25,77.4)),
 'F6.10':dict(C30=(101,92.35),C31=(101,96.85),C25=(127.85,83.34),U10=(108.8,108.9),TP3=(118.7,97.24),U9=(116.3,108.94),R34=(125.65,120.32),J7=(58.8,94.45),TP8=(55.7,93.15))}
 for ref,pos in positions.get(rev,{}).items():b.FindFootprintByReference(ref).Reference().SetPosition(xy(*pos))
 k.ZONE_FILLER(b).Fill(b.Zones())
 k.SaveBoard(str(pcb),b)
 def cli(*args):subprocess.run(['kicad-cli',*args],cwd=d,stdout=subprocess.DEVNULL,check=True)
 cli('pcb','drc','--schematic-parity','--all-track-errors','-o','drc.txt',pcb.name)
 cli('sch','erc','-o','erc.txt',name+'.kicad_sch')
 cli('sch','export','pdf','-o',name+'.pdf',name+'.kicad_sch')
 if 'export' not in sys.argv:return
 for report in ['erc.txt','drc.txt']:assert not re.search(r'^\[', (d/report).read_text(),re.M),rev
 layers='F.Cu,'+('In1.Cu,In2.Cu,' if name=='MCA' else '')+'B.Cu,F.Mask,B.Mask,F.Silkscreen,Edge.Cuts'+(',B.Silkscreen' if rev!='F6.10' else '')
 cli('pcb','export','gerbers','--no-protel-ext','--layers',layers,'-o','fab/',pcb.name)
 cli('pcb','export','drill','--excellon-separate-th','--excellon-units','mm','-o','fab/',pcb.name)
 archive=rev+'-candidate.zip'
 with zipfile.ZipFile(d/archive,'w',zipfile.ZIP_DEFLATED) as z:
  for f in sorted((d/'fab').iterdir()):
   if f.suffix in ('.gbr','.drl'):z.write(f,f.name)
 code=update((s/'connectivity.py').read_text())
 code=re.sub(r"archive = Path\(.*?\)",f"archive = Path('{archive}')",code)
 (d/'connectivity.py').write_text(code)
 with open(d/'connectivity.txt','w') as out:subprocess.run([sys.executable,'connectivity.py'],cwd=d,stdout=out,check=True)
for old,new,name,holes in [('A19.3','A19.4','MCA',{'J1':1.05,'J6':.85}),('F6.9','F6.10','MCA',{'J4':1.75}),('../slcd-c3.1','../slcd-c3.2','Carrier',{'J1':.85})]:
 if 'only' not in sys.argv or new in sys.argv:generate(old,new,name,holes)
