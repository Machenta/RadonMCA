"""Generate matching KiCad 9 assembly copies with native DNP flags."""
from pathlib import Path
import re,shutil,subprocess
from variants import fitted
for v in ['Lite','Full']:
    folder=Path('assemblies')/v
    folder.mkdir(parents=True,exist_ok=True)
    for name in ['MCA.kicad_pro','MCA.kicad_sym','sym-lib-table','fp-lib-table']:
        shutil.copy(name,folder)
    shutil.copytree('Local.pretty',folder/'Local.pretty',dirs_exist_ok=True)
    def mark(m):
        part=m[0]
        r=re.search(r'\(property "Reference" "([^"]+)"',part)[1]
        if fitted(r,v):return part
        if part.startswith('(symbol'):return part.replace('(on_board yes)','(on_board yes)(dnp yes)')
        return re.sub(r'\(attr ([^)]+)\)',r'(attr \1 dnp)',part)
    for sheet in [Path('MCA.kicad_sch')]:
        (folder/sheet).write_text(re.sub(r'^\(symbol\(lib_id .*$',mark,sheet.read_text(),flags=re.M))
    data=re.sub(r'^\t\(footprint .*?^\t\)$',mark,Path('MCA.kicad_pcb').read_text(),flags=re.M|re.S)
    assert data.count(' dnp)')=={'Full':8,'Lite':20}[v]
    (folder/'MCA.kicad_pcb').write_text(data)
    subprocess.run(['kicad-cli','pcb','drc','--schematic-parity','--exit-code-violations','-o','drc.txt','MCA.kicad_pcb'],cwd=folder,check=True)
