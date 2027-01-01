import os,json,pcbnew as k
from pathlib import Path
os.chdir(Path(__file__).parent)
def read(file):
 b=k.LoadBoard(file)
 def pos(p):return [round(t-50,4) for t in k.ToMM(p.GetPosition())]
 return [dict(ref=f.GetReference(),fp=str(f.GetFPID().GetLibItemName()),xy=pos(f),pads=[pos(p) for p in f.Pads()],ang=f.GetOrientationDegrees()) for f in b.GetFootprints() if not f.IsDNP() or f.GetReference() in ('JP3','JP4')]
json.dump([read('../afe-a12/MCA.kicad_pcb')],open('positions.json','w'),indent=1)
