"""Generate a single A1 KiCad drawing from the verified Revision F6.3 assembly matrix."""
from pathlib import Path
import csv,os,re,subprocess,uuid
from xml.etree import ElementTree as ET
os.chdir(Path(__file__).parent)
def uid(key):return str(uuid.uuid5(uuid.NAMESPACE_URL,'mca-01f/'+key))
def mm(x):return round(x*1.27,4)
def pt(x,y):return f'{mm(x)} {mm(y)}'
def fx(n=1.65,j=''):return f'(effects(font(size {n} {n})){j})'
def prop(k,v,x,y):return f'(property "{k}" "{v}"(at {pt(x,y)} 0){fx()})'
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
chip('Test',[],[(1,0,'PROBE')],5)
chip('PGA',[(2,-8,'CH0'),(3,-2,'REF'),(5,4,'~CS'),(6,10,'DIN')],[(1,-8,'OUT'),(8,-2,'VDD'),(4,4,'GND'),(7,10,'CLK')],14)
chip('Dual',[(3,-16,'+'),(2,-8,'−'),(4,0,'GND'),(5,8,'+'),(6,16,'−')],[(1,-12,'~'),(8,0,'VDD'),(7,12,'~')],21,True)
chip('Reg',[(2,-4,'IN'),(1,4,'GND')],[(3,-4,'OUT')],8)
chip('Shunt',[(3,-6,'REF'),(2,6,'A')],[(1,-6,'K')],10)
chip('Lite',[(2,-4,'K'),(1,4,'AUX')],[(3,4,'A')],8)
chip('Prec',[(1,-9,'DNC'),(2,-3,'IN'),(3,3,'TEMP'),(4,9,'GND')],[(8,-9,'DNC'),(7,-3,'NC'),(6,3,'OUT'),(5,9,'NR')])
chip('Switch',[(i,(i-4)*5,t) for i,t in enumerate('1Y 1Z 2Z 2Y 2E 3E GND'.split(),1)],[(14-i,(i-3)*5,t) for i,t in enumerate('VDD 1E 4E 4Y 4Z 3Z 3Y'.split())],18)
for key in ('In','Out','Bus'):
 group=[(i+1,6*i-(6 if key=='Bus' else 0),t) for i,t in enumerate(['GND','SCK','MOSI','CS1','CS2'] if key=='Bus' else ['LINE','GND'])]
 chip(key,group if key=='Out' else [],[] if key=='Out' else group,21 if key=='Bus' else 9)
Path('MCA.kicad_sym').write_text('(kicad_symbol_lib(version 20231120)(generator "kicad_symbol_editor")'+lib+')')
embedded=re.sub(r'\(symbol "([^"]+)"\s',lambda m:'(symbol "MCA:'+m[1]+'" ' if not re.search(r'_\d_\d$',m[1]) else m[0],lib)
pages=[];placed={};refs={}
def text(x,y,s,n=1.85):
 items.append(f'(text "{s}"(at {pt(x,y)} 0){fx(n)}(uuid {uid(str(page)+s+str(x))}))')
def begin(name,title):
 global page,items,sid,terms,used
 page=len(pages)+1;sid=uid(name);items=[];terms={};used=set()
 pages.append((name,title,sid,items))
 text(112,-10 if name=='Output' else 16,f'{page:02}    /    {title}',3.15)
def part(r,k,x,y):
 row=bom[r];value=row['Value'];assert r not in placed
 placed[r]=sid
 if k in pins:coords=pins[k]
 elif k=='Reverseh':coords={2:(-6,0),1:(6,0)}
 elif k.endswith('h'):coords={1:(-6,0),2:(6,0)}
 else:coords={1:(0,-6),2:(0,6)}
 assert len(coords)==len(nets(r))
 p=f'(symbol(lib_id "MCA:{k}")(at {pt(x,y)} 0)(unit 1)(in_bom yes)(on_board yes)(uuid {uid(r)}))'[:-1]
 if k in pins:
  h={'Test':5,'Dual':21,'PGA':14,'Bus':21,'Switch':18,'Lite':8,'Reg':8,'In':9,'Out':9,'Shunt':10}.get(k,12)
  p+=prop('Reference',r,x,y-h-3)+prop('Value',value,x,y+h+3)
 elif k.endswith('h'):p+=prop('Reference',r,x,y-4)+prop('Value',value,x,y+4)
 elif r in ('C26','C27'):p+=prop('Reference',r,x-7,y-1.6)+prop('Value',value,x-7,y+1.6)
 else:p+=prop('Reference',r,x+7,y-1.6)+prop('Value',value,x+7,y+1.6)
 p+=f'(property "Footprint" "{row["KiCad footprint"]}"(at {pt(x,y)} 0)(effects(font(size 1 1)) hide))'
 for i,(dx,dy) in coords.items():
  p+=f'(pin "{i}"(uuid {uid(r+":"+str(i))}))'
  terms[r,i]=(x+dx,y+dy,dx,dy,nets(r)[i-1])
 items.append(p+f'(instances(project "MCA"(path "/{root}"(reference "{r}")(unit 1)))))')
