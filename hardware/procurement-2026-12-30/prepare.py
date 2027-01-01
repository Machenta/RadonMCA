from pathlib import Path
from decimal import Decimal as D
import csv,os,zipfile,hashlib
os.chdir(Path(__file__).parent)
src=Path('../prototype-3')
def read(p):
 with open(p,encoding='utf-8-sig') as file:return list(csv.DictReader(file))
def write(name,rows):
 with open(name,'w',encoding='utf-8-sig',newline='') as f:csv.writer(f).writerows(rows)
rows=read(src/'Materials.csv')
parts={r['MPN or material']:r for r in rows if r['Section'] in ('Boards','Harness','Optional A')}
assert {m:int(r['Buy']) for m,r in parts.items()}=={r['MPN']:int(r['Qty']) for r in read(src/'Mouser-review.csv')}
for b in ['A19.3','F6.6']:
 expected={p['Ref'] for p in read(src/b/'fit.csv')}
 refs=[ref for r in parts.values() for ref in r[b].split()]
 assert len(refs)==len(set(refs)) and set(refs)==expected|({'JP4'} if b=='A19.3' else set())
 print(b,len(refs))
 p=src/b/(b+'-candidate.zip')
 assert hashlib.sha256(p.read_bytes()).hexdigest() in (p.parent/'connectivity.txt').read_text()
 with zipfile.ZipFile(p) as z:assert z.testzip()==None
for m,r in parts.items():assert int(r['Buy'])>=sum(len(r[b].split()) for b in ['A19.3','F6.6','C3.1'])
head=['Manufacturer Part Number','Quantity']
write('Mouser-import.csv',[head]+[[m,r['Buy']] for m,r in parts.items()])
Path('Mouser-paste.txt').write_text(''.join(m+'\t'+r['Buy']+'\n' for m,r in parts.items()))
write('Optional-spare-only.csv',[head,['60712002241502',1]])
write('Held-detector.csv',[head,['SLCD-61N5',1]])
write('Review-before-checkout.csv',[list(rows[0])]+[list(r.values()) for m,r in parts.items() if 'Check' in r['Evidence'] or m in ('1N4148','5000','C1206C681J5GAC')])
total=sum(D(r['Line € net']) for r in parts.values())
print(len(parts),sum(int(r['Buy']) for r in parts.values()),total,total*D('1.23'))
