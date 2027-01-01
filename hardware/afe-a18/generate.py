"""Generate the single-sheet A18 circuit and check every physical pin."""
from pathlib import Path
import csv,os,re,subprocess,uuid
from xml.etree import ElementTree as ET
os.chdir(Path(__file__).parent)
def uid(key):return str(uuid.uuid5(uuid.NAMESPACE_URL,'afe-a18/'+key))
def mm(x):return round(x*1.27,4)
def pt(x,y):return f'{mm(x)} {mm(y)}'
def fx(n=1.9,j=''):return f'(effects(font(size {n} {n})){j})'
def prop(k,v,x,y):return f'(property "{k}" "{v}"(at {pt(x,y)} 0){fx()})'
import parts
bom={r['Ref']:r for r in csv.DictReader(open('bom.csv'))}
def nets(r):return [a.split('=')[1] for a in bom[r]['Physical pins'].split()]
root='ecf651c6-460e-4626-bbb9-1d2acccfdade'
lib=Path('passives.libsrc').read_text()
reverse=lib[lib.index('(symbol "Rh"'):].split('(symbol "C"')[0].replace('"Rh','"Reverseh')
lib+=reverse.replace('(number "1"','(number "X"').replace('(number "2"','(number "1"').replace('(number "X"','(number "2"')
pins={}
def chip(key,left,right,h=12,amp=False):
 global lib
 pins[key]={}
 def xy(x,y):return f'(xy {pt(x,y)})'
 stroke='(stroke(width 0.3)(type default))(fill(type background))'
 body=f'(rectangle(start -15.24 {mm(h)})(end 15.24 -{mm(h)}){stroke})'
 if amp:
  body=''.join('(polyline(pts'+''.join(xy(x,y+a) for x,y in [(-12,8),(-12,-8),(12,0),(-12,8)])+')'+stroke+')' for a in (12,-12))
 pintext=''
 for side,group in [(-1,left),(1,right)]:
  for i,y,name in group:
   pins[key][i]=(16*side,y)
   pintext+=f'(pin passive line(at {pt(16*side,-y)} {0 if side<0 else 180})(length 5.08)(name "{name}" {fx(1.45)})(number "{i}" {fx(1.3)}))'
 lib+=f'(symbol "{key}" (pin_names(offset 1))(in_bom yes)(on_board yes)'+prop('Reference',key[0],0,h+3)+prop('Value',key,0,h+6)+f'(symbol "{key}_0_1" {body})(symbol "{key}_1_1" {pintext}))'
chip('Detector',[(2,-4,'K')],[(1,4,'A')],9)
chip('Power',[(3,-4,'IN'),(2,4,'GND')],[(1,-4,'OUT')],8)
chip('Shunt',[(3,-6,'REF'),(2,6,'A')],[(1,-6,'K')],10)
chip('Selector',[(1,-6,'INT'),(3,6,'EXT')],[(2,0,'RAW')],10)
chip('In',[],[(1,0,'LINE'),(2,6,'GND')],9)
chip('Charge',[(1,-5,'GND'),(3,5,'GND')],[(2,0,'IN')],9)
chip('Out',[(1,0,'LINE'),(2,6,'GND')],[],9)
# Real, independently movable amplifier units plus a separate power unit.
lib+='(symbol "Op" (pin_names(offset 1))(in_bom yes)(on_board yes)'+prop('Reference','U',0,10)+prop('Value','Op',0,-10)
for unit,group in enumerate([[(2,-16,-4,'−'),(3,-16,4,'+'),(1,16,0,'~')],
                             [(5,-16,-4,'+'),(6,-16,4,'−'),(7,16,0,'~')],
                             [(8,-16,0,'V+'),(4,16,0,'V−')]],1):
 pins['Op'+str(unit)]={i:(a,b) for i,a,b,_ in group}
 shape='(polyline(pts(xy -15.24 10.16)(xy -15.24 -10.16)(xy 15.24 0)(xy -15.24 10.16))' if unit!=3 else '(rectangle(start -15.24 5.08)(end 15.24 -5.08)'
 lib+=f'(symbol "Op_{unit}_1"{shape}(stroke(width 0.3)(type default))(fill(type background)))'
 for i,a,b,s in group:
  lib+=f'(pin passive line(at {pt(a,-b)} {0 if a<0 else 180})(length 5.08)(name "{s}" {fx(1.5)})(number "{i}" {fx(1.3)}))'
 lib+=')'
