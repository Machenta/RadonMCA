"""Generate shared 98 x 76 mm layout from the exported KiCad netlist."""
import os,subprocess,pcbnew as k,xml.etree.ElementTree as ET
from pathlib import Path
pos=dict(
 J1=(4,31),R3=(8,38),C1=(11,31),R1=(22,31),D1=(17,25),D2=(23,37),R2=(30,42),R11=(30,31),
 U1=(39,31),C5=(39.8,26.8),C10=(36,40),R5=(44,41),
 U2=(58,31),C6=(58.8,26.8),C22=(54,40),R6=(60,43),R25=(50,32),
 U3=(79,27),C7=(79.8,22.8),R4=(87,28),C2=(89,33),J2=(95,28),
 R32=(67.5,26),R33=(76,35),C25=(77,31.5),C26=(82,35),C27=(83.7,31.7),
 R12=(71,21),C13=(72.7,26),R14=(71,31),C3=(70,40),R10=(76,40),R9=(81,41),
 C8=(32,23),C9=(32,18),C14=(39,18),C15=(39,23),
 U4=(55,14),C17=(55.8,9.8),R15=(47,11),C18=(47,15),R16=(47,19),C19=(54,21),C20=(61,21),
 R19=(64,16),J6=(70,12),
 C23=(91,40),J3=(95,44),R7=(78,45),R8=(83,63),
 R27=(85,45),R28=(85,49),R29=(85,53),R30=(85,57),
 J7=(8,51),TP1=(86,72),TP2=(46,68),TP3=(68,45),TP4=(35,46),
 TP5=(44,24),TP6=(51,25),TP7=(95,19),TP8=(6,41),TP9=(88,18),TP10=(94,35),
 J4=(90.6,61.7),D3=(76,68),R20=(70,68),R23=(63,68),C16=(52,63.4),U5=(51,68),C4=(54.5,72.4),
 U6=(68,52),C12=(61.6,51.4),R13=(76,50),C11=(76,56),U9=(67,60),R26=(60,56),
 C24=(12,22),R31=(22,21),U8=(15,17),R21=(16,11),R22=(9,16),R24=(27,65),
 U7=(22,56),R17=(17,44),C21=(28.4,52.2),R18=(30,48),J5=(36,53))
def point(x,y):return k.VECTOR2I_MM(50+x,50+y)
b=k.BOARD(); b.SetCopperLayerCount(4)
b.GetDesignSettings().m_MinClearance=k.FromMM(.2)
b.GetDesignSettings().m_TrackMinWidth=k.FromMM(.2)
b.GetTitleBlock().SetRevision('F6.3');b.GetTitleBlock().SetTitle('MCA-01 shared analog board')
def label(x,y,s,h=1):
 t=k.PCB_TEXT(b); t.SetText(s);t.SetLayer(k.F_SilkS);t.SetPosition(point(x,y))
 t.SetTextSize(k.VECTOR2I_MM(h,h));t.SetTextThickness(k.FromMM(h*.16));b.Add(t)
for a,c in zip([(0,0),(98,0),(98,76),(0,76)],[(98,0),(98,76),(0,76),(0,0)]):
 e=k.PCB_SHAPE(b);e.SetShape(k.SHAPE_T_SEGMENT);e.SetStart(point(*a));e.SetEnd(point(*c));e.SetLayer(k.Edge_Cuts);e.SetWidth(k.FromMM(.1));b.Add(e)
label(26,4,'MCA-01 F6.3   /   UNIVERSAL',1.65)
label(73,4,'4 LAYER   -   PROTOTYPE',1.2)
label(25,71,'LITE   R25 + R26 + U9',1.1)
label(25,74,'FULL   U2 + U4 + U6',1.1)
label(5,26,'IN');label(94,24,'ADC');label(92,68.1,'+5V   GND',.95)
label(88,36.3,'SPI 3V3',.9);label(37,60,'CLR');label(76,13,'MID')
label(80,6.2,'FIT C26 + C27 BEFORE C25',.95)
label(80,8,'WIDE: R32+R33 0R',1)
label(80,10,'OMIT C25 C26 C27',1)
label(87,13,'HYBRID: C2 4n7',.9)
label(48,34.4,'LITE',.85)
for i,n in enumerate(['GND','CLK','DIN','CS1','CS2']):label(91,44+2.54*i,n,.9)
label(10,61,'BNC IN')
label(3,39,'GND',.85);label(95,32.8,'GND',.85)
tree=ET.parse('MCA.xml')
pads={};nets={}
for net in tree.findall('nets/net'):
 name=net.get('name');obj=k.NETINFO_ITEM(b,name);b.Add(obj);nets[name]=obj
 for n in net.findall('node'):pads[n.get('ref'),n.get('pin')]=name
