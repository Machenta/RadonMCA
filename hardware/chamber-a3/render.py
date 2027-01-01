"""Blender 4.3 concept assembly in mm. Run blender -b -t 6 -P render.py."""
import bmesh, bpy as b, os,json,math as m
from mathutils import Vector
from pathlib import Path
os.chdir(Path(__file__).parent)
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=20;sc.cycles.use_denoising=False;sc.cycles.max_bounces=4
sc.render.resolution_x=1540;sc.render.resolution_y=1080;sc.render.resolution_percentage=100
sc.world=b.data.worlds.new('Studio');sc.world.use_nodes=True
sc.world.node_tree.nodes['Background'].inputs[0].default_value=(.65,.73,.85,1)
sc.world.node_tree.nodes['Background'].inputs[1].default_value=.55
sc.view_settings.view_transform='AgX';sc.view_settings.look='AgX - Medium High Contrast'
def mat(n,c,metal=0,r=.36):
 a=b.data.materials.new(n);a.use_nodes=True
 p=a.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*c,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=r;return a
dark=mat('Graphite',(.018,.029,.045),.28);black=mat('Epoxy',(.008,.013,.021));teal=mat('Detector solder mask',(.008,.155,.14));blue=mat('F2 solder mask',(.011,.077,.19));gold=mat('Gold',(.88,.52,.13),.8);silver=mat('Nickel',(.56,.64,.71),.8);white=mat('Ceramic',(.86,.87,.79));ink=mat('Ink',(.85,.96,.96));orange=mat('Orange',(.99,.23,.034));green=mat('Pico',(.028,.29,.135));tan=mat('Ceramic capacitor',(.54,.28,.105));floor=mat('Ground',(.62,.68,.74));die=mat('Silicon',(.017,.026,.1),.6,.15);cyan=mat('Signal',(.01,.56,.63))
def group(n):
 a=b.data.objects.new(n,None);sc.collection.objects.link(a);return a
base=group('Head');afe=group('Socket support');mca=group('03   F2 Full');pico=group('04   Pico');shell=group('Sensor');cap=group('06   Collar');cable=group('07   Low voltage leads')
g=base
def finish(o,c,bev=0):
 o.parent=g;o.data.materials.append(c)
 if bev:
  mod=o.modifiers.new('Edges','BEVEL');mod.width=bev;mod.segments=3
 return o
def shape(x,y,z,n=0,r=1,h=1):
 mesh=b.data.meshes.new('Solid')
 bm=bmesh.new()
 if n:bmesh.ops.create_cone(bm,cap_ends=True,segments=n,radius1=r,radius2=r,depth=h)
 else:bmesh.ops.create_cube(bm,size=1)
 bm.to_mesh(mesh);bm.free()
 o=b.data.objects.new('Part',mesh);sc.collection.objects.link(o);o.location=(x,y,z);return o
def box(x,y,z,a,d,h,c,v=.1):
 o=shape(x,y,z)
 for p in o.data.vertices:p.co.x*=a;p.co.y*=d;p.co.z*=h
 return finish(o,c,min(v,h*.42))
def cyl(x,y,z,r,h,c,n=48):
 return finish(shape(x,y,z,n,r,h),c,min(.18,r*.1,h*.2))
def ring(x,y,z,r,t,h,c):
 N=96;v=[];faces=[]
 for rad,dz in [(r,-h/2),(r,h/2),(r-t,h/2),(r-t,-h/2)]:
  for i in range(N):v.append((x+rad*m.cos(i*m.tau/N),y+rad*m.sin(i*m.tau/N),z+dz))
 for j in range(4):
  for i in range(N):
   a=j*N+i;d=j*N+(i+1)%N;faces.append((a,d,(d+N)%(4*N),(a+N)%(4*N)))
 mesh=b.data.meshes.new('Annulus');mesh.from_pydata(v,[],faces);o=b.data.objects.new('Ring',mesh);sc.collection.objects.link(o);return finish(o,c,.12)
