"""Generate fresh F6.3 decks from its KiCad sheet in a scratch directory."""
from pathlib import Path
import shutil,subprocess
src=Path('../mca-01f6.3')
tmp=Path('build/mca')
(tmp/'build').mkdir(parents=True,exist_ok=True)
for f in ['simulate.py','spice_run.py','variants.py','MCA.kicad_sch','build/SBOM885.zip']:shutil.copy(src/f,tmp/f)
subprocess.run(['python3','-c','''import simulate as m
for g in (1,2,4,8):
 (m.work/f"Full_noise{g}.cir").write_text(m.linear_net(g))
 (m.work/f"Full_shape_{g}_1_5_0.cir").write_text(m.make(g,1,5,1.2,"shape",0)[0])
''','Full'],cwd=tmp,check=True)
