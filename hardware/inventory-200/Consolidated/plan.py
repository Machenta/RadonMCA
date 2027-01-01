import csv,json,collections,zipfile,os
from pathlib import Path
import xlsxwriter as xl
os.chdir(Path(__file__).parent)
def read(p):return list(csv.reader(open(p,encoding='utf-8-sig')))[1:]
def source(m):return 'https://www.digikey.pt/en/products/result?keywords='+m
rows=[]
def add(m,q,p,k,note,url='',item='',a='',f='',vendor='DigiKey'):
 rows.append([vendor,k,m,item,a,f,q,round(p,6),round(q*p,6),note,url or source(m)])
for vendor in ['DigiKey','Mouser']:
 for r in read('../SLCD-61N5/'+vendor+'-plan.csv'):
  m,q,item,mp,a,f,p,b,url,check=r[:10]
  if m=='CRMV1210AF18M0FKEF':p=.45;url='https://www.digikey.pt/en/products/detail/vishay-techno/CRMV1210AF18M0FKEF/24881638';b='PT indexed'
  if m=='KGM31BCG1H1R0BT':url='https://www.digikey.com/en/products/detail/kyocera-avx/KGM31BCG1H1R0BT/20413986'
  note=b+' • '+check+' • '+r[-1]
  if m=='TL431BCLP':note='Marketplace. Check separate freight and MOQ before ordering.'
  if m=='M7582-46':note='One required for J5 internal bias, four spare.'
  add(m,int(q),float(p),'Base',note,url,item,a,f,vendor)
tiers=json.load(open('tiers.json'))
def resistor(i,group,item,a='',f=''):
 m,p,url=tiers[i]
 unit=float(p.strip('$€ ').replace(',','.'))*(.9 if '$' in p else 1)
 add(m,10,unit,group,'10-piece tier '+p+' • 1206 1% • verify local pricing',url,item,a,f)
mapping='C17928 C26030 C17901 C17900 C17902 C25828 C4410 C17927 C17948 C17957 C17930 C4502 C25833 C17975'.split()
for code,q,item,mp,a,f,*_ in read('../SLCD-61N5/LCSC-plan.csv'):
 if not (a or f):continue
 if code=='C377066':add('CL31B104KBCNNNC',20,.12,'Base','Conservative 1-piece proxy. Check 20-piece tier.','https://www.digikey.com/en/products/detail/samsung-electro-mechanics/CL31B104KBCNNNC/3889103',item,a,f)
 elif code=='C28322':add(mp,10,.0774,'Base','USD 0.086 at 10 × 0.90','https://www.digikey.com/en/products/detail/samsung-electro-mechanics/CL31B105KAHNNNE/3886755',item,a,f)
 else:resistor(mapping.index(code),'Base',item,a,f)
for i,b in enumerate(['A18.1','F6.4']):
 assert collections.Counter(x for r in rows for x in r[4+i].split())==collections.Counter(r[0] for r in read('../'+b+'/fit.csv'))
assert all(r[6]>=len((r[4]+' '+r[5]).split()) for r in rows)
for h,m,price,num,loc in [('XHP-2','ASXHSXH22K305',.69,6684932,'A18.1 J1 • 15 V'),('VHR-2N','ASVHSVH16K305',.82,6009483,'F6.4 J4 • 5 V'),('PHR-2','ASPHSPH24K102',.36,9918854,'A18.1 J6 • sensor')]:
 add(h,2,.09,'Harness',loc+' • one spare housing',item='JST 2-way housing')
 add(m,2,price,'Harness',loc+' • black socket/socket. Label polarity. Check fit and strain relief.','https://www.digikey.pt/en/products/detail/jst-sales-america-inc/'+m+'/'+str(num),'Pre-crimped lead')
resistor(14,'Trial','2.2 MΩ • AFE R21')
resistor(15,'Trial','1.54 kΩ • AFE R22')
for code in ['C1206C471J5GACTU','C1206C102J5GACTU','CRMV1210AF18M0FKEF','CBR08C339BAGAC','KGM31BCG1H1R0BT','OPA2316IDR','MCP6S21-I/SN']:
 r=next(r for r in rows if r[2]==code)
 add(code,1,r[7],'Trial' if code.startswith('C1206') else 'Spare','Dummy detector load only' if code.startswith('C1206') else 'Rework spare',r[-1],r[3])
hdr=['Vendor','Group','Order code','Item','AFE refs','MCA refs','Buy','Unit EUR','Net EUR','Notes','Source']
def export(name,data,head):
 with open(name+'.csv','w',encoding='utf-8-sig') as f:
  o=csv.writer(f);o.writerow(head);o.writerows(data)
