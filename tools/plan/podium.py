"""Basement, ground, first and second floor from the sale plan -> data/podium.json (metres, same axes as plan.json).
usage: podium.py plan.pdf [debug.png]"""
import sys, json, re, numpy as np, pymupdf
from extract import poly_of, K, CX, CY
from shapely.geometry import Polygon, box, Point
from shapely.ops import unary_union
from shapely import affinity
STAIR = [(.85,-18.35,5.95,-15.05), (.85,-15.05,5.95,-11.6), (.85,11.25,5.95,14.55), (.85,14.55,5.95,17.8)]; LV = ['B', 'G', '1', '2']; doc = pymupdf.open(sys.argv[1]); __file__ = __import__('os').path.abspath(__file__); parts = lambda g: [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon']
def lifts(p):
    c = [((w[0]+w[2])/2, (w[1]+w[3])/2) for w in p.get_text('words') if w[4] == 'LIFT']; a = sorted([q for q in c if q[1] > 700 and q[0] < 500], key=lambda q: q[1])
    a = [q for q in a if abs(q[0]-np.median([r[0] for r in a])) < 3]; return np.array(a[-3:])
ref = lifts(doc[2])
def holes(g, amax): return unary_union([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area > amax]) for p in parts(g)])
def level(i):
    p = doc[i]; L = lifts(p); k = (ref[-1, 1]-ref[0, 1])/(L[-1, 1]-L[0, 1]); o = ref.mean(0)-L.mean(0)*k     # page points -> first-floor page points
    f = lambda g: affinity.affine_transform(g, [k*K/K**2, 0, 0, k*K/K**2, (o[0]-CX)/K, (o[1]-CY)/K])
    from extract import T
    G = {}; W = []; bays = []
    for q in p.get_drawings():
        if not q['fill'] or q['layer'] in ('FORMAT',): continue
        its = []
        for it in q['items']:
            if it[0] == 're': r = it[1]; its.append(('l', [(r.x0,r.y0),(r.x1,r.y0),(r.x1,r.y1),(r.x0,r.y1),(r.x0,r.y0)]))
            elif it[0] == 'qu': u = it[1]; its.append(('l', [(a.x,a.y) for a in (u.ul,u.ur,u.lr,u.ll,u.ul)]))
            else: its.append((it[0], [(a.x,a.y) for a in it[1:]]))
        g = f(poly_of(dict(items=its))); 
        if g.is_empty: continue
        if q['layer'] == 'DAID-HATCH_WALL' or (q['layer'] == 'DAID-STAIRCASE' and q['type'] == 'fs'): W.append(g)
        elif q['layer'] == 'CAR':
            b = g.bounds; w, h = b[2]-b[0], b[3]-b[1]
            if min(w, h) > .6 and max(w, h) > 1.5 and g.area > .85*w*h: bays.append([round(v, 3) for v in b])
        else: G.setdefault((q['layer'], tuple(round(x, 2) for x in q['fill'])), []).append(g.buffer(.012, join_style=2))
    u = lambda l, *c: unary_union([g for (a, b), v in G.items() if a == l and b in c for g in v]) if any(a == l and b in c for a, b in G) else Polygon()
    walls = unary_union([w.buffer(.012, join_style=2) for w in W]); wd = [((w[0]+w[2])/2*k+o[0]-CX, (w[1]+w[3])/2*k+o[1]-CY, w[4]) for w in p.get_text('words')]; wd = [(x/K, y/K, t) for x, y, t in wd]
    uq = []; [uq.append(b) for b in bays if not any(box(*b).intersection(box(*c)).area > .5*box(*b).area for c in uq)]
    return dict(k=k, walls=walls, core=holes(walls.buffer(.74, join_style=2).buffer(-.74, join_style=2), 12), bays=uq, words=wd, grey=u('A-HATH-2BHK', (.86,.86,.86)), shop=u('A-HATH-2BHK', (.86,.81,.81)), ramp=u('A-HATH-2BHK', (.73,.73,.73)), out=u('A-HATH-BALC', (.93,.93,.93)), svc=u('A-HATH-BALC', (.72,.76,.85)).union(u('DAID-SALE AREA', (.5,.5,.5))), tan=f(unary_union([box(*[v*842/1623 for v in b]) for b in ((943,622,1094,754),(951,750,990,944),(951,1418,990,1556),(943,1552,1206,1667),(943,1660,1062,1739))])))
