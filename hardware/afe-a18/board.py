"""Generate detector 98 x 76 mm layout from the exported KiCad netlist."""
import uuid,os,subprocess,pcbnew as k,xml.etree.ElementTree as ET
from pathlib import Path
from parts import pos,options,ac_parts
def point(x,y):return k.VECTOR2I_MM(50+x,50+y)
b=k.BOARD(); b.SetCopperLayerCount(4)
b.GetDesignSettings().m_MinClearance=k.FromMM(.2)
b.GetDesignSettings().m_TrackMinWidth=k.FromMM(.2)
b.GetTitleBlock().SetRevision('A18');b.GetTitleBlock().SetTitle('AFE A18 detector')
def label(x,y,s,h=1):
 t=k.PCB_TEXT(b); t.SetText(s);t.SetLayer(k.F_SilkS);t.SetPosition(point(x,y))
 t.SetTextSize(k.VECTOR2I_MM(h,h));t.SetTextThickness(k.FromMM(h*.16));b.Add(t)
for a,c in zip([(0,0),(98,0),(98,76),(0,76)],[(98,0),(98,76),(0,76),(0,0)]):
 e=k.PCB_SHAPE(b);e.SetShape(k.SHAPE_T_SEGMENT);e.SetStart(point(*a));e.SetEnd(point(*c));e.SetLayer(k.Edge_Cuts);e.SetWidth(k.FromMM(.1));b.Add(e)
label(27,5,'AFE A18   /   ALPHA',1.8)
label(75,5,'LOW VOLTAGE ONLY',1.25)
label(60,10,'A  R21 R22     /     B  C17 C18     /     C  C19 C20 C21',.95)
label(6,12,'J8 LV');label(94,35,'MCA',.85);label(8.5,43,'CAL BNC')
label(90,67,'+15  GND');label(7,68,'EXT  G')
label(8,50,'INT');label(8,55,'EXT');label(44,72,'J5   1-2 INT   /   2-3 EXT   /   POWER OFF TO CHANGE')
label(24,35,'DIRECT');label(88,19,'OUT LINK')
label(49,54,'DIRECT: R24    /    AC: J8 C22 R25-27 D1 D2',1)
label(49,57,'J8 Q ONLY   -   NO HV',1)
tree=ET.parse('MCA.xml')
pads={};nets={}
for net in tree.findall('nets/net'):
 name=net.get('name');obj=k.NETINFO_ITEM(b,name);b.Add(obj);nets[name]=obj
 for n in net.findall('node'):pads[n.get('ref'),n.get('pin')]=name
lib=os.environ['KICAD9_FOOTPRINT_DIR']
cache={}
data=[]
# Preserve A18 routing order independently of KiCad sheet traversal.
order='C1 C2 C3 C7 C8 J1 J2 J5 R1 R2 R3 R19 U1 U2 C4 C5 C10 C11 J6 R24 R4 R5 R9 R10 C6 C9 C12 C13 R6 R7 R8 R11 U3 C14 C15 C16 J4 JP4 R12 R13 R14 R15 R16 R17 R18 U4 R20 TP1 TP2 TP3 TP4 TP5 TP6 TP7 TP8 TP9 TP10 C17 C18 C19 C20 C21 R21 R22 R23 J7 J8 C22 R25 R26 R27 D1 D2'.split()
components={c.get('ref'):c for c in tree.findall('components/comp')}
assert set(order)==set(components)
for reference in order:
 c=components[reference]
 ref=c.get('ref');fp=c.findtext('footprint');a,d=fp.split(':')
 if fp not in cache:cache[fp]=k.FootprintLoad('Local.pretty' if a=='Local' else lib+'/'+a+'.pretty',d)
 f=cache[fp].Duplicate();f.SetFPID(k.LIB_ID(a,d));f.SetReference(ref);f.SetValue(c.findtext('value'))
 path=k.KIID_PATH();path.append(k.KIID(str(uuid.uuid5(uuid.NAMESPACE_URL,"afe-a18/"+ref))));f.SetPath(path)
 if ref in ("R2","R5","R23","C11"):f.SetOrientationDegrees(180)
 f.SetPosition(point(*pos[ref]));f.Value().SetVisible(False)
 b.Add(f)
 if ref=='J6':
  f.Flip(f.GetPosition(),k.FLIP_DIRECTION_LEFT_RIGHT)
  f.SetOrientationDegrees(-90)
  f.Reference().SetPosition(point(15,31))
  label(16,30,'1 A');label(16,33,'2 K')
 if ref.startswith('JP') or ref in options or ref in ac_parts:f.SetDNP(True)
 t=f.Reference();t.SetTextSize(k.VECTOR2I_MM(.85,.85));t.SetTextThickness(k.FromMM(.14))
 if ref in ('C10','R25','C22'):t.SetPosition(point(21.9,pos[ref][1] if ref!='C22' else 19.8))
 if ref=='C22':t.SetPosition(point(15,20))
 if ref=='R25':t.SetPosition(point(26,23))
 if ref=='R26':t.SetPosition(point(15,17))
 if ref=='C10':t.SetPosition(point(26,25))
 if ref=='R27':t.SetPosition(point(32,16))
 if ref=='C11':t.SetPosition(point(12,27))
 if ref=='D2':t.SetPosition(point(9,13.5))
 if ref=='R24':t.SetPosition(point(26,32))

 for p in f.Pads():
  name=pads[ref,p.GetNumber()];p.SetNet(nets[name]);x,y=k.ToMM(p.GetPosition())
  data.append(f'{name} {x-50:.4f} {y-50:.4f} {k.ToMM(p.GetSize())[0]} {k.ToMM(p.GetSize())[1]} {int(p.GetAttribute()==k.PAD_ATTRIB_PTH)}')
