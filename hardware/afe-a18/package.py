"""Bundle A18 plus the unchanged sibling inputs required by the simulations and carrier checks."""
from pathlib import Path
import os,zipfile
os.chdir(Path(__file__).resolve().parent.parent)
p=Path('afe-a18')
files=[q for q in p.rglob('*') if q.is_file() and not {'__pycache__','build'}.intersection(q.parts) and q.suffix not in ('.zip','.kicad_prl') and not q.name.startswith('~')]
files.extend(q for q in Path('afe-a12/carrier').rglob('*') if q.is_file() and q.suffix!='.kicad_prl')
files.extend(Path(q) for q in ['afe-a12/README.md','mca-01f5/Full.cir','mca-01f5/Lite.cir','chamber-a3/pico/pulse.h'])
files.extend(q for q in Path('preflight-a18').rglob('*') if q.is_file() and '__pycache__' not in q.parts)
if (p/'A18-prototype-Gerbers.zip').exists():files.append(p/'A18-prototype-Gerbers.zip')
with zipfile.ZipFile(p/'AFE-A18.zip','w',zipfile.ZIP_DEFLATED) as z:
 for q in sorted(files):z.write(q)
with zipfile.ZipFile(p/'AFE-A18.zip') as z:
 assert z.testzip() is None
 print(len(z.namelist()),'files')
