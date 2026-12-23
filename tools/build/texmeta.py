"""average linear colour + which maps exist, for the simplified floor overview -> public/tex/in/meta.json; also wall caps for the cutaway"""
import glob, os, json, numpy as np; from PIL import Image; from common import *; from mesh import Mesh, write_bin
d = ROOT+'/public/tex/in/'; o = {}
for f in sorted(glob.glob(d+'*.webp')):
    n = os.path.basename(f)[:-5]
    if n.endswith('_n'): continue
    a = np.asarray(Image.open(f).convert('RGB').resize((64, 64)), float)/255; l = np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4); o[n] = [*[round(float(v), 3) for v in l.mean((0, 1))], int(os.path.exists(d+n+'_n.webp'))]
json.dump(o, open(d+'meta.json', 'w'), separators=(',', ':'))
P = {}
for v in ('typical', 'podium', 'refuge', 'top'):
    F = Floor(v); M = Mesh(); g = unary_union([F.walls, F.winp]).buffer(.012, join_style=2); from shapely.affinity import scale; M.poly('cap', (0, 2.735, 0), (1,0,0), (0,0,-1), scale(g, 1, -1, origin=(0,0)), lm=False); lob = unary_union([F.walls, F.winp, F.units, *F.gaps, F.slab]).buffer(.25, join_style=2).buffer(-.25, join_style=2).difference(unary_union([F.units.buffer(.02), F.out])).buffer(-.03).buffer(.03).simplify(.03); lob = unary_union([p for p in getattr(lob, 'geoms', [lob]) if p.area > .3]); M.poly('lobby', (0, .012, 0), (1,0,0), (0,0,-1), scale(lob, 1, -1, origin=(0,0)), lm=False); P[v] = M.final()
write_bin(ROOT+'/public/model/caps.bin', P)
F = Floor('typical'); g = unary_union([F.walls, F.winp, F.units, *F.gaps]).buffer(.8, join_style=2).buffer(-.75, join_style=2); g = max(getattr(g, 'geoms', [g]), key=lambda p: p.area); json.dump([[round(x, 2), round(y, 2)] for x, y in g.exterior.simplify(.3).coords[:-1]], open(ROOT+'/public/model/foot.json', 'w'))
