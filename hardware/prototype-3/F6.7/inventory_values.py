import csv,re,xlsxwriter
from pathlib import Path
from collections import defaultdict
def read(name):
 with Path(__file__).with_name(name+'.csv').open(encoding='utf-8-sig') as f:return list(csv.reader(f))[1:]
need=dict(read('Mouser-one-set'))
groups=[defaultdict(list),defaultdict(list)]
for s,m,q,v,a,b,c,*_ in read('Components'):
 if 'Ω' in v and 'BNC' not in v:i=0
 elif (a+b).startswith('C') or (s=='Inventory' and 'F' in v):i=1
 else:continue
 n,u=re.match(r'([\d.]+)\s*(?=meg|[µupnkM]?\s*[ΩF])(meg|[µupnkM]?)',v.replace('33 mΩ','0.033 Ω')).groups()
 val=round(float(n)*{'':1,'k':1000,'M':1e6,'meg':1e6,'p':1,'n':1000,'u':1e6,'µ':1e6}[u],4)
 groups[i][val].append((m,v,int(q),int(need.get(m,0))))
w=xlsxwriter.Workbook(str(Path(__file__).with_name('Inventory-by-value.xlsx')))
head=w.add_format({'bold':1,'bg_color':'#11564e','font_color':'white'})
for i,g in enumerate(groups):
 t=w.add_worksheet(['Resistors','Capacitors'][i]);t.freeze_panes(1,1);t.set_column(0,3,14);t.set_column(4,4,94)
 t.write_row(0,0,['Value','Mouser','Fit','Left','Remaining by part and specification'],head)
 total=[0]*3
 for j,(v,lines) in enumerate(sorted(g.items()),1):
  d=1e6 if v>=1e6 else 1000 if v>=1000 else 1
  unit=([{1:'Ω',1000:'kΩ',1e6:'MΩ'},{1:'pF',1000:'nF',1e6:'µF'}])[i][d]
  label=f'{v/d:g} {unit}' if v!=.033 else '33 mΩ'
  q=sum(x[2] for x in lines);used=sum(x[3] for x in lines)
  nums=[q,used,q-used];total=[a+b for a,b in zip(total,nums)]
  t.write_row(j,0,[label,*nums,' | '.join(f'{n-u} × {m} ({desc})' for m,desc,n,u in lines)])
  print(label,q,used,q-used)
 t.autofilter(0,0,j,5);t.write_row(j+1,0,['Total',*total],head);print(total)
 assert total==[[569,54,515],[283,46,237]][i]
w.close()
