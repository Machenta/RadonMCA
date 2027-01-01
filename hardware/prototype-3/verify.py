"""Measure J7-only KiCad 9 STEP exports with cadquery-ocp-novtk 8."""
from OCP.STEPControl import STEPControl_Reader
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.gp import gp_Pnt
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeBox
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from pathlib import Path
import os
os.chdir(Path(__file__).parent)
def solids(fname):
    step=STEPControl_Reader()
    step.ReadFile(fname)
    step.TransferRoots()
    it=TopExp_Explorer(step.OneShape(),TopAbs_SOLID)
    while it.More():
        s=it.Current()
        b=Bnd_Box()
        BRepBndLib.AddOptimal_s(s,b,False,False)
        yield s,tuple(round(x,5) for x in (*b.CornerMin().Coord(),*b.CornerMax().Coord()))
        it.Next()
def distance(a,b):
    d=BRepExtrema_DistShapeShape(a,b)
    assert d.IsDone()
    return d.Value()
for fname in ['A19.3-J7.step','F6.6-J7.step']:
    ss=list(solids(fname))
    print(fname)
    for _,bb in ss:print('solid bounds (mm)',bb)
    housing,= [s for s,b in ss if 9.64<b[3]-b[0]<9.66]
    pcb,= [s for s,b in ss if b[3]-b[0]>90]
    for s,b in ss:
        if s is pcb:continue
        common=BRepAlgoAPI_Common(s,pcb)
        assert common.IsDone()
        prop=GProp_GProps()
        BRepGProp.VolumeProperties_s(common.Shape(),prop)
        print('PCB overlap mm3',round(prop.Mass(),8))
        assert abs(prop.Mass())<1e-6
    # Solid disc envelope at pad and wider than actual 0.22 mm trace.
    pad=BRepPrimAPI_MakeCylinder(1.2,1.615).Shape()
    track=BRepPrimAPI_MakeBox(gp_Pnt(-.23,-.33,1.58),.46,6.4,.035).Shape()
    for label,obj in [('pad',pad),('trace',track)]:
        gap=distance(housing,obj)
        print(label,'to housing (mm)',round(gap,5))
        assert gap>.49
