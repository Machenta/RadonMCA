"""Ensure unrelated pad nets, footprints, values and routes did not change."""
from pathlib import Path
import os,pcbnew as k
os.chdir(Path(__file__).parent)
def snapshot(path):
 board=k.LoadBoard(str(path/'MCA.kicad_pcb'))
 parts={f.GetReference():(f.GetValue(),f.GetFPIDAsString(),tuple(f.GetPosition()),f.GetOrientationDegrees()) for f in board.GetFootprints()}
 pins=sorted((f.GetReference(),p.GetNumber(),p.GetNetname()) for f in board.GetFootprints() for p in f.Pads())
 tracks=sorted((t.GetNetname(),tuple(t.GetStart()),tuple(t.GetEnd()),(t.GetWidth(k.F_Cu),t.GetDrillValue()) if isinstance(t,k.PCB_VIA) else t.GetWidth(),t.GetLayer()) for t in board.GetTracks())
 return parts,pins,tracks
for old,new in [('A19.2','A19.3'),('F6.5','F6.6')]:
 a,p,t=snapshot(Path('../prototype-2')/old)
 b,q,u=snapshot(Path(new))
 assert p==q and t==u and a.keys()==b.keys()
 changed={x for x in a if a[x]!=b[x]}
 assert changed==({'J7','R1'} if new=='A19.3' else {'J7'}),changed
 assert a['J7'][2:]==b['J7'][2:]
 print(new,len(p),'pads,',len(t),'route elements, changed parts',sorted(changed))