lib+=')'
pins['Probe']={1:(0,4)}
lib+='(symbol "Probe" (pin_names hide)(pin_numbers hide)(in_bom yes)(on_board yes)'+prop('Reference','TP',0,4)+prop('Value','Probe',0,7)+'(symbol "Probe_1_1"(circle(center 0 0)(radius 1.27)(stroke(width 0.3)(type default))(fill(type none)))(pin passive line(at 0 -5.08 90)(length 3.81)(name "~" '+fx()+')(number "1" '+fx()+'))))'
Path('MCA.kicad_sym').write_text('(kicad_symbol_lib(version 20231120)(generator "kicad_symbol_editor")'+lib+')')
embedded=re.sub(r'\(symbol "([^"]+)"\s',lambda m:'(symbol "MCA:'+m[1]+'" ' if not re.search(r'_\d_\d$',m[1]) else m[0],lib)
page=1;items=[];terms={};used=set();placed=set();segments=[];tags={}
def text(x,y,s,n=1.85):
 items.append(f'(text "{s}"(at {pt(x,y)} 0){fx(n)}(uuid {uid(str(page)+s+str(x))}))')

def part(r,k,x,y):
 row=bom[r];value=row['Value'];unit=int(k[-1]) if k.startswith('Op') else 1
 placed.add(r)
 if k in pins:coords=pins[k]
 elif k=='Reverseh':coords={2:(-6,0),1:(6,0)}
 elif k.endswith('h'):coords={1:(-6,0),2:(6,0)}
 else:coords={1:(0,-6),2:(0,6)}
 key="Op" if unit!=1 or k=="Op1" else k
 ident=r if unit==1 else r+str(unit)
 p=f'(symbol(lib_id "MCA:{key}")(at {pt(x,y)} 0)(unit {unit})(in_bom yes)(on_board yes)(dnp {"yes" if r.startswith("JP") or r in parts.options or r in parts.ac_parts else "no"})(uuid {uid(ident)}))'[:-1]
 if k=='Probe':p+=prop('Reference',r,x,y-4)+prop('Value',value,x,y-7)
 elif k in pins:
  height=8 if k.startswith('Op') else 10
  p+=prop('Reference',r,x,y-height-3)+prop('Value',value,x,y+height+3)
 elif k.endswith('h'):p+=prop('Reference',r,x,y-4)+prop('Value',value,x,y+4)
 elif r in ('C15','C20','R18'):p+=prop('Reference',r,x-6,y-1.6)+prop('Value',value,x-6,y+1.6)
 else:p+=prop('Reference',r,x+7,y-1.6)+prop('Value',value,x+7,y+1.6)
 p+=f'(property "Footprint" "{row["KiCad footprint"]}"(at {pt(x,y)} 0)(effects(font(size 1 1)) hide))'
 for i,(dx,dy) in coords.items():
  p+=f'(pin "{i}"(uuid {uid(r+":"+str(i))}))'
  terms[r,i]=(x+dx,y+dy,dx,dy,nets(r)[i-1])
 items.append(p+f'(instances(project "MCA"(path "/{root}"(reference "{r}")(unit {unit})))))')
def h(r,x,y):part(r,('R' if r.startswith('JP') else r[0])+'h',x,y)
def v(r,x,y):part(r,'Clamp' if r[0]=='D' else r[0],x,y)
def wire(*points):
 for a,b in zip(points,points[1:]):
  if a==b:continue
  assert a[0]==b[0] or a[1]==b[1]
  items.append(f'(wire(pts(xy {pt(*a)})(xy {pt(*b)}))(stroke(width 0)(type default))(uuid {uid(str(page)+str((a,b)))}))')
def dot(x,y):
 items.append(f'(junction(at {pt(x,y)})(diameter 0)(color 0 0 0 0)(uuid {uid(str(page)+str((x,y)))}))')
def label(s,x,y,right=False):
 items.append(f'(global_label "{s}"(shape bidirectional)(at {pt(x,y)} {0 if right else 180}){fx(1.55,"(justify "+("left" if right else "right")+")")}(uuid {uid(str(page)+s+str((x,y)))}))')
