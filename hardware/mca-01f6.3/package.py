from pathlib import Path
import zipfile
with zipfile.ZipFile('../mca-01f6.3.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(Path('.').rglob('*')):
  if p.is_file() and not {'build','__pycache__','fab'}.intersection(p.parts) and p.suffix not in ['.zip','.kicad_prl'] and not p.name.startswith('~'):z.write(p,'mca-01f6.3/'+str(p))
with zipfile.ZipFile('../mca-01f6.3.zip') as z:
 assert z.testzip() is None
 print(len(z.namelist()),'files')
