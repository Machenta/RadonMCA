import sys, math, re
from shapely import Point, LineString, Polygon, box, get_parts
from shapely.ops import unary_union
from gerbonara import GerberFile
def prims(file):
    out = []
    for o in GerberFile.open(file).objects:
        for p in o.to_primitives():
            n = type(p).__name__
            if n == 'Circle': s = Point(p.x, p.y).buffer(p.r, quad_segs=32)
            elif n == 'Rectangle':
                w_, h_ = (p.h, p.w) if round(p.rotation / (math.pi / 2)) % 2 else (p.w, p.h)
                s = box(p.x - w_ / 2, p.y - h_ / 2, p.x + w_ / 2, p.y + h_ / 2)
            elif n == 'ArcPoly': s = Polygon(p.outline).buffer(0)
            elif n == 'Line': s = LineString([(p.x1, p.y1), (p.x2, p.y2)]).buffer(p.width / 2, quad_segs=32)
            out.append(s)
    return out
for f in sys.argv[1:]:
    cu = unary_union(prims(f)); g = 0.25 / 2 - 1e-4
    closed = cu.buffer(g, join_style='mitre', mitre_limit=3).buffer(-g, join_style='mitre', mitre_limit=3)
    res = [p for p in get_parts(closed.difference(cu)) if p.area > 0.03]
    rows = []
    for p in res:
        lo, hi = 0, 0.25
        for _ in range(14):
            m = (lo + hi) / 2
            if p.buffer(-m / 2).is_empty: hi = m
            else: lo = m
        rows.append((round(hi, 3), round(p.area, 3), [round(v, 1) for v in (p.bounds[0], p.bounds[2], -p.bounds[3], -p.bounds[1])]))
    rows.sort()
    print(f.split('/')[-3] if 'slcd' not in f else 'C3.2', f.split('/')[-1], 'same-net air gaps under 0.25 mm (area>0.03):', len(rows))
    for r in rows: print('    width<=%.3f area %.3f x %.1f..%.1f y %.1f..%.1f' % (r[0], r[1], *r[2]))
