"""Exterior shell of one residential storey, generated from the plan."""
import numpy as np, shapely
from shapely.geometry import Polygon, box, LineString, Point
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from common import *
from mesh import Mesh
H = FH-SLAB

def shell(name):
    F = Floor(name); M = Mesh(); W, O = F.walls, F.out; Opts = O.buffer(-.004); solid = W.union(F.winp); Wb = W.buffer(.01); [shapely.prepare(g) for g in (Opts, O, Wb)]
    core = box(.5,-39,7.6,39)
    blanks = []; BP = [(b, Polygon(b['p'])) for b in BAL[name]]; ext = unary_union([p for b, p in BP if b['src'] == 'dash' or p.area > 7] or [Polygon()])
    # --- wall faces that see the sky
    for poly in W.geoms:
        poly = orient(poly.simplify(.01), 1)
        for ring in [poly.exterior, *poly.interiors]:
            C = np.array(ring.coords)
            for a, b in zip(C[:-1], C[1:]):
                L = np.linalg.norm(b-a)
                if L < .02: continue
                d = (b-a)/L; n = np.array([d[1], -d[0]]); k = max(1, int(round(L/.1))); cls = []
                ms = a+d*(L*(np.arange(k)+.5)/k)[:,None]; q = ms+n*.03; vis = shapely.contains_xy(Opts, q[:,0], q[:,1])
                fin = np.zeros(k, bool); open_ = np.zeros(k, bool)   # thickness probe: open air behind the wall -> free standing fin
                for t in np.arange(.06, .46, .05):
                    r = ms-n*t; w = shapely.contains_xy(Wb, r[:,0], r[:,1]); o = ~w&~open_; fin |= o&shapely.contains_xy(O, r[:,0], r[:,1]); open_ |= o
                cls = [None if not v else 'white' if f or L < .3 else 'wall' for v, f in zip(vis, fin)]
                i = 0
                while i < k:
                    j = i
                    while j < k and cls[j] == cls[i]: j += 1
                    if cls[i]:
                        p, q = a+d*L*i/k, a+d*L*j/k; mat = cls[i]; mid = (p+q)/2; ln = np.linalg.norm(q-p)
                        if mat == 'wall' and ln > 2.2 and abs(n[0]) > .9 and not core.contains(Point(mid)): mat = 'stripe'; blanks.append((p, q, n))
                        if mat == 'wall' and core.contains(Point(mid)) and abs(mid[0]) < 1.4: mat = 'dark'
                        M.wall(mat, p, q, 0, H)
                    i = j
    # --- slab: only what is outside, plus its edge; projecting bands on blank walls
    band = unary_union([LineString([p, q]).buffer(.32, cap_style=2, single_sided=False).intersection(O.buffer(.01)) for p, q, n in blanks]) if blanks else Polygon()
    slab = F.slab.union(W).union(F.winp).union(band).buffer(.01, join_style=2).buffer(-.01, join_style=2)
    rnd = slab.buffer(-.28).buffer(.28, quad_segs=6); slab = rnd.union(W).union(slab.intersection(F.units.buffer(1, join_style=2))).buffer(.004, join_style=2)
    slab = clean(slab, .03)
    slab = unary_union([p for p in getattr(slab, 'geoms', [slab]) if p.area > .5])
    ex = clean(slab.intersection(O.buffer(.01, join_style=2)), .02)
    from shapely.affinity import scale
    M.poly('deck', (0,0,0), (1,0,0), (0,0,-1), scale(ex, 1, -1, origin=(0,0)))
    M.poly('white', (0,-SLAB,0), (1,0,0), (0,0,1), ex)
    for p in getattr(slab, 'geoms', [slab]):
        p = orient(p, 1)
        for r in [p.exterior, *p.interiors]:
            C = np.array(r.coords)
            for a, b in zip(C[:-1], C[1:]):
                m = (a+b)/2; d = b-a; l = np.linalg.norm(d)
                if l > 1e-3 and O.contains(Point(m+np.array([d[1], -d[0]])/l*.03)): M.wall('white', a, b, -SLAB-.04, .06); (lambda P: P.__setitem__((slice(None), [0, 2]), P[:, [0, 2]]+np.array([d[1], -d[0]])/l*.009))(M.g['white']['p'][-1]); (lambda P: P.__setitem__((slice(None), 1), np.minimum(P[:, 1], -.004)))(M.g['white']['p'][-1]) if ext.buffer(-.1).contains(Point(m+np.array([d[1], -d[0]])/l*.1)) else None
    # --- windows
    wins = []
    for wi, (x0, z0, x1, z1) in enumerate(F.win):
        hz = x1-x0 > z1-z0; L = (x1-x0) if hz else (z1-z0)
        c = np.array([(x0+x1)/2, (z0+z1)/2]); T = (z1-z0) if hz else (x1-x0)
        ns = [np.array(v) for v in (((0,1),(0,-1)) if hz else ((1,0),(-1,0)))]
        hit = [n for n in ns if O.contains(Point(c+n*(T/2+.12)))]
        if not hit: continue
        n = hit[0]; inner = Point(c-n*(T/2+.25)); room = next((t for u, t, g in F.rooms if g.contains(inner)), None)
        unit = next((u for u, t, g in F.rooms if g.contains(inner)), None)
        if L < .95 or room == 'toilet': y0, y1, kind = 1.35, 2.3, 2
        elif room is None: y0, y1, kind = .95, 2.35, 3
        else: y0, y1, kind = .08, 2.5, 0 if room == 'living' else 1
        if L > 1.19 and room not in (None, 'toilet') and any(p.distance(box(x0, z0, x1, z1)) < .2 for _, p in BP): y0 = .02
        d = np.array([-n[1], n[0]])            # a->b with n on its right hand side
        d = d if np.allclose(np.array([d[1], -d[0]]), n) else -d
        a, b = c-d*L/2+n*T/2, c+d*L/2+n*T/2; mat = 'dark' if room is None else 'wall'
        if y0 > .1: M.wall(mat, a, b, 0, y0)
        M.wall(mat, a, b, y1, H)
        inset = .07; ga, gb = a-n*inset, b-n*inset
        # reveals
        for y, up in ((y0, 1), (y1, 0)):
            q = Polygon([a, b, gb, ga]); q = orient(q, 1)
            if up: M.poly('white', (0,y,0), (1,0,0), (0,0,-1), scale(q, 1, -1, origin=(0,0)), lm=False)
            else: M.poly(mat, (0,y,0), (1,0,0), (0,0,1), q, lm=False)
        M.wall('glass', ga, gb, y0, y1, lm=False, aux=(L, y1-y0, wi+1, kind)); G_ = M.g['glass']; G_['uv'][-1] = np.array([[0,0],[L,0],[L,y1-y0],[0,y1-y0]], float)
        # aluminium frame
        def bar(s0, s1, h0, h1, dep=.05, off=0.0):
            p = a+d*s0-n*(inset+off); q = a+d*s1-n*(inset+off); r = q+n*dep; lo = np.minimum(np.minimum(p, q), r); hi = np.maximum(np.maximum(p, q), r)
            sk = ('z-' if n[1] > .5 else 'z+' if n[1] < -.5 else 'x-' if n[0] > .5 else 'x+')
            M.box('alu', (lo[0],h0,lo[1]), (hi[0],h1,hi[1]), skip=sk); A_ = M.g['alu']['aux']; [A_.__setitem__(-1-i, np.tile([0., 0, wi+1, 0], (4, 1))) for i in range(5)]
        f = .05; bar(0, L, y0, y0+f); bar(0, L, y1-f, y1); bar(0, f, y0+f, y1-f); bar(L-f, L, y0+f, y1-f)
        nm = max(1, int(round(L/(1.0 if kind != 3 else 1.05))))
        for i in range(1, nm): bar(L*i/nm-.022, L*i/nm+.022, y0+f, y1-f)
        if kind < 2: bar(f, L-f, .98, 1.03, .06)
        rl = LineString([c+n*(T/2+.02), c+n*4]).intersection(slab); rl = min(getattr(rl, 'geoms', [rl]), key=lambda g: g.distance(Point(c))) if not rl.is_empty else None
        dep = 0 if rl is None or rl.distance(Point(c)) > T else rl.length+T/2     # chajja depth in front of the window
        wins.append(dict(d=round(float(dep),2), c=[round(float(v),3) for v in c], n=[float(v) for v in n], L=round(float(L),3), k=kind, u=(unit['wing']+unit['no']) if unit else None))
    # --- parapets where a slab is a walkable terrace / refuge / lobby end
    wide = slab.intersection(O).buffer(-.72).buffer(.72)
    if name == 'podium': wide = Polygon()
    for p in getattr(wide, 'geoms', [wide]):
        if p.is_empty or p.area < 2: continue
        edge = p.exterior.intersection(slab.buffer(.02).exterior.buffer(.12) if slab.geom_type == 'Polygon' else unary_union([q.exterior for q in slab.geoms]).buffer(.12)).difference(solid.buffer(.12))
        for l in getattr(edge, 'geoms', [edge]):
            if l.geom_type == 'LineString' and l.length > .5: M.prism('white', l.simplify(.05).buffer(.06, cap_style=2, join_style=2), .0, 1.05, bot=False)
    balconies(M, F, BP, slab, solid)
    return M, wins

