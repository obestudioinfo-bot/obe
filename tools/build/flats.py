"""Interior shell of every unique flat, from the CAD plan.
-> public/model/flats/<id>.bin, public/model/flats.json, .cache/flats.pkl (for the light bake)"""
import sys, json, pickle, hashlib, base64
from concurrent.futures import ProcessPoolExecutor
from common import *; from mesh import Mesh, write_bin
from shapely.geometry import MultiPolygon
from shapely.geometry.polygon import orient
from shapely.affinity import scale
LOW, HIGH, WET, DOOR = 2.5, 2.72, 2.4, 2.1; LM = 1024; PROBE = (.45, (.2, .85, 1.55, 2.25))
NV = dict(N=(0,-1), S=(0,1), W=(-1,0), E=(1,0))          # side of the item that touches the wall
R3 = lambda v: [round(float(x), 3) for x in v]
def big(g): return max(getattr(g, 'geoms', [g]), key=lambda p: p.area)
def tidy(g): return orient(big(g.buffer(.036, join_style=2).buffer(-.072, join_style=2).buffer(.036, join_style=2)).simplify(.012), 1)
def edges(p): c = np.array(p.exterior.coords); return [(a, b) for a, b in zip(c[:-1], c[1:]) if np.linalg.norm(b-a) > .02]
def lines(g): return [l for l in getattr(g, 'geoms', [g]) if l.geom_type == 'LineString' and l.length > .02]

