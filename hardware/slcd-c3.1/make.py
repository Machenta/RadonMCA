"""Rebuild C3.1 with KiCad 9 and its system Python."""
from pathlib import Path
import uuid,subprocess,os,pcbnew as k
from xml.etree import ElementTree as ET
os.chdir(Path(__file__).parent)
def uid(s):return str(uuid.uuid5(uuid.NAMESPACE_URL,'slcd-c3.1/'+s))
def fx(h):return f'(effects(font(size {h} {h})))'
def prop(key,value,x,y,hide=False):return f'(property "{key}" "{value}" (at {x} {y} 0)(effects(font(size 1.4 1.4)) {"hide" if hide else ""}))'
root=uid('root')
lib=body=''
def note(x,y,text,h=2):return f'(text "{text}"(at {x} {y} 0){fx(h)}(uuid {uid(text)}))'
body+=note(148,27,'SLCD-61N5    /    Passive photodiode carrier    C3.1',3.3)+note(148,42,'DIE LEADS                                         REAR CONNECTOR',2.2)
parts=[('X1','Wire','Anode wire',76.2,76.2,7.37,3.3),('X2','Rear','Cathode wire',76.2,101.6,20.5,12),('J1','PH','B2B-PH-K',213.36,88.9,11,20.5)]
for ref,name,val,x,y,px,py in parts:
 j=name=='PH'
 pins=[('A',12.7),('K',-12.7)] if j else [('A' if name=='Wire' else 'K',0)]
 h=17.78 if j else 5.08
 lib+=f'''(symbol "{name}"(pin_names(offset 1))(in_bom yes)(on_board yes)
 {prop('Reference',ref[0],0,h+3)}{prop('Value',name,0,-h-3)}
 (symbol "{name}_0_1"(rectangle(start -7.62 {h})(end 7.62 {-h})(stroke(width 0.3)(type default))(fill(type background))))
 (symbol "{name}_1_1"'''
 body+=f'''(symbol(lib_id "Head:{name}")(at {x} {y} 0)(unit 1)(in_bom yes)(on_board yes)(uuid {uid(ref)})
 {prop("Reference",ref,x,y-h-3)}{prop("Value",val,x,y+h+3)}{prop("Footprint","Local:"+name,x,y,True)}'''
 for i,(label,dy) in enumerate(pins,1):
  lib+=f'(pin passive line(at {-12.7 if j else 12.7} {dy} {0 if j else 180})(length 5.08)(name "{label}" {fx(1.3)})(number "{i}" {fx(1.2)}))'
  body+=f'(pin "{i}"(uuid {uid(ref+label)}))'
 lib+='))'
 body+=f'(instances(project "Carrier"(path "/{root}"(reference "{ref}")(unit 1)))))'
for y,net,end in [(76.2,'ANODE','J6.1   ANODE'),(101.6,'BIAS','J6.2   CATHODE')]:
 body+=f'(wire(pts(xy 88.9 {y})(xy 200.66 {y}))(stroke(width 0)(type default))(uuid {uid(net)}))'
 body+=f'(label "{net}"(at 137.16 {y} 0)(effects(font(size 1.6 1.6))(justify left bottom))(uuid {uid(end)}))'+note(247,y,end,1.65)
