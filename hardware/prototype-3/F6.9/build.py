import os,re,csv,shutil,uuid,subprocess,zipfile
from pathlib import Path
import pcbnew as k
root=Path(__file__).resolve().parent
os.chdir(root)
src=root.parent/'F6.7'
for name in ['MCA.kicad_pro','MCA.kicad_sym','sym-lib-table','fp-lib-table','STP_WR-BNC_60712002241502.stp']:
 shutil.copy(src/name,name)
shutil.copytree(src/'Local.pretty','Local.pretty',dirs_exist_ok=True)
b=k.LoadBoard(str(src/'MCA.kicad_pcb'))
sch=(src/'MCA.kicad_sch').read_text().replace('F6.7','F6.9').replace('(paper "A1")','(paper "User" 841 695)')
b.GetTitleBlock().SetRevision('F6.9')
for obj in list(b.GetDrawings()):
 if isinstance(obj,k.PCB_TEXT):
  if obj.GetText().startswith(('LITE','CLR','FULL','HYBRID','OMIT','WIDE','FIT C26')):obj.SetText("")
  else:obj.SetText(obj.GetText().replace('F6.7','F6.9'))
rows=list(csv.reader(open(src/'fit.csv')))
fp=b.FindFootprintByReference
for r in rows:
 if r[0]=='C3':r[4]='1210 X7R 25 V ±20%, verify effective capacitance'
 if r[0]=='D3':r[3]='1=RECT 2=PWR'
 if r[0]=='R9':r[3]='1=SWREF 2=DIV'
 if r[0]=='R20':r[1]='1';r[4]='1% 1206 250 mW'
fp('R20').SetValue('1')
sch=re.sub(r'("Reference" "R20".*?"Value" ")10"',r'\g<1>1"',sch).replace('global_label "VREF"(shape bidirectional)(at 430.53 400.05','global_label "SWREF"(shape bidirectional)(at 430.53 400.05')
for net in ('SWREF','READY','RECT'):b.Add(k.NETINFO_ITEM(b,net))
fp('D3').FindPadByNumber('1').SetNet(b.FindNet('RECT'))
fp('R9').FindPadByNumber('1').SetNet(b.FindNet('SWREF'))
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'F6.9/'+str(s)))
def xy(x,y):return k.VECTOR2I_MM(x,y)
def wire(x,y,a,d):
 return f'(wire(pts(xy {x} {y})(xy {a} {d}))(stroke(width 0)(type default))(uuid {uid((x,y,a,d))}))'
def label(n,x,y,right=False):
 return f'(global_label "{n}"(shape bidirectional)(at {x} {y} {0 if right else 180})(effects(font(size 1.55 1.55))(justify {"left" if right else "right"}))(uuid {uid((n,x,y))}))'
def junction(x,y):return f'(junction(at {x} {y})(diameter 0)(color 0 0 0 0)(uuid {uid((x,y))}))'
def txt(x,y,t,z=2):
 return f'(text "{t}"(at {x} {y} 0)(effects(font(size {z} {z})))(uuid {uid(t)}))'
def trace(net,*path,w=.35,layer=k.F_Cu):
 for x,y in zip(path,path[1:]):
  t=k.PCB_TRACK(b);t.SetLayer(layer);t.SetNet(b.FindNet(net));t.SetWidth(k.FromMM(w))
  t.SetStart(xy(*x));t.SetEnd(xy(*y));b.Add(t)
def via(net,x,y):
 v=k.PCB_VIA(b);v.SetPosition(xy(x,y));v.SetNet(b.FindNet(net));v.SetDrill(k.FromMM(.3));v.SetWidth(k.F_Cu,k.FromMM(.7));b.Add(v)
table=Path('fp-lib-table')
table.write_text(table.read_text().strip()[:-1]+'(lib(name "Resistor_THT")(type "KiCad")(uri "${KICAD9_FOOTPRINT_DIR}/Resistor_THT.pretty")(options "")(descr ""))(lib(name "Package_TO_SOT_SMD")(type "KiCad")(uri "${KICAD9_FOOTPRINT_DIR}/Package_TO_SOT_SMD.pretty")(options "")(descr "")))')
extra=[txt(149.86,589.28,'08    /    Automatic reference shutdown',3.15)]
def field(key,v,x,y):return f'(property "{key}" "{v}"(at {x} {y} 0)(effects(font(size 1.65 1.65))))'
def ic(name,pins):
 global sch
 s='(symbol "'+name+'" (pin_names(offset 1))(in_bom yes)(on_board yes)'+field('Reference','U',0,15)+field('Value',name,0,-15)+f'(symbol "{name}_0_1"(rectangle(start -15.24 11.43)(end 15.24 -11.43)(stroke(width 0.3)(type default))(fill(type background))))(symbol "{name}_1_1"'
 for i,(side,dy,n) in enumerate(pins,1):
  s+=f'(pin passive line(at {side*20.32} {-dy} {0 if side<0 else 180})(length 5.08)(name "{n}"(effects(font(size 1.45 1.45))))(number "{i}"(effects(font(size 1.3 1.3)))))'
 s+='))'
 lib=Path('MCA.kicad_sym')
 lib.write_text(lib.read_text().strip()[:-1]+s+')')
 sch=sch.replace('(lib_symbols ','(lib_symbols '+s.replace('symbol "'+name+'"','symbol "MCA:'+name+'"')+' ')
