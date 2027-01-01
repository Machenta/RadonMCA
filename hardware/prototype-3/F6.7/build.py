import os,re,csv,shutil,uuid,subprocess,zipfile
from pathlib import Path
import pcbnew as k
root=Path(__file__).resolve().parent
os.chdir(root)
src=root.parent/'F6.6'
for name in ['MCA.kicad_pro','MCA.kicad_sym','sym-lib-table','fp-lib-table','STP_WR-BNC_60712002241502.stp']:
 shutil.copy(src/name,name)
shutil.copytree(src/'Local.pretty','Local.pretty',dirs_exist_ok=True)
b=k.LoadBoard(str(src/'MCA.kicad_pcb'))
sch=(src/'MCA.kicad_sch').read_text().replace('F6.6','F6.7')
b.GetTitleBlock().SetRevision('F6.7')
for obj in b.GetDrawings():
 if isinstance(obj,k.PCB_TEXT):obj.SetText(obj.GetText().replace('F6.6','F6.7'))
rows=list(csv.reader(open(src/'fit.csv')))
fp=b.FindFootprintByReference
for row in rows:
 ref=row[0]
 if ref in ['U3','U4','C8','C9','C14','C15','C19','C20','R12','R15']:
  v,n={'U':('OPA2320AIDR','SOIC-8 dual'),'C':('100u','1210 10 V X5R. Verify effective bank at 1.65 V'),'R':('0.033','33 milliohm 1% 1206')}[ref[0]]
  sch,count=re.subn(r'(\(property "Reference" "'+ref+r'".*?\(property "Value" ")[^"]+',r'\g<1>'+v,sch)
  assert count==1
  row[1],row[-1]=v,n
  fp(ref).SetValue(v)
 if ref=='U6':row[3]=row[3].replace('5=NC','5=NR')
sch=re.sub(r'^\(no_connect\(at 374.65 355.6\).*\n','',sch,flags=re.M)
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'F6.7/'+str(s)))
def wire(x,y,a,d):
 return f'(wire(pts(xy {x} {y})(xy {a} {d}))(stroke(width 0)(type default))(uuid {uid((x,y,a,d))}))'
def label(n,x,y):
 return f'(global_label "{n}"(shape bidirectional)(at {x} {y} 180)(effects(font(size 1.55 1.55))(justify right))(uuid {uid((n,x,y))}))'
def junction(x,y):return f'(junction(at {x} {y})(diameter 0)(color 0 0 0 0)(uuid {uid((x,y))}))'
extra=[wire(374.65,355.6,381,355.6),label('NR',381,355.6).replace('355.6 180','355.6 0').replace('justify right','justify left')]
nr=k.NETINFO_ITEM(b,'NR')
b.Add(nr)
u=fp('U6').FindPadByNumber('5')
old=u.GetNet()
u.SetNet(nr)
b.Remove(old)
def xy(x,y):return k.VECTOR2I_MM(x,y)
def trace(net,*path):
 for x,y in zip(path,path[1:]):
  t=k.PCB_TRACK(b);t.SetLayer(k.F_Cu);t.SetNet(b.FindNet(net));t.SetWidth(k.FromMM(.35))
  t.SetStart(xy(*x));t.SetEnd(xy(*y));b.Add(t)
def via(x,y):
 v=k.PCB_VIA(b);v.SetPosition(xy(x,y));v.SetNet(b.FindNet('0'));v.SetDrill(k.FromMM(.3));v.SetWidth(k.F_Cu,k.FromMM(.7));b.Add(v)