def h(r,x,y):part(r,r[0]+'h',x,y)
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
 wire(*coords)
def tap(s,x,y,dy):
 wire((x,y),(x,y+dy));dot(x,y);label(s,x,y+dy,True)
def finish():
 for k,(x,y,dx,dy,s) in terms.items():
  if k in used:continue
  if s=='NC':items.append(f'(no_connect(at {pt(x,y)})(uuid {uid(str(k))}))');continue
  a=x+(4 if dx>0 else -4 if dx<0 else 0);b=y+(0 if dx else 4 if dy>0 else -4)
  wire((x,y),(a,b));label(s,a,b,dx>0)
def bank(row,x,y,rail,pitch=18):
 for j,r in enumerate(row):
  a=x+pitch*j;v(r,a,y)
  for i,(s,b) in enumerate([(rail,y-10),('0',y+10)],1):
   join(s,f'{r}.{i}',(a,b))
   if j:wire((a-pitch,b),(a,b))
   else:label(s,a-5,b);wire((a-5,b),(a,b))
   if j<len(row)-1:dot(a,b)
begin('Signal','Pulse input and programmable gain')
text(78,24,'J1 accepts shaped voltage pulses only. Keep detector bias off this connector.')
part('J1','In',26,44);h('C1',73,44);h('R1',101,44);h('R11',185,44)
v('R3',54,57);v('R2',124,57);v('D1',147,34);v('D2',147,57)
join('IN','J1.1',(54,44),'C1.1');join('IN','R3.1',(54,44));dot(54,44);wire((54,44),(54,36));label('IN',54,36,True)
join('AC','C1.2',(87,44),'R1.1');tap('AC',87,44,-7)
join('SIG','R1.2',(124,44),(147,44),'R11.1');join('SIG','R2.1',(124,44));dot(124,44)
join('SIG','D1.2',(147,44),'D2.1');dot(147,44);wire((124,44),(124,36));label('SIG',124,36,True)
join('CH','R11.2',(204,44));label('CH',204,44,True)
text(186,61,'DUMP rail below')
text(117,80,'Full uses both stages. Lite routes P1 directly to P2 through R25.',2.1)
part('U1','PGA',56,111);part('U2','PGA',153,111)
join('CH',(204,44),(204,71),(27,71),(27,103),'U1.2')
join('P1','U1.1',(95,103),'U2.2');label('P1',95,90,False);dot(95,103)
h('R25',120,90)
join('P1',(95,103),(95,90),'R25.1')
join('P2','R25.2',(190,90),(190,103));join('P2','U2.1',(190,103),(201,103));dot(190,103);wire((201,103),(201,95));label('P2',201,95,True)
text(161,87,'Lite only');join('P2',(201,103),(214,103));dot(201,103)
text(60,144,'Never fit R25 and U2 together.',2.1)
finish()
def dual(full):
 u,cap,res,fb,out,mid=('U4','C18','R15','R16','DRV2','MID2') if full else ('U3','C13','R12','R14','REFBUF','MID')
 sense='FB2' if full else 'FB'
 part(u,'Dual',77,69);h(cap,106,38);h(res,142,57);part(fb,'Reverseh',142,27)
 join(out,u+'.1',(125,57),res+'.1');dot(125,57)
 join(out,cap+'.2',(125,38),(125,57));join(sense,u+'.2',(44,61),(44,38),cap+'.1')
 # R14 and R16 have pin 1 on the MID side.
 join(sense,(44,38),(44,27),fb+'.2')
 dot(44,38)
 join(mid,fb+'.1',(164,27),(164,57))
 join(mid,res+'.2',(164,57),(176,57));dot(164,57);label(mid,176,57,True)
 join('REST' if full else 'BUF',u+'.6',(59,85),(59,99),(113,99),(113,81))
 dot(113,81)
 label(sense,44,38);label(out,125,38,True);label('REST' if full else 'BUF',113,99,True)
 r,j=('R19','J6') if full else ('R4','J2')
 h(r,139,81);part(j,'Out',202,81)
 join('REST' if full else 'BUF',u+'.7',(113,81),r+'.1')
 net='MON' if full else 'ADC'
 join(net,r+'.2',(159,81),j+'.1');tap(net,159,81,-7)
 if not full:
  v('C2',159,95);join(net,'C2.1',(159,81))