ic('Supervisor',[(-1,6.35,'GND'),(1,0,'~{RESET}'),(-1,-6.35,'VCC')])
ic('Select',[(-1,-6.35,'NO'),(1,6.35,'GND'),(-1,6.35,'NC'),(1,0,'COM'),(1,-6.35,'V+'),(-1,0,'IN')])
def add(ref,val,lib,sym,nets,x,y,px,py,angle,tx,ty,note):
 fid,name=lib.split(':')
 folder=Path('Local.pretty') if fid=='Local' else Path(os.environ['KICAD9_FOOTPRINT_DIR'])/(fid+'.pretty')
 f=k.FootprintLoad(str(folder),name)
 f.SetFPID(k.LIB_ID(fid,name));f.SetReference(ref);f.SetValue(val);f.SetOrientationDegrees(angle);f.SetPosition(xy(px,py))
 f.Reference().SetPosition(xy(tx,ty));f.Reference().SetTextAngleDegrees(0);f.Reference().SetTextSize(xy(.8,.8));f.Reference().SetTextThickness(k.FromMM(.13));f.Value().SetVisible(False)
 proj='ecf651c6-460e-4626-bbb9-1d2acccfdade'
 f.SetPath(k.KIID_PATH('/'+proj+'/'+uid(ref)));b.Add(f)
 links=nets.split()
 for p in f.Pads():p.SetNet(b.FindNet(links[int(p.GetNumber())-1]))
 rows.append([ref,val,lib,' '.join(f'{i}={n}' for i,n in enumerate(links,1)),note])
 offset=4.8 if sym=="Rh" else 10.16 if sym=='Test' else 15.24
 fields=field('Reference',ref,x,y-offset)+field('Value',val,x,y+offset) if sym not in ('C','R') else field('Reference',ref,x+12.7,y-2.54)+field('Value',val,x+12.7,y+2.54)
 pins=''.join(f'(pin "{i}"(uuid {uid(ref+":"+str(i))}))' for i in range(1,len(links)+1))
 extra.append(f'(symbol(lib_id "MCA:{sym}")(at {x} {y} 0)(unit 1)(in_bom yes)(on_board yes)(uuid {uid(ref)}){fields}(property "Footprint" "{lib}"(at {x} {y} 0)(effects(font(size 1 1)) hide)){pins}(instances(project "MCA"(path "/{proj}"(reference "{ref}")(unit 1)))))')
 if sym in ('C','R'):
  for sign,n in zip((-1,1),links):
   h=round(y+sign*12.7,3)
   extra.extend([wire(x,round(y+sign*7.62,3),x,h),label(n,x,h)])
 if sym=='Test':extra.extend([wire(round(x+20.32,2),y,round(x+25.4,2),y),label(nets,round(x+25.4,2),y,True)])
