"""C3.1 bare-board connectivity from positive metric Gerbers. KiCad 9, Gerbonara 1.6.3, Shapely 2.2."""
from pathlib import Path
import csv, hashlib, math, os, subprocess, tempfile, zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
import pcbnew as k
from gerbonara import GerberFile, ExcellonFile
from shapely import Point, LineString, Polygon, box, union_all, get_parts

os.chdir(Path(__file__).resolve().parent)
if not __debug__:
    raise RuntimeError('Assertions required')
archive = Path('../SLCD-C3.1-trial-Gerbers.zip')
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)
    subprocess.run(['kicad-cli','sch','export','netlist','--format','kicadxml',
                    '-o',path/'nets.xml','Carrier.kicad_sch'],check=True)
    expected = {(node.get('ref'),node.get('pin')):net.get('name')
                for net in ET.parse(path/'nets.xml').findall('./nets/net')
                for node in net.findall('node')}
    with zipfile.ZipFile(archive) as z:
        def extract(name):
            f = path/('Carrier-'+name)
            f.write_bytes(z.read(f.name))
            assert f.read_bytes()==(Path('fab')/f.name).read_bytes()
            return f
        holes = []
        barrels = []
        for kind in ('PTH','NPTH'):
            for d in ExcellonFile.open(extract(kind+'.drl')).objects:
                center = Point(d.x,d.y)
                radius = d.tool.diameter/2
                holes.append(center.buffer(radius,quad_segs=48))
                if kind=='PTH':
                    barrels.append(center.buffer(radius+.005,quad_segs=48))
        drills = union_all(holes)
        layers = []
        for name in ('F','B'):
            g = GerberFile.open(extract(name+'_Cu.gbr'))
            shapes = []
            for t in g.objects:
                for p in t.to_primitives():
                    assert p.polarity_dark
                    match type(p).__name__:
                        case 'Circle':
                            shape = Point(p.x,p.y).buffer(p.r,quad_segs=48)
                        case 'Rectangle':
                            turn = p.rotation/(math.pi/2)
                            assert abs(turn-round(turn))<1e-8
                            w,h = (p.h,p.w) if round(turn)%2 else (p.w,p.h)
                            shape = box(p.x-w/2,p.y-h/2,p.x+w/2,p.y+h/2)
                        case 'ArcPoly':
                            assert not any(p.arc_centers)
                            shape = Polygon(p.outline).buffer(0)
                        case 'Line':
                            shape = LineString([(p.x1,p.y1),(p.x2,p.y2)]).buffer(p.width/2,quad_segs=48)
                        case _:
                            raise ValueError(type(p))
                    shapes.append(shape)
            layers.append(list(get_parts(union_all(shapes).difference(drills))))

# One vertex per connected copper region. Join layers only through plated holes.
parent = {(l,i):(l,i) for l,layer in enumerate(layers) for i in range(len(layer))}
def root(a):
    while parent[a]!=a:
        a = parent[a]
    return a
for barrel in barrels:
    contacts = [(l,i) for l,layer in enumerate(layers) for i,s in enumerate(layer)
                if s.intersects(barrel)]
    assert {l for l,i in contacts}==set(range(2)),barrel.bounds
    for a in contacts:
        parent[root(a)] = root(contacts[0])

# Use PCB coordinates and pin numbers only. Net names come from a fresh schematic export.
board = k.LoadBoard('Carrier.kicad_pcb')
seen = set()
regions = defaultdict(set)
nets = defaultdict(set)
pads = defaultdict(list)
for pad in board.GetPads():
    if pad.GetAttribute()==k.PAD_ATTRIB_NPTH:
        continue
    key = (pad.GetParentFootprint().GetReference(),pad.GetNumber())
    seen.add(key)
    net = expected[key]
    x,y = k.ToMM(pad.GetPosition())
    side = 0 if pad.IsOnLayer(k.F_Cu) else 1
    probe = Point(x,-y).buffer(k.ToMM(pad.GetDrillSize().x)/2+.01)
    hits = [root((side,i)) for i,s in enumerate(layers[side]) if s.intersects(probe)]
    assert len(hits)==1,(key,hits)
    regions[hits[0]].add(net)
    nets[net].add(hits[0])
    pads[net].append(f'{key[0]}.{key[1]} ({x-80:.3f}, {y-80:.3f})')
assert seen==set(expected),seen.symmetric_difference(expected)
shorts = [n for n in regions.values() if len(n)>1]
opens = [n for n,r in nets.items() if len(r)>1]
assert not shorts and not opens,(shorts,opens)
print('Fabrication ZIP SHA256',hashlib.sha256(archive.read_bytes()).hexdigest())
print(len(seen),'unique pins,',sum(map(len,pads.values())),'physical pads,',len(nets),'nets including isolated pins')
print(len(barrels),'plated holes,',len(holes)-len(barrels),'nonplated holes')
print('Opens:',opens,'Shorts:',shorts,'Copper groups without pads:',len(set(map(root,parent))-set(regions)))
with open('continuity.csv','w') as f:
    out = csv.writer(f)
    out.writerow(['Bare board net','Anchor (mm from top left)','Check continuity to (mm from top left)','Result'])
    for net,points in sorted(pads.items()):
        anchor,*others = sorted(points)
        for point in others or ['Verify isolated']:
            out.writerow([net,anchor,point,''])