body+=note(148,132,'A18 J6    /    Straight 1 to 1 and 2 to 2    /    Neither pin is ground')+note(148,145,'X1 fine wire to top strip   •   X2 rear wire through cutout   •   Swap complete carrier')+note(148,158,'Low voltage only. Disconnect power and discharge bias before handling.')
Path('Head.kicad_sym').write_text('(kicad_symbol_lib(version 20231120)(generator "kicad_symbol_editor")'+lib+')')
for _,name,*rest in parts:lib=lib.replace('(symbol "'+name+'"','(symbol "Head:'+name+'"')
Path('Carrier.kicad_sch').write_text(f'(kicad_sch(version 20231120)(generator "eeschema")(uuid {root})(paper "A4")(title_block(title "SLCD-61N5 carrier")(rev "C3.1"))(lib_symbols {lib})'+body+'(sheet_instances(path "/"(page "1"))))')
def cli(cmd):subprocess.run(['kicad-cli']+cmd.split(),check=True)
cli('sch export pdf -o Carrier.pdf Carrier.kicad_sch')
cli('sch export netlist --format kicadxml -o Carrier.xml Carrier.kicad_sch')
netmap={(p.get('ref'),p.get('pin')):n.get('name').lstrip('/') for n in ET.parse('Carrier.xml').findall('nets/net') for p in n.findall('node')}
assert netmap=={('J1','1'):'ANODE',('X1','1'):'ANODE',('J1','2'):'BIAS',('X2','1'):'BIAS'},netmap
for name,size in [('Rear','2 1.8'),('Wire','1.6 1.8'),('M2',None)]:
 pad=f'(pad "1" smd rect(at 0 0)(size {size})(solder_mask_margin 0.05)(layers "F.Cu" "F.Mask"))' if size else '(pad "" np_thru_hole circle(at 0 0)(size 2.3 2.3)(drill 2.3)(layers "*.Cu" "*.Mask"))'
 Path('Local.pretty/'+name+'.kicad_mod').write_text(f'''(footprint "{name}" (version 20240108)(generator pcbnew)(layer "F.Cu")
 (property "Reference" "X" (at 0 -2.35)(layer "F.SilkS"){fx(.8)})
 (property "Value" "{name}" (at 0 0)(layer "F.Fab"){fx(.8)})
 (attr {'smd' if size else 'through_hole'}) {pad})''')
cli('sch erc --exit-code-violations -o erc.txt Carrier.kicad_sch')
b=k.BOARD();b.SetCopperLayerCount(2);b.GetTitleBlock().SetTitle('SLCD-61N5 carrier');b.GetTitleBlock().SetRevision('C3.1')
def pt(x,y):return k.VECTOR2I_MM(80+x,80+y)
nets={}
for net in ('ANODE','BIAS'):
 nets[net]=k.NETINFO_ITEM(b,'/'+net);b.Add(nets[net])
for i,(x,y) in enumerate([(3,3),(21,3),(3,21),(21,21)],1):parts.append(('H'+str(i),'M2','M2',0,0,x,y))
for ref,name,val,_,_,x,y in parts:
 f=k.FootprintLoad('Local.pretty',name);f.SetFPID(k.LIB_ID('Local',name));f.SetReference(ref);f.SetValue(val);f.SetPosition(pt(x,y));f.Value().SetVisible(False);f.Reference().SetVisible(False)
 b.Add(f)
 if name in ('PH','Rear'):f.Flip(pt(x,y),True)
 if name=='M2':f.SetAttributes(f.GetAttributes()|k.FP_BOARD_ONLY);f.SetExcludedFromBOM(True)
 else:
  path=k.KIID_PATH();path.append(k.KIID(uid(ref)));f.SetPath(path)
 if name!='M2':
  for p in f.Pads():
   p.SetNet(nets[netmap[ref,p.GetNumber()]])
   if name=='PH':assert p.GetPosition()==pt(9+2*int(p.GetNumber()),20.5),p.GetPosition()
for n,points in [('ANODE',[(7.37,3.3),(6.4,3.3),(5.5,4.2),(5.5,17),(9,20.5),(11,20.5)]),('BIAS',[(20.5,12),(20.5,15),(15,20.5),(13,20.5)])]:
 for a,c in zip(points,points[1:]):
  t=k.PCB_TRACK(b);t.SetLayer(k.F_Cu if n=="ANODE" else k.B_Cu);t.SetStart(pt(*a));t.SetEnd(pt(*c));t.SetWidth(k.FromMM(.25));t.SetNet(nets[n]);b.Add(t)
def rect(x,y,u,v,layer):
 for a,c in zip([(x,y),(u,y),(u,v),(x,v)],[(u,y),(u,v),(x,v),(x,y)]):
  t=k.PCB_SHAPE(b);t.SetLayer(layer);t.SetShape(k.SHAPE_T_SEGMENT);t.SetStart(pt(*a));t.SetEnd(pt(*c));t.SetWidth(k.FromMM(.12));b.Add(t)