def add(ref,net,x,y,px,py,angle,tx,ty,gx,gy):
 val='1u' if ref in ['C28','C29'] else '100u'
 s=next(l for l in sch.splitlines() if l.startswith('(symbol(lib') and '"Reference" "C24"' in l)
 s=re.sub(r'\(at ([-.\d]+) ([-.\d]+) ',lambda m:'(at %g %g '%(float(m[1])+x-49.53,float(m[2])+y-397.51),s)
 s=re.sub(r'\(uuid ([\w-]+)\)',lambda m:'(uuid '+uid(ref+m[1])+')',s)
 s=s.replace('"C24"','"'+ref+'"').replace('"1u"','"'+val+'"')
 extra.extend([s,wire(x,round(y-7.62,3),x,round(y-12.7,3)),wire(x,round(y+7.62,3),x,round(y+12.7,3))])
 if net!='MID2':extra.extend([label(net,x,round(y-12.7,3)),label('0',x,round(y+12.7,3))])
 else:
  for h in (179.07,204.47):
   a=round(x-22.86,2)
   extra.extend([wire(a,h,x,h),junction(a,h)])
 f=fp('C24').Duplicate()
 f.SetReference(ref);f.SetValue(val);f.SetOrientationDegrees(angle);f.SetPosition(xy(px,py))
 f.Reference().SetPosition(xy(tx,ty))
 f.SetPath(k.KIID_PATH('/'+re.search(r'path "/([\w-]+)',s)[1]+'/'+re.search(r'uuid ([\w-]+)',s)[1]))
 b.Add(f)
 for p in f.Pads():p.SetNet(b.FindNet(net if p.GetNumber()=='1' else '0'))
 trace('0',k.ToMM(f.FindPadByNumber('2').GetPosition()),(gx,gy));via(gx,gy)
 rows.append([ref,val,rows[[r[0] for r in rows].index('C24')][2],'1='+net+' 2=0','1210 X7R 25 V' if val=='1u' else '1210 X5R 10 V'])
add('C28','NR',407.67,360.68,120.9,106.55,0,115.5,107.55,122.46,108.1)
add('C29','VREF',303.53,415.29,122.84,95.3,180,122.84,92.98,119.9,95.3)
add('C30','MID2',670.56,191.77,101,94.5,0,101,92.55,104.4,94.5)
add('C31','MID2',693.42,191.77,101,99,0,101,97.05,104,99)
fp('U9').SetPosition(xy(117,112.5))
fp('U9').Reference().SetPosition(xy(114.1,111))
trace('VREF',(119.6,110),(119.6,112.5))
for t in list(b.GetTracks()):
 if t.GetNetname()=='VREF' and k.ToMM(t.GetStart())==(119.,109.4):
  b.Remove(t);trace('VREF',(119,109.4),(117.8,108.2),(117.8,104.6),(119,103.4))
trace('NR',(120.47,103.905),(120.47,104.6),(119.34,105.73),(119.34,106.55))
trace('MID2',(102.4,90),(99.44,92.96),(99.44,94.5),(99.44,99))
sch=sch.rstrip()[:-1]+'\n'+'\n'.join(extra)+'\n)\n'
Path('MCA.kicad_sch').write_text(sch)
# Replace the long MID detour around U4 with one broad feed below the VDD plane.
for t in list(b.GetTracks()):
 if t.GetNetname()=='MID' and k.ToMM(t.GetStart()) in [(106.8,66.),(106.,65.2),(106.,63.6),(103.6,61.2),(103.4,61.2),(101.,58.8),(94.2,58.8),(93.4,59.6),(93.4,62.)]:
  b.Remove(t)
v=k.PCB_VIA(b);v.SetPosition(xy(87.4,70));v.SetNet(b.FindNet('MID'));v.SetDrill(k.FromMM(.3));v.SetWidth(k.F_Cu,k.FromMM(.7));b.Add(v)
path=[(114,74.6),(112.1,72.7),(99,72.7),(96.3,70),(87.4,70)]
for a,z in zip(path,path[1:]):
 t=k.PCB_TRACK(b);t.SetLayer(k.B_Cu);t.SetNet(b.FindNet('MID'));t.SetWidth(k.FromMM(1.6))
 t.SetStart(xy(*a));t.SetEnd(xy(*z));b.Add(t)
k.ZONE_FILLER(b).Fill(b.Zones())
k.SaveBoard('MCA.kicad_pcb',b)
with open('fit.csv','w') as f:csv.writer(f).writerows(rows)
afe=False
rev='F6.7'
changes=['J7']+['TP'+str(i) for i in range(1,10)]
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
Path('connectivity.py').write_text((src/'connectivity.py').read_text().replace('F6.6','F6.7'))
subprocess.run(['/usr/bin/python3','connectivity.py'],stdout=open('connectivity.txt','w'),check=True)
