"""Components-only view retaining chosen pack sizes. Source is the full project budget."""
import csv, xlsxwriter
from stock_update import update
from pathlib import Path
from decimal import Decimal as D, ROUND_HALF_UP
import os
os.chdir(Path(__file__).resolve().parent)
def read(name):
 with open(name,encoding='utf-8-sig') as f:return list(csv.reader(f))
def write(name,data):
 with open(name,'w',encoding='utf-8-sig') as f:csv.writer(f).writerows(data)
def gross(net):return (net*D('1.23')).quantize(D('.01'),rounding=ROUND_HALF_UP)
hdr,*src=read('Materials.csv')
changes=update(src)
rows=[];fit=[];cart=[['MPN','Qty']]
for r in src:
 group,m=r[:2]
 if group not in ('Boards','Detector','Optional A','Inventory') and m!='M7582-46':continue
 if m=='M7582-46':r[10]='AFE J5 bias selector. One shunt needed.'
 if m=='C1206C471J5GACTU':r[10]='One fitted and four spares.'
 if m=='C1206C102J5GACTU':r[10]='Two fitted and three spares.'
 if m=='CL31B105KAHNNNE':r[10]='Verify 50-piece price.'
 if m=='RC1206FR-0710KL':r[10]='Three fitted and 47 spares.'
 n=sum(len(v.split()) for v in r[4:7]) if group=='Boards' else int(m=='M7582-46')
 rows.append(r)
 if group!='Detector':cart.append([m,r[2]])
 if n:fit.append([m,n])
write('Components.csv',[hdr]+rows)
write('Mouser-components.csv',cart)
write('Mouser-with-spare.csv',[[m,int(q)+1 if m=='OPA2320AIDR' else q] for m,q in cart])
write('Mouser-one-set.csv',[cart[0]]+fit)
assert sum(n for m,n in fit)==149 and len(set(m for m,n in cart))==len(cart)
assert not any('lead' in r[3].lower() or 'wire' in r[3].lower() for r in rows)
w=xlsxwriter.Workbook('Components.xlsx')
s=w.add_worksheet('Budget')
header=w.add_format(dict(bg_color='#10435D',font_color='white',bold=True))
eur=w.add_format({'num_format':'"€"0.00'})
s.set_column(0,0,45);s.set_column(1,2,17);s.set_column(3,3,80)
s.write_row(0,0,['Components only • Portugal','Net EUR','Incl. 23% VAT','Scope'],header)
t=w.add_worksheet('Parts');t.freeze_panes(1,2);t.write_row(0,0,hdr+['One set*','Budget group'],header)
for j,size in enumerate([15,31,9,39,32,34,13,16,15,23,70,30,13,22]):t.set_column(j,j,size)
totals={k:D(0) for k in ['Board packs','Stock and options','Held detector']}
for i,r in enumerate(rows,1):
 m=r[1];group='Held detector' if r[0]=='Detector' else 'Board packs' if m in dict(fit) else 'Stock and options'
 totals[group]+=D(r[8]);t.write_row(i,0,r+[dict(fit).get(m,0),group])
 t.write(i,2,int(r[2]));t.write(i,7,float(r[7]));t.write_formula(i,8,f'=ROUND(C{i+1}*H{i+1},2)',eur,float(r[8]))
t.autofilter(0,0,len(rows),13)
for j,(name,val) in enumerate(totals.items(),2):
 s.write('A'+str(j),name);s.write_formula(f'B{j}',f'=SUMIF(Parts!N2:N{len(rows)+1},A{j},Parts!I2:I{len(rows)+1})',eur,float(val))
 s.write_formula(f'C{j}',f'=ROUND(B{j}*1.23,2)',eur,float(gross(val)))
for j,(label,k) in enumerate([('Mouser including inventory',2),('Including held photodiode',3)],7):
 v=sum(list(totals.values())[:k]);s.write(f'A{j}',label);s.write_formula(f'B{j}',f'=SUM(B2:B{k+1})',eur,float(v));s.write_formula(f'C{j}',f'=ROUND(B{j}*1.23,2)',eur,float(gross(v)));print(label,gross(v))
for j,note in enumerate(['Includes the chosen pack sizes for board parts and the bias shunt.','Includes extra stock and alternate resistor pairs.','SLCD-61N5 held pending attachment tests. Excluded from both imports.','* One set gives fit quantities plus J5 shunt. Requote before reducing packs.','Prices are estimates. No wires, cable housings, bench materials or tools.','Bare boards and delivery excluded.'],2):s.write(f'D{j}',note)
u=w.add_worksheet('Pack changes')
u.freeze_panes(1,2)
u.write_row(0,0,['MPN','Value','Old qty','New qty','Old net','New net','Δ net','Pricing basis','Source'],header)
for j,size in enumerate([26,34,10,10,12,12,12,44,40]):u.set_column(j,j,size)
for j,c in enumerate(changes,1):
 u.write_row(j,0,c)
 for k in range(4,7):u.write(j,k,c[k],eur)
u.autofilter(0,0,len(changes),8)
s.write('A9','One extra OPA2320')
s.write('A10','Components with detector and spare')
spare=next(D(r[7]) for r in rows if r[1]=='OPA2320AIDR')
s.write('B9',float(spare),eur)
s.write_formula('C9','=ROUND(B9*1.23,2)',eur,float(gross(spare)))
s.write_formula('B10','=B8+B9',eur,float(v+spare))
s.write_formula('C10','=ROUND(B10*1.23,2)',eur,float(gross(v+spare)))
s.write('D10','Mouser-with-spare.csv includes the spare. Both CSVs exclude the held photodiode.')
net=v+spare
for j,r in enumerate([r for r in src if r[0] in ('Fabrication','Delivery')],11):
 val=D(r[8]);net+=val
 s.write(f'A{j}',r[1]);s.write(f'B{j}',float(val),eur)
 s.write_formula(f'C{j}',f'=ROUND(B{j}*1.23,2)',eur,float(gross(val)))
 s.write(f'D{j}',r[3]+' • estimate only')
assert j==15
s.write('A16','Delivered estimate with spare',header)
s.write_formula('B16','=SUM(B10:B15)',eur,float(net))
s.write_formula('C16','=ROUND(B16*1.23,2)',eur,float(gross(net)))
s.write('A17','Delivered without spare')
s.write_formula('B17','=B16-B9',eur,float(net-spare))
s.write_formula('C17','=ROUND(B17*1.23,2)',eur,float(gross(net-spare)))
print('with spare',gross(v+spare),'delivered',gross(net),'without spare',gross(net-spare))
w.close()
print('board packs',gross(totals['Board packs']),len(rows),len(cart)-1)
