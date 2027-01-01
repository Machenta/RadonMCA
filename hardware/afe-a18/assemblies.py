"""Generate two mutually exclusive input populations on one PCB."""
import csv,re,shutil,subprocess
from pathlib import Path
from parts import ac_parts,options
rows=list(csv.DictReader(open('bom.csv')))
for mode,unused in [('Direct',ac_parts),('Coupled',{'J6','J5','J2','R24'}),('Filtered',{'R24'})]:
    omit=unused|set(options)|{'JP4'}
    folder=Path(mode)
    folder.mkdir(exist_ok=True)
    for name in ['MCA.kicad_pro','MCA.kicad_sym','sym-lib-table','fp-lib-table']:
        shutil.copy(name,folder)
    shutil.copytree('Local.pretty',folder/'Local.pretty',dirs_exist_ok=True)
    def mark(m):
        part=m[0]
        ref=re.search(r'\(property "Reference" "([^"]+)"',part)[1]
        if part.startswith('(symbol'):
            return re.sub(r'\(dnp (yes|no)\)','(dnp '+('yes' if ref in omit else 'no')+')',part)
        part=part.replace(' dnp)',')')
        if ref in omit:part=re.sub(r'\(attr ([^)]+)\)',r'(attr \1 dnp)',part)
        return part
    s=re.sub(r'^\(symbol\(lib_id .*$',mark,Path('MCA.kicad_sch').read_text(),flags=re.M)
    b=re.sub(r'^\t\(footprint .*?^\t\)$',mark,Path('MCA.kicad_pcb').read_text(),flags=re.M|re.S)
    assert b.count(' dnp)')==s.count('(dnp yes)')==len(omit)
    (folder/'MCA.kicad_sch').write_text(s)
    (folder/'MCA.kicad_pcb').write_text(b)
    with (folder/'fit.csv').open('w') as f:
        out=csv.DictWriter(f,fieldnames=rows[0]);out.writeheader()
        for row in rows:
            if row['Ref'] not in omit:
                out.writerow(dict(row,Notes=row['Notes'].removeprefix('DNP. ')))
    for args in [['pcb','drc','--schematic-parity','--all-track-errors','--exit-code-violations','-o','drc.txt','MCA.kicad_pcb'],
                 ['sch','erc','--exit-code-violations','-o','erc.txt','MCA.kicad_sch'],
                 ['sch','export','pdf','-o','MCA.pdf','MCA.kicad_sch'],
                 ['sch','export','netlist','--format','kicadxml','-o','MCA.xml','MCA.kicad_sch']]:
        subprocess.run(['kicad-cli',*args],cwd=folder,check=True)