def join(s,*points):
 coords=[]
 for p in points:
  if isinstance(p,str):
   r,i=p.split('.');k=(r,int(i));x,y,_,_,net=terms[k];assert net==s,(p,s,net)
   used.add(k);coords.append((x,y))
  else:coords.append(p)
 for a,b in zip(coords,coords[1:]):
  if a!=b:segments.append((s,a,b))
def tag(s,x,y,right=True):
 assert s in ('VIN','VDD','0') or s not in tags.values(),s
 tags[x,y]=s
 label(s,x,y,right)
def probe(i,x,y):
 part('TP'+str(i),'Probe',x,y)
def branch(s,x,y,dy,right=True):
 join(s,(x,y),(x,y+dy));tag(s,x,y+dy,right)
def ground(pin):
 r,i=pin.split('.');x,y,*_=terms[r,int(i)]
 join('0',pin,(x,y+5));tag('0',x,y+5)
def parallel(s,t,x1,x2,y,x,refs,pitch=15):
 for i,ref in enumerate(refs):
  yy=y-pitch*i
  h(ref,x,yy);join(s,(x1,yy),ref+'.1');join(t,ref+'.2',(x2,yy))
def title(x,y,s):text(x,y,s,2.7)
text(233,19,'AFE A18     /     Photodiode charge amplifier and pulse shaper',4)
title(72,32,'01     Detector and calibration')
title(167,32,'02     Charge conversion')
title(226,32,'03     Pole-zero compensation')
title(282,32,'04     Active shaper')
title(371,32,'05     Filter and output driver')
part('J6','Detector',45,92);h('R24',86,96)
join('ANODE','J6.1','R24.1');branch('ANODE',69,96,-10)
part('J8','Charge',28,52);h('R27',52,52);h('C22',104,52);h('R25',123,52)
for y,pin in [(47,1),(57,3)]:
 join('0','J8.'+str(pin),(10,y));tag('0',10,y,False)
join('PORT','J8.2','R27.1');branch('PORT',45,52,-9)
join('AUXQ','R27.2','C22.1');branch('AUXQ',77,52,-9)
v('D1',60,68);v('D2',76,68);v('R26',92,68)
join('AUXQ',(60,52),'D1.1');ground('D1.2')
join('AUXQ',(69,52),(69,76),(76,76),'D2.2')
join('0','D2.1',(76,60),(84,60),(84,79));tag('0',84,79)
join('AUXQ',(92,52),'R26.1');ground('R26.2')
join('BLOCK','C22.2','R25.1');join('SUM','R25.2',(132,52),(132,96))
branch('BLOCK',113,52,-9)
text(77,37,'J8    LV dummy only   /   no HV isolation',1.8)
text(116,66,'AC   /   omit R24',1.7)
text(116,73,'Direct   /   omit J8, D1, D2',1.6)
text(116,79,'C22 and R25 to R27',1.6)
text(89,109,'Direct    /    J6.1 +2.5 V    /    J6.2 +12.5 V nominal',1.8)
part('J7','In',45,140);h('R9',75,140);v('R10',88,154);v('C11',105,154);h('C10',120,140)
join('TEST','J7.1','R9.1');branch('TEST',65,140,-9)
join('CAL','R9.2','C10.1');branch('CAL',96,140,-9)
for r,x in [('R10',88),('C11',105)]:
 join('CAL',(x,140),r+'.1');ground(r+'.2')
ground('J7.2')

