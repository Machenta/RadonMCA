from pathlib import Path
import zipfile,hashlib,os
os.chdir(Path(__file__).parent.parent)
def package(name,paths,base=Path('.')):
 with zipfile.ZipFile(name,'w',zipfile.ZIP_DEFLATED) as z:
  for f in paths:
   if f.is_file() and not {'build','__pycache__'}.intersection(f.parts) and f.suffix not in ('.kicad_prl','.pyc'):z.write(f,f.relative_to(base))
 with zipfile.ZipFile(name) as z:
  assert z.testzip() is None
  print(name,len(z.namelist()))
for path,name in [('slcd-c3.1','SLCD-C3.1'),('afe-a19','AFE-A19')]:
 root=Path(path)
 package(name+'.zip',sorted(root.rglob('*')))
 package(name+'-trial-Gerbers.zip',sorted((root/'fab').glob('*')),root/'fab')
p=Path('validation-a19')
(p/'packages.sha256').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+str(f)+'\n' for f in sorted(p.glob('*/*-HOLD.zip'))+[p/'Portugal.xlsx',Path('AFE-A19.zip'),Path('SLCD-C3.1.zip')]))
paths=sorted(p.rglob('*'))+[Path('AFE-A19.zip'),Path('SLCD-C3.1.zip')]+[Path('mca-01f6.3')/n for n in ('fabrication.txt','MANUFACTURING.md','MCA.pdf','Full-Active-BOM.csv','Full-assembly.pdf','MCA.kicad_pcb','MCA.kicad_sch','MCA.kicad_pro','MCA.kicad_sym','fp-lib-table','sym-lib-table')]
package('Three-board-trial.zip',paths)
