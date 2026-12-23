"""Read the architect's vector sale plan (PDF) and emit metric floor data as JSON.

usage: extract.py plan.pdf out.json [debug_dir]
World axes: x = plan right, y = plan down (towards the 24 m road), metres,
origin at the centre of the building footprint.
"""
import sys, json, math, collections
import numpy as np, pymupdf
from shapely.geometry import Polygon, box, LineString, Point
from shapely.ops import unary_union
from shapely import affinity, set_precision
from scipy.sparse.csgraph import connected_components
from scipy.sparse import coo_matrix

K = 13.62            # pdf points per metre (calibrated on 10'0" lift shafts)
CX, CY = 420.4, 553.5
PAGES = {'podium': 4, 'typical': 5, 'refuge': 6, 'top': 7}
def T(p): return ((p[0]-CX)/K, (p[1]-CY)/K)

def load(page):
    P = []
    for q in page.get_drawings():
        its = []
        for it in q['items']:
            if it[0] == 're':
                r = it[1]; its.append(('l', [T(a) for a in ((r.x0,r.y0),(r.x1,r.y0),(r.x1,r.y1),(r.x0,r.y1),(r.x0,r.y0))]))
            elif it[0] == 'qu':
                u = it[1]; its.append(('l', [T((a.x,a.y)) for a in (u.ul,u.ur,u.lr,u.ll,u.ul)]))
            else: its.append((it[0], [T((a.x,a.y)) for a in it[1:]]))
        pts = np.array([p for _, a in its for p in a])
        P.append(dict(layer=q['layer'], type=q['type'], fill=q['fill'], items=its, pts=pts, bb=(*pts.min(0), *pts.max(0))))
    return P

def poly_of(q):
    """fill path -> polygon (sub-paths xor'ed)."""
    rings, cur = [], []
    for t, a in q['items']:
        if cur and math.dist(cur[-1], a[0]) > 1e-3: rings.append(cur); cur = []
        cur += a if not cur else a[1:]
    rings.append(cur); g = Polygon()
    for r in rings:
        if len(r) >= 3:
            p = Polygon(r).buffer(0); g = g.symmetric_difference(p)
    return g

