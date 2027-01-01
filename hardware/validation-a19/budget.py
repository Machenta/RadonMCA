import csv,os,xlsxwriter
from pathlib import Path
os.chdir(Path(__file__).parent)
def read(p):return list(csv.DictReader(open(p,encoding='utf-8-sig')))
src=read('../inventory-200/Mouser/Prices.csv')
rows=[]
def add(group,m,q,item,price,a='',b='',c='',status='Allowance',note='',url=''):
 rows.append([group,m,q,item,a,b,c,price,round(q*price,2),status,note,url])
for r in src:
 m=r['Proposed MPN'];a,b=r['AFE refs'],r['MCA refs'];q=int(r['Buy']);c=''
 if a in ('R8','C9') or m=='5000':continue
 group='Boards' if a or b else 'Harness'
 note=r['Note'];status='Prior '+r['Review']
 if m=='112404':status='Hold fit';note='TE 1-1478204-0 obsolete. Trial 112404 against 1:1 sheets before purchase. F6.3 can use J1.'
 if m.startswith('B2B-PH'):q=2;c='J1'
 if m=='C1206C471J5GACTU':note='Second part reserved for A19 J6 dummy'
 if m=='SLCD-61N5':group='Detector';c='DUT';status='Hold process';note='One die. Indexed €16.10. Verify bonding first.'
 if m in ('RV1206FR-072M2L','RC1206FR-071K54L'):group='Optional A';note='Alternative pair ONLY. Do not mix with H.'
 if m.startswith(('XHP','VHR','PHR','ASX','ASV','ASP')):note+=' Remove only if matching wired plugs are on hand.'
 add(group,m,q,r['Item'],float(r['Unit EUR']),a,b,c,status,note,r['Mouser listing'])
add('Boards','CRCW1206511KFKEAHP',1,'511 kΩ 1206 1%',.417,'R21',status='Indexed',url='https://eu.mouser.com/en/c/passive-components/resistors/smd-resistors-chip-resistors/thick-film-resistors/?m=Vishay&series=CRCW')
add('Boards','TNPW1206357RBEEN',1,'357 Ω 1206 0.1%',.834,'R22',status='Indexed',url='https://eu.mouser.com/pl/ProductDetail/Vishay/TNPW1206357RBEEN?qs=AeBljyeJo%252BiCXGA7TJgemg%3D%3D')
add('Boards','RPC1206FT18M0',1,'18 MΩ 1206 1%',.181,'R8',status='Hold sourcing',note='Non-stocked, check MOQ. Do not order prior 1210.',url='https://eu.mouser.com/en/ProductDetail/SEI-Stackpole/RPC1206FT18M0?qs=LnCj936TGbXmAxNzJCDcNw%3D%3D')
add('Boards','1206Y0503P30BAT',1,'3.3 pF 1206 ±0.1 pF C0G ≥50 V',2,'C9',status='Hold sourcing',note='Budget only. Confirm cut tape, rating and tolerance. Do not order prior 0805.')
add('Boards','RC1206JR-070RL',1,'0 Ω link 1206',.15,'JP4',status='Hold quote',note='Install only after checks')
tp=' '.join('TP'+str(i) for i in range(1,11))
add('Bench','Formed loop',20,'0.5 mm tinned wire',.03,tp,tp,note='1 mm holes. Replace previous Keystone parts')
for item,cost,c in [('40 AWG enamelled wire',5,'X1 X2'),('Insulating adhesive for mounts and stakes',7,'Mount Anchor'),('M2 insulating feet and carrier fixings',4,'Hardware'),('PCB supports and cable clamp',3,''),('A19 to F6.3, SPI, ADC and ground jumpers',0,'')]:
 add('Bench',item,1,item,cost,c=c,note='Reuse if suitable. Zero assumes owned.')
for item,cost in [('A19 four layer',3),('F6.3 four layer',3),('C3.1 ENIG two layer',1.6)]:add('Fabrication',item,5,'5 bare PCBs per design',cost,note='Planning allowance, confirm DFM and panel charges')
add('Delivery','Fabricator freight',1,'Combined shipment',6)
add('Delivery','Parts delivery',1,'Assume eligible free shipping',0,note='Add second supplier freight if needed')
positions=[]
for idx,fn in [(4,'../afe-a19/fit.csv'),(5,'../mca-01f6.3/Full-Active-BOM.csv')]:
 refs=read(fn)
 for p in refs:
  matches=[r for r in rows if p['Ref'] in r[idx].split()]
  assert len(matches)==1,p
  positions.append(['A19' if idx==4 else 'F6.3',p['Ref'],p['Value'],p['KiCad footprint'],matches[0][1],matches[0][9]])
