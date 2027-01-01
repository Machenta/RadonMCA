import os,csv,json,collections,zipfile
from pathlib import Path
import xlsxwriter as xl
os.chdir(Path(__file__).parent)
def read(p):return list(csv.reader(open(p,encoding='utf-8-sig')))[1:]
src=Path('../Consolidated')
old=read(src/'DigiKey-Recommended.csv')+[['SLCD-61N5','1']]
detail=read(src/'Detailed.csv')
ev=json.load(open('evidence.json'))
changes={7:'Vishay Techno CRMA series, 1210, 18 MΩ 1%. Check CSA leakage and noise on prototype.',19:'WIMA MKS2 220 nF 63 V 5%, 5 mm pitch. Verify lead form and body clearance.',23:'KEMET 270 pF 50 V C0G 5% 1206. Check packing suffix.',31:'Vishay Thin Film 5.11 kΩ 0.1% 1206. Two instead of ten to limit cost. One fitted.',33:'KEMET 680 pF 50 V C0G 5% 1206. Verify exact order suffix.',37:'TI 5 V TO-92. Check LFT4 lead form, OUT/GND/IN and 2.54 mm hole pitch before ordering.',68:'2.2 MΩ 1% 1206 high voltage series. Spare for optional leakage pair only.'}
checks={8:'onsemi axial DO-35 only',12:'Kyocera AVX 1 pF ±0.1 pF, C0G. Check legacy number match.',38:'Keystone miniature 5000 only',43:'Texas Instruments version only. Check TO-92 pinout.',44:'Amphenol RF 112404 only',70:'One bare photodiode. Contact fixture and dark enclosure extra.'}
audit=[];imp=[]
for i,((o,q),(m,n,u)) in enumerate(zip(old,ev,strict=True),1):
 q=2 if i==31 else int(q)
 if n:assert n>=q
 assert i in changes or m==o or m==o+'(LF)(SN)'
 lines=[r for r in detail if r[2]==('846-SLCD-61N5' if i==70 else o)]
 assert lines
 a,f=[' '.join(r[j] for r in lines).strip() for j in [4,5]]
 assert q>=len((a+' '+f).split())
 status='Check stock' if not n else 'Substitute' if i in changes else 'JST suffix' if o!=m else 'Indexed'
 note=changes.get(i,checks.get(i,''))
 if not n:note='Exact catalogue listing found. Stock for this quantity unverified.'
 if i in [63,65,67]:note='Double-ended black lead. Mark polarity and verify housing fit.'
 if i==69:note='Spare for optional AFE R22. Leave empty initially.'
 audit.append([status,m,q,lines[0][3],a,f,o,n,note,u])
 imp.append([m,q])
assert len(set(x[0] for x in imp))==len(imp)==70
for i,b in enumerate(['A18.1','F6.4']):
 assert collections.Counter(ref for r in audit for ref in r[4+i].split())==collections.Counter(r[0] for r in read('../'+b+'/fit.csv'))
with open('Mouser-import.csv','w',encoding='utf-8-sig') as f:
 w=csv.writer(f);w.writerow(['Manufacturer Part Number','Quantity']);w.writerows(imp)
w=xl.Workbook('Mouser-check.xlsx')
s=w.add_worksheet('Decision');t=w.add_worksheet('Audit')
h=w.add_format(dict(bg_color='#183E54',font_color='white',bold=True))
money=w.add_format({'num_format':'"€"0.00'})
edit=w.add_format({'bg_color':'#D9EFFA','num_format':'0.00'})
s.set_column('A:A',32);s.set_column('B:B',17);s.set_column('C:C',92)
s.write_row(0,0,['Portugal • 29 Dec 2026','Value','Use the separate CSV in Mouser FORTE. No order has been placed.'],h)
for j,(l,v,n) in enumerate([('Target incl VAT',200,'One A18.1 Direct + F6.4 Full Active assembly, spares and one SLCD-61N5.'),('VAT fraction',.23,'Mainland Portugal assumption.'),('Boards and delivery net',36,'Separate PCB fabrication allowance, five bare boards per design.'),('Mouser parts net',None,'Enter the quoted subtotal for all 70 lines excluding VAT. Blank until quoted.'),('Additional gross costs',0,'Enter shipping, extra fees and other materials. Most eligible orders above €75 ship free.')],1):
 s.write(j,0,l);s.write(j,1,v,edit);s.write(j,2,n)
for j,(l,f,v,n) in enumerate([('Maximum parts net','=ROUNDDOWN((B2-B6)/(1+B3)-B4,2)',126.60,'Ceiling for parts including the sensor. Allow for checkout rounding.'),('Projected gross total','=IF(B5="","",(B4+B5)*(1+B3)+B6)','','Fixture, enclosure, mounting kit, signal leads and tools excluded unless added above.'),('Room left','=IF(B5="","",B2-B8)','','Check minimum quantities, backorders and any split-shipment charges.')],6):
 s.write(j,0,l);s.write_formula(j,1,f,money,v);s.write(j,2,n)
for j,msg in enumerate(['Review all changes before adding to cart. The approved KiCad files still reference the original parts.','Regional Mouser catalogue snapshots are not live PT inventory. Check the three unresolved stock lines first.','Match 5000 to Keystone, 112404 to Amphenol RF, 1N4148 to onsemi and TL431BCLP to TI.','Select cut tape where available. Do not populate the optional R21/R22 leakage pair initially.','Use this list in place of both Consolidated vendor CSVs. Do not combine orders.'],11):s.merge_range(j,0,j,2,msg)
s.write_url('A18','https://eu.mouser.com/en/help/tools/how-to-create-a-new-bom',string='FORTE import guide')
s.write_url('A19','https://pt.mouser.com/en/cs/localsites/',string='Portugal shipping')
t.write_row(0,0,['Evidence','Proposed MPN','Buy','Description','AFE','MCA','Previous MPN','Stock snapshot','Check before buying','Source'],h)
for j,width in enumerate([17,28,8,31,26,34,25,17,56,12]):t.set_column(j,j,width)
style=w.add_format({'text_wrap':True,'valign':'vcenter'})
colors={k:w.add_format({'bg_color':c}) for k,c in zip(['Check stock','Substitute','JST suffix','Indexed'],['#FFD4CC','#FFE4AC','#D5EAFB','#DEF4EA'])}
for j,r in enumerate(sorted(audit,key=lambda r:list(colors).index(r[0])),1):
 t.set_row(j,46);t.write(j,0,r[0],colors[r[0]]);t.write_row(j,1,r[1:-1],style);t.write_url(j,9,r[-1],string='Mouser')
t.freeze_panes(1,2);t.autofilter(0,0,len(audit),9)
w.close()
print(collections.Counter(r[0] for r in audit),sum(x[1] for x in imp))
with zipfile.ZipFile('Mouser.zip','w',zipfile.ZIP_DEFLATED) as z:
 for name in ['Mouser-import.csv','Mouser-check.xlsx']:z.write(name)
