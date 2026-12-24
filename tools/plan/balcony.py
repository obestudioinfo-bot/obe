"""Balconies of the four residential plans -> data/balcony.json.
The sale plan marks the extension of a chajja into a balcony with a double dashed line (layer 'duct'): that line is the parapet, and the
balcony is everything between it, the side walls and the glazing. Natural terraces (3rd and 18th floor) come from the grey hatch.
usage: balcony.py plan.pdf [debug.png]"""
import sys, os, json, numpy as np, pymupdf
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, HERE+'/../build')
from extract import poly_of, K, CX, CY, PAGES
from shapely.geometry import Polygon, box, Point, LineString
from shapely.ops import unary_union
from shapely.affinity import affine_transform
from common import Floor, G
doc = pymupdf.open(sys.argv[1]); parts = lambda g: [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon']; out = {}; dbg = {}
def grey(page):
    g = []
    for q in page.get_drawings():
        if q['layer'] != 'A-HATH-2BHK' or not q['fill'] or tuple(round(x, 2) for x in q['fill']) != (.86, .86, .86): continue
        its = []
        for it in q['items']:
            if it[0] == 're': r = it[1]; its.append(('l', [(r.x0,r.y0),(r.x1,r.y0),(r.x1,r.y1),(r.x0,r.y1),(r.x0,r.y0)]))
            elif it[0] == 'qu': u = it[1]; its.append(('l', [(a.x,a.y) for a in (u.ul,u.ur,u.lr,u.ll,u.ul)]))
            else: its.append((it[0], [(a.x,a.y) for a in it[1:]]))
        p = poly_of(dict(items=its))
        if not p.is_empty: g.append(affine_transform(p, [1/K, 0, 0, 1/K, -CX/K, -CY/K]).buffer(.02, join_style=2))
    return unary_union(g).buffer(-.02, join_style=2)
def dashes(page):
    """dashed axis-parallel lines of the 'duct' layer: (horizontal?, position, from, to)"""
    B = {}; L = []
    for q in page.get_drawings():
        if q['layer'] != 'duct' or q['type'] != 's': continue
        for it in q['items']:
            if it[0] != 'l': continue
            (x0, y0), (x1, y1) = [((a.x-CX)/K, (a.y-CY)/K) for a in it[1:]]; hz = abs(y1-y0) < .012
            if not hz and abs(x1-x0) > .012: continue
            a, b = sorted((x0, x1) if hz else (y0, y1)); pos = (y0+y1)/2 if hz else (x0+x1)/2
            k = next((k for k in ((hz, round(pos/.02)+o) for o in (0, -1, 1)) if k in B), (hz, round(pos/.02))); B.setdefault(k, []).append((a, b, pos))
    for (hz, _), I in B.items():         # neighbouring dashes make one line
        I.sort(); run = [I[0]]
        for e in I[1:]+[(1e9, 1e9, 0)]:
            if e[0]-max(r[1] for r in run) > .3:
                a, b = run[0][0], max(r[1] for r in run)
                if b-a > .4 and (len(run) > 1): L.append((hz, float(np.mean([r[2] for r in run])), a, b))
                run = [e]
            else: run.append(e)
    return L
for v, i in sorted(PAGES.items(), key=lambda q: q[0] != 'typical'):
    page = doc[i]; F = Floor(v); W = G(F.d['walls']); g = grey(page); D = dashes(page); S = []
    words = [((w[0]+w[2])/2/K-CX/K, (w[1]+w[3])/2/K-CY/K, w[4]) for w in page.get_text('words')]
    for a in range(len(D)):
        for b in range(a+1, len(D)):
            p, q = D[a], D[b]; d = abs(p[1]-q[1]); lo, hi = max(p[2], q[2]), min(p[3], q[3])
            if p[0] == q[0] and .06 < d < .18 and hi-lo > .35: y0, y1 = sorted((p[1], q[1])); lo -= .13; hi += .13; S.append(box(lo, y0, hi, y1) if p[0] else box(y0, lo, y1, hi))
    par = unary_union(S) if S else Polygon(); solid = unary_union([W.buffer(.012, join_style=2), F.winp.buffer(.03, join_style=2), *[r[2].buffer(.02, join_style=2) for r in F.rooms]])
    ops = lambda q: q.buffer(-.12, join_style=2).buffer(.12, join_style=2)
    fr = [p for p in parts(ops(box(-22,-42,22,42).difference(unary_union([solid, par])))) if .9 < p.area < 19]; gr = [p for p in parts(ops(g.difference(solid))) if p.area > .9]; R = []; bnd = unary_union([w for w in F.win and [box(*w) for w in F.win]])
    for ui, u in enumerate(F.d['units']):
        rooms = [(r['t'], G(r['p'])) for r in u['rooms']]; got = {}
        for w in F.win:
            hz = w[2]-w[0] > w[3]-w[1]; L = max(w[2]-w[0], w[3]-w[1]); b = box(*w); t = next((t for t, p in rooms if p.distance(b) < .12 and p.intersection(b.buffer(.3)).area > .1*L), None)
            if L < 1.2 or t in (None, 'toilet'): continue
            c = next((('dash', k, p) for k, p in enumerate(fr) if p.distance(b) < .15 and p.intersection(b.buffer(.35)).area > .12*L and p.distance(par) < .2), None) or next((('grey', k, p) for k, p in enumerate(gr) if p.distance(b) < .15 and p.intersection(b.buffer(.35)).area > .12*L), None)
            big = next((('grey', k, p) for k, p in enumerate(gr) if p.area > 7 and p.distance(b) < .15 and p.intersection(b.buffer(.35)).area > .12*L), None); c = big or c
            if c: got.setdefault(c[:2], [c[2], set()])[1].add(t)
        for d in F.d['doors']:       # terraces reached by a door
            e = LineString([d['h'], d['e']])
            if any(p.distance(e) < .15 for _, p in rooms):
                for k, c in enumerate(gr):
                    if c.area > 11 and c.distance(e) < .2 and any(w[2].startswith('TERR') and c.contains(Point(w[:2])) for w in words): f = next((p for p in fr if p.intersection(c).area > .8*c.area), c); got.setdefault(('dash' if f is not c else 'grey', 100+k), [f, set()])[1].add('door')
        for (src, k), (c, t) in got.items():
            if src == 'grey' and v in ('refuge', 'top'):       # same balcony as on the typical floor where the line is broken by a note or drawn once
                same = [Polygon(r['p']) for r in out['typical'] if r['i'] is not None and r['u'] == u['wing']+u['no'] and r['src'] == 'dash']
                if 'door' in t: c = max(parts(unary_union([c.buffer(.16, join_style=2)]+[q.buffer(.16, join_style=2) for q in same if q.distance(c) < .4]).buffer(-.16, join_style=2)), key=lambda q: q.area)
                else: c = next((q for q in same if q.intersection(c).area > .6*c.area), c)
            if src == 'dash' and 'door' not in t: q_ = box(*c.bounds).difference(solid); c = max(parts(q_), key=lambda q: q.area) if parts(q_) else c
            c = c.simplify(.03); m = c.minimum_rotated_rectangle.exterior.coords; e = sorted([Point(m[0]).distance(Point(m[1])), Point(m[1]).distance(Point(m[2]))])
            R.append(dict(u=u['wing']+u['no'], i=ui, src=src, p=[[round(a, 3), round(b, 3)] for a, b in c.exterior.coords[:-1]], area=round(c.area, 1), size=[round(x, 2) for x in e], rooms=sorted(t)))
    out[v] = R; dbg[v] = par; print('\n', v, len(R), 'parapet strips', len(S)); [print('  ', r['u'], r['src'], r['size'], r['area'], r['rooms']) for r in sorted(R, key=lambda r: r['u']) if 'door' in r['rooms'] or v == 'typical' and r['src'] == 'grey']
json.dump(out, open(HERE+'/../../data/balcony.json', 'w'), separators=(',', ':'))
if len(sys.argv) > 2:
    from PIL import Image, ImageDraw
    Z = 17; im = Image.new('RGB', (4*41*Z, 82*Z), 'white'); dr = ImageDraw.Draw(im)
    for j, v in enumerate(PAGES):
        F = Floor(v); f = lambda p: ((p[0]+20+41*j)*Z, (p[1]+41)*Z)
        for u in F.d['units']:
            for r in u['rooms']: [dr.polygon([f(q) for q in p['o']], fill='#e8dcc8') for p in r['p']]
        for p in F.d['walls']: dr.polygon([f(q) for q in p['o']], fill='#444')
        for r in out[v]: dr.polygon([f(q) for q in r['p']], fill='#8ec07c' if r['src'] == 'dash' else '#e0b060', outline='#264'); c = Polygon(r['p']).centroid; dr.text(f((c.x-.6, c.y-.3)), r['u'], fill='black')
        for p in parts(dbg[v]): dr.polygon([f(q) for q in p.exterior.coords], fill='#d33')
    im.save(sys.argv[2])
