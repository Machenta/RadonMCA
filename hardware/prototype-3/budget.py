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
 if a=='C9':continue
 group='Boards' if a or b else 'Harness'
 note=r['Note'];status='Prior '+r['Review']
 if m=='112404':
  add('Boards','60712002241502',2,'Würth WR-BNC vertical 50 Ω',7.75,'J7','J7',status='Check quote',note='4.78 mm square. Verify seating and plug access.',url='https://eu.mouser.com/en/ProductDetail/Wurth-Elektronik/60712002241502?qs=NeOn4crkEuuvoJ60oQHxdQ%3D%3D')
  continue
 if m=='RC1206FR-07680RL':continue
 if m=='RC1206FR-07470RL':a='R1'
 if m.startswith('B2B-PH'):q=5;c='J1'
 if m=='C1206C471J5GACTU':note='Second part reserved for A19.3 J6 dummy'
 if m=='SLCD-61N5':group='Detector';c='DUT';status='Hold process';note='One die. Indexed €16.10. Verify bonding first.'
 if m in ('RV1206FR-072M2L','RC1206FR-071K54L'):group='Optional A';note='Alternative pair ONLY. Do not mix with H.'
 if m in ('LM78L05ACZ/LFT4','MCP1702-3302E/TO','TL431BCLP'):q+=1
 if m=='C1206C102J5GACTU':q+=2;note='Two extra in parallel for 2 nF dummy'
 if m in ('RC1206FR-0710KL','CL31B105KAHNNNE'):note+=' Reserve two 10k and one 1uF from stock for monitor.'
 if m=='PHR-2':q+=1
 if m=='ASPHSPH24K102':q+=2
 if m in ('PHR-2','ASPHSPH24K102'):note+=' Keep one housing and two leads for the dummy.'
 if m.startswith(('XHP','VHR','PHR','ASX','ASV','ASP')):note+=' Remove only if matching wired plugs are on hand.'
 add(group,m,q,r['Item'],float(r['Unit EUR']),a,b,c,status,note,r['Mouser listing'])
add('Boards','CRCW1206511KFKEAHP',3,'511 kΩ 1206 1%',.417,'R21',status='Indexed',url='https://eu.mouser.com/en/c/passive-components/resistors/smd-resistors-chip-resistors/thick-film-resistors/?m=Vishay&series=CRCW')
add('Boards','TNPW1206357RBEEN',3,'357 Ω 1206 0.1%',.834,'R22',status='Indexed',url='https://eu.mouser.com/pl/ProductDetail/Vishay/TNPW1206357RBEEN?qs=AeBljyeJo%252BiCXGA7TJgemg%3D%3D')
add('Boards','1206N3R3C202CT',3,'3.3 pF 1206 ±0.25 pF C0G',.34,'C9',status='Check quote',note='Select one and keep two spares',url='https://hu.mouser.com/en/ProductDetail/Walsin/1206N3R3C202CT?qs=ZrPdAQfJ6DOtW2EoFWNpxA%3D%3D')
add('Boards','RC1206JR-070RL',3,'0 Ω link 1206',.15,'JP4',status='Check quote',note='Install only after checks')
add('Boards','SS14-E3/61T',3,'40 V Schottky SMA',.35,'D3',status='Check quote',url='https://www.vishay.com/docs/88746/ss12.pdf')
for part,value in [('RC1206FR-07390KL','390 kΩ R21'),('RC1206FR-07274RL','274 Ω R22')]:
 add('Boards',part,3,value+' 1% 1206',.10,status='Check quote',note='Contingency pair only. Replace both H parts together.')
add('Bench','Tinned braid, heat shrink and grounded rear shield',1,'Shield materials',6,note='Insulate both ends. Terminate braid at AFE ground only.')
add('Bench','Small adapter board',1,'ADC1 monitor and dummy fixtures',2)
for item,cost,c in [('40 AWG enamelled wire',5,'X1 X2'),('Insulating adhesive for mounts and stakes',7,'Mount Anchor'),('M2 insulating feet and carrier fixings',4,'Hardware'),('PCB supports and cable clamp',3,''),('A19.3 to F6.6, SPI, ADC and ground jumpers',0,'')]:
 add('Bench',item,1,item,cost,c=c,note='Reuse if suitable. Zero assumes owned.')
for item,cost in [('A19.3 four layer',3),('F6.6 four layer',3),('C3.1 ENIG two layer',1.6)]:add('Fabrication',item,5,'5 bare PCBs per design',cost,note='Planning allowance, confirm DFM and panel charges')
add('Delivery','Fabricator freight',1,'Combined shipment',6)
add('Delivery','Parts delivery',1,'Assume eligible free shipping',0,note='Add second supplier freight if needed')
positions=[]
for idx,fn in [(4,'A19.3/fit.csv'),(5,'F6.6/fit.csv')]:
 refs=read(fn)
 for p in refs:
  matches=[r for r in rows if p['Ref'] in r[idx].split()]
  assert len(matches)==1,p
  positions.append(['A19.3' if idx==4 else 'F6.6',p['Ref'],p['Value'],p['KiCad footprint'],matches[0][1],matches[0][9]])
assert len(positions)==142
positions.extend([['A19.3','JP4','0 Ω','1206','RC1206JR-070RL','After checks'],['C3.1','J1','PH 2 pin','Rear 2 mm',next(r[1] for r in rows if r[6]=='J1'),'Check fit']])
for r in rows:
 if r[0]=='Boards':assert r[2]>=sum(len(r[i].split()) for i in (4,5,6))
hdr=['Section','MPN or material','Buy','Description','A19.3','F6.6','C3.1','Unit € net','Line € net','Evidence','Notes','Source']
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
s.write_formula('B19',f'=ROUND((SUM(B2:B8)-B{list(dict.fromkeys(r[0] for r in rows)).index("Optional A")+2}-Materials!H{idx("60712002241502")}-Materials!H{idx("MCP6S21-I/SN")})*(1+B9),2)',money,round((net-.83-7.75-1.28)*1.23,2))
s.write('C19','Original basket minus optional pair, one spare PGA and MCA J7. Use J1. Recheck if quantities change.')
s.write('A20','With existing harnesses')
s.write_formula('B20',f'=ROUND((SUM(B2:B8)-B{list(dict.fromkeys(r[0] for r in rows)).index("Optional A")+2}-Materials!H{idx("60712002241502")}-Materials!H{idx("MCP6S21-I/SN")}-SUM(Materials!I{idx("XHP-2")}:I{idx("ASPHSPH24K102")})+Materials!H{idx("PHR-2")}+2*Materials!H{idx("ASPHSPH24K102")})*(1+B9),2)',money,round((net-.83-7.75-1.28-5.11+.086+2*.327)*1.23,2))
s.write('C20','Trimmed build if XH, VH and PH two-position cables are already wired and checked.')
s.write('A21','With additional spares')
extra=['CRCW1206511KFKEAHP','TNPW1206357RBEEN','LM78L05ACZ/LFT4','TL431BCLP','B2B-PH-K-S(LF)(SN)']
s.write_formula('B21','=ROUND(B10+('+'+'.join('Materials!H'+str(idx(m)) for m in extra)+')*(1+B9),2)',money,round(round(net*1.23,2)+sum(rows[idx(m)-2][7] for m in extra)*1.23,2))
s.write('C21','Full build plus one extra R21, R22, LM78L05, TL431 and PH header each. Extras excluded from import.')
w.close();print('gross',round(net*1.23,2))
