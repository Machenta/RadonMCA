from gerbonara import GerberFile
from pathlib import Path
from collections import Counter
import os
os.chdir(Path(__file__).parent)
def geo(p):
 return Counter(repr(i) for o in GerberFile.open(p).objects for i in o.to_primitives())
for f in Path('F6.5/fab').glob('*Cu.gbr'):
 a,b=geo(f),geo(Path('../fit-trial/F6.4/fab')/f.name)
 assert a==b,(f,len(a-b),str(next(iter(a-b),''))[:220])
 print(f,'same copper primitives')