def flat(args):
    vn, ui = args; F = Floor(vn); d = F.d; u = d['units'][ui]; furn = d['furn']
    raw = [(r['t'], tidy(G(r['p']))) for r in u['rooms']]; rooms = []
    for t, p in raw:
        if t == 'pass': t = 'living'
        st = [f for f in furn if f['k'] in ('stove', 'sink') and p.contains(Point(f['x'], f['y']))] if t == 'living' else []
        if st:
            comps = [c for c in getattr(p.buffer(-.56, join_style=2), 'geoms', [p.buffer(-.56, join_style=2)]) if c.geom_type == 'Polygon' and not c.is_empty]
            k = [c for c in comps if c.buffer(.62, join_style=2).contains(Point(st[0]['x'], st[0]['y']))]; oth = [c for c in comps if c not in k and c.area > .3]
            if k and oth:
                K = k[0].buffer(.575, join_style=2).intersection(p); K = big(K.difference(unary_union([o.buffer(.575, join_style=2) for o in oth])))
                rest = big(p.difference(K)); lo_ = [q for q in getattr(p.difference(K), 'geoms', []) if not q.equals(rest) and q.area > .02]; K = big(unary_union([K, *[q for q in lo_ if q.distance(rest) > .01]]).buffer(.002, join_style=2)); rest = tidy(p.difference(K)); K = tidy(p.difference(rest.buffer(.001, join_style=2))); rooms += [('living', orient(rest, 1), p), ('kitchen', orient(K, 1), p)]; continue
        rooms.append((t, p, p))
    rooms.sort(key=lambda r: ('living', 'kitchen', 'bed', 'toilet').index(r[0])*1000-r[1].area)
    U = unary_union([r[1] for r in rooms]); near = U.buffer(.3); M = Mesh(); meta = dict(id=u['wing']+u['no'], bhk=u['bhk'], area=u['area'], rooms=[], doors=[], windows=[], items=[], counters=[], lights=[])
    ceilH = lambda t: WET if t == 'toilet' else LOW
    # ---- openings per wall edge
    E = []
    for ri, (t, p, full) in enumerate(rooms):
        for a, b in edges(p):
            for l in lines(LineString([a, b]).difference(full.buffer(-.03, join_style=2))):
                c = np.array(l.coords)[[0, -1]]; q = (c[1]-c[0])@(b-a); c = c if q > 0 else c[::-1]; E.append(dict(r=ri, a=c[0], b=c[1], L=np.linalg.norm(c[1]-c[0]), op=[]))
    for e in E: e['d'] = (e['b']-e['a'])/e['L']; e['n'] = np.array([-e['d'][1], e['d'][0]])       # ccw in (x,z): inside is on the left
    def hit(p0, p1, tol, minov=.35):
        o = []; dv = (p1-p0)/np.linalg.norm(p1-p0)
        for e in E:
            if abs(dv@e['d']) < .99: continue
            if abs((p0-e['a'])@e['n']) > tol: continue
            s = sorted([(p0-e['a'])@e['d'], (p1-e['a'])@e['d']]); lo, hi = max(s[0], 0), min(s[1], e['L'])
            if hi-lo > minov: o.append((e, lo, hi, (p0-e['a'])@e['n']))
        return o
    for q in d['doors']:
        h, e, t = (np.array(q[k], float) for k in 'het')
        if not near.contains(Point(*h)): continue
        hs = hit(h, e, .24); sides = {}
        for x in hs:
            k = x[0]['r'], x[3] > 0
            if k not in sides or abs(x[3]) < abs(sides[k][3]): sides[k] = x
        hs = sorted(sides.values(), key=lambda x: abs(x[3]))
        pr = None
        for i in range(len(hs)):
            for j in range(i+1, len(hs)):
                if hs[i][0]['n']@hs[j][0]['n'] < -.9: pr = pr or (hs[i], hs[j])
        wd = (e-h)/np.linalg.norm(e-h); L = np.linalg.norm(e-h); nn = np.array([-wd[1], wd[0]])
        if pr:
            A, B = pr; 
            for x in pr: x[0]['op'].append((x[1], x[2], 0, DOOR))
            pa = [A[0]['a']+A[0]['d']*s for s in A[1:3]]; off = (B[0]['a']-A[0]['a'])@A[0]['n']; pb = [v+A[0]['n']*off for v in pa]        # B plane behind A (off<0)
            if abs(off) > .03:
                q4 = orient(Polygon([pa[0], pa[1], pb[1], pb[0]]), 1); M.poly(f"{A[0]['r']}:sill", (0,0,0), (1,0,0), (0,0,-1), scale(q4, 1, -1, origin=(0,0))); M.poly('trim', (0,DOOR,0), (1,0,0), (0,0,1), q4, lm=False)
                M.wall('trim', pa[0], pb[0], 0, DOOR, lm=False); M.wall('trim', pb[1], pa[1], 0, DOOR, lm=False)
            for x in pr:   # architrave
                O = x[0]['a']; D = x[0]['d']; N = x[0]['n']
                for s0, s1, y0, y1 in ((x[1]-.06, x[1], 0, DOOR+.06), (x[2], x[2]+.06, 0, DOOR+.06), (x[1], x[2], DOOR, DOOR+.06)):
                    c = np.array([O+D*s0, O+D*s1, O+D*s0+N*.014]); lo, hi = c.min(0), c.max(0); M.box('trim', (lo[0],y0,lo[1]), (hi[0],y1,hi[1]))
            od = (t-h)/np.linalg.norm(t-h); H = h+od*0; wall = abs(off)
            # hinge on the face of the room the leaf swings into
            face = max((A, B), key=lambda x: x[0]['n']@od); H = h-nn*((h-face[0]['a'])@nn) if abs(nn@od) > .5 else h
            meta['doors'].append(dict(h=R3(H+wd*.02), o=R3(od), w=R3(wd), L=round(float(L-.03), 3), r=[A[0]['r'], B[0]['r']], open=1))
        elif hs:
            A = hs[0]; A[0]['op'].append((A[1], A[2], 0, DOOR)); O = A[0]['a']; D = A[0]['d']; N = A[0]['n']; pa = [O+D*s for s in A[1:3]]; pb = [v-N*.09 for v in pa]
            q4 = orient(Polygon([pa[0], pa[1], pb[1], pb[0]]), 1); M.poly('trim', (0,0,0), (1,0,0), (0,0,-1), scale(q4, 1, -1, origin=(0,0)), lm=False); M.poly('trim', (0,DOOR,0), (1,0,0), (0,0,1), q4, lm=False); M.wall('trim', pa[0], pb[0], 0, DOOR, lm=False); M.wall('trim', pb[1], pa[1], 0, DOOR, lm=False)
            for s0, s1, y0, y1 in ((A[1]-.08, A[1], 0, DOOR+.08), (A[2], A[2]+.08, 0, DOOR+.08), (A[1], A[2], DOOR, DOOR+.08)):
                c = np.array([O+D*s0, O+D*s1, O+D*s0+N*.018]); lo, hi = c.min(0), c.max(0); M.box('trim', (lo[0],y0,lo[1]), (hi[0],y1,hi[1]))
            meta['doors'].append(dict(h=R3(pb[0]), o=R3(D), w=R3(N), L=round(float(A[2]-A[1]), 3), r=[A[0]['r']], open=0))
    for w in F.win:
        W = box(*w); 
        if not near.intersects(W): continue
        x0, y0_, x1, y1_ = w; hz = x1-x0 > y1_-y0_; T = min(x1-x0, y1_-y0_); L = max(x1-x0, y1_-y0_); c = np.array([(x0+x1)/2, (y0_+y1_)/2]); dv = np.array([1,0]) if hz else np.array([0,1])
        hs = hit(c-dv*L/2, c+dv*L/2, T/2+.12, .3); hs = [x for x in hs if x[3] < .02]
        if not hs: continue
        A = min(hs, key=lambda x: abs(x[3])); e, s0, s1, off = A; rt = rooms[e['r']][0]; wet = L < .95 or rt == 'toilet'; y0, y1 = (1.35, 2.3) if wet else (.08, 2.5)
        O, D, N = e['a'], e['d'], e['n']; g = off-T/2+.07+.012; pa = O+D*s0; pb = O+D*s1; ga = pa+N*g; gb = pb+N*g; r = f"{e['r']}:rev"; e['op'].append((s0, s1, y0, y1))
        q4 = orient(Polygon([pa, pb, gb, ga]), 1); M.poly(r, (0,y0,0), (1,0,0), (0,0,-1), scale(q4, 1, -1, origin=(0,0))); M.poly(r, (0,y1,0), (1,0,0), (0,0,1), q4)
        M.wall(r, pa, ga, y0, y1); M.wall(r, gb, pb, y0, y1)
        def bar(a_, b_, h0, h1, dep=.045):
            q = np.array([O+D*a_+N*g, O+D*b_+N*g, O+D*a_+N*(g+dep)]); lo, hi = q.min(0), q.max(0); M.box('frame', (lo[0],h0,lo[1]), (hi[0],h1,hi[1]))
        f = .05; bar(s0, s1, y0, y0+f); bar(s0, s1, y1-f, y1); bar(s0, s0+f, y0+f, y1-f); bar(s1-f, s1, y0+f, y1-f); Lw = s1-s0; nm = max(1, int(round(Lw/1.0)))
        for i in range(1, nm): bar(s0+Lw*i/nm-.022, s0+Lw*i/nm+.022, y0+f, y1-f, .05)
        M.wall('glass', gb+N*.02, ga+N*.02, y0+f, y1-f, lm=False); meta['windows'].append(dict(r=e['r'], a=R3(pa), b=R3(pb), n=R3(N), y=[y0, y1], g=round(float(g), 3), wet=int(wet)))
    # ---- furniture: snap to walls, real sizes
    REAL = dict(bed=(1.72, 2.08), sofa=(0, .9), wardrobe=(0, .6), tvunit=(0, .42), wc=(.38, .68), basin=(.62, .46), walltv=(1.25, .06), fridge=(.72, .7), stove=(.6, .5), sink=(.62, .46), coffee=(0, 0), dining=(0, 0))
    placed = []
    for f in furn:
        P = Point(f['x'], f['y']); ri = next((i for i, r in enumerate(rooms) if r[1].buffer(.12).contains(P)), None)
        if ri is None: continue
        k = f['k']; n = np.array(NV[f['d']], float) if f.get('d') else None; c = np.array([f['x'], f['y']]); along = f['w'] if (n is None or n[1]) else f['h']; deep = f['h'] if (n is None or n[1]) else f['w']
        rw, rd = REAL.get(k, (0, 0)); W_ = max(along, rw) if k in ('walltv',) else rw or along; D_ = max(deep, rd) if k == 'bed' else rd or deep
        if k in ('coffee', 'dining'):
            placed.append(dict(k=k, r=ri, c=c, n=np.array([0, -1.]), w=f['w'], d=f['h'], seats=f.get('seats'), tables=f.get('tables'))); continue
        if k == 'sofa': W_ = max(W_, 1.0)
        back = c+n*deep/2; bx = [(e, (e['a']-back)@n) for e in E if e['r'] == ri and e['n']@n < -.9 and -.05 <= (c-e['a'])@e['d'] <= e['L']+.05]; bx = [x for x in bx if -.45 < x[1] < .45]
        if bx and k not in ('coffee',): e, g = min(bx, key=lambda x: abs(x[1])); back = back+n*g; s = (back-e['a'])@e['d']; m = W_/2+.01; s = min(max(s, m), max(e['L']-m, m)) if e['L'] > W_ else e['L']/2; back = e['a']+e['d']*s; wall = e
        else: wall = None
        placed.append(dict(k=k, r=ri, c=back-n*D_/2, n=n, w=W_, d=D_, wall=wall))
    def rect(p, m=0, front=0):
        n = p['n']; s = np.array([-n[1], n[0]]); c = p['c']; w, dd = p['w']/2+m, p['d']/2+m; return Polygon([c+s*w+n*dd, c-s*w+n*dd, c-s*w-n*(dd+front), c+s*w-n*(dd+front)])
    S_ = [p for p in placed if p['k'] == 'sofa']
    for i, a_ in enumerate(S_):       # corner seating: the shorter piece slides clear of the longer one
        for b2 in S_[i+1:]:
            if a_['r'] != b2['r'] or not any(q is a_ for q in placed) or not any(q is b2 for q in placed): continue
            lo2, hi2 = sorted((a_, b2), key=lambda q: q['w']); ax = np.array([-lo2['n'][1], lo2['n'][0]]); R0 = rect(hi2, .03)
            if rect(lo2).intersects(R0):
                far = 1 if (lo2['c']-hi2['c'])@ax > 0 else -1
                for _ in range(80):
                    if not rect(lo2).intersects(R0): break
                    if lo2['w'] > .95: lo2['w'] -= .03; lo2['c'] = lo2['c']+ax*far*.015
                    else: lo2['c'] = lo2['c']+ax*far*.03
                if not rooms[lo2['r']][1].buffer(.02).contains(rect(lo2)): placed = [q for q in placed if q is not lo2]
    for q in placed:
        if q['k'] == 'coffee':        # keep a walkway between table and seats
            for a_ in placed:
                if a_['k'] == 'sofa' and a_['r'] == q['r']:
                    gap = (a_['c']-q['c'])@a_['n']-a_['d']/2-(q['d'] if a_['n'][1] else q['w'])/2; lat = abs((a_['c']-q['c'])@np.array([-a_['n'][1], a_['n'][0]]))
                    if gap < .34 and lat < a_['w']/2+.2: q['c'] = q['c']-a_['n']*(.34-gap)
    ctr = [(ri, q) for w in d['counters'] for q in [Polygon(w['o'], w['h']).buffer(0)] for ri, r in enumerate(rooms) if r[0] == 'kitchen' and q.intersection(r[1]).area > .5*q.area and q.area > .25]
    if not ctr and not any(r[0] == 'kitchen' for r in rooms): ctr = [(ri, q) for w in d['counters'] for q in [Polygon(w['o'], w['h']).buffer(0)] for ri, r in enumerate(rooms) if r[0] == 'living' and q.intersection(r[1]).area > .5*q.area and q.area > .25]
    for ri, q in ctr:
        q = q.buffer(.02, join_style=2).intersection(rooms[ri][1]); b_ = q.bounds; w_, h_ = b_[2]-b_[0], b_[3]-b_[1]; best = None
        for k, n in NV.items():
            n = np.array(n, float); L_ = w_ if n[1] else h_
            c = np.array([(b_[0]+b_[2])/2, (b_[1]+b_[3])/2]); back = c+n*np.array([w_, h_])/2
            for e in E:
                if e['r'] == ri and e['n']@n < -.9 and abs((e['a']-back)@n) < .15:
                    s = sorted([(back-e['a'])@e['d']-L_/2, (back-e['a'])@e['d']+L_/2]); ov = min(s[1], e['L'])-max(s[0], 0)
                    if ov > .3 and (best is None or L_*ov > best[0]): best = (L_*ov, k, e)
        meta['counters'].append(dict(r=ri, b=R3(b_), d=best[1] if best else 'N')); 
        if best: best[2]['splash'] = 1
    obst = [rect(p) for p in placed]+[box(*c['b']) for c in meta['counters']]; swing = [Polygon([h, h+np.array(q['w'])*q['L'], h+(np.array(q['w'])+np.array(q['o']))*q['L']*.95, h+np.array(q['o'])*q['L']]) for q in meta['doors'] if q['open'] for h in [np.array(q['h'])]]
    for q in meta['doors']:
        if not q['open']: h = np.array(q['h']); swing.append(Polygon([h, h+np.array(q['o'])*q['L'], h+np.array(q['o'])*q['L']+np.array(q['w'])*1.0, h+np.array(q['w'])*1.0]))
    free = lambda ri, P, m=.02: rooms[ri][1].buffer(.012).contains(P) and not any(P.buffer(-m).intersects(o) for o in obst) and not any(P.buffer(-m).intersects(s) for s in swing)
    for p in list(placed):       # bedside tables
        if p['k'] == 'bed':
            n = p['n']; s = np.array([-n[1], n[0]])
            for sg in (-1, 1):
                for w_ in (.48, .38, .3):
                    q = dict(k='side', r=p['r'], n=n, w=w_, d=.4, c=p['c']+s*sg*(p['w']/2+w_/2+.03)+n*(p['d']/2-.2))
                    if free(p['r'], rect(q), .015): placed.append(q); obst.append(rect(q)); break
    for ri, (t, p, _) in enumerate(rooms):       # corners for plants, lamps, chairs; shower
        cs = np.array(p.exterior.coords)[:-1]; best = None; spots = []
        for SZ in ((.9, .85), (.75, .75), (.62, .62), (.45, .5)) if t == 'toilet' else ((.5, .5),):
          if spots: break
          for c in cs:
            for sx in (-1, 1):
                for sz in (-1, 1):
                    sz_ = SZ; q = box(*sorted((c[0], c[0]+sx*sz_[0]))[:1], *sorted((c[1], c[1]+sz*sz_[1]))[:1], *sorted((c[0], c[0]+sx*sz_[0]))[1:], *sorted((c[1], c[1]+sz*sz_[1]))[1:])
                    if not (free(ri, q, .03) if SZ[0] > .5 else rooms[ri][1].buffer(.012).contains(q) and not any(q.buffer(-.03).intersects(o) for o in obst)): continue
                    dd = min([q.distance(s) for s in swing]+[9]); spots.append((dd, c, sx, sz, q))
        spots.sort(key=lambda s: -s[0])
        if t == 'toilet' and spots:
            dd, c, sx, sz, q = spots[0]; meta['items'].append(dict(k='shower', r=ri, c=R3(c), s=[sx, sz], w=float(q.bounds[2]-q.bounds[0]), d=float(q.bounds[3]-q.bounds[1])))
        elif t in ('living', 'bed'):
            got = []
            for dd, c, sx, sz, q in spots:
                if any(q.distance(g) < .6 for g in got) or dd < .1: continue
                got.append(q); cc = q.centroid; meta['items'].append(dict(k='spot', r=ri, c=R3((cc.x, cc.y)), s=[sx, sz])); 
                if len(got) >= 3: break
            obst += [g.centroid.buffer(.16) for g in got]
    # ---- feature walls
    for ri, (t, p, _) in enumerate(rooms):
        k = dict(living='tvunit', bed='bed', toilet='wc').get(t); f = next((q for q in placed if q['r'] == ri and q['k'] == k and q.get('wall')), None)
        if t == 'toilet':
            s = next((i for i in meta['items'] if i['k'] == 'shower' and i['r'] == ri), None)
            if s: c = np.array(s['c']); ew = [e for e in E if e['r'] == ri and min(np.linalg.norm(e['a']-c), np.linalg.norm(e['b']-c)) < .05]; f = dict(wall=max(ew, key=lambda e: e['L'])) if ew else f
        if f: f['wall']['feat'] = 1
    # ---- walls
    for ei, e in enumerate(E):
        t = rooms[e['r']][0]; H = ceilH(t); a, D, N = e['a'], e['d'], e['n']; op = sorted(e['op']); xs = sorted({0, e['L'], *[x for o in op for x in o[:2]]}); surf = 'feat' if e.get('feat') else 'splash' if e.get('splash') else 'wall'; nm = f"{e['r']}:{surf}"
        def put(s0, s1, y0, y1):
            if s1-s0 < .004 or y1-y0 < .004: return
            M.quad(nm, (*(a+D*s0)[:1], y0, (a+D*s0)[1]), (D[0],0,D[1]), (0,1,0), s1-s0, y1-y0, True, (s0-e['L']/2, y0), (e['L'], H, ei, e['r']))
        # merge spans: full-height piers and above/below openings
        for s0, s1 in zip(xs[:-1], xs[1:]):
            hol = sorted((o[2], o[3]) for o in op if o[0] <= s0+1e-6 and o[1] >= s1-1e-6); y = 0
            for h0, h1 in hol: put(s0, s1, y, min(h0, H)); y = max(y, h1)
            put(s0, s1, y, H)
            if t != 'toilet' and not (hol and hol[0][0] < .05) and s1-s0 > .02:     # skirting
                h = .09 if not hol else min(.09, hol[0][0]); q = np.array([a+D*s0, a+D*s1, a+D*s0+N*.014]); lo, hi = q.min(0), q.max(0); M.box(f"{e['r']}:skirt", (lo[0],0,lo[1]), (hi[0],h,hi[1]), skip='y-')
    # ---- floors + ceilings
    wk = []
    for ri, (t, p, _) in enumerate(rooms):
        fl = scale(p, 1, -1, origin=(0,0)); M.poly(f'{ri}:floor', (0,0,0), (1,0,0), (0,0,-1), fl); H = ceilH(t); tray = Polygon()
        if t in ('living', 'bed'):
            tr = p.buffer(-.5, join_style=2).buffer(-.45, join_style=2).buffer(.45, join_style=2); tr = [q for q in getattr(tr, 'geoms', [tr]) if q.area > 1.2]; tray = unary_union(tr) if tr else Polygon()
        if tray.is_empty: M.poly(f'{ri}:ceil', (0,H,0), (1,0,0), (0,0,1), p)
        else:
            M.poly(f'{ri}:ceil', (0,H,0), (1,0,0), (0,0,1), p.difference(tray))
            for q in getattr(tray, 'geoms', [tray]):
                o = orient(q.buffer(.13, join_style=2), 1); q = orient(q, 1); M.poly(f'{ri}:tray', (0,HIGH,0), (1,0,0), (0,0,1), o)
                for a, b in edges(q): M.wall(f'{ri}:ceil', b, a, H, H+.07)
                for a, b in edges(o): M.wall(f'{ri}:tray', b, a, H, HIGH)
                M.poly(f'{ri}:ceil', (0,H+.07,0), (1,0,0), (0,0,-1), scale(o.difference(q), 1, -1, origin=(0,0)), lm=False)
                i_ = q.buffer(.09, join_style=2).difference(q.buffer(.055, join_style=2)); M.poly('cove', (0,H+.078,0), (1,0,0), (0,0,-1), scale(i_, 1, -1, origin=(0,0)), lm=False)
        # downlights
        ring = (p.buffer(-.28, join_style=2) if tray.is_empty is False else p.buffer(-.5, join_style=2)); ring = big(ring) if not ring.is_empty else p.buffer(-.3)
        if tray.is_empty: b_ = p.bounds; nx, nz = max(1, round((b_[2]-b_[0])/1.4)), max(1, round((b_[3]-b_[1])/1.4)); pts = [(b_[0]+(i+.5)*(b_[2]-b_[0])/nx, b_[1]+(j+.5)*(b_[3]-b_[1])/nz) for i in range(nx) for j in range(nz)]; pts = [q for q in pts if p.buffer(-.18).contains(Point(q))]
        else:
            r_ = big(p.buffer(-.25, join_style=2)).exterior; n_ = max(4, round(r_.length/1.6)); pts = [r_.interpolate((i+.5)/n_, normalized=True).coords[0] for i in range(n_)]
        meta['lights'] += [[ri, *R3(q), H] for q in pts]
        c = big(p.buffer(-.3)).representative_point(); T_ = big(tray).centroid if not tray.is_empty else c
        meta['rooms'].append(dict(t=t, h=H, c=R3((c.x, c.y)), m=R3((T_.x, T_.y)), b=R3(p.bounds), p=[R3(q) for q in p.exterior.coords[:-1]], a=round(p.area, 2), tray=int(not tray.is_empty)))
        wk.append(p.buffer(-.2, join_style=2))
    for q in placed:
        n = q['n']; r = dict(k=q['k'], r=q['r'], c=R3(q['c']), n=R3(n), w=round(float(q['w']), 3), d=round(float(q['d']), 3))
        if q.get('seats'): r['seats'] = q['seats'] if isinstance(q['seats'], int) else [R3(s[:2]) for s in q['seats']]
        if q.get('tables'): r['tables'] = q['tables']
        if q.get('wall') is not None: s = (q['c']-q['wall']['a'])@q['wall']['d']; r['side'] = R3((s-q['w']/2, q['wall']['L']-s-q['w']/2))
        meta['items'].append(r)
    # ---- walkable grid
    thr = [LineString([h+np.array(q['w'])*.27, h+np.array(q['w'])*(q['L']-.27)]).buffer(.42, cap_style=2) for q in meta['doors'] if q['open'] for h in [np.array(q['h'])]]
    solid = [o for p, o in zip(placed, obst) if p['k'] not in ('walltv',)]+obst[len(placed):]; W = unary_union(wk+thr); W = W.difference(unary_union([o.buffer(.09) for o in solid])); W = W.union(unary_union([t.intersection(U.buffer(.2)) for t in thr])) if thr else W
    fullw = unary_union([rooms[0][1], rooms[1][1]]).buffer(-.2, join_style=2) if len(rooms) > 1 and rooms[1][0] == 'kitchen' else Polygon(); W = W.union(fullw.difference(unary_union([o.buffer(.09) for o in solid])))
    b0 = U.bounds; g = .08; nx, nz = int((b0[2]-b0[0])/g)+2, int((b0[3]-b0[1])/g)+2; import shapely; X, Z = np.meshgrid(b0[0]+np.arange(nx)*g, b0[1]+np.arange(nz)*g); bits = shapely.contains_xy(W, X.ravel(), Z.ravel()); 
    from scipy.ndimage import label
    lb, k = label(bits.reshape(nz, nx)); main = np.argmax(np.bincount(lb.ravel())[1:])+1 if k else 0; sz2 = np.bincount(lb.ravel()); bits = (lb > 0) & (sz2[lb] > 45)
    meta['walk'] = dict(o=R3(b0[:2]), g=g, n=[nx, nz], b=base64.b64encode(np.packbits(bits.ravel())).decode())
    # ---- best standing view per room
    for ri, (t, p, _) in enumerate(rooms):
        q = p
        tall = [rect(f) for f in placed if f['r'] == ri and f['k'] in ('wardrobe', 'fridge')]+[Point(*i['c']).buffer(.3, 3) for i in meta['items'] if i['k'] == 'spot' and i['r'] == ri]+[rect(f, .02) for f in placed if f['r'] == ri and f['k'] == 'side']+[LineString([d_['h'], np.array(d_['h'])+np.array(d_['o'])*d_['L']]).buffer(.03, cap_style=2) for d_ in meta['doors'] if d_['open']]
        for mg in (.32, .2, .08, 0):
            in_ = bits & shapely.contains_xy(p.buffer(-mg) if mg else p, X.ravel(), Z.ravel()).reshape(bits.shape) & ~shapely.contains_xy(unary_union(tall).buffer(.3 if mg > .1 else .02), X.ravel(), Z.ravel()).reshape(bits.shape)
            if in_.sum() > 6: break
        if not in_.any(): in_ = bits & shapely.contains_xy(p, X.ravel(), Z.ravel()).reshape(bits.shape)
        zz, xx = np.nonzero(in_); best = None; sel = range(0, len(xx), max(1, len(xx)//160)); V = np.array(q.exterior.coords)
        TV = [np.array(g_.exterior.coords) for g_ in tall]; P0, P1 = np.concatenate([V[:-1], *[t_[:-1] for t_ in TV]]), np.concatenate([V[1:], *[t_[1:] for t_ in TV]]); wins = [(np.array(w['a'])+np.array(w['b']))/2 for w in meta['windows'] if w['r'] == ri] if t != 'toilet' else [f['c'] for f in placed if f['r'] == ri and f['k'] == 'basin']*3
        sA, sB = P0, P1-P0
        for i in sel:
            c = np.array([X[zz[i], xx[i]], Z[zz[i], xx[i]]]); ang = np.arange(48)*np.pi/24; dr = np.c_[np.cos(ang), np.sin(ang)]
            den = dr[:,None,0]*sB[None,:,1]-dr[:,None,1]*sB[None,:,0]; den = np.where(abs(den) < 1e-9, 1e-9, den); w_ = sA-c; tt = (w_[None,:,0]*sB[None,:,1]-w_[None,:,1]*sB[None,:,0])/den; uu = (w_[None,:,0]*dr[:,None,1]-w_[None,:,1]*dr[:,None,0])/den; tt = np.where((tt > 0) & (uu >= 0) & (uu <= 1), tt, 99).min(1); tt = np.where(tt > 90, 0, np.minimum(tt, 8))
            for a in range(48):
                idx = np.arange(a-5, a+6) % 48; sc = np.minimum(tt[np.arange(a-9, a+10) % 48], 6).mean()*1.6+.3*tt[a]-2.2*max(0, .8-tt[idx].min())
                for w in wins: v = w-c; l = np.linalg.norm(v); cs_ = v@dr[a]/max(l, .1); sc += .9*max(0, cs_-.5) if l > (.7 if t == 'toilet' else 1.2) else 0
                if best is None or sc > best[0]: best = (sc, c, a)
        if best is not None: a = best[2]*np.pi/24; meta['rooms'][ri]['view'] = R3((*best[1], np.arctan2(-np.cos(a), -np.sin(a))))      # camera yaw (looks along -z at 0)
    dens = M.pack(LM, pad=2); s, hs = PROBE; px, pz = int(np.ceil((b0[2]-b0[0])/s))+1, int(np.ceil((b0[3]-b0[1])/s))+1; meta['probe'] = dict(o=R3(b0[:2]), s=s, n=[px, pz], y=hs); meta['density'] = round(dens, 1); meta['b'] = R3(b0)
    parts = M.final(); return dict(v=vn, i=ui, meta=meta, parts=parts, polys=[r[1] for r in rooms])
def key(r):
    h = hashlib.md5()
    for m in sorted(r['parts']): h.update(m.encode()); h.update(np.round(r['parts'][m]['p'], 2).tobytes())
    h.update(json.dumps(r['meta']['items']).encode()); return h.hexdigest()
if __name__ == '__main__':
    import os; os.makedirs(ROOT+'/public/model/flats', exist_ok=True); jobs = [(v, i) for v in ('typical', 'podium', 'refuge', 'top') for i in range(len(PLAN[v]['units']))]; only = sys.argv[1:]
    if only: jobs = [j for j in jobs if j[0]+':'+PLAN[j[0]]['units'][j[1]]['wing']+PLAN[j[0]]['units'][j[1]]['no'] in only]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(flat, jobs))
    seen = {}; index = {}; out = {}; bake = {}
    for r in R:
        k = key(r); u = r['meta']['id']
        if k not in seen: fid = u if u not in out else u+r['v'][0]; seen[k] = fid; out[fid] = r['meta']; bake[fid] = r; write_bin(f'{ROOT}/public/model/flats/{fid}.bin', dict(flat=r['parts']))
        index.setdefault(r['v'], {})[u] = seen[k]
    json.dump(dict(index=index, flats=out), open(ROOT+'/public/model/flats.json', 'w'), separators=(',', ':'), default=float); pickle.dump(bake, open(ROOT+'/.cache/flats.pkl', 'wb'))
    print(len(R), 'flats', len(out), 'unique', list(out)); print({f: (m['density'], len(m['rooms']), len(m['doors']), len(m['windows']), len(m['items']), [r['t'][:3] for r in m['rooms']]) for f, m in list(out.items())[:18]})