lib=os.environ['KICAD9_FOOTPRINT_DIR']
cache={}
data=[]
# Reserve short top-layer links between the supply pin and its local capacitor.
pairs={'U1.8':1,'C5.1':1,'U2.8':2,'C6.1':2,'U3.8':3,'C7.1':3,'U4.8':4,'C17.1':4,'U7.14':5,'C21.1':5,'U5.3':6,'C4.1':6}
# Stable pad order for the deterministic router.
order='C1 D1 D2 J1 R1 R2 R3 R11 R25 U1 U2 C2 C8 C9 C10 C13 C14 C15 J2 R4 R12 R14 U3 C18 C19 C20 C22 J6 R15 R16 R19 U4 C4 C5 C6 C7 C16 C17 C23 D3 J4 R20 R21 R22 R23 R24 U5 U8 C3 C11 C12 R9 R10 R13 R26 U6 U9 C21 J3 J5 R5 R6 R7 R8 R17 R18 R27 R28 R29 R30 U7 J7 TP1 TP2 TP3 TP4 TP5 TP6 TP7 TP8 TP9 TP10 C24 R31 R32 R33 C25 C26 C27'.split()
components={c.get('ref'):c for c in tree.findall('components/comp')}
assert set(order)==set(components)
for ref in order:
 c=components[ref]
 ref=c.get('ref');fp=c.findtext('footprint');a,d=fp.split(':')
 if fp not in cache:cache[fp]=k.FootprintLoad('Local.pretty' if a=='Local' else lib+'/'+a+'.pretty',d)
 f=cache[fp].Duplicate();f.SetFPID(k.LIB_ID(a,d));f.SetReference(ref);f.SetValue(c.findtext('value'))
 path=k.KIID_PATH();path.append(k.KIID(c.findtext('tstamps')));f.SetPath(path)
 if ref in ("R9","R27","R28","R29","R30","C4","C16","C12","R24","C5","C6","C7","C17"):f.SetOrientationDegrees(180)
 f.SetPosition(point(*pos[ref]));f.Value().SetVisible(False)
 t=f.Reference();t.SetTextSize(k.VECTOR2I_MM(.85,.85));t.SetTextThickness(k.FromMM(.14))
 if ref=='TP5':t.SetPosition(point(44,21.5))
 if ref in ("C5","C6","C7","C17"):t.SetPosition(point(pos[ref][0]+4,pos[ref][1]))
 if ref in ("U1","U2","U3","U4"):t.SetPosition(point(pos[ref][0],pos[ref][1]+4.2))
 if ref=='R4':t.SetPosition(point(87,30))
 if ref=='U3':t.SetPosition(point(79,20))
 if ref=='C25':t.SetPosition(point(77,33.2))
 if ref=='C27':t.SetPosition(point(83.7,30))
 if ref=='C26':t.SetPosition(point(82,36.9))
 if ref=='R33':t.SetPosition(point(71.8,35))
 if ref=='U4':t.SetPosition(point(57.5,18.1))
 if ref=='U5':t.SetPosition(point(58.5,66))
 if ref=='C16':t.SetPosition(point(52,61))
 if ref=='C12':t.SetPosition(point(61.6,49))
 b.Add(f)
 for p in f.Pads():
  name=pads[ref,p.GetNumber()];p.SetNet(nets[name]);x,y=k.ToMM(p.GetPosition())
  pair=pairs.get(ref+'.'+p.GetNumber(),0)
  data.append(f'{name} {x-50:.4f} {y-50:.4f} {k.ToMM(p.GetSize())[0]} {k.ToMM(p.GetSize())[1]} {int(p.IsOnLayer(k.B_Cu))} {pair}')
for x,y in [(4,4),(94,4),(4,72),(94,72)]:
 f=k.FootprintLoad(lib+'/MountingHole.pretty','MountingHole_3.2mm_M3')
 f.SetFPID(k.LIB_ID('MountingHole','MountingHole_3.2mm_M3'));f.SetReference('H'+str(x)+str(y));f.Reference().SetVisible(False);f.Value().SetVisible(False);f.SetAttributes(f.GetAttributes()|k.FP_BOARD_ONLY);f.SetExcludedFromBOM(True); f.SetPosition(point(x,y));b.Add(f)
 data.append(f'hole {x} {y} 6.4 6.4 1 0')
Path('build/pads').write_text('\n'.join(data)+'\n')
if not Path("build/router").exists():raise RuntimeError("Compile router first")
routes=subprocess.check_output(['build/router'],input='\n'.join(data),text=True)
seen=set()
for line in routes.splitlines():
 name,z,x,y,u,v=line.split();p=point(float(x),float(y));q=point(float(u),float(v))
 key=(name,z,tuple(sorted(((x,y),(u,v)))))
 if key in seen:continue
 seen.add(key)
 if z=='2':
  t=k.PCB_VIA(b);t.SetPosition(p);t.SetWidth(k.F_Cu,k.FromMM(.7));t.SetDrill(k.FromMM(.35))
 else:
  t=k.PCB_TRACK(b);t.SetStart(p);t.SetEnd(q);t.SetWidth(k.FromMM(.5 if name in "PWR PROT RAW VREF MID MID2 DUMP VDD 0".split() else .22));t.SetLayer(k.F_Cu if z=='0' else k.B_Cu)
 t.SetNet(nets[name]);b.Add(t)
for layer,rail in [(k.In1_Cu,'0'),(k.In2_Cu,'VDD')]:
 z=k.ZONE(b);z.SetLayer(layer);z.SetNet(nets[rail]);z.SetLocalClearance(k.FromMM(.25));z.SetMinThickness(k.FromMM(.25));z.SetPadConnection(k.ZONE_CONNECTION_THERMAL)
 for x,y in [(7,.5),(91,.5),(91,7),(97.5,7),(97.5,69),(88,65),(91,75.5),(7,75.5),(7,69),(.5,69),(.5,7),(7,7)]:z.AppendCorner(point(x,y),-1)
 b.Add(z)
file=Path("MCA.kicad_pcb")
k.SaveBoard(str(file),b)
stack=Path("stackup.kicad_inc").read_text()
raw=file.read_text()
assert raw.count("(setup")==1 and "(stackup" not in raw
file.write_text(raw.replace("(setup","(setup\n"+stack))
b=k.LoadBoard(str(file))
b.BuildListOfNets();b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones())
k.SaveBoard('MCA.kicad_pcb',b)
