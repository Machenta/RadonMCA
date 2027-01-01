# Run from views in Blender to sample nominal wire centre lines.
from pathlib import Path
exec(Path('render.py').read_text().split("render('Carrier'")[0])
from mathutils.geometry import interpolate_bezier
for name in ['Anode','Cathode']:
 curve=b.data.objects[name].data
 pts=curve.splines[0].bezier_points
 xyz=[p for a,z in zip(pts,pts[1:]) for p in interpolate_bezier(a.co,a.handle_right,z.handle_left,z.co,401)]
 if name=='Anode':
  distances=[math.hypot(y-5.12,z-.515) for x,y,z in xyz]
 else:
  distances=[math.hypot(max(0,3.5-x),max(0,-1.6-z,z)) for x,y,z in xyz]
 clearance=min(distances)-curve.bevel_depth
 print('Nominal',name,'wire surface to',('upper silicon edge' if name=='Anode' else 'rear mask along run to X2'),round(clearance,3),'mm')
 assert clearance>0
 if name=='Cathode':
  print('Nominal clearance at aperture exit',round(-min(xyz,key=lambda p:abs(p.x-3.5)).z-1.6-curve.bevel_depth,3),'mm')