text(78,119,'J7 BNC     Charge injection     /     0.5 pC per volt at input',2)
part('U3','Op1',173,100);part('U3','Op2',173,159)
join('SUM','R24.2','U3.2');join('SUM','C10.2',(132,140),(132,96))
join('SUM',(149,96),(149,45));tag('SUM',149,45,False)
parallel('SUM','CSA',149,195,81,173,['C9','C17','R8','R21'],12)
join('CSA','U3.1',(195,100),(195,96),(195,45))
tag('CSA',195,45)
h('R20',215,126);probe(6,234,116)
join('CSA',(195,100),(195,126),'R20.1');join('SCAN','R20.2',(234,126),'TP6.1');tag('SCAN',234,126)
h('R11',212,96);h('C13',235,96);h('R22',212,110)
join('CSA',(195,96),'R11.1');join('CSA',(195,110),'R22.1')
join('PZ','R11.2','C13.1');join('PZ','R22.2',(224,110),(224,96));tag('PZ',224,110)
parallel('CSA','HP',195,246,79,224,['C12','C18'])
h('R12',255,96)
join('HP','C13.2','R12.1');join('HP',(246,96),(246,64));tag('HP',246,64)
part('U4','Op1',286,100);part('U4','Op2',367,100)
join('INV','R12.2','U4.2');join('INV',(265,96),(265,49));tag('INV',265,49,False)
parallel('INV','SHAPE',265,309,79,286,['C14','C19','R13'])
join('SHAPE','U4.1',(309,100),(309,49));tag('SHAPE',309,49)
h('R14',323,96);probe(7,314,80)
join('SHAPE',(309,96),'R14.1');join('SHAPE','TP7.1',(314,96))
join('FILT','R14.2','U4.5');branch('FILT',340,96,-13)
for r,x in [('C15',331),('C20',343)]:
 v(r,x,113);join('FILT',(x,96),r+'.1');ground(r+'.2')
join('NEG','U4.6',(350,104),(350,150));tag('NEG',350,150,False)
parallel('NEG','OUT',350,388,150,367,['C21','C16','R16'])
v('R15',327,139);join('NEG',(350,130),(327,130),'R15.1')
join('OUT','U4.7',(388,100),(388,150));tag('OUT',388,150)
probe(8,388,79);join('OUT','TP8.1',(388,100))
h('R17',398,100);h('JP4',416,100);part('J4','Out',443,100)
join('OUT',(388,100),'R17.1');join('OP','R17.2','JP4.1');branch('OP',408,100,-13)
join('PULSE','JP4.2','J4.1');branch('PULSE',424,100,-13)
v('R18',424,120);join('PULSE',(424,100),'R18.1');ground('R18.2')
join('0','J4.2',(427,111));tag('0',427,111)
text(420,60,'J4     AC-coupled MCA input',2);text(420,67,'JP4     Fit 0 ohm after checks',2)
# Divider and buffered guard
v('R6',138,118);v('R7',127,157);v('C6',141,157)
join('VDD','R6.1',(138,107));tag('VDD',138,107,True)
join('DIV','R6.2',(138,144),(127,144),'R7.1');join('DIV',(138,133),(150,133),(150,104),'U3.3')
join('DIV',(150,133),(150,144),(141,144),'C6.1');join('DIV',(150,144),(152,144),(152,155),'U3.5')
tag('DIV',150,133,True);ground('R7.2');ground('C6.2')
join('MID','U3.6',(153,163),(153,177),(196,177),(196,159))
join('MID','U3.7',(327,159),'R15.2')
join('MID','U4.3',(265,104),(265,159))
h('R23',223,143);probe(5,244,133);join('MID',(209,159),(209,143),'R23.1');join('GUARD','R23.2',(244,143),'TP5.1');tag('GUARD',244,143);tag('MID',327,159)
title(266,170,'06     Buffered 2.5 V guard and shaper reference')
# Bias return up the left edge, power below the signal chain.
title(75,204,'07     15 V input and internal bias')
title(227,204,'08     Bias selection and filtering')
part('J1','In',45,229);ground('J1.2');probe(1,72,218);v('C1',84,242);ground('C1.2')
h('R1',103,229)
join('VIN','J1.1','R1.1');join('VIN','TP1.1',(72,229));join('VIN',(84,229),'C1.1')
branch('VIN',64,229,-11,False)
v('R2',120,242);v('R3',120,267);part('U2','Shunt',150,261)
join('ON','R1.2',(166,229),'U2.1');join('ON',(120,229),'R2.1')
join('SET','R2.2','R3.1');join('SET',(120,255),'U2.3');tag('SET',120,255,False)
ground('R3.2');ground('U2.2')
probe(3,148,215);join('ON','TP3.1',(148,229));tag('ON',166,229)
part('J5','Selector',197,248)
join('ON',(166,242),'J5.1')
part('J2','In',45,294);h('R19',105,294);ground('J2.2')
join('EXT','J2.1','R19.1');branch('EXT',80,294,-9)
join('LIMIT','R19.2',(181,294),'J5.3');tag('LIMIT',181,294)
h('R4',234,248);h('R5',269,248)
join('RAW','J5.2','R4.1');branch('RAW',219,248,-10)
join('BF','R4.2','R5.1');branch('BF',251,248,-10)
for x,r,s in [(251,'C4','BF'),(288,'C5','BIAS')]:
 v(r,x,262);join(s,(x,248),r+'.1');ground(r+'.2')
