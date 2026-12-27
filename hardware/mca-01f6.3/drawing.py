"""Filter the serialized KiCad footprints for the assembly-only plot."""
from pathlib import Path
import re,sys
from variants import fitted
v=sys.argv[1]
def select(m):
    ref=re.search(r'\(property "Reference" "([^"]+)"',m[0])[1]
    return m[0] if fitted(ref,v) else ''
data=Path('MCA.kicad_pcb').read_text()
data=re.sub(r'^\t\(footprint .*?^\t\)$',select,data,flags=re.M|re.S)
assert data.count('\n\t(footprint ')==4+{'Lite':69,'Full':81}[v]
Path('build/'+v+'.kicad_pcb').write_text(data.replace('4 LAYER   -   PROTOTYPE',v.upper()+'   /   FITTED PARTS'))