def balconies(M, F, BP, slab, solid):
    """slab extension out to the dashed parapet line, glass balustrade with handrail, screens between neighbours. No lightmap, so the baked atlas stays as it is."""
    rooms = F.units.buffer(.03); blocked = unary_union([solid.buffer(.03), rooms]); allp = unary_union([p.buffer(.05) for _, p in BP])
    for b, p in BP:
        dash = b['src'] == 'dash' or p.area > 7 and F.name != 'podium'; full = p.buffer(.13 if dash else .02, join_style=2)
        x = full.difference(slab.buffer(.01)).difference(solid); x = unary_union([q for q in getattr(x, 'geoms', [x]) if q.area > .03])
        if not x.is_empty and F.name != 'podium': M.prism('bslab', x, -SLAB-.04, 0, lm=False)
        own = p.buffer(.05); others = unary_union([q for c, q in BP if q is not p] or [Polygon()]); C = np.array(orient(p, 1).exterior.coords); off = .06 if dash else -.06
        for a, c in zip(C[:-1], C[1:]):
            d = c-a; L = np.linalg.norm(d)
            if L < .15: continue
            d = d/L; n = np.array([d[1], -d[0]]); k = max(1, int(round(L/.05))); t = (np.arange(k)+.5)/k*L
            st = [None if blocked.contains(Point(a+d*s+n*.1)) or blocked.contains(Point(a+d*s+n*.02)) else 'scr' if others.contains(Point(a+d*s+n*.2)) else 'rail' for s in t]; i = 0
            while i < k:
                j = i
                while j < k and st[j] == st[i]: j += 1
                s0, s1 = L*i/k, L*j/k
                if st[i] and s1-s0 > .12:
                    if s0 < .06: s0 -= max(off, 0)
                    if s1 > L-.06: s1 += max(off, 0)
                    P_, Q_ = a+d*s0+n*off, a+d*s1+n*off; seg = LineString([P_, Q_])
                    if st[i] == 'scr': M.prism('bslab', LineString([a+d*s0+n*.05, a+d*s1+n*.05]).buffer(.045, cap_style=2), 0, 1.6, bot=False, lm=False)
                    else:
                        M.prism('brail', seg.buffer(.03, cap_style=2), 1.07, 1.115, lm=False); M.prism('brail', seg.buffer(.035, cap_style=2), -.0, .09, bot=False, lm=False); m = max(1, round((s1-s0)/1.25))
                        for e in range(m): u0, u1 = s0+(s1-s0)*e/m+.012, s0+(s1-s0)*(e+1)/m-.012; M.wall('bglass', a+d*u0+n*(off+.004), a+d*u1+n*(off+.004), .09, 1.07, lm=False)
                i = j