assert len(positions)==141
for r in rows:
 if r[0]=='Boards':assert r[2]>=sum(len(r[i].split()) for i in (4,5,6))
hdr=['Section','MPN or material','Buy','Description','A19','F6.3','C3.1','Unit € net','Line € net','Evidence','Notes','Source']
def write(name,data):
 with open(name+'.csv','w',encoding='utf-8-sig') as f:csv.writer(f).writerows(data)
write('Materials',[hdr]+rows)
write('Mouser-review',[['MPN','Qty']]+[[r[1],r[2]] for r in rows if r[0] in ('Boards','Harness','Optional A') and not r[9].startswith('Hold')])
write('Open-items',[hdr]+[r for r in rows if r[9].startswith(('Hold','Allowance')) or 'Check' in r[9]])
w=xlsxwriter.Workbook('Portugal.xlsx');s=w.add_worksheet('Budget')
h=w.add_format(dict(bg_color='#10435D',font_color='white',bold=True));money=w.add_format({'num_format':'"€"0.00'});edit=w.add_format({'font_color':'#1266AD','num_format':'0.0000'})
for name,head,data,widths in [('Materials',hdr,rows,[17,34,8,43,32,32,18,14,14,22,78,40]),('Fit map',['Board','Ref','Value','Footprint','Selected part','Status'],positions,[12,10,23,65,28,21])]:
 t=w.add_worksheet(name);t.freeze_panes(1,2);t.write_row(0,0,head,h);t.autofilter(0,0,len(data),len(head)-1)
 for i,width in enumerate(widths):t.set_column(i,i,width)
 for i,r in enumerate(data,1):
  t.write_row(i,0,r)
  if name=='Materials':
   t.write(i,7,r[7],edit);t.write_formula(i,8,f'=ROUND(C{i+1}*H{i+1},2)',money,r[8])
s.set_column(0,0,32);s.set_column(1,1,16);s.set_column(2,2,96);s.write_row(0,0,['Portugal · one set','EUR','Five bare boards each • assemble one set • existing Pico and tools'],h);net=0
for i,g in enumerate(dict.fromkeys(r[0] for r in rows),1):
 v=round(sum(r[8] for r in rows if r[0]==g),2);net+=v;s.write(i,0,g);s.write_formula(i,1,f'=SUMIF(Materials!A2:A{len(rows)+1},A{i+1},Materials!I2:I{len(rows)+1})',money,v);print(g,v)
assert i==7
s.write('A9','VAT assumption');s.write('B9',.23,w.add_format({'num_format':'0%'}));s.write('A10','Estimated total incl VAT');s.write_formula('B10','=ROUND(SUM(B2:B8)*(1+B9),2)',money,round(net*1.23,2));s.write('A11','Remaining from €200');s.write_formula('B11','=200-B10',money,round(200-net*1.23,2))
for i,n in enumerate(['Includes prior basket quantity breaks and spares. Prices are planning estimates, no live cart.','Update quantities and unit prices together. Verify every price tier, MOQ and stock.','Hold items are included in totals but excluded from the review import. No chamber or HV.','Reuse only verified matching cables. Cable row under Harness includes the C3.1 PH pair.','Bench supplies assume purchase of small packs. Tools, Pico, USB and jumpers assumed owned.'],12):s.write(i,2,n)
s.write('A19','Trimmed build incl VAT')
idx=lambda m:next(i for i,r in enumerate(rows,2) if r[1]==m)
s.write_formula('B19',f'=ROUND((SUM(B2:B8)-B{list(dict.fromkeys(r[0] for r in rows)).index("Optional A")+2}-Materials!H{idx("112404")}-Materials!H{idx("MCP6S21-I/SN")})*(1+B9),2)',money,round((net-.83-3.36-1.28)*1.23,2))
s.write('C19','Original basket minus optional pair, one spare PGA and MCA J7. Use J1. Recheck if quantities change.')
s.write('A20','With existing harnesses')
s.write_formula('B20',f'=ROUND((SUM(B2:B8)-B{list(dict.fromkeys(r[0] for r in rows)).index("Optional A")+2}-Materials!H{idx("112404")}-Materials!H{idx("MCP6S21-I/SN")}-SUM(Materials!I{idx("XHP-2")}:I{idx("ASPHSPH24K102")}))*(1+B9),2)',money,round((net-.83-3.36-1.28-4.36)*1.23,2))
s.write('C20','Trimmed build if XH, VH and PH two-position cables are already wired and checked.')
w.close();print('gross',round(net*1.23,2))