rect(0,0,24,24,k.Edge_Cuts);rect(6.88,6.88,17.12,17.12,k.F_Fab);rect(7.18,7.3,7.56,16.7,k.F_Fab)
# 7 mm internal route, radius 1 mm.
for i in range(4):
 def rot(x,y):
  for _ in range(i):x,y=-y,x
  return pt(12+x,12+y)
 t=k.PCB_SHAPE(b);t.SetLayer(k.Edge_Cuts);t.SetShape(k.SHAPE_T_SEGMENT);t.SetStart(rot(-2.5,-3.5));t.SetEnd(rot(2.5,-3.5));t.SetWidth(k.FromMM(.12));b.Add(t)
 t=k.PCB_SHAPE(b);t.SetLayer(k.Edge_Cuts);t.SetShape(k.SHAPE_T_ARC);t.SetArcGeometry(rot(2.5,-3.5),rot(3.207107,-3.207107),rot(3.5,-2.5));t.SetWidth(k.FromMM(.12));b.Add(t)
rect(6.97,4.85,7.77,5.65,k.F_Fab)
rect(15.85,11.6,16.65,12.4,k.B_Fab)
rect(17.2,11.6,18,12.4,k.B_Fab)
for x,sx in [(6.48,-1),(17.52,1)]:
 for y,sy in [(6.48,-1),(17.52,1)]:
  for dx,dy in [(-sx,0),(0,-sy)]:
   if x<10 and y<10 and dx:continue
   t=k.PCB_SHAPE(b);t.SetLayer(k.F_SilkS);t.SetShape(k.SHAPE_T_SEGMENT);t.SetStart(pt(x,y));t.SetEnd(pt(x+dx,y+dy));t.SetWidth(k.FromMM(.16));b.Add(t)
for x,y,s in [(14.4,2,'SLCD-61N5'),(14.4,4,'C3.1  NO HV'),(7.37,1.15,'X1 A'),(20.5,9,'X2 K'),(9,22.6,'1 A'),(15,22.6,'2 K')]:
 rear=s=='X2 K'
 t=k.PCB_TEXT(b);t.SetText(s);t.SetLayer(k.B_SilkS if rear else k.F_SilkS);t.SetMirrored(rear);t.SetPosition(pt(x,y));t.SetTextSize(k.VECTOR2I_MM(1,1));t.SetTextThickness(k.FromMM(.16));b.Add(t)
# Registration ticks beside the wire stakes, outside adhesive footprint
for x,y,layer in [(8.35,5.25,k.F_SilkS),(16.25,10.95,k.B_SilkS),(17.6,10.95,k.B_SilkS)]:
 t=k.PCB_SHAPE(b);t.SetLayer(layer);t.SetShape(k.SHAPE_T_SEGMENT);t.SetStart(pt(x,y));t.SetEnd(pt(x+.65,y) if layer==k.F_SilkS else pt(x,y-.65));t.SetWidth(k.FromMM(.18));b.Add(t)
k.SaveBoard('Carrier.kicad_pcb',b)
import json
pro=Path('Carrier.kicad_pro')
cfg=json.loads(pro.read_text())
cfg['board']['design_settings']['rules'].update(min_clearance=.2,min_track_width=.2,min_silk_clearance=.15,min_text_height=1,min_text_thickness=.15)
pro.write_text(json.dumps(cfg,indent=2))
pcb=Path('Carrier.kicad_pcb')
pcb.write_text(pcb.read_text().replace('(setup','(setup\n'+Path('stackup.inc').read_text(),1))
cli('pcb drc --exit-code-violations --schematic-parity -o drc.txt Carrier.kicad_pcb')
cli('pcb export pdf --layers F.Silkscreen,F.Fab,F.Cu,Edge.Cuts -o fit.pdf Carrier.kicad_pcb')
cli('pcb export pdf --mirror --layers B.Silkscreen,B.Fab,B.Cu,Edge.Cuts -o rear.pdf Carrier.kicad_pcb')
cli('pcb export gerbers --no-protel-ext --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts -o fab/ Carrier.kicad_pcb')
cli('pcb export drill --excellon-separate-th -o fab/ Carrier.kicad_pcb')