cap=next(r[2] for r in rows if r[0]=='C5')
tp=next(r[2] for r in rows if r[0]=='TP1')
add('U10','MAX809MEUR+T','Package_TO_SOT_SMD:SOT-23','Supervisor','0 READY PROT',203.2,629.92,108.8,111.7,0,108.8,109.2,'Active low, M threshold')
add('U11','TS5A3159DBVR','Package_TO_SOT_SMD:SOT-23-6_Handsoldering','Select','VREF 0 0 SWREF PROT READY',292.1,629.92,126.6,112.6,90,134,115.5,'DBV only')
add('C32','10000u','Capacitor_THT:CP_Radial_D16.0mm_P7.50mm','C','PROT 0',57.15,629.92,87,119.7,90,87,123,'10 V radial, positive at PROT')
add('C33','100n',cap,'C','PROT 0',111.76,629.92,112.5,111.7,90,112.5,108.4,'U10 bypass')
add('C34','100n',cap,'C','PROT 0',378.46,629.92,126.65,108.8,180,130.3,108.8,'U11 bypass')
add('TP11','PROT',tp,'Test','PROT',444.5,629.92,109,123,0,109,120.7,'Protected reservoir')
add('TP12','READY',tp,'Test','READY',525.78,629.92,112.6,123.35,0,115.9,124.4,'High enables reference')
add('R34','1','Resistor_THT:R_Axial_DIN0411_L9.9mm_D3.6mm_P12.70mm_Horizontal','Rh','RECT PROT',88.9,309.88,132.75,123,180,125.65,120.55,'Vishay AC01 1 W axial wirewound ±5%')
add('R35','100k',next(r[2] for r in rows if r[0]=='R3'),'R','READY 0',596.9,629.92,115.75,120.6,0,116,122.55,'READY pull-down 1%')
sch=sch.replace('43.18 295.91','43.18 290.83').replace('(xy 74.93 309.88)(xy 102.87 309.88)','(xy 74.93 309.88)(xy 81.28 309.88)').replace('74.93 300.99','100.33 300.99').replace('xy 74.93 309.88)(xy 100.33','xy 100.33 309.88)(xy 100.33').replace('junction(at 74.93 309.88','junction(at 100.33 309.88')
extra.extend([wire(96.52,309.88,100.33,309.88),wire(100.33,309.88,102.87,309.88),wire(74.93,309.88,74.93,300.99),label('RECT',74.93,300.99),junction(74.93,309.88)])
extra.extend([txt(51,626,'+',2.75),wire(223.52,629.92,245.11,629.92),wire(245.11,629.92,271.78,629.92),wire(245.11,629.92,245.11,619.76),label('READY',245.11,619.76,True),junction(245.11,629.92),txt(235,663,'READY low grounds the R9 feed. Leave the Pico disconnected during power tests.'),txt(477,663,'C32 positive to PROT    /    Current-limited 5 V input')])
for x,y,n,d in [(182.88,623.57,'PROT',-1),(182.88,636.27,'0',-1),(271.78,623.57,'VREF',-1),(271.78,636.27,'0',-1),(312.42,623.57,'PROT',1),(312.42,629.92,'SWREF',1),(312.42,636.27,'0',1)]:
 a=round(x+d*5.08,2);extra.extend([wire(x,y,a,y),label(n,a,y,d>0)])
Path('MCA.kicad_sch').write_text(sch.rstrip()[:-1]+'\n'+'\n'.join(extra)+'\n)')
fp("R24").SetPosition(xy(74.5,115));fp("TP2").SetPosition(xy(97.2,118))
reroute={(125.6,93.6):((131.95,94.6),(131.95,93.4)),(130.,93.6):((131.95,93.4),(132.55,92.8)),(124.4,94.8):((132.55,92.8),(132.55,91))}
for t in list(b.GetTracks()):
 pt=k.ToMM(t.GetStart())
 if t.GetNetname()=='VREF' and pt in reroute:
  start,end=reroute[pt]
  t.SetNet(b.FindNet('SWREF'));t.SetWidth(k.FromMM(.25));t.SetStart(xy(*start));t.SetEnd(xy(*end))
 if t.GetNetname()=='PROT' and pt==(123.8,118.):t.SetNet(b.FindNet('RECT'));t.SetStart(xy(126,118));t.SetEnd(xy(128,118));t.SetWidth(k.FromMM(.8))
 if t.GetNetname()=='PROT' and pt==(122.4,119.4):t.SetStart(xy(119.3,119.9));t.SetEnd(xy(119.3,120.1))
 if t.GetNetname()=='PROT' and pt==(119.8,119.4):t.SetEnd(xy(119.3,119.9))
 if t.GetNetname()=='CS1' and pt==(125.8,108.8):t.SetStart(xy(126.9,108.8))
 if t.GetNetname()=='CS1' and pt==(129.6,112.6):t.SetEnd(xy(126.9,108.8))
 if t.GetNetname()=='RAW' and pt==(79.,115.4):t.SetLayer(k.B_Cu);t.SetStart(xy(77.8,115.4))
 if t.GetNetname()=='RAW' and pt==(78.6,115.):t.SetStart(xy(77.4,115));t.SetEnd(xy(77.8,115.4))
 if t.GetNetname()=='DUMP' and pt==(75.4,115.):t.SetStart(xy(72.95,115))
