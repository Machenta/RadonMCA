from pathlib import Path
import csv, re, os, collections
import xlsxwriter as xl
os.chdir(Path(__file__).resolve().parent)
def read(p):return list(csv.reader(open(p,encoding='utf-8-sig')))[1:]
boards=['A18.1','F6.4']
fit=[{r[0]:r[1:] for r in read(b+'/fit.csv')} for b in boards]
head=['Relevance','Use','Item','MPN / specification','Need','Plan qty','Extra','A18.1 refs','F6.4 refs','Source','Order code','Check','Plan € net','Notes','Link']
rows=[]; placements=[]; omit=[]
def add(stage,use,item,mpn='',need=1,qty='',extra='',a='',f='',supplier='',code='',check='Unpriced',cost='',note='',url=''):
 rows.append([stage,use,item,mpn,need,qty,extra,a,f,supplier,code,check,cost,note,url])
for i,b in enumerate(boards):
 add('PCB',b,'Bare board','98 × 76 mm • 4 layers',1,5,4,supplier='PCB fab',code=b+'-candidate.zip',check='Estimate',cost=12,note='One fitted, four bare spares. See fabrication instructions.')
for vendor in ['DigiKey','LCSC','Mouser']:
 plan={r[0]:r for r in read('SLCD-61N5/'+vendor+'-plan.csv')}
 for r in (list(plan.values()) if vendor=='Mouser' else read(vendor+'-plan.csv')):
  code,_,item,mp,a,f=r[:6]; q=int(plan[code][1]) if code in plan else 0
  refs=[a.split(),f.split()]; n=sum(map(len,refs)); note=plan.get(code,r)[15]; check=r[9]; url=r[8]
  use='Both' if a and f else boards[0] if a else boards[1] if f else 'Bench'
  stage='PCB' if n else 'Stock only'
  if code=='M7582-46':stage,use,n,note='Bias','A18.1',1,'Removable J5 shunt. Open for first checks. 1–2 internal or 2–3 external.'
  if vendor=='Mouser':stage,use,n='Detector','Sensor',1
  if code=='KGM31BCG1H1R0BT':
   url='https://www.digikey.com/en/products/detail/kyocera-avx/KGM31BCG1H1R0BT/20413986'
   note='Kyocera AVX 1206 C0G ±0.1 pF. Verify cut tape price for one.'
  if code=='CRMV1210AF18M0FKEF':check='Review'
  if code=='5000':note+=' Probe access. Use signal names to identify grounds.'
  if not q:check='Deferred';note='Excluded from sensor plan. Original stock target '+r[1]+'.'
  assert q>=n
  add(stage,use,item,mp,n,q,q-n,a,f,vendor,code,check,round(q*float(r[6])*(.9 if vendor=='LCSC' else 1),6),note,url)
  for i,ls in enumerate(refs):
   for ref in ls:
    val,fp,pins,spec=fit[i][ref]
    placements.append([boards[i],ref,val,mp,fp,pins,spec,vendor,code,check])
for i,b in enumerate(boards):
 assert collections.Counter(p[1] for p in placements if p[0]==b)==collections.Counter(fit[i].keys())
 for line in Path(b+'/MCA.kicad_sch').read_text().splitlines():
  if not line.startswith('(symbol(lib_id'):continue
  ref,val,fp=re.findall(r'property "(?:Reference|Value|Footprint)" "([^"]*)"',line)[:3]
  if '(dnp yes)' in line:
   assert ref not in fit[i]
   omit.append([b,ref,val,fp,'Leave empty'])
  else:assert fit[i][ref][:2]==[val,fp]
assert len(placements)==139 and len(omit)==23
def ext(stage,use,item,mp='',n=1,note='',url='',check='Unpriced'):
 add(stage,use,item,mp,n,check=check,note=note,url=url)
for stage,use,conn,housing,contact,wire,link in [
 ('Power','A18.1 J1','XH','XHP-2','SXH-001T-P0.6','24 AWG, 15 V and return','https://www.digikey.com/en/resources/datasheets/jst/xh-connector'),
 ('Power','F6.4 J4','VH','VHR-2N','SVH-21T-P1.1','22 AWG, 5 V and return','https://www.jst.com/wp-content/uploads/2021/08/eVH.pdf'),
 ('Detector','A18.1 J6','PH','PHR-2','SPH-002T-P0.5S','28 AWG, short anode and cathode leads','https://www.digikey.com/en/resources/datasheets/jst/ph-series-datasheet')]:
 ext(stage,use,'JST '+conn+' cable housing',housing,url=link)
 ext(stage,use,'Crimp contacts',contact,2,'Check insulation and tool or use pre-crimped leads.',link)
 ext(stage,use,'Wire lengths',wire,2,'Skip loose wire and crimps if buying a complete pigtail.')