begin('Output','Midpoint and Sallen-Key ADC driver')
dual(False)
h('R32',9,77);h('R33',32,77)
join('P2',(0,77),'R32.1')
join('SKJ','R32.2',(20,77),'R33.1');tap('SKJ',20,77,-8)
join('SKIN','R33.2',(42,77),(54,77),'U3.5');tap('SKIN',42,77,-7)
v('C26',42,91);join('SKIN',(42,77),'C26.1');label('0',42,105);join('0','C26.2',(42,105))
v('C27',54,91);join('SKIN',(54,77),'C27.1');dot(54,77);label('0',54,105);join('0','C27.2',(54,105))
h('C25',64,111);join('SKJ',(20,77),(20,111),'C25.1');join('BUF','C25.2',(113,111),(113,99));dot(113,99)
text(173,62,'Wideband / R32 and R33 = 0 ohm',1.65)
text(173,67,'Wide: omit C25, C26, C27',1.65)
text(173,72,'Hybrid / C2 = 4.7 nF',1.65)
text(172,51,'Active and Wide / C2 = 470 pF',1.65)
text(194,46,'MID feeds U1 and R2')
bank(['C8','C9','C10','C14','C15'],40,136,'MID')
text(171,118,'C14 and C15 are Full only.')
text(171,127,'J2 goes to the external ADC.')
finish()
begin('Monitor','Second midpoint and monitor')
dual(True)
text(193,46,'MID2 feeds U2')
bank(['C19','C20','C22'],44,124,'MID2')
text(159,118,'Full only. Omit this section for Lite.',2.1)
text(159,127,'J6 monitors MID through a unity buffer.')
finish()
begin('Supply','Supply filtering and clamp rail')
part('J4','In',26,34);v('D3',56,44);h('R20',84,34);v('R23',106,48);v('C16',126,48);part('U5','Reg',163,38);v('C4',199,48)
text(31,23,'5 V only / B2P-VH',1.8)
join('PWR','J4.1',(50,34),(50,58),(56,58),'D3.2');label('PWR',56,58,True)
join('PROT','D3.1',(56,34),'R20.1');wire((56,34),(56,27));label('PROT',56,27,True);dot(56,34)
join('RAW','R20.2',(106,34),(126,34),'U5.2');wire((106,34),(106,26));label('RAW',106,26,True)
for r,x in [('R23',106),('C16',126)]:join('RAW',r+'.1',(x,34));dot(x,34)
join('VDD','U5.3',(199,34),'C4.1');label('VDD',199,34,True)
text(65,75,'Upper clamp rail to D1   /   input',2.2)
h('R24',24,87);h('R31',51,87);v('C24',36,103);v('R21',65,97);v('R22',65,119);part('U8','Shunt',105,114)
join('DUMP','R24.2',(36,87),'R31.1');join('DUMP',(36,87),'C24.1');tap('DUMP',36,87,-6)
join('KSH','R31.2',(65,87),(132,87),(132,108),'U8.1');dot(65,87);join('KSH',(65,87),'R21.1');label('KSH',132,87,True)
join('SENSE','R21.2',(65,108),'R22.1');dot(65,108);join('SENSE',(65,108),'U8.3');label('SENSE',65,108)
text(180,75,'Local bypass capacitors',2.2)
bank(['C5','C6','C7','C17','C23'],146,98,'VDD',16)
text(179,119,'U1     /     U2     /     U3     /     U4     /     J3')
text(179,128,'Fit all five on both versions.')
finish()
begin('Reference','Reference selection and divider')
text(117,26,'Choose one 2.5 V source. The divider and output filter are common to both assemblies.')
text(55,37,'Full   /   series reference',2.3);text(164,37,'Lite   /   shunt reference',2.3)
part('U6','Prec',62,61);v('C12',24,70)
join('RAW','U6.2',(24,58),'C12.1');label('RAW',24,58)
h('R26',143,56);part('U9','Lite',185,60)
join('VREF','R26.2',(155,56),'U9.2');tap('VREF',155,56,-8)
text(117,91,'Common network   /   nominal DIV is 1.655 V',2.2)
h('R13',54,105);v('C11',75,117);join('CL','R13.2',(75,105),'C11.1');label('CL',75,105,True)
h('R9',132,105);v('R10',157,117);v('C3',181,117)
join('DIV','R9.2',(157,105),(181,105),'C3.1');dot(157,105);join('DIV',(157,105),'R10.1');label('DIV',181,105,True)
finish()
begin('Control','SPI control and optional reset')
part('J3','Bus',27,50)
for i,(r,x,net) in enumerate([('R7',113,'SCK'),('R8',131,'MOSI'),('R5',143,'CS1'),('R6',174,'CS2')]):
 y=50+6*i;down=i<2
 v(r,x,83 if down else 35)
 series='R'+str(27+i)
 h(series,69+10*i,y)
 src=nets(series)[0]
 join(src,'J3.'+str(i+2),(49,y),series+'.1')
 tap(src,49,y,-3)
 join(net,series+'.2',(x,y),r+('.1' if down else '.2'));label(net,x,y,True)
