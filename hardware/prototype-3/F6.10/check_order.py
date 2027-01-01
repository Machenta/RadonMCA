"""Run from F6.10 using KiCad 9's Python environment."""
from collections import Counter
import csv
import pcbnew as k

def rows(path):
    with open(path,encoding='utf-8-sig',newline='') as f:
        return list(csv.reader(f))[1:]

def pins(path):
    board=k.LoadBoard(path+'.kicad_pcb')
    return Counter((f.GetReference(),p.GetNumber(),p.GetNetname(),p.GetPosition().x,p.GetPosition().y)
                   for f in board.GetFootprints() for p in f.Pads())

for old,new in [('../A19.3/MCA','../A19.4/MCA'),('../F6.9/MCA','MCA'),
                ('../../slcd-c3.1/Carrier','../../slcd-c3.2/Carrier')]:
    assert pins(old)==pins(new),new
fit=[{r[0]:r[1] for r in rows(path)} for path in ['../A19.4/fit.csv','fit.csv']]
fit[0]['JP4']='0 after checks'
fit.append({'J1':'B2B-PH-K','DUT':'SLCD-61N5'})
seen=[Counter() for _ in fit]
cart=rows('Mouser-F6.10.csv')
buy={m:int(q) for m,q in cart}
assert len(cart)==len(buy)
expected={}
out=[]
for section,m,q,desc,*rest in rows('Components.csv'):
    if section=='Detector':
        assert (m,q,rest[:3]) == ('SLCD-61N5','1',['','','DUT'])
    assert m not in expected
    expected[m]=int(q)
    required=int(section=='Harness')
    refs=[]
    for i,field in enumerate(rest[:3]):
        for ref in field.split():
            seen[i][ref]+=1
            required+=1
            refs.append(['AFE','MCA','Carrier'][i]+' '+ref+' '+fit[i][ref])
    assert buy[m]>=required,m
    out.append([m,required,buy[m],buy[m]-required,desc,' | '.join(refs) or section])
assert expected==buy
for actual,wanted in zip(seen,fit):
    assert actual==Counter(wanted.keys()),actual-Counter(wanted.keys())
print(len(cart),'lines',list(map(len,fit)),sum(r[1] for r in out),'required including shunt',sum(buy.values()),'ordered quantities in file')
with open('Order-check.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['MPN','One set','Cart','Extra','Description','References and design values'])
    w.writerows(out)
with open('One-set.csv','w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['MPN','Qty'])
    w.writerows((m,n) for m,n,*_ in out if n)

# Distinguish common short part numbers without changing manufacturer identities.
sku={'SLCD-61N5':'846-SLCD-61N5','C1206C681J5GAC':'80-C1206C681J5GAC','LM78L05ACZ/LFT4':'926-LM78L05ACZ/LFT4','5000':'534-5000','1N4148':'512-1N4148','TLV809EA43DBZR':'595-TLV809EA43DBZR','CC1206BRNPO9BN1R0':'603-CC126BRNPO9BN1R0','ERA-8AEB3570V':'667-ERA-8AEB3570V','OPA2322AID':'595-OPA2322AID'}
for label,col in [('minimum',1),('inventory',2)]:
    with open('Import-'+label+'.csv','w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['Mouser Part Number','Manufacturer Part Number','Quantity'])
        for row in out:
            m=row[0]
            if row[col]:w.writerow([sku.get(m,''),m,row[col]])
