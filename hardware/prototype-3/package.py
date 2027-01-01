from pathlib import Path
import hashlib,zipfile,os,csv
os.chdir(Path(__file__).parent)
assert len(list(csv.DictReader(open('corners.csv'))))==128
with zipfile.ZipFile('../PCB-A19.3-F6.6.zip','w',zipfile.ZIP_DEFLATED) as z:
 for name in ['A19.3','F6.6']:
  p=Path(name)/(name+'-candidate.zip')
  assert hashlib.sha256(p.read_bytes()).hexdigest() in (p.parent/'connectivity.txt').read_text()
  with zipfile.ZipFile(p) as fab:
   assert fab.testzip() is None
   for f in fab.namelist():assert fab.read(f)==(p.parent/'fab'/f).read_bytes()
 for f in sorted(Path('.').rglob('*')):
  if f.is_file() and f.suffix not in ('.pyc','.kicad_prl') and not f.name.endswith('HOLD.zip'):
   z.write(f)
 z.write('../slcd-c3.1/FAB.md','carrier-fab.md')
with zipfile.ZipFile('../PCB-A19.3-F6.6.zip') as z:assert z.testzip() is None