for x,y in [(4,4),(94,4),(4,72),(94,72)]:
 f=k.FootprintLoad(lib+'/MountingHole.pretty','MountingHole_3.2mm_M3')
 f.SetFPID(k.LIB_ID('MountingHole','MountingHole_3.2mm_M3'));f.SetReference('H'+str(x)+str(y));f.Reference().SetVisible(False);f.Value().SetVisible(False);f.SetAttributes(f.GetAttributes()|k.FP_BOARD_ONLY);f.SetExcludedFromBOM(True); f.SetPosition(point(x,y));b.Add(f)
 data.append(f'hole {x} {y} 6.4 6.4 1')
Path('build/pads').write_text('\n'.join(data)+'\n')
if not Path("build/router").exists():raise RuntimeError("Compile router first")
routes=subprocess.check_output(['build/router'],input='\n'.join(data),text=True)
for line in routes.splitlines():
 name,z,x,y,u,v=line.split();p=point(float(x),float(y));q=point(float(u),float(v))
 if z=='2':
  t=k.PCB_VIA(b);t.SetPosition(p);t.SetWidth(k.F_Cu,k.FromMM(.7));t.SetDrill(k.FromMM(.35))
 else:
  t=k.PCB_TRACK(b);t.SetStart(p);t.SetEnd(q);t.SetWidth(k.FromMM(.5 if name in "VIN VDD 0".split() else .22));t.SetLayer(k.F_Cu if z=='0' else k.B_Cu)
 t.SetNet(nets[name]);b.Add(t)
for layer,rail in [(k.In1_Cu,'0'),(k.In2_Cu,'VDD')]:
 z=k.ZONE(b);z.SetLayer(layer);z.SetNet(nets[rail]);z.SetLocalClearance(k.FromMM(.25));z.SetMinThickness(k.FromMM(.25));z.SetPadConnection(k.ZONE_CONNECTION_THERMAL)
 for x,y in [(7,.5),(91,.5),(91,7),(97.5,7),(97.5,69),(91,69),(91,75.5),(7,75.5),(7,69),(.5,69),(.5,7),(7,7)]:z.AppendCorner(point(x,y),-1)
 b.Add(z)
# Buffered midpoint guard around the sensor and CSA, isolated by zone clearances.
z=k.ZONE(b);z.SetLayer(k.F_Cu);z.SetNet(nets['GUARD']);z.SetLocalClearance(k.FromMM(.45));z.SetMinThickness(k.FromMM(.25));z.SetPadConnection(k.ZONE_CONNECTION_FULL)
for x,y in [(16,18),(24,18),(24,17),(36,17),(36,21),(45,21),(45,39),(17,39)]:z.AppendCorner(point(x,y),-1)
b.Add(z)
# Join the two guard pours away from the sensor leads.
t=k.PCB_VIA(b);t.SetPosition(point(18,28.5));t.SetWidth(k.F_Cu,k.FromMM(.7));t.SetDrill(k.FromMM(.35));t.SetNet(nets['GUARD']);b.Add(t)
t=k.PCB_VIA(b);t.SetPosition(point(22.8,34));t.SetWidth(k.F_Cu,k.FromMM(.7));t.SetDrill(k.FromMM(.35));t.SetNet(nets['GUARD']);b.Add(t)
for a,c in [((22.8,34),(22.8,37)),((18,28.5),(18,36)),((18,36),(19,37)),((19,37),(44,37))]:
 t=k.PCB_TRACK(b);t.SetLayer(k.B_Cu);t.SetStart(point(*a));t.SetEnd(point(*c));t.SetWidth(k.FromMM(.25));t.SetNet(nets["GUARD"]);b.Add(t)
z=k.ZONE(b);z.SetLayer(k.B_Cu);z.SetNet(nets['GUARD']);z.SetLocalClearance(k.FromMM(.45));z.SetMinThickness(k.FromMM(.25));z.SetPadConnection(k.ZONE_CONNECTION_FULL)
for x,y in [(17,27),(24,27),(24,35),(17,35)]:z.AppendCorner(point(x,y),-1)
b.Add(z)
for layer in [k.F_Mask,k.B_Mask]:
 for start,end in [((19.4,28.35),(21.2,28.35)),((20,33.65),(21.2,33.65))] if layer==k.F_Mask else [((17.4,29.3),(17.4,32.7)),((23.35,29.3),(23.35,32.7))]:
  e=k.PCB_SHAPE(b);e.SetShape(k.SHAPE_T_SEGMENT);e.SetStart(point(*start));e.SetEnd(point(*end));e.SetWidth(k.FromMM(.45));e.SetLayer(layer);b.Add(e)
file=Path("MCA.kicad_pcb")
k.SaveBoard(str(file),b)
stack=Path("stackup.kicad_inc").read_text()
raw=file.read_text()
assert raw.count("(setup")==1 and "(stackup" not in raw
file.write_text(raw.replace("(setup","(setup\n"+stack))
b=k.LoadBoard(str(file))
b.BuildListOfNets();b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
k.SaveBoard('MCA.kicad_pcb',b)
