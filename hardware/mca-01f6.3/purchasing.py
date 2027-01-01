"""Generate one grouped candidate list per actual assembly. Stock and prices are unverified."""
import csv,json,itertools
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote
os_path=Path(__file__).parent
catalog=json.loads((os_path/'candidates.json').read_text())
for v,m in itertools.product(('Full','Lite'),('Active','Wide','Hybrid','Damped')):
    groups=defaultdict(list)
    parts=list(csv.DictReader(open(os_path/f'{v}-{m}-BOM.csv')))
    for row in parts:
        r,x,fp=row['Ref'],row['Value'],row['KiCad footprint']
        note=''
        if r=='J4':
            mpn='B2P-VH'
            note='Check 1.70 mm finished holes and latch clearance'
        elif r in ('C2','C25','C26','C27'):
            mpn='C1206C'+{'270p':'271','200p':'201','680p':'681','1n':'102','470p':'471','4.7n':'472'}[x]+'J5GACTU'
        elif r in ('R32','R33'):
            mpn={'0':'RC1206JR-070RL','1.5k':'RC1206FR-071K5L'}[x]
        else:
            val,foot,mpn,note=catalog[r]
            assert (val,foot)==(x,fp),r
        groups[mpn,x,fp,note].append(r)
    outfile=os_path/'purchase'/f'{v}-{m}.csv'
    outfile.parent.mkdir(exist_ok=True)
    with outfile.open('w') as f:
        out=csv.writer(f)
        out.writerow(['Qty','References','Value','Candidate MPN or material','Footprint','Constraint','Portugal lookup'])
        def link(p):return 'https://www.digikey.pt/en/products/result?keywords='+quote(p,safe='')
        for (p,x,fp,note),refs in sorted(groups.items()):
            out.writerow([len(refs),' '.join(refs),x,p,fp,note,'' if p.startswith('FORMED') else link(p)])
        assert sum(map(len,groups.values()))==len(set(r['Ref'] for r in parts))==len(parts)
        out.writerow([1,'Harness','2-way housing','VHR-2N','','5 V only',link('VHR-2N')])
        out.writerow([2,'Harness','crimp','SVH-21T-P1.1','','22-18 AWG, check insulation OD and tooling',link('SVH-21T-P1.1')])