D = [level(i) for i in range(4)]; out = {}
for i, (n, d) in enumerate(zip(LV, D)):
    O = holes(unary_union([D[3]['out'] if n in 'G1' else d['out'], d['grey'] if n != 'G' else Polygon()]).buffer(.3, join_style=2).buffer(-.3, join_style=2), 30); core = d['core']
    if n == 'B': O = holes(D[0]['out'].buffer(.4, join_style=2).buffer(-.4, join_style=2), 1e9)
    if n == 'G': O = unary_union([O, box(-18.1, 25, 1.5, 31).difference(shop0 := d['shop'].buffer(.1, join_style=2))]).buffer(.3, join_style=2).buffer(-.3, join_style=2)
    st = unary_union([box(*q) for q in STAIR]); tan = d['tan'].intersection(box(-19, -39, 19, 39)) if n == 'G' else Polygon(); tan = holes(tan.buffer(.2, join_style=2).buffer(-.2, join_style=2), 1e9)
    x = lambda a, b, c, e: box((a-CX)/K, (b-CY)/K, (c-CX)/K, (e-CY)/K); void = unary_union([x(526.6,231,669,310.4), x(526.6,795.5,669,872.5)]) if n == '1' else Polygon()
    ramp = d['ramp'].buffer(.3, join_style=2).buffer(-.3, join_style=2); rb = [round(v, 3) for v in ramp.bounds] if not ramp.is_empty else None
    shop = d['shop']; S = []
    for q in parts(shop.buffer(-.02, join_style=2).difference(core).buffer(-.12, join_style=2).buffer(.12, join_style=2)):
        if q.area < 8: continue
        t = [w for w in d['words'] if q.contains(Point(w[:2]))]; nn = [w[2] for w in t if re.fullmatch(r'\d\d', w[2])]; ar = [int(w[2]) for w in t if re.fullmatch(r'\d{3,4}', w[2])]; dm = ' '.join(w[2] for w in t if '"' in w[2] or "'" in w[2] or w[2] == 'X'); S.append(dict(no=nn[0] if nn else None, area=ar[0] if ar else None, dim=dm, poly=q))
    free = O.difference(unary_union([core, shop.buffer(.08, join_style=2), tan, d['svc'].buffer(.12, join_style=2), box(*rb) if rb else Polygon(), void, st])).buffer(-.2, join_style=2).buffer(.2, join_style=2)
    F = sorted([q for q in parts(free) if q.area > 6], key=lambda q: -q.area)
    if n == 'B': F = F[:1]
    R = lambda g: [dict(o=[[round(a, 3), round(b, 3)] for a, b in q.simplify(.015).exterior.coords[:-1]], h=[[[round(a, 3), round(b, 3)] for a, b in h.coords[:-1]] for h in q.simplify(.015).interiors]) for q in parts(g) if q.area > .01]
    car = [b for b in d['bays'] if min(b[2]-b[0], b[3]-b[1]) > 1.9]; bike = [b for b in d['bays'] if min(b[2]-b[0], b[3]-b[1]) <= 1.9]
    out[n] = dict(outline=R(O), walls=R(d['walls']), core=R(core), ramp=rb, bays=car, bikes=bike, free=R(unary_union(F)), lobby=R(tan.difference(unary_union([core, st])).buffer(-.2, join_style=2).buffer(.2, join_style=2)), void=R(void), stairs=STAIR, shops=[dict(no=s['no'], area=s['area'], dim=s['dim'], p=R(s['poly'])) for s in sorted(S, key=lambda s: s['no'] or 'z')])
    print(n, 'k %.3f' % d['k'], 'cars', len(car), 'bikes', len(bike), 'free', [round(q.area) for q in F], 'ramp', rb, 'outline', [round(v, 1) for v in O.bounds], 'lobby', [round(q.area) for q in parts(tan)], 'shops', [(s['no'], s['area'], round(s['poly'].area), s['dim']) for s in sorted(S, key=lambda s: s['no'] or 'z')])
json.dump(out, open(__file__.rsplit('/', 3)[0]+'/data/podium.json', 'w'), separators=(',', ':'))
if len(sys.argv) > 2:
    from PIL import Image, ImageDraw
    Z = 13; im = Image.new('RGB', (4*50*Z, 84*Z), 'white'); dr = ImageDraw.Draw(im)
    for i, n in enumerate(LV):
        q = out[n]; f = lambda p: ((p[0]+25+50*i)*Z, (p[1]+42)*Z)
        def dp(L, c):
            for g in L:
                dr.polygon([f(p) for p in g['o']], fill=c); [dr.polygon([f(p) for p in h], fill='white') for h in g['h']]
        dp(q['outline'], '#fdd'); dp(q['free'], '#cde'); dp(q['lobby'], '#fd8'); [dp(s['p'], '#dab') for s in q['shops']]; dp(q['core'], '#aaa'); dp(q['walls'], '#333')
        if q['ramp']: dr.rectangle([*f(q['ramp'][:2]), *f(q['ramp'][2:])], fill='#888')
        for b in q['bays']+q['bikes']: dr.rectangle([*f(b[:2]), *f(b[2:])], outline='#06c')
        for s in q['shops']: c = Polygon(s['p'][0]['o']).centroid; dr.text(f((c.x-1, c.y)), f"{s['no']}\n{s['area']}", fill='red')
    im.save(sys.argv[2])