text(78,31,'3.3 V logic   /   mode 0',2.1)
text(163,81,'Omit R6 and leave CS2 open for Lite.')
text(163,89,'Keep SPI quiet during acquisition.')
part('U7','Switch',104,120);h('R17',56,105);part('J5','Out',194,110);v('R18',146,119);v('C21',38,121)
join('RST','R17.2',(68,105),'U7.1');tap('RST',68,105,-6)
join('CLEAR','U7.13',(146,110),'J5.1');dot(146,110);join('CLEAR',(146,110),'R18.1');wire((146,110),(146,102));label('CLEAR',146,102,True)
text(56,144,'Omit U7, R17, R18, J5 and C21 on both builds.',1.9)
finish()
begin('Bench','Generator input and probe points')
part('J7','In',32,40)
text(140,35,'J7 and J1 share the same high-impedance input.',2.2)
text(140,44,'Use one source only. Disconnect the detector before applying pulses.')
for i in range(10):
 part('TP'+str(i+1),'Test',223+44*i,43)
text(309,78,'TP8 and TP10 are ground. Use a short probe return and a high-impedance probe.')
finish()
assert set(placed)==set(bom)
items=[];page=1
text(330,17,'MCA-01 F6.3    /    Universal pulse-height analyzer    /    SOIC',4.1)
def write(name,title,content,id,extra=''):
 Path(name+'.kicad_sch').write_text(f'(kicad_sch(version 20231120)(generator "eeschema")(uuid {id})(paper "A1")(title_block(title "{title}")(rev "F6.3")(company "MCA-01    /    Engineering prototype"))(lib_symbols {embedded})'+'\n'.join(content)+extra+')')
# Translate block coordinates, leaving embedded library symbols untouched.
for (name,title,s,content),(dx,dy) in zip(pages,[(3,27),(217,53),(430,27),(3,210),(217,210),(430,210),(3,365)],strict=True):
 def shift(m):
  return f'({m[1]} {round(float(m[2])+mm(dx),4)} {round(float(m[3])+mm(dy),4)}'
 for item in content:
  items.append(re.sub(r'\((at|xy) (-?[\d.]+) (-?[\d.]+)',shift,item))
write('MCA','Universal analyzer',items,root,'(sheet_instances(path "/"(page "1")))')
for action in ['pdf','netlist']:
 subprocess.run(['kicad-cli','sch','export',action]+(['--format','kicadxml'] if action=='netlist' else [])+['-o','MCA.'+('pdf' if action=='pdf' else 'xml'),'MCA.kicad_sch'],check=True)
tree=ET.parse('MCA.xml')
actual={(n.get('ref'),int(n.get('pin'))):net.get('name').lstrip('/') for net in tree.findall('nets/net') for n in net.findall('node')}
expected={(r,i):s for r in bom for i,s in enumerate(nets(r),1) if s!='NC'}
got={k:v for k,v in actual.items() if not v.startswith('unconnected-')}
assert got==expected,(got.items()-expected.items(),expected.items()-got.items())
subprocess.run(['kicad-cli','sch','erc','--exit-code-violations','-o','erc.txt','MCA.kicad_sch'],check=True)