def cluster(B, e):
    B = np.asarray(B); n = len(B); g = collections.defaultdict(list); c = .5; I = []; J = []
    for i, b in enumerate(B):
        for x in range(int((b[0]-e)//c), int((b[2]+e)//c)+1):
            for y in range(int((b[1]-e)//c), int((b[3]+e)//c)+1): g[x, y].append(i)
    for v in g.values():
        v = np.array(v); b = B[v]
        for i in v:
            m = (b[:,0] <= B[i,2]+e)&(b[:,2] >= B[i,0]-e)&(b[:,1] <= B[i,3]+e)&(b[:,3] >= B[i,1]-e)
            I += [i]*int(m.sum()); J += list(v[m])
    k, l = connected_components(coo_matrix((np.ones(len(I)), (I, J)), (n, n)))
    return [np.where(l == i)[0] for i in range(k)]

DIRS = {'W': (-1,0), 'E': (1,0), 'N': (0,-1), 'S': (0,1)}
def back_dir(bb, walls, axes='WENS'):
    """side of bb that sits against a wall"""
    best = None
    for d in axes:
        dx, dy = DIRS[d]; x0,y0,x1,y1 = bb; t = .5
        s = {'W': (x0-t,y0+.05,x0,y1-.05), 'E': (x1,y0+.05,x1+t,y1-.05), 'N': (x0+.05,y0-t,x1-.05,y0), 'S': (x0+.05,y1,x1-.05,y1+t)}[d]
        hit = walls.intersection(box(*s))
        if hit.is_empty: continue
        gap = hit.distance(box(*bb)); L = hit.area
        sc = gap*2 - L*.15/max(.1, (s[2]-s[0] if d in 'NS' else s[3]-s[1]))
        if best is None or sc < best[0]: best = (sc, d)
    return best[1] if best else axes[0]

def furniture(P, walls):
    F = [q for q in P if q['layer'] == 'DAID FURNITURE']; B = np.array([q['bb'] for q in F]); out = []
    for ix in cluster(B, .011):
        n = len(ix); b = B[ix]; bb = (b[:,0].min(), b[:,1].min(), b[:,2].max(), b[:,3].max())
        w, h = bb[2]-bb[0], bb[3]-bb[1]; L, S = max(w,h), min(w,h); long = 'NS' if w >= h else 'WE'
        def add(k, bb=bb, d=None, **e):
            out.append(dict(k=k, x=(bb[0]+bb[2])/2, y=(bb[1]+bb[3])/2, w=bb[2]-bb[0], h=bb[3]-bb[1], d=d or back_dir(bb, walls), **e))
        if n in (333,): add('basin')
        elif n == 323: add('wc', d=back_dir(bb, walls, 'WE' if w > h else 'NS'))
        elif n in (145, 143, 118) or (n == 73 and L > 1.7):
            sz = b[:,2:]-b[:,:2]; A = sz.prod(1); mb = b[A >= A.max()*.55]
            mb = (mb[:,0].min(), mb[:,1].min(), mb[:,2].max(), mb[:,3].max())
            m = (sz.max(1) < .7)&(sz.min(1) > .17)
            c = ((b[m,:2]+b[m,2:])/2).mean(0); v = c-np.array([(mb[0]+mb[2])/2, (mb[1]+mb[3])/2])
            hz = mb[2]-mb[0] > mb[3]-mb[1]      # bed length is the longer mattress side
            d = ('E' if v[0] > 0 else 'W') if hz else ('S' if v[1] > 0 else 'N')
            tb = [((r[0]+r[2])/2, (r[1]+r[3])/2) for r, s in zip(b, sz) if .28 < s.min() and s.max() < .5 and abs(s[0]-s[1]) < .03 and not (mb[0]+.05 < (r[0]+r[2])/2 < mb[2]-.05 and mb[1]+.05 < (r[1]+r[3])/2 < mb[3]-.05)]
            tb = [t for i, t in enumerate(tb) if all(math.dist(t, u) > .2 for u in tb[:i])]
            add('bed', mb, d, tables=tb)
        elif n == 126:
            sz = b[:,2:]-b[:,:2]; A = sz.prod(1); o = np.array([(bb[0]+bb[2])/2, (bb[1]+bb[3])/2]); seats = []
            for i in np.argsort(-A):
                r = b[i]
                if min(sz[i]) < .45 or max(sz[i]) < .95: continue
                if any(box(*r).intersection(box(*s)).area > .3*A[i] for s in seats): continue
                seats.append(r)
            for r in seats[:2]:
                c = (r[:2]+r[2:])/2-o; hz = r[2]-r[0] > r[3]-r[1]
                add('sofa', tuple(r), ('S' if c[1] > 0 else 'N') if hz else ('E' if c[0] > 0 else 'W'))
            for i in np.argsort(-A):
                if .28 < sz[i].min() and sz[i].max() < .5 and abs(sz[i][0]-sz[i][1]) < .03: add('sidetable', tuple(b[i]), 'N'); break
        elif n == 89: add('dining', seats=8)
        elif n == 71: add('dining', seats=6)
        elif n == 59: add('dining', seats=5)
        elif n == 73: add('dining', seats=3)
        elif n == 69: add('tvunit', d=back_dir(bb, walls, long))
        elif n in (64, 65): add('wardrobe', d=back_dir(bb, walls, long))
        elif n == 51: add('wardrobe', d=back_dir(bb, walls, long))
        elif n == 45: add('stove')
        elif n == 32: add('sink')
        elif n == 24: add('fridge')
        elif n == 20: add('coffee', d='N')
        elif n == 7 and L > .7: add('walltv', d=back_dir(bb, walls, long))
    return out

def doors(P):
    out = []; Q = [q for q in P if q['layer'] == 'DOOR' and q['type'] == 's']
    leaf = np.array([q['pts'].mean(0) for q in Q if q['fill'] is None and len(q['items']) == 1])
    for q in Q:
        if len(q['items']) < 6: continue
        a, b, m = q['pts'][0], q['pts'][-1], q['pts'][len(q['pts'])//2]; L = float(np.linalg.norm(b-a)/math.sqrt(2))
        if not .5 < L < 1.4: continue
        h = max([np.array((a[0], b[1])), np.array((b[0], a[1]))], key=lambda c: np.linalg.norm(c-m))
        def dens(p):
            u = (p-h)/L; w = leaf-h; s = w@u; return ((s > .15*L)&(s < .9*L)&(abs(w[:,0]*u[1]-w[:,1]*u[0]) < .07)).sum()
        t, e = (a, b) if dens(a) > dens(b) else (b, a)
        out.append(dict(h=[round(float(v),3) for v in h], t=[round(float(v),3) for v in t], e=[round(float(v),3) for v in e], L=round(L,3)))
    return out

def rings(g):
    g = g.simplify(.004); ps = [g] if g.geom_type == 'Polygon' else [p for p in getattr(g, 'geoms', []) if p.geom_type == 'Polygon']
    R = lambda r: [[round(x,3), round(y,3)] for x, y in list(r.coords)[:-1]]
    return [dict(o=R(p.exterior), h=[R(i) for i in p.interiors]) for p in ps if p.area > .004]

def run(doc, name, i):
    page = doc[i]; P = load(page)
    walls = unary_union([poly_of(q).buffer(.004, join_style=2) for q in P if q['layer'] == 'DAID-HATCH_WALL' and q['fill']]).buffer(.03, join_style=2).buffer(-.034, join_style=2)
    wb = [q['bb'] for q in P if q['layer'] == 'DAID-WINDOW']; W = []
    for ix in cluster(wb, .07):
        b = np.array(wb)[ix]; r = (b[:,0].min(), b[:,1].min(), b[:,2].max(), b[:,3].max())
        if max(r[2]-r[0], r[3]-r[1]) > .3: W.append([round(v,3) for v in r])
    raw = {}
    col = lambda f: tuple(round(x,2) for x in f)
    for q in P:
        if q['layer'] == 'A-HATH-2BHK' and q['fill']: raw.setdefault(col(q['fill']), []).append(poly_of(q))
    fills = {k: unary_union([g.buffer(.01, join_style=2) for g in v]) for k, v in raw.items()}
    bldg = walls.buffer(2.5).buffer(-2.4)
    D = doors(P); F = furniture(P, walls)
    # opening = strip through the wall between hinge and jamb
    for o in D:
        o['gap'] = LineString([o['h'], o['e']]).buffer(.1, cap_style=3)
    words = [(*T(((w[0]+w[2])/2, (w[1]+w[3])/2)), w[4]) for w in page.get_text('words')]
    grey, counter = (.86,.86,.86), (.73,.73,.73)
    inb = lambda g: g.intersection(box(-19,-39.3,19,39.3))
    slab = inb(unary_union([walls]+[box(*w) for w in W]+[o['gap'] for o in D]+list(fills.values()))).buffer(.12, join_style=2).buffer(-.12, join_style=2)
    slab = unary_union([p for p in getattr(slab, 'geoms', [slab]) if p.area > 1])
    closed = unary_union([walls]+[o['gap'] for o in D]+[box(*w) for w in W]).buffer(.03, join_style=2)
    U = []; units = [k for k in fills if k not in (grey, counter)]
    ucol = {k: fills[k] for k in units}
    for k in units:
        # (kitchen counters are hatched separately, fold them back in)
        g = inb(fills[k].union(inb(fills[counter]).intersection(fills[k].buffer(.3)) if counter in fills else fills[k])).buffer(-.02).buffer(.02)
        for p in getattr(g, 'geoms', [g]):
            if p.area < 15: continue
            U.append(dict(poly=p, col=k))
    # merge pieces separated by walls but linked by a door, never across an entrance
    out = []
    for u in U:
        p = u['poly']; bb = p.buffer(.12)
        fs = [f for f in F if bb.contains(Point(f['x'], f['y']))]
        free = p.difference(closed); R = []
        for r in getattr(free, 'geoms', [free]):
            if r.geom_type != 'Polygon' or r.area < .6: continue
            ks = [f['k'] for f in fs if r.buffer(.1).contains(Point(f['x'], f['y']))]
            t = 'toilet' if 'wc' in ks or 'basin' in ks else 'bed' if 'bed' in ks else 'living' if 'sofa' in ks else 'kitchen' if 'stove' in ks else 'pass'
            R.append(dict(t=t, a=round(r.area, 2), p=rings(r.buffer(.03, join_style=2))))
        lab = [w[2] for w in words if p.contains(Point(w[0], w[1]))]
        area = [int(x) for x in lab if x.isdigit() and 600 < int(x) < 2000]; no = [x for x in lab if len(x) == 2 and x.isdigit() and x[0] == '0']
        beds = sum(f['k'] == 'bed' for f in fs); c = p.centroid
        out.append(dict(no=no[0] if no else None, wing='A' if c.y > 0 else 'B', area=area[0] if area else None, bhk=beds, c=[round(c.x,2), round(c.y,2)], poly=rings(p), rooms=R))
    for f in F:
        for k in 'xywh': f[k] = round(float(f[k]), 3)
        if 'tables' in f: f['tables'] = [[round(float(v),3) for v in t] for t in f['tables']]
    for o in D: o.pop('gap')
    return dict(walls=rings(walls), slab=rings(slab), counters=rings(inb(fills[counter])) if counter in fills else [], windows=W, doors=D, units=out, furn=F)

def job(a): return a[1], run(pymupdf.open(a[0]), a[1], a[2])
if __name__ == '__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(4) as ex: R = dict(ex.map(job, [(sys.argv[1], n, i) for n, i in PAGES.items()]))
    json.dump(R, open(sys.argv[2], 'w'), separators=(',', ':'), default=float)
    for n, r in R.items():
        print(n, 'win', len(r['windows']), 'doors', len(r['doors']), 'units', [(u['wing'], u['no'], u['area'], u['bhk'], len(u['rooms'])) for u in r['units']])
    if len(sys.argv) > 3:
        from PIL import Image, ImageDraw
        S = 40; C = dict(toilet='#9cf', bed='#fd9', living='#fbb', kitchen='#bfb', **{'pass': '#eee'})
        for n, r in R.items():
            im = Image.new('RGB', (int(39*S), int(80*S)), 'white'); d = ImageDraw.Draw(im); f = lambda p: ((p[0]+19.5)*S, (p[1]+40)*S)
            def poly(G, c):
                for g in G:
                    d.polygon([f(p) for p in g['o']], fill=c)
                    for h in g['h']: d.polygon([f(p) for p in h], fill='white')
            poly(r['slab'], '#ccc')
            for u in r['units']:
                for q in u['rooms']: poly(q['p'], C[q['t']])
                d.text(f(u['c']), f"{u['wing']}{u['no']} {u['area']}", fill='red')
            for g in r['walls']:
                d.polygon([f(p) for p in g['o']], fill='#444')
            poly(r['counters'], '#777')
            for w in r['windows']: d.rectangle([*f(w[:2]), *f(w[2:])], fill='#08f')
            for o in r['doors']: d.line([f(o['h']), f(o['t'])], fill='red', width=3); d.line([f(o['h']), f(o['e'])], fill='#0a0', width=3)
            for q in r['furn']:
                a = (q['x']-q['w']/2, q['y']-q['h']/2); b = (q['x']+q['w']/2, q['y']+q['h']/2); d.rectangle([*f(a), *f(b)], outline='#a0f', width=2)
                v = DIRS[q['d']]; c = (q['x'], q['y']); d.line([f(c), f((c[0]+v[0]*q['w']/2, c[1]+v[1]*q['h']/2))], fill='#a0f', width=3)
            im.save(f'{sys.argv[3]}/{n}.png')
