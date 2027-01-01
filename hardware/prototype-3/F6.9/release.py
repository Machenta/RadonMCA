"""Generate the combined F6.9 candidate budget and check the new board against F6.7."""
import csv,os,hashlib
from decimal import Decimal as D, ROUND_HALF_UP
from pathlib import Path
import pcbnew as k
root=Path(__file__).resolve().parent
os.chdir(root)
prev=root.parent/'F6.7'
def read(p):
 with open(p,encoding='utf-8-sig') as f:return list(csv.reader(f))
def write(p,rows):
 with open(p,'w',encoding='utf-8-sig') as f:csv.writer(f).writerows(rows)
def cents(v):return v.quantize(D('0.01'),rounding=ROUND_HALF_UP)
def nets(b):
 return {(f.GetReference(),p.GetNumber()):p.GetNetname() for f in b.GetFootprints() for p in f.Pads() if p.GetNumber()}
b=k.LoadBoard('MCA.kicad_pcb')
old=k.LoadBoard(str(prev/'MCA.kicad_pcb'))
assert k.ToMM(b.GetBoardEdgesBoundingBox().GetSize())==k.ToMM(old.GetBoardEdgesBoundingBox().GetSize())
assert b.GetCopperLayerCount()==4
assert all(f.GetLayer()==k.F_Cu for f in b.GetFootprints())
p=nets(old)
p['D3','1']='RECT'
p['R34','1']='RECT'
p['R34','2']='PROT'
p['R35','1']='READY'
p['R35','2']='0'
p['R9','1']='SWREF'
for ref,links in {'C32':'PROT 0','C33':'PROT 0','C34':'PROT 0','TP11':'PROT','TP12':'READY','U10':'0 READY PROT','U11':'VREF 0 0 SWREF PROT READY'}.items():
 for i,n in enumerate(links.split(),1):p[ref,str(i)]=n
assert nets(b)==p
fit=read('fit.csv')[1:]
assert {r[0] for r in fit}=={f.GetReference() for f in b.GetFootprints() if not f.IsDNP() and not f.GetReference().startswith('H')}
for r in fit:
 f=b.FindFootprintByReference(r[0])
 assert f.GetValue()==r[1] and f.GetFPID().GetUniStringLibId()==r[2],r
for f in old.GetFootprints():
 n=f.GetReference()
 if n not in ['R24','TP2']:assert k.ToMM(b.FindFootprintByReference(n).GetPosition())==k.ToMM(f.GetPosition())
# Clear the component-side seal including track widths and via annuli.
from shapely.geometry import Point, LineString
centre=Point(87,115.95)
for t in b.GetTracks():
 if isinstance(t,k.PCB_VIA):
  distance=centre.distance(Point(k.ToMM(t.GetPosition())))-k.ToMM(t.GetWidth(k.F_Cu))/2
 elif t.GetLayer()==k.F_Cu:
  distance=centre.distance(LineString([k.ToMM(t.GetStart()),k.ToMM(t.GetEnd())]))-k.ToMM(t.GetWidth())/2
 else:continue
 assert distance>=8.25,(t.GetNetname(),distance)
archive=Path('F6.9-candidate.zip')
assert hashlib.sha256(archive.read_bytes()).hexdigest() in Path('connectivity.txt').read_text()
hdr,*parts=read(prev/'Components.csv')
hdr[5]='F6.9'
by={r[1]:r for r in parts}
by['ERJ-8ENF10R0V'][5]='R31'
by['RC1206FR-071RL'][5]='R13 R20'
by['RC1206FR-071RL'][10]='R20 changed to 1 ohm. Keep R31 at 10 ohms.'
by['CL31B104KBCNNNC'][5]+=' C33 C34'
by['RC1206FR-07100KL'][5]='R35'
by['5000'][5]+=' TP11 TP12'
by['5000'][2]='22'
by['5000'][7:10]=['0.222','4.88','EU 10+ estimate']
by['OPA2320AIDR'][2]='3'
by['OPA2320AIDR'][8]='10.71'
for m,ref,v,price,evidence,url in [
 ('AC01000001008JA100','R34','1 Ω 1 W axial wirewound ±5%','1.00','Allowance only','https://www.digikey.com/en/products/detail/vishay/AC01000001008JA100/595335'),
 ('UVK1A103MHD','C32','10000 uF 10 V 16 x 30.5 mm radial 7.5 mm pitch','3.50','Planning allowance only','https://www.nichicon.com/en-us/part/uvk1a103mhd/8890/'),
 ('MAX809MEUR+T','U10','Active low 4.38 V SOT-23-3','4.78','DigiKey proxy','https://www.digikey.de/en/products/detail/analog-devices-inc-maxim-integrated/MAX809MEUR-T/1173225'),
 ('TS5A3159DBVR','U11','SPDT DBV SOT-23-6','0.482','EU indexed','https://eu.mouser.com/en/ProductDetail/Texas-Instruments/TS5A3159DBVR?qs=0O%2FZFlpUpJWGf6nmVX%2FYzw%3D%3D')]:
 qty=1 if ref=='R34' else 2
 parts.append(['Boards',m,str(qty),v,'',ref,'',price,str(cents(D(price)*qty)),evidence,'Verify exact part at checkout',url])
refs=[n for r in parts if r[0]=='Boards' for n in r[5].split()]
assert len(set(refs))==len(refs)==len(fit)==94 and set(refs)=={r[0] for r in fit}
cart=[['MPN','Qty']]
for r in parts:
 if r[0]=='Detector':continue
 cart.append([r[1],r[2]])
 if r[0]=='Boards':assert int(r[2])>=sum(len(x.split()) for x in r[4:7]),r
assert len(cart)==len(set(r[0] for r in cart))==80
write('Components.csv',[hdr]+parts)
write('Mouser-F6.9.csv',cart)
net=sum(D(r[8]) for r in parts)
print(len(p),'unique pins matched,',len(fit),'fitted locations,',len(cart)-1,'purchase lines')
print('Estimated components including held detector',cents(net*D('1.23')),'with prior fabrication and delivery allowances',cents((net+44)*D('1.23')))