export('Detailed',rows,hdr)
for vendor in ('DigiKey','Mouser'):
 for opt in (True,False):
  qty=collections.Counter()
  for v,k,m,_,_,_,q,*rest in rows:
   if v==vendor and (opt or k=='Base'):qty[m]+=q
  export(vendor+('-Recommended' if opt else '-Base'),qty.items(),['Part number','Quantity'])
w=xl.Workbook('Delivered-cost.xlsx')
s=w.add_worksheet('Compare');t=w.add_worksheet('Order')
h=w.add_format(dict(bg_color='#104451',font_color='white',bold=True))
money=w.add_format({'num_format':'"€"0.00'})
edit=w.add_format({'num_format':'0.0000','bg_color':'#DEF2FF'})
s.set_column('A:A',32);s.set_column('B:B',16);s.set_column('C:C',95)
s.write_row(0,0,['Portugal • estimates','EUR','Shipping and prices require confirmation at checkout'],h)
for i,(l,v,n) in enumerate([('Mainland VAT',.23,'Fraction. All unit costs exclude VAT. USD proxies converted at 0.90.'),('Mouser postage gross',0,'Unknown. Replace zero with actual freight. Only the sensor is at Mouser.'),('Marketplace extras gross',0,'Check TL431BCLP seller minimum and freight. Enter charges here.'),('Bare PCBs + freight net',36,'Five boards of each type, shared delivery. Unchanged.'),('DigiKey postage gross',0,'Check eligible subtotal ≥ €75. If below, enter actual delivery cost.')],1):
 s.write(i,0,l);s.write(i,1,v,edit);s.write(i,2,n)
def cost(i,l,v,f,n):
 s.write(i-1,0,l);s.write_formula(i-1,1,'='+f,money,v);s.write(i-1,2,n)
tot={}
for i,k in enumerate(['Base','Harness','Trial','Spare'],7):
 v=sum(r[8] for r in rows if r[1]==k);tot[k]=v
 cost(i,k+' net',v,f'SUMIF(Order!B2:B{len(rows)+1},"{k}",Order!I2:I{len(rows)+1})',dict(Base='All 139 positions, J5 shunt and one SLCD-61N5. Reduced bulk quantities.',Harness='Mating JST parts only. Terminations and Pico cables extra.',Trial='Buy R21/R22 together for later. Leave both empty on first build. Dummy capacitors for bench use.',Spare='One extra of each of five critical parts.')[k])
for i,l,net,f in [(11,'Previous split plan',194.337248,'194.337248+B3+B4+B6'),(12,'Consolidated base',(36+tot['Base'])*1.23,'(B5+B7)*(1+B2)+B3+B4+B6'),(13,'Recommended basket',(36+sum(tot.values()))*1.23,'(B5+SUM(B7:B10))*(1+B2)+B3+B4+B6')]:
 cost(i,l,net,f,'Includes entered freight. Excludes unpriced equipment and the custom sensor mount.')
 print(l,net)
cost(14,'Base saving',194.337248-(36+tot['Base'])*1.23,'B11-B12','Includes reduced stock and updated R8 pricing. Not a like-for-like quantity comparison.')
cost(15,'Room to €200, recommended',200-(36+sum(tot.values()))*1.23,'200-B13','Before any costs omitted above.')
for i,l in enumerate(['Use one pair of CSVs. Recommended includes Base. Do not combine with the prior shopping lists.','Preserve the original DNP instructions. Review supplier substitutions against the master BOM.','Separate costs remain for the mounting hardware, light-tight fixture, signal leads and supply ends.','The split total is a fixed historical reference plus the three delivery inputs.'],17):s.write(i,0,l)
t.write_row(0,0,hdr,h)
for i,r in enumerate(rows,1):
 t.write_row(i,0,r[:-1]);t.write(i,6,r[6],edit);t.write(i,7,r[7],edit);t.write_formula(i,8,f'=G{i+1}*H{i+1}',money,r[8]);t.write_url(i,10,r[-1],string='Check')
for j,width in enumerate([13,12,25,30,29,30,8,13,13,85,11]):t.set_column(j,j,width)
t.autofilter(0,0,len(rows),10);t.freeze_panes(1,3)
w.close()
print(tot)
with zipfile.ZipFile('Consolidated.zip','w',zipfile.ZIP_DEFLATED) as z:
 for f in [*Path('.').glob('*.csv'),Path('Delivered-cost.xlsx')]:z.write(f)
