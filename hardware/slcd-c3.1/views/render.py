import bpy as b, os, math
from mathutils import Vector
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene
s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=False
s.render.resolution_x=1440;s.render.resolution_y=1000
s.world=b.data.worlds.new('Studio');s.world.color=(.46,.52,.62)
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
def mat(n,c,m=0,r=.38):
 a=b.data.materials.new(n);a.use_nodes=True
 p=a.node_tree.nodes.get('Principled BSDF').inputs
 p['Base Color'].default_value=(*c,1);p['Metallic'].default_value=m;p['Roughness'].default_value=r
 return a
pcb=mat('Solder mask',(.009,.117,.088));au=mat('ENIG',(.96,.53,.085),.85,.3);leaf=mat('Spring',(.97,.46,.057),.72,.29)
plastic=mat('Frame',(.24,.34,.43));nylon=mat('Nylon',(.86,.85,.77));si=mat('Silicon',(.012,.036,.13),.55,.21)
edge=mat('Die edge',(.136,.17,.23),.53);sn=mat('Tin',(.6,.64,.65),.83);bg=mat('Backdrop',(.57,.62,.67))
def finish(m,v):
 o=b.context.object;o.data.materials.append(m)
 if v:
  a=o.modifiers.new('Edges','BEVEL');a.width=v;a.segments=4;a.harden_normals=True
  o.modifiers.new('Normals','WEIGHTED_NORMAL')
 return o
def cube(p,d,m,v=.02):
 b.ops.mesh.primitive_cube_add(size=1,location=p);o=b.context.object;o.dimensions=d;b.ops.object.transform_apply(location=False,rotation=False,scale=True);return finish(m,v)
def cyl(p,r,h,m,v=.03):
 b.ops.mesh.primitive_cylinder_add(vertices=64,radius=r,depth=h,location=p);return finish(m,v)
def stl(path,m):
 b.ops.wm.stl_import(filepath=os.path.abspath(path));b.ops.object.mode_set(mode='EDIT');b.ops.mesh.select_all(action='SELECT');b.ops.mesh.remove_doubles(threshold=.0001);b.ops.mesh.normals_make_consistent();b.ops.object.mode_set(mode='OBJECT');return finish(m,0)
stl('board.stl',pcb)


cube((-4.63,8.7,.0175),(1.6,1.8,.035),au,.01)
cube((8.5,0,-1.6175),(2,1.8,.035),au,.01)
cube((0,-7.95,-4.1),(5.9,4.5,5),nylon,.16)
for x in [-1,1]:
 cyl((x,-8.5,.04),.62,.08,au)
 cyl((x,-8.5,.9),.235,1.8,sn)
 b.ops.mesh.primitive_cone_add(vertices=48,radius1=.59,radius2=.25,depth=.46,location=(x,-8.5,.31));finish(sn,.045)
for x,y,t in [(2.4,10,'SLCD-61N5'),(2.4,8,'C3.1  NO HV'),(-4.63,10.85,'X1 A'),(-3,-10.6,'1 A'),(3,-10.6,'2 K')]:
 b.ops.object.text_add(location=(x,y,.013));a=b.context.object.data;a.body=t;a.size=1.4;a.align_x='CENTER';a.align_y='CENTER';a.materials.append(nylon)
die=[cube((0,0,.315),(10.24,10.24,.4),edge),cube((.34,0,.515),(9.4,9.34,.005),si,.002),cube((-4.63,0,.52),(.38,9.4,.01),au,.003)]

wire=mat('Copper',(.98,.34,.075),.7,.26)
stake=mat('Insulating anchor',(.04,.39,.45),.06,.31)
silver=mat('Ag adhesive',(.34,.36,.4),.45,.42)
for x in [-5.52,5.52]:
 for y in [-5.52,5.52]:
  if x<0 and y>0:continue
  cube((x*.91,y,.01),(1,.13,.02),nylon,.003);cube((x,y*.91,.01),(.13,1,.02),nylon,.003)
def dot(p,d,m):
 b.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=32,location=p);o=finish(m,0);o.scale=d;b.ops.object.shade_smooth();return o

b.ops.object.text_add(location=(8.5,3,-1.615),rotation=(0,math.pi,0));a=b.context.object.data;a.body='X2 K';a.size=1.4;a.align_x='CENTER';a.align_y='CENTER';a.materials.append(nylon)
for x in [-4.25,4.25]:
 for y in [-4.25,4.25]:cyl((x,y,.0575),.44,.115,stake,.035)
cube((0,0,.115),(10.2,10.2,.005),sn,.002)
dot((-4.63,8.7,.04),(.43,.58,.18),sn)
dot((-4.63,6.75,.008),(.38,.4,.84),stake)
cube((-4.63,1.4,.58),(.24,1.38,.115),sn,.055)
dot((8.5,0,-1.64),(.58,.42,.18),sn)
dot((4.25,0,-1.61),(.4,.38,.42),stake)
dot((5.6,0,-1.61),(.4,.38,.245),stake)
cube((.1,0,.04),(1.7,.55,.15),sn,.074)
cube((-3.325,6.75,.008),(.65,.18,.016),nylon,.003)
for x in (4.25,5.6):cube((x,1.375,-1.608),(.18,.65,.016),nylon,.003)
def flex(name,path):
 cu=b.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=48;cu.bevel_depth=.04;cu.bevel_resolution=6
 sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(path)-1)
 for pt,xyz in zip(sp.bezier_points,path):
  pt.co=xyz;pt.handle_left_type=pt.handle_right_type='AUTO'
 lead=b.data.objects.new(name,cu);s.collection.objects.link(lead);cu.materials.append(wire)
flex('Anode',[(-4.63,y,z) for y,z in [(8.8,.12),(7.7,.21),(6.75,.72),(6.29,.78),(5.5,.84),(5.05,.86),(3.5,.75),(1.98,.58),(1.4,.57),(.8,.57)]])
flex('Cathode',[(x,0,z) for x,z in [(-.6,.05),(.7,.05),(1.18,-.21),(1.94,-1.57),(2.6,-1.99),(3.5,-2.05),(4.25,-1.89),(5.6,-1.73),(7,-1.73),(8.6,-1.73)]])
floor=cube((0,0,-7.15),(500,500,1),bg)
def aim(o,t):o.rotation_euler=(Vector(t)-o.location).to_track_quat('-Z','Y').to_euler()
for p,w,size in [((-20,-12,32),17500,24),((15,18,26),13000,18),((-6,25,9),4900,12)]:
 b.ops.object.light_add(type='AREA',location=p);o=b.context.object;o.data.energy=w;o.data.shape='DISK';o.data.size=size;aim(o,(0,0,0))
b.ops.object.camera_add();s.camera=c=b.context.object;c.data.type='ORTHO'
def render(n,t,d,scale):
 c.location=Vector(t)+Vector(d);aim(c,t);c.data.ortho_scale=scale;s.render.filepath=os.path.abspath(n+'.png');b.ops.render.render(write_still=True)

s.render.resolution_y=854

render('Carrier',(0,0,0),(-8,-34,54),50)
render('Anode',(-4.63,4.8,.37),(-36,-9,24),11)
floor.location.z=7
for ob in b.data.objects:
 if ob.type=='LIGHT':ob.location.z*=-1;aim(ob,(0,0,0))
render('Cathode',(3.7,0,-.8),(1,12,-39),14.2)
render('Back',(0,0,-1),(6,15,-52),49)