ext('Power','Bench','DC supply outputs','15 V and 5 V, current limited',2,'Bench supply owned. Confirm two outputs for simultaneous operation.',check='Verify owned')
ext('Power','Bench','Power lead terminations','Pairs to suit supply',2,'One pair per power cable.')
ext('Link','Both','A18.1 J4 to F6.4 J1','Short 2-way female to female 2.54 mm signal and return',note='Pin 1 to 1 and 2 to 2. Disconnect before driving F6.4 J7.')
ext('Digital','Pico','Controller','RP2040 Raspberry Pi Pico',check='Owned')
ext('Digital','Pico','USB data cable','Micro USB to host',check='Check bench')
ext('Digital','Pico','Pico headers','1×20 male 2.54 mm',2,'Only for an unpinned Pico with socket leads. One spare 40-way strip could supply both.',check='Conditional')
ext('Digital','F6.4 J3','Removable SPI leads','2.54 mm socket leads',5,'GND, GP2, GP3, GP4, GP5 in order. Verify host firmware.')
ext('Digital','F6.4 J2','ADC signal and return','Short paired socket leads',2,'GP26 and AGND. Verify output on scope first.')
ext('Digital','Host','Computer with USB','Acquisition software',check='Check bench')
ext('Detector','Sensor','Removable die fixture','Insulated support and two compliant contacts',note='Custom, unresolved mechanical design. Existing S3590 carrier does not fit. No heat on die.',check='Design needed')
ext('Detector','Sensor','Light-tight enclosure','Dark test box with sealed lead entry',note='Required for dark tests. Chamber and sample calibration are separate.')
ext('Mount','Both','M3 standoff sets','Insulated standoff and matching fasteners',8,'Four per board. Verify underside and rear J6 clearance.')
for item,n in [('Oscilloscope',1),('Signal generator',1),('10× probe and short ground spring',1),('BNC male–male coaxial cable',1),('Multimeter for continuity and DC',1),('Hand soldering tools, solder, flux and cleaning supplies',1),('ESD handling kit',1)]:
 ext('Test','Bench',item,n=n,check='Owned' if item in ('Oscilloscope','Signal generator') else 'Check bench')
ext('Later','Chamber','HV supply and HV interface',n=0,note='Excluded. No chamber HV connection to these PCBs.',check='Excluded')
ext('Later','Chamber','Radon chamber, seals and sample fixture',n=0,note='Separate experiment. No calibrated radon result from this BOM alone.',check='Excluded')
ext('Later','A18.1 J2','External bias cable and source',n=0,note='Only for external bias experiments.',check='Excluded')
order=['PCB','Bias','Power','Link','Digital','Detector','Mount','Test','Stock only','Later']
rows.sort(key=lambda r:order.index(r[0]))
placements.sort(key=lambda p:(p[0],re.sub(r'\d','',p[1]),int(re.search(r'\d+',p[1])[0])))
with open('Master-BOM.csv','w',encoding='utf-8-sig') as f:csv.writer(f).writerows([head]+rows)
w=xl.Workbook('Master-BOM.xlsx')
hdr=w.add_format(dict(bg_color='#123B50',font_color='white',bold=True,valign='vcenter'))
def fmt(color):return w.add_format(dict(bg_color=color,bold=True,valign='vcenter'))
colors=[fmt(c) for c in ['#B9E6CC','#CDE6F7','#FFE0A9','#E5E8ED','#FFD4CE']]
body=w.add_format(dict(text_wrap=True,valign='vcenter'))
money=w.add_format(dict(num_format='"€"0.00',valign='vcenter'))
def tab(name,headers,data,widths,freeze=2):
 s=w.add_worksheet(name);s.hide_gridlines(2);s.freeze_panes(1,freeze);s.write_row(0,0,headers,hdr);s.set_row(0,29)
 for j,v in enumerate(widths):s.set_column(j,j,v)
 for i,r in enumerate(data,1):
  s.set_row(i,55 if name!='Overview' else 44)
  for j,v in enumerate(r):
   style=body
   if j==0:style=colors[0 if v in ['PCB','Bias','A18.1'] else 3 if v in ['Stock only','Later'] else 2 if v=='Detector' else 1]
   if v in ['Review','Design needed','Leave empty','Unpriced']:style=colors[4]
   if isinstance(v,float):style=money
   if isinstance(v,str) and v.startswith('https://'):s.write_url(i,j,v,string='Source')
   else:s.write(i,j,v,style)
 s.autofilter(0,0,len(data),len(headers)-1);s.set_landscape();s.fit_to_pages(1,0);s.repeat_rows(0)
