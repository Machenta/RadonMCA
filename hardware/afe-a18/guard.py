"""Measure filled front GUARD copper 1 mm outside C17 pad 1 on a rectangular contour."""
import pcbnew as k
def coverage(board):
 zone=next(z for z in board.Zones() if z.GetLayer()==k.F_Cu and z.GetNetname()=='GUARD')
 copper=zone.GetFilledPolysList(k.F_Cu)
 pad=board.FindFootprintByReference('C17').FindPadByNumber('1')
 assert pad.GetNetname()=='SUM'
 x,y=k.ToMM(pad.GetPosition())
 a,b=[d/2+1 for d in k.ToMM(pad.GetSize())]
 points=[]
 for sign in (-1,1):
  for d in range(round(200*a)):
   points.append((x-a+d/100,y+sign*b))
  for d in range(round(200*b)):
   points.append((x+sign*a,y-b+d/100))
 return copper.Area()/1e12, sum(copper.Contains(k.VECTOR2I_MM(i,j)) for i,j in points)/len(points)
if __name__=='__main__':
 import sys
 for file in sys.argv[1:] or ['MCA.kicad_pcb']:
  print(file,coverage(k.LoadBoard(file)))
