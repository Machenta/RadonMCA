"""Build A19.3 H + F6.7 Full Active + C3.1 Portugal basket from frozen F6.6 data."""
from pathlib import Path
import csv,os,xlsxwriter,satkit
from decimal import Decimal as D, ROUND_HALF_UP
os.chdir(Path(__file__).resolve().parent)
def money(v):return D(v).quantize(D('.01'),rounding=ROUND_HALF_UP)
def read(file):
 with open(file,encoding='utf-8-sig') as f:return list(csv.reader(f))
def write(file,data):
 with open(file,'w',encoding='utf-8-sig') as f:csv.writer(f).writerows(data)
hdr,*original=read('../Materials.csv')
hdr[5]='F6.7'
purchases={m:(int(q),refs) for m,q,refs in read('parts.csv')[1:]}
previous={r[1]:r for r in original}
new={
'OPA2320AIDR':(2,'Dual SOIC-8 • MCA only','3.57','https://eu.mouser.com/en/ProductDetail/Texas-Instruments/OPA2320AIDR?qs=tTIQDc3uNmVIif8mgpifPg%3D%3D','Keep OPA2316IDR for A19.3.'),
'GRM32ER61A107ME20L':(10,'100 µF 10 V X5R 1210','0.959','https://eu.mouser.com/en/c/passive-components/capacitors/ceramic-capacitors/mlccs-multilayer-ceramic-capacitors/?capacitance=100+uF&voltage+rating+dc=10+VDC','8 fitted + 2 spares. Check effective capacitance at 1.65 V.'),
'WSL1206R0330FEA':(2,'33 mΩ 1206 1%','0.559','https://eu.mouser.com/en/ProductDetail/Vishay-Dale/WSL1206R0330FEA?qs=sGAEpiMZZMvdGkrng054t4Z%2FIy2lRahIXoVzisWq7c8%3D','R12 and R15 only. Preserve 1 Ω on R13.')}
rows=[]
for old in original:
 r=[v.replace('F6.6','F6.7') for v in old]
 m=r[1]
 if m=='GRM32ER71A226KE20L':continue
 if r[0]=='Boards':
  r[5]=purchases.get(m,(0,''))[1]
  if m=='OPA2316IDR':
   r[2]='3';r[10]='Two for A19.3 plus one spare. Verify price for three.';r[9]='Check tier'
  if m=='C1210C105K3RACTU':
   r[2]='3';r[10]='C24 plus C28 and C29. Prior estimate only, confirm Portugal stock and tier.';r[9]='Check price'
  if m=='RC1206FR-071RL':r[10]='Keep pack of 10 for R13 and spare stock.'
  if m in ('C1210C105K3RACTU','OPA2316IDR'):r[8]=str(money(D(r[2])*D(r[7])))
 rows.append(r)
for m,(qty,desc,unit,link,note) in new.items():
 rows.append(['Boards',m,str(qty),desc,'',purchases[m][1],'',unit,str(money(qty*D(unit))),'EU indexed • check cart',note,link])
# Keep all rated PCB parts until kit power ratings and freight are confirmed.
base_net=sum(D(r[8]) for r in rows)
stock=[]
for m,q,unit,link,note in [
 ('CL31B104KBCNNNC',100,'0.042','https://www.mouser.be/en/ProductDetail/Samsung-Electro-Mechanics/CL31B104KBCNNNC?qs=349EhDEZ59oHABbyGq1iKA%3D%3D','Mouser Belgium 100 tier.'),
 ('CL31B105KAHNNNE',50,'0.089','','Prior price allowance. Verify Portuguese 50 tier. Reserve one for monitor.'),
 ('CL31B106KAHNNNE',20,'0.152','https://eu.mouser.com/en/ProductDetail/Samsung-Electro-Mechanics/CL31B106KAHNNNE?qs=349EhDEZ59r5EZhnLOTsYA%3D%3D','10 µF 25 V X7R 1206'),
 ('C1206C103K5RACTU',20,'0.107','https://eu.mouser.com/en/ProductDetail/KEMET/C1206C103K5RACTU?qs=SqWQE2lyfUm%2FIck9Rvog%252Bg%3D%3D','10 nF 50 V X7R 1206'),
 ('Satkit 680',1,'4.50',satkit.kit,'680 resistors • 34 values • 1206 1%')]:
 kit=m=='Satkit 680'
 row=next((r for r in rows if r[1]==m),None)
 if row is None:
  row=['Inventory',m,'0',note,'','','','0','0','','','']
  rows.append(row)
  note='Satkit €5.54 incl VAT. Keep rated board parts. Kit lacks 220 Ω, 470 Ω, 2.2 kΩ and 47 kΩ.' if kit else 'General stock only. Mouser Europe 10 tier. Retain the specified PCB capacitors.'
 oldqty,oldcost=int(row[2]),D(row[8])
 row[2]=str(q);row[7]=unit;row[8]=str(money(q*D(unit)));row[9]='Hold • separate Satkit' if kit else 'Check tier';row[10]=note
 if link:row[11]=link
 stock.append([m,oldqty,q,float(oldcost),float(row[8]),float(D(row[8])-oldcost),note])
satkit.apply(rows)
write("Satkit.csv",satkit.table)
where={r[1]:r for r in rows}
assert len(where)==len(rows)
positions=[['Board','Ref','Value','Footprint','Selected part','Status']]
for ix,name,path in [(4,'A19.3','../A19.3/fit.csv'),(5,'F6.7','fit.csv')]:
 for ref,v,fp,*_ in read(path)[1:]:
  row,=[r for r in rows if r[0]=='Boards' and ref in r[ix].split()]
  positions.append([name,ref,v,fp,row[1],row[9]])