net=sum(r[12] or 0 for r in rows);total=(net+12)*1.23+20
assert round(total,2)==194.34
tab('Overview',['Stage','Scope','How to read this BOM'],[
['PCB','One board of each type','58 A18.1 Direct and 81 F6.4 Full Active fitted positions. Includes all connectors and test points. Five bare boards each in the price plan.'],
['Bias','One J5 shunt','Required for internal bias after initial checks. It is separate from the soldered J5 header.'],
['Power','Bench operation','Mating plugs and wires are separate from the PCB headers. Use a complete harness or loose components.'],
['Link','Combined signal chain','Connect the two boards for end-to-end testing. A generator can drive F6.4 separately.'],
['Digital','Channel assignment','Pico and data connections are required for digital acquisition.'],
['Detector','One SLCD-61N5','Sensor included. Fixture, PH cable and dark enclosure are unpriced. No sensor is needed for electrical injection tests.'],
['Mount','Support','Fasteners and supports are outside the quoted basket.'],
['Test','Equipment','Check existing bench equipment before buying anything.'],
['Stock only','No fitted references','Optional general inventory. Extra on other lines includes spares and minimum pack quantities.'],
['Later','Outside this build','Use the Leave empty tab for the 23 unpopulated schematic positions.'],
['Plan','Need vs Plan qty','Need is for one working pair at the indicated stage. Plan qty follows the SLCD basket. Blank quantities and prices mean outside the priced basket.'],
['Check','Independent from relevance','Review identifies sourcing or fit concerns. Listed is historical catalogue evidence. Prices are planning estimates, not live offers.'],
['Cost',round(total,2),'Partial gross estimate including 23% VAT, €12 net PCB freight and €20 gross LCSC extras. Excludes unpriced items and additional Mouser or marketplace freight.']], [18,31,86],1)
tab('Master',head,rows,[16,17,29,34,8,10,8,24,24,13,24,17,12,52,12])
tab('Fit by reference',['Board','Ref','Value','MPN','Footprint','Pin map','Assembly notes','Supplier','Code','Check'],placements,[13,10,20,28,44,40,44,13,24,14])
tab('Leave empty',['Board','Ref','Value','Footprint','Action'],omit,[13,10,25,60,19])
from collections import Counter
spend=Counter({'Delivery and fees':12*1.23+20})
for r in rows:
 if not r[5]:continue
 unit=r[12]*1.23/r[5]
 if r[2]=='Bare board':
  spend['Boards in use']+=unit
  spend['Spare boards']+=unit*r[6]
 elif r[0]=='Stock only':spend['General stock']+=r[12]*1.23
 else:
  if r[0]=='PCB':
   for j,key in [(7,'AFE components'),(8,'MCA components')]:spend[key]+=len(r[j].split())*unit
  else:spend[r[0]]+=unit*r[4]
  spend['Extra components']+=unit*r[6]
assert abs(sum(spend.values())-total)<1e-6
info={'AFE components':'58 fitted parts','MCA components':'81 fitted parts','Boards in use':'One of each, allocated at batch unit cost','Bias':'One shunt for J5','Detector':'One SLCD-61N5 only','Spare boards':'Four extra bare boards of each type','Extra components':'Surplus on required lines, including pack minimums','General stock':'Inventory with no build requirement','Delivery and fees':'PCB freight with VAT and LCSC allowance'}
tab('Spending',['Category','Gross EUR','% of plan','Basis'],[[k,v,f'{v/total:.2%}',info[k]] for k,v in spend.most_common()]+[['Total',total,'100%','Priced items only. Excludes unpriced equipment, wiring, fixture and extra delivery.']], [26,16,15,62],1)
w.close()
print(len(rows),len(placements),len(omit),total,collections.Counter(r[0] for r in rows))