def label(x,y,z,s,size,c=ink,angle=0):
 data=b.data.curves.new('Print','FONT');data.body=s;data.size=size;data.align_x='CENTER';data.align_y='CENTER';data.extrude=.016
 o=b.data.objects.new(s,data);sc.collection.objects.link(o);o.location=(x,y,z);o.rotation_euler.z=angle;return finish(o,c)
def wire(points,c,r=.56):
 d=b.data.curves.new('Wire','CURVE');d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=3
 sp=d.splines.new('BEZIER');sp.bezier_points.add(len(points)-1)
 for q,p in zip(sp.bezier_points,points):q.co=p;q.handle_left_type='AUTO';q.handle_right_type='AUTO'
 o=b.data.objects.new('Lead',d);sc.collection.objects.link(o);return finish(o,c)
def screw(x,y,z):
 cyl(x,y,z,2.7,1.3,silver);cyl(x,y,z+.67,1.25,.04,black,6)
# Standalone assembly. Z=0 is the board's upper surface.
g=base
box(0,0,-.8,24,24,1.6,teal,.25)
for x in [-9,9]:
 for y in [-9,9]:
  cyl(x,y,.01,1.14,.07,black);cyl(x,y,-3.55,2,3.8,dark)
for y,sign,color in [(2.5,'1   A',cyan),(-2.5,'2   K',orange)]:
 cyl(6,y,.05,1.125,.1,silver);cyl(6,y,1.015,1.19,2.03,black)
 cyl(6,y,2.16,1.397,.26,black);ring(6,y,2.68,.89,.41,.8,gold);cyl(6,y,2.38,.46,.05,black)
 cyl(6,y,-2.14,.38,1.1,silver)
 cyl(10,y,.1,1,.2,silver);cyl(10,y,.37,.45,.5,silver)
 label(1,y,.02,sign,1.4)
label(0,9,.02,'A12   /   HEAD',1.22);label(0,-9,.02,'NO HV',1.15)
g=afe
b.ops.wm.stl_import(filepath=os.path.abspath('../afe-a12/carrier/support.stl'))
finish(b.context.object,dark,.08)
for x in [-9,9]:
 for y in [-9,9]:
  cyl(x,y,11.86,1.93,1.58,dark);cyl(x,y,12.67,.88,.05,black,6)
g=shell
box(0,0,11.55,14.5,12.7,.96,white,.08)
for side in [-1,1]:box(-.85,side*5.875,12.44,10.8,.95,.82,white,.05)
box(-6.75,0,12.44,1,12.7,.82,white,.05);box(5.9,0,12.44,2.7,12.7,.82,white,.05)
box(-.85,0,12.055,10.55,10.55,.05,gold);box(-.85,0,12.115,10,10,.07,die)
for y in [-2.5,2.5]:
 cyl(6,y,6.07,.225,10,gold);cyl(6,y,12.9,.45,.11,gold)
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
for xyz,energy,size in [((-170,-200,280),1150000,190),((230,120,240),1000000,165),((-120,230,150),850000,120)]:
 b.ops.object.light_add(type='AREA',location=xyz);o=b.context.object;o.data.energy=energy;o.data.shape='DISK';o.data.size=size;aim(o,(0,0,0))
b.ops.object.camera_add();cam=b.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_end=2500
def render(name,target,offset,width):
 cam.location=Vector(target)+Vector(offset);aim(cam,target);cam.data.ortho_scale=width;sc.render.filepath=os.path.abspath(name+'.png')
 b.ops.render.render(write_still=True)