positions.extend([['A19.3','JP4','0 Ω','1206','RC1206JR-070RL','After checks'],['C3.1','J1','PH 2 pin','Rear 2 mm',next(r[1] for r in rows if r[6]=='J1'),'Check fit']])
assert len(positions)==149
for r in rows:
 if r[0]=='Boards':assert int(r[2])>=sum(len(r[i].split()) for i in [4,5,6])
assert {r[1] for r in rows if r[0]=='Boards' and r[5]}==set(purchases)
change=[['MPN','Old buy','New buy','Old MCA refs','New MCA refs','Net delta EUR','Reason']]
for m in ['OPA2316IDR','OPA2320AIDR','GRM32ER71A226KE20L','GRM32ER61A107ME20L','RC1206FR-071RL','WSL1206R0330FEA','C1210C105K3RACTU']:
 empty=['','','0','','','','','','0','','Removed from standard build.']
 a,b=previous.get(m,empty),where.get(m,empty)
 change.append([m,int(a[2]),int(b[2]),a[5],b[5],float(D(b[8])-D(a[8])),b[10]])
net=lambda rs:sum(D(r[8]) for r in rs)
assert money(sum(D(str(r[5])) for r in change[1:]))==base_net-net(original)
write('Inventory.csv',[['Part','Base qty','Buy','Base net','New net','Added net','Notes']]+stock)
write('Materials.csv',[hdr]+rows)
write('Changes.csv',change)
write('Mouser-review.csv',[['MPN','Qty']]+[[r[1],r[2]] for r in rows if r[0] in ('Boards','Harness','Optional A','Inventory') and not r[9].startswith('Hold')])
write('Open-items.csv',[hdr]+[r for r in rows if r[9].startswith(('Hold','Allowance','EU indexed')) or 'Check' in r[9]])
w=xlsxwriter.Workbook('Portugal.xlsx')
h=w.add_format(dict(bg_color='#10435D',font_color='white',bold=True))
eur=w.add_format({'num_format':'"€"0.00'})
edit=w.add_format({'font_color':'#1266AD','num_format':'0.0000'})
s=w.add_worksheet('Budget')
s.set_column(0,0,34);s.set_column(1,2,18);s.set_column(3,3,102)
s.write_row(0,0,['Portugal • one set','F6.6 basket','F6.7 basket','A19.3 H + F6.7 Full Active + C3.1 dummy carrier'],h)
for name,data,widths in [('Inventory',[['Part','Base qty','Buy','Base net','New net','Added net','Notes']]+stock,[26,13,12,14,14,14,100]),('Changes',change,[27,12,12,28,34,17,82]),('Materials',[hdr]+rows,[17,36,9,47,32,36,18,14,14,25,80,40]),('Fit map',positions,[12,10,23,65,28,25])]:
 t=w.add_worksheet(name);t.freeze_panes(1,1);t.write_row(0,0,data[0],h);t.autofilter(0,0,len(data)-1,len(widths)-1)
 for i,width in enumerate(widths):t.set_column(i,i,width)
 for i,r in enumerate(data[1:],1):
  t.write_row(i,0,r)
  if name=='Materials':
   t.write(i,2,int(r[2]));t.write(i,7,float(r[7]),edit);t.write_formula(i,8,f'=ROUND(C{i+1}*H{i+1},2)',eur,float(r[8]))
for i,g in enumerate(dict.fromkeys(r[0] for r in rows),1):
 s.write(i,0,g);s.write(i,1,float(net(r for r in original if r[0]==g)),eur)
 s.write_formula(i,2,f'=SUMIF(Materials!A2:A{len(rows)+1},A{i+1},Materials!I2:I{len(rows)+1})',eur,float(net(r for r in rows if r[0]==g)))
assert i==8
s.write('A12','VAT assumption');s.write('C12',.23,w.add_format({'num_format':'0%'}))
s.write('A10','Estimated total incl VAT');s.write('A11','Remaining from €200')
for col,rs in [('B',original),('C',rows)]:
 gross=money(net(rs)*D('1.23'))
 s.write_formula(col+'10',f'=ROUND(SUM({col}2:{col}9)*(1+$C$12),2)'+('+Satkit!E11' if col=='C' else ''),eur,float(gross))
 s.write_formula(col+'11',f'=200-{col}10',eur,float(200-gross))
 print(col,'net',net(rs),'gross',gross)
for i,n in enumerate(['Five bare boards each. Assemble one set. Existing Pico and tools.','Inventory tab shows quantity and cost changes from F6.7. Prices are estimates.','Verify exact stock and quantity tiers before purchase. No order has been placed.','Includes a held SLCD-61N5 die, optional parts, freight and fabrication allowances.','Review import excludes the held die. Optional A and spare parts remain in the import.','Changes and fit map reflect the initial quantities. Adjust prices and quantities together.'],2):s.write('D'+str(i),n)
s.write('A14','F6.7 before stock, gross')
s.write('C14',float(money(base_net*D('1.23'))),eur)
s.write('A15','Satkit base including shipping')
s.write_formula('C15','=Satkit!E12',eur,7.28)
s.write('D9','Enter shipping on Satkit tab. Base includes three Satkit lines. Optional tools excluded.')
satkit.sheet(w,h,eur)
w.close()

import runpy
runpy.run_path("components.py")
