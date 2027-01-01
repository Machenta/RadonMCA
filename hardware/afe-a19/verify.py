from xml.etree import ElementTree as ET
import csv
from pathlib import Path
t=ET.parse('MCA.xml')
pop={x.get('ref'):x.findtext('value') for x in t.findall('components/comp') if x.find('property[@name="dnp"]') is None}
rows=list(csv.reader(open('fit.csv')))[1:]
assert pop=={r[0]:r[1] for r in rows} and len(rows)==len(pop)
pads={(p.get('ref'),p.get('pin')):n.get('name').lstrip('/') for n in t.findall('nets/net') for p in n.findall('node')}
for ref,v,a,b in [('R8','18meg','SUM','CSA'),('R21','511k','SUM','CSA'),('R22','357','CSA','PZ'),('R11','12.7k','CSA','PZ'),('R24','1.5k','ANODE','SUM')]:
 assert (pop[ref],pads[ref,'1'],pads[ref,'2'])==(v,a,b)
assert (pads['J6','1'],pads['J6','2'])==('ANODE','BIAS')
print(len(rows),'fitted parts verified')
def clean(f):
 return [l for l in f.read_text().splitlines() if not any(k in l for k in ('CreationDate','ProjectId','Created by','DRILL file'))]
base=Path('../preflight-a18/A18')
if base.exists():
 for p in Path('fab').glob('*'):
  if p.suffix in ('.gbr','.drl') and 'Silkscreen' not in p.name:
   assert clean(p)==clean(base/p.name),p
   print(p.name,'unchanged')