fp('U9').Reference().SetPosition(xy(116.3,108.7))
trace('RAW',(76.05,115),(77.4,115))
trace('PROT',(87,119.7),(92.3,125),(114,125),(118.4,120.6),(118.4,118.9),w=.75,layer=k.B_Cu)
via('PROT',118.4,118.9)
trace('PROT',(118.4,118.9),(118.4,118))
via('RAW',77.8,115.4);via('RAW',101.2,115.4)
trace('RECT',(128,118),(132.75,122.75),(132.75,123),w=.8)
trace('PROT',(120.05,123),(119.3,120.1),w=.75)
via('PROT',119.8,119.4)
trace('PROT',(118.4,118.9),(119.3,118.9),(119.8,119.4),layer=k.B_Cu,w=.75)
trace('PROT',(109,123),(109,125),layer=k.B_Cu,w=.6)
trace('READY',(114.2,120.6),(114.2,121.8),(112.6,123.35))
trace('0',(117.3,120.6),(116,118))
trace('PROT',(109.7375,111.7),(110.94,111.7),(112.5,113.26))
trace('0',(112.5,110.14),(113.8,110.14));via('0',113.8,110.14)
trace('0',(107.86,110.75),(106.55,110.75));via('0',106.55,110.75)
trace('READY',(107.86,112.65),(107.86,114.1));via('READY',107.86,114.1)
trace('READY',(107.86,114.1),(113,119.24),(112.6,123.35),layer=k.B_Cu)
trace('PROT',(112.5,113.26),(114,113.26));via('PROT',114,113.26)
trace('PROT',(114,113.26),(118.4,117.66),(118.4,118.9),layer=k.B_Cu)
trace('VREF',(119.54,112.5),(119.54,114.6),(120.44,115.5),(124.1,115.5),(125.65,113.95))
trace('0',(126.6,113.95),(127.55,113.95),(128.9,113.95));via('0',128.9,113.95)
trace('PROT',(126.6,111.25),(126.6,110.4),(128.2,108.8))
trace('0',(125.09,108.8),(123.95,109.94))
via('0',123.95,109.94);trace('PROT',(126.6,110.4),(126.6,109.8));via('PROT',126.6,109.8)
trace('PROT',(126.6,109.8),(126.6,113.7),(119.3,121),(120.05,123),layer=k.B_Cu)
trace('READY',(125.65,111.25),(124.2,111.25));via('READY',124.2,111.25)
trace('READY',(124.2,111.25),(113.6,111.25),(110.75,114.1),(107.86,114.1),layer=k.B_Cu)
trace('SWREF',(127.55,111.25),(128.9,111.25),(130.2,109.95),(130.2,97.51),(131.41,96.3),(131.41,95.65),(131.95,95.11),(131.95,94.6),w=.25)
k.ZONE_FILLER(b).Fill(b.Zones())
k.SaveBoard('MCA.kicad_pcb',b)
with open('fit.csv','w') as f:csv.writer(f).writerows(rows)
afe=False
rev='F6.9'
changes=['J7']+['TP'+str(i) for i in range(1,13)]
Path('fab').mkdir(exist_ok=True)
def cli(*args):
    subprocess.run(['kicad-cli',*args],check=True)
cli('pcb','drc','--schematic-parity','--all-track-errors','--exit-code-violations','-o','drc.txt','MCA.kicad_pcb')
cli('sch','erc','--exit-code-violations','-o','erc.txt','MCA.kicad_sch')
cli('sch','export','pdf','-o','MCA.pdf','MCA.kicad_sch')
layers='F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,Edge.Cuts'+(',B.Silkscreen' if afe else '')
cli('pcb','export','gerbers','--no-protel-ext','--layers',layers,'-o','fab/','MCA.kicad_pcb')
cli('pcb','export','drill','--excellon-separate-th','--excellon-units','mm','-o','fab/','MCA.kicad_pcb')
tools={}
drills={}
for line in Path('fab/MCA-PTH.drl').read_text().splitlines():
    if line.startswith('T') and 'C' in line:
        tool,size=line.split('C')
        tools[tool]=float(size)
    elif line.startswith('T'):size=tools[line]
    elif line.startswith('X'):
        x,y=map(float,line[1:].split('Y'))
        drills[x,-y]=size
for ref in changes:
    if ref.startswith('TP') or ref=='J7':
        for p in b.FindFootprintByReference(ref).Pads():
            wanted=1.02 if ref.startswith('TP') else (1.37 if p.GetNumber()=='1' else 1.91)
            assert drills[tuple(round(v,3) for v in k.ToMM(p.GetPosition()))]==wanted
files=sorted(p for p in Path('fab').iterdir() if p.suffix in ('.gbr','.drl'))
assert len(files)==(11 if afe else 10)
with zipfile.ZipFile(rev+'-candidate.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in files:z.write(p,p.name)
Path('connectivity.py').write_text((src/'connectivity.py').read_text().replace('F6.7','F6.9'))
subprocess.run(['/usr/bin/python3','connectivity.py'],stdout=open('connectivity.txt','w'),check=True)