sc.render.resolution_x=1280;sc.render.resolution_y=920;sc.cycles.samples=14
def populated(data,cx,cy,z,flip):
 def xy(pair):return cx+pair[0]-49,cy+(pair[1]-38)*flip
 a=-flip
 for f in data:
  ref=f['ref'];fp=f['fp'];pads=list(map(xy,f['pads']));x,y=xy(f['xy'])
  if ref.startswith('H') or (flip==1 and ref=='D1'):continue
  for u,v in pads:
   cyl(u,v,z+a*.84,.79,.095,silver,16)
   if ref[0] in 'JT' or 'DIP' in fp or 'TO-92' in fp or 'THT' in fp or 'Axial' in fp:cyl(u,v,z-a*1.03,.61,.52,silver,12)
  if ref=='J6':
   box(x+1,y,z-4.2,6,5,7,white)
  elif ref.startswith('TP'):
   cyl(x,y,z+a*1.2,1.25,.8,black)
   wire([(x-1,y,z+a*1.3),(x-1.1,y,z+a*4.4),(x,y,z+a*5.2),(x+1.1,y,z+a*4.4),(x+1,y,z+a*1.3)],gold,.27)
   if a>0:label(x,y+2.6,z+.84,ref,1.15)
  elif ref=='J7':
   box(x,y,z+4,11,11,6,silver);cyl(x,y,z+10,5,10,silver);ring(x,y,z+16,4.9,.8,5,silver);cyl(x,y,z+16,3.4,3.5,white);cyl(x,y,z+17,1,2,gold)
  elif ref.startswith('J') and not ref.startswith('JP'):
   if 'JST' in fp:box(x+1.25,y,z+a*4.3,7.5,6,6.8,white);box(x+1.25,y,z+a*7.7,5.6,4,.1,dark)
   for u,v in pads:box(u,v,z+a*2,2.5,2.5,2.5,black);box(u,v,z+a*5.4,.62,.62,5.8,gold)
  elif ref.startswith('U'):
   if 'TO-92' in fp:cyl(x+2.54,y,z+a*4.1,2.45,5,black,20)
   else:
    x=sum(t[0] for t in pads)/8;y=sum(t[1] for t in pads)/8
    for u,v in pads:box(u,v,z+a*1.6,2.1,.45,1.35,silver)
    dip='DIP' in fp;box(x,y,z+a*2.35,6.5 if dip else 4,9.5 if dip else 5,2.55,black,.33)
    if a>0:label(x,y,z+3.67,ref,1.4)
  else:
   if len(pads)!=2:continue
   (u,v),(s,t)=pads;x=(u+s)/2;y=(v+t)/2
   if 'THT' in fp or ref.startswith('D'):box(x,y,z+a*2.8,6.8,3,3.4,orange if ref.startswith('C') else black,.5)
   else:
    box(x,y,z+a*1.39,3.2,1.72,1.0,tan if ref.startswith('C') else black)
    for dx in [-1.34,1.34]:box(x+dx,y,z+a*1.4,.57,1.76,1.03,silver)
al=mat('Cast aluminium',(.53,.57,.60),.52,.47)
stone=mat('Example coupon',(.49,.31,.16),0,.8)
body=group('1550WF casting');plate=group('Removable lid');pcb=group('A12');dish=group('Sample pan')
g=body
ground=box(0,0,-4,6000,6000,7.9,floor)
box(0,0,1,169,119,2,al,.94)
walls=[]
for i in (-1,1):
 walls.append(box(0,i*59.25,51,171,2.5,100,al,1.1))
 box(i*84.25,0,51,2.5,116,100,al,1)
 for x in (-80.49,0,80.49):
  cyl(x,i*55.5,51,4.85,100,al)
  cyl(x,i*55.5,101.02,1.8,.1,dark)
g=plate
box(0,0,54.1,171,121,2,al,1)
for i in (-1,1):
 box(0,i*58.9,52.05,170,2.7,2.1,black,.4)
 box(i*83.7,0,52.05,2.8,116,2.1,black,.4)
 for x in (-80.49,0,80.49):
  cyl(x,i*55.5,52,4.7,2,black)
  screw(x,i*55.5,55.55)