join('BIAS','R5.2',(306,248),(306,187),(18,187),(18,88),'J6.2')
probe(4,288,232);join('BIAS','TP4.1',(288,248));tag('BIAS',306,187)
text(217,222,'J5     1–2 internal     /     2–3 external     /     open for first power',2)
text(241,289,'Power off before changing the shunt. No chamber high voltage.',2)
title(385,204,'09     5 V rail and local bypass')
part('U1','Power',344,233)
join('VIN','U1.3',(322,229));tag('VIN',322,229,False)
ground('U1.2')
join('VDD','U1.1',(449,229));tag('VDD',449,229)
probe(2,370,214);join('VDD','TP2.1',(370,229))
for x,r in [(380,'C2'),(400,'C3'),(420,'C7'),(440,'C8')]:
 v(r,x,241);join('VDD',(x,229),r+'.1');ground(r+'.2')
text(388,287,'C7 at U3 pin 8    /    C8 at U4 pin 8    /    100 nF X7R each',1.9)
for r,x in [('U3',348),('U4',408)]:
 part(r,'Op3',x,270)
 join('VDD',r+'.8',(x-20,270));tag('VDD',x-20,270,False)
 join('0',r+'.4',(x+20,270));tag('0',x+20,270)
for i,x in [(9,85),(10,449)]:
 probe(i,x,266);join('0','TP'+str(i)+'.1',(x,276));tag('0',x,276)
title(396,161,'Assembly options     /     crossed parts omitted')
for y,s in [(171,'A     Leakage tolerance     R21 + R22'),(179,'B     Charge range     C17 + C18'),(187,'C     Slow shaping     C19 + C20 + C21')]:text(395,y,s,2)
assert placed==set(bom) and used==set(terms),(set(bom)-placed,set(terms)-used)
# Split at each endpoint. Reject accidental contacts between different nets.
from collections import defaultdict
owners=defaultdict(set)
for s,a,b in segments:
 assert a[0]==b[0] or a[1]==b[1],(s,a,b)
 owners[a].add(s);owners[b].add(s)
for point,s in tags.items():owners[point].add(s)
degree=defaultdict(int)
for s,a,b in segments:
 pts=sorted(p for p in owners if all(min(u,v)<=w<=max(u,v) for u,v,w in zip(a,b,p)))
 for p in pts:assert owners[p]=={s},(p,s,owners[p])
 for u,vv in zip(pts,pts[1:]):
  degree[u]+=1;degree[vv]+=1;wire(u,vv)
for x,y,*_ in terms.values():degree[x,y]+=1
for p,n in degree.items():
 if n>=3:dot(*p)
def write(name,title,content,id,extra=''):
 Path(name+'.kicad_sch').write_text(f'(kicad_sch(version 20231120)(generator "eeschema")(uuid {id})(paper "A2")(title_block(title "{title}")(rev "A18")(company "AFE    /    Engineering prototype"))(lib_symbols {embedded})'+'\n'.join(content)+extra+')')
write('MCA','Detector module',items,root,'(sheet_instances(path "/"(page "1")))')
for action in ['pdf','netlist']:
 subprocess.run(['kicad-cli','sch','export',action]+(['--format','kicadxml'] if action=='netlist' else [])+['-o','MCA.'+('pdf' if action=='pdf' else 'xml'),'MCA.kicad_sch'],check=True)
tree=ET.parse('MCA.xml')
actual={(n.get('ref'),int(n.get('pin'))):net.get('name').lstrip('/') for net in tree.findall('nets/net') for n in net.findall('node')}
expected={(r,i):s for r in bom for i,s in enumerate(nets(r),1) if s!='NC'}
got={k:v for k,v in actual.items() if not v.startswith('unconnected-')}
assert got==expected,(got.items()-expected.items(),expected.items()-got.items())
subprocess.run(['kicad-cli','sch','erc','--exit-code-violations','-o','erc.txt','MCA.kicad_sch'],check=True)
