"""Verify every old net and fit reference, make an unpriced Full Active purchase list."""
import csv,os,pcbnew as k
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
old=k.LoadBoard('../F6.6/MCA.kicad_pcb')
new=k.LoadBoard('MCA.kicad_pcb')
def pins(b):
 return {(p.GetParentFootprint().GetReference(),p.GetNumber()):p.GetNetname() for p in b.GetPads() if p.GetNumber()}
expected=pins(old)
assert expected['U6','5']=='unconnected-(U6-NR-Pad5)'
expected['U6','5']='NR'
for ref,n in [('C28','NR'),('C29','VREF'),('C30','MID2'),('C31','MID2')]:
 expected[ref,'1']=n
 expected[ref,'2']='0'
assert expected==pins(new)
print(len(expected),'unique pin assignments match, including U6.5 and new capacitors')
def placements(b):
 return {f.GetReference():(k.ToMM(f.GetPosition()),f.GetOrientationDegrees(),f.GetLayer(),f.GetFPID().GetUniStringLibId()) for f in b.GetFootprints()}
prev,now=placements(old),placements(new)
assert [r for r in prev if prev[r]!=now[r]]==['U9']
fit=list(csv.DictReader(open('fit.csv')))
assert {r['Ref'] for r in fit}=={f.GetReference() for f in new.GetFootprints() if not f.IsDNP() and not f.GetReference().startswith('H')}
for r in fit:
 ref=r['Ref']
 f=new.FindFootprintByReference(ref)
 assert f.GetValue()==r['Value'] and now[ref][-1]==r['KiCad footprint']
 for term in r['Physical pins'].split():
  pin,net=term.split('=')
  actual=expected[ref,pin]
  assert net==actual or (net=='NC' and actual.startswith('unconnected-'))
parts={ref:r['MPN or material'] for r in csv.DictReader(open('../Materials.csv',encoding='utf-8-sig')) if r['Section']=='Boards' for ref in r['F6.6'].split()}
for mpn,refs in [('OPA2320AIDR','U3 U4'),('GRM32ER61A107ME20L','C8 C9 C14 C15 C19 C20 C30 C31'),('WSL1206R0330FEA','R12 R15'),('C1210C105K3RACTU','C28 C29')]:
 for ref in refs.split():parts[ref]=mpn
assert set(parts)=={r['Ref'] for r in fit}
with open('parts.csv','w') as stream:
 w=csv.writer(stream);w.writerow(['MPN','Qty for one','F6.7 Full Active'])
 for part in sorted(set(parts.values())):
  refs=sorted(ref for ref in parts if parts[ref]==part)
  w.writerow([part,len(refs),' '.join(refs)])
print('Only U9 moved among pre-existing parts. All',len(parts),'fit rows match. All have purchasing references.')