box(-56,0,55.23,35,81,.24,dark)
box(-56,36,55.4,28,1,.12,orange)
for x,msg,size in [(-64,'RADON   /   MCA',4),(-55,'EXHALATION',3.3),(-46,'A3   /   PASSIVE',2.2)]:
 label(x,0,55.43,msg,size,ink,m.pi/2)
for o in (base,afe,shell):
 o.parent=plate;o.location=(0,0,47.65);o.rotation_euler.x=m.pi
cyl(10,0,54,3.8,5,dark)
for i,c in [(-1,cyan),(1,orange)]:
 wire([(10,i*2.5,49.25),(10,i*2,50),(10,i,52),(10,i,58),(5,i,60),(0,i,63)],c,.45)
g=pcb
box(28,-8,71.9,98,76,1.6,teal,.35)
for x in (-17,73):
 for y in (-42,26):
  cyl(x,y,63.1,2.95,16,silver,6);screw(x,y,73.3)
populated(json.load(open('positions.json'))[0],28,-8,71.9,-1)
label(30,-42,72.74,'A12    /    CHARGE AMPLIFIER',2.25)
insert=group('Passive vessel')
ins=mat('Insulating body',(.025,.24,.31),.1)

cutparts=[]
# Revolve the cross section, keeping a second, half-open version for illustration.
def lathe(profile,color):
 for half in [False,True]:
  steps=128 if not half else 64
  pts=[];faces=[];k=len(profile)
  for i in range(steps+int(half)):
   a=m.tau*i/128
   for r,z in profile:pts.append((max(.001,r)*m.cos(a),max(.001,r)*m.sin(a),z))
  for i in range(steps):
   j=(i+1)%(steps+int(half))
   for q in range(k):
    t=(q+1)%k
    faces.append((i*k+q,j*k+q,j*k+t,i*k+t))
  if half:faces.extend([tuple(range(k)),tuple(reversed(range(steps*k,(steps+1)*k)))])
  mesh=b.data.meshes.new('Profile');mesh.from_pydata(pts,[],faces);o=b.data.objects.new('Section' if half else 'Whole',mesh);sc.collection.objects.link(o);finish(o,color,.06);o.hide_render=half;o.hide_viewport=half;cutparts.append(o)
g=insert
lathe([(0,2),(45,2),(45,85.5),(35,85.5),(35,12),(0,12)],ins)
g=dish
lathe([(0,12),(34,12),(34,20),(32,20),(32,14),(0,14)],white)
cyl(0,0,17,31.8,6,stone,128)
g=cap
lathe([(18,85.5),(45,85.5),(45,103),(18,103)],ins)
g=body
sc.cycles.samples=18
plate.location.z=pcb.location.z=50
render('closed',(0,0,60),(123,-274,180),293)
b.ops.wm.save_as_mainfile(filepath=os.path.abspath('Chamber-A3.blend'))
def visible(a,show):
 for o in a.children:
  o.hide_render=not show
  if o.type=='EMPTY':visible(o,show)
visible(plate,False);visible(pcb,False);visible(cap,False)
render('open',(0,0,61),(110,-270,300),245)
visible(plate,True);visible(pcb,True)
for a in cap.children:a.hide_render=a.hide_viewport
for a in body.children:
 if a.location.y<-54 and abs(a.location.x)<1:a.hide_render=True
for a in cutparts:a.hide_render=not a.hide_render
b.ops.object.light_add(type='AREA',location=(-24,-165,38));o=b.context.object;o.data.energy=210000;o.data.size=84;aim(o,(0,0,35))
render('section',(0,0,63),(35,-300,53),231)
render('detail',(0,0,80),(-5,-300,14),142)
o.hide_render=True
for a in body.children:a.hide_render=False
for a in cutparts:a.hide_render=not a.hide_render
insert.location.z=112;dish.location.z=205;cap.location.z=157
plate.location.z=237;pcb.location.z=267
render('exploded',(0,0,167),(140,-340,140),540)
