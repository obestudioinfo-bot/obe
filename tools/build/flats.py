"""Interior shell of every unique flat, from the CAD plan.
-> public/model/flats/<id>.bin, public/model/flats.json, .cache/flats.pkl (for the light bake)"""
import sys, json, pickle, hashlib, base64
from concurrent.futures import ProcessPoolExecutor
from common import *; from mesh import Mesh, write_bin; from carve import carve
from shapely.geometry import MultiPolygon
from shapely.geometry.polygon import orient
from shapely.affinity import scale, translate
LOW, HIGH, WET, DOOR = 2.64, 2.745, 2.45, 2.1; LM = 1024; PROBE = (.45, (.2, .85, 1.55, 2.25))
NV = dict(N=(0,-1), S=(0,1), W=(-1,0), E=(1,0))          # side of the item that touches the wall
R3 = lambda v: [round(float(x), 3) for x in v]
def big(g): return max(getattr(g, 'geoms', [g]), key=lambda p: p.area)
def tidy(g): return orient(big(g.buffer(.036, join_style=2).buffer(-.072, join_style=2).buffer(.036, join_style=2)).simplify(.012), 1)
def edges(p): c = np.array(p.exterior.coords); return [(a, b) for a, b in zip(c[:-1], c[1:]) if np.linalg.norm(b-a) > .02]
def lines(g): return [l for l in getattr(g, 'geoms', [g]) if l.geom_type == 'LineString' and l.length > .02]

def fill_floor(parts, meta, rooms):
    """closes cracks between the floors of rooms and the thresholds with small pieces that carry on the nearest floor's texture and baked light"""
    T_ = []
    for k, a in parts.items():
        if k.split(':')[-1] not in ('floor', 'sill') or int(k.split(':')[0]) >= len(rooms): continue
        for t in a['i'].reshape(-1, 3):
            if np.abs(a['p'][t][:,1]).max() < .012 and a['n'][t][0,1] > .9: q = Polygon(a['p'][t][:,[0,2]]); q.area > 1e-6 and T_.append((k, t, q))
    have = unary_union([q for *_, q in T_]); ps = [r[1] for r in rooms]; hull = unary_union(ps).buffer(.13, join_style=2).buffer(-.13, join_style=2)
    gap = unary_union(ps+[LineString([q['h'], np.array(q['h'])+np.array(q['w'])*q['L']]).buffer(.3, cap_style=2).intersection(hull) for q in meta['doors'] if q['open'] and not q.get('terrace')]).difference(have)
    for g in getattr(gap, 'geoms', [gap]):
        if g.geom_type != 'Polygon' or g.area < 2e-5: continue
        big_ = [x for x in T_ if x[2].area > .004]; k, t, q = min(big_, key=lambda x: x[2].distance(g.centroid)); a = parts[k]; A, B, C = a['p'][t][:,[0,2]]; mi = np.linalg.inv(np.c_[B-A, C-A]); g = big(g.buffer(.0012, join_style=2)); g = orient(g, 1); v = np.array(g.exterior.coords)[:-1]; import mapbox_earcut as ec
        I = ec.triangulate_float64(v, np.array([len(v)], np.uint32)).reshape(-1, 3).astype(int); w = (v-A)@mi.T; W = np.c_[1-w.sum(1), w]; cr = lambda i: (v[i[:,1]]-v[i[:,0]])[:,0]*(v[i[:,2]]-v[i[:,0]])[:,1]-(v[i[:,1]]-v[i[:,0]])[:,1]*(v[i[:,2]]-v[i[:,0]])[:,0]; f = cr(I) > 0; I[f] = I[f][:, ::-1]; base = len(a['p'])
        new = {c: W@a[c][t] for c in ('p', 'n', 'uv', 'aux')}; new['p'][:,1] = a['p'][t][:,1].mean()-.0004; wl = np.clip(W, 0, 1); wl /= wl.sum(1, keepdims=True); wl = wl*.9+.1/3; new['uv2'] = wl@a['uv2'][t]; new['lm'] = np.full(len(v), a['lm'][t[0]])
        for c in new: a[c] = np.concatenate([a[c], new[c]])
        a['i'] = np.concatenate([a['i'], (I+base).ravel()])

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
                if K.area > 9: cb = unary_union([Polygon(w['o'], w['h']).buffer(0) for w in d['counters'] if K.intersection(Polygon(w['o'], w['h']).buffer(0)).area > .2]+[box(f['x']-f['w']/2, f['y']-f['h']/2, f['x']+f['w']/2, f['y']+f['h']/2) for f in furn if f['k'] == 'fridge' and K.contains(Point(f['x'], f['y']))]).bounds; K = big(K.intersection(box(cb[0]-.06, cb[1]-.06, cb[2]+.06, cb[3]+.06)))
                rest = big(p.difference(K)); lo_ = [q for q in getattr(p.difference(K), 'geoms', []) if not q.equals(rest) and q.area > .02]; K = big(unary_union([K, *[q for q in lo_ if q.distance(rest) > .01]]).buffer(.002, join_style=2)); rest = tidy(p.difference(K)); K = tidy(p.difference(rest.buffer(.001, join_style=2))); rooms += [('living', orient(rest, 1), p), ('kitchen', orient(K, 1), p)]; continue
        rooms.append((t, p, p))
    rooms.sort(key=lambda r: ('living', 'kitchen', 'bed', 'toilet').index(r[0])*1000-r[1].area)
    bal = [Polygon(b['p']) for b in BAL[vn] if b['i'] == ui]; U = unary_union([r[1] for r in rooms]); near = U.buffer(.3); M = Mesh(); meta = dict(id=u['wing']+u['no'], bhk=u['bhk'], area=u['area'], rooms=[], doors=[], windows=[], items=[], counters=[], lights=[])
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
                q4 = orient(Polygon([pa[0], pa[1], pb[1], pb[0]]), 1); M.poly(f"{A[0]['r']}:sill", (0,0,0), (1,0,0), (0,0,-1), scale(q4, 1, -1, origin=(0,0)))
                # lining: from frame to frame; the far end is taken from the other wall itself, walls of the plan are not always quite parallel
                k = min(.03, abs(off)/2-.002); u = [v-A[0]['n']*k for v in pa]; v_ = [B[0]['a']+B[0]['d']*q-B[0]['n']*k for q in (B[2], B[1])]; M.poly('trim', (0,DOOR,0), (1,0,0), (0,0,1), orient(Polygon([u[0], u[1], v_[1], v_[0]]), 1), lm=False)
                M.wall('trim', v_[0], u[0], 0, DOOR, lm=False); M.wall('trim', u[1], v_[1], 0, DOOR, lm=False)
            else: k = 0
            for x in pr:   # architrave, let into the wall by k so that no slit is left behind it
                O = x[0]['a']; D = x[0]['d']; N = x[0]['n']
                for s0, s1, y0, y1 in ((x[1]-.06, x[1], 0, DOOR+.06), (x[2], x[2]+.06, 0, DOOR+.06), (x[1], x[2], DOOR, DOOR+.06)):
                    c = np.array([O+D*s0-N*k, O+D*s1-N*k, O+D*s0+N*.024, O+D*s1+N*.024]); lo, hi = c.min(0), c.max(0); M.box('trim', (lo[0],y0,lo[1]), (hi[0],y1,hi[1]))
            od = (t-h)/np.linalg.norm(t-h); H = h+od*0; wall = abs(off)
            # hinge on the face of the room the leaf swings into
            face = max((A, B), key=lambda x: x[0]['n']@od); H = h-nn*((h-face[0]['a'])@nn) if abs(nn@od) > .5 else h
            meta['doors'].append(dict(h=R3(H+wd*.02), o=R3(od), w=R3(wd), L=round(float(L-.03), 3), r=[A[0]['r'], B[0]['r']], open=1))
        elif hs and any(q.buffer(.3).contains(Point(*(hs[0][0]['a']+hs[0][0]['d']*(hs[0][1]+hs[0][2])/2-hs[0][0]['n']*.45))) for q in bal):
            A = hs[0]; A[0]['op'].append((A[1], A[2], 0, DOOR)); O = A[0]['a']; D = A[0]['d']; N = A[0]['n']; pa = [O+D*s for s in A[1:3]]; pb = [v-N*.2 for v in pa]; q4 = orient(Polygon([pa[0], pa[1], pb[1], pb[0]]), 1)
            M.poly('trim', (0,.018,0), (1,0,0), (0,0,-1), scale(q4, 1, -1, origin=(0,0)), lm=False); M.poly('trim', (0,DOOR,0), (1,0,0), (0,0,1), q4, lm=False); M.wall('trim', pb[0], pa[0], 0, DOOR, lm=False); M.wall('trim', pa[1], pb[1], 0, DOOR, lm=False)
            for s0, s1, y0, y1 in ((A[1]-.06, A[1], 0, DOOR+.06), (A[2], A[2]+.06, 0, DOOR+.06), (A[1], A[2], DOOR, DOOR+.06)): c = np.array([O+D*s0, O+D*s1, O+D*s0+N*.024]); lo, hi = c.min(0), c.max(0); M.box('trim', (lo[0],y0,lo[1]), (hi[0],y1,hi[1]))
            od = (t-h)/np.linalg.norm(t-h); H = h-N*((h-pa[0])@N) if od@N > 0 else h-N*((h-pb[0])@N); meta['doors'].append(dict(h=R3(H+wd*.02), o=R3(od), w=R3(wd), L=round(float(L-.03), 3), r=[A[0]['r']], open=1, terrace=1))
        elif hs:
            A = hs[0]; A[0]['op'].append((A[1], A[2], 0, DOOR)); O = A[0]['a']; D = A[0]['d']; N = A[0]['n']; pa = [O+D*s for s in A[1:3]]; pb = [v-N*.09 for v in pa]
            q4 = orient(Polygon([pa[0], pa[1], pb[1], pb[0]]), 1); M.poly('trim', (0,0,0), (1,0,0), (0,0,-1), scale(q4, 1, -1, origin=(0,0)), lm=False); M.poly('trim', (0,DOOR,0), (1,0,0), (0,0,1), q4, lm=False); M.wall('trim', pb[0], pa[0], 0, DOOR, lm=False); M.wall('trim', pa[1], pb[1], 0, DOOR, lm=False)
            for s0, s1, y0, y1 in ((A[1]-.08, A[1], 0, DOOR+.08), (A[2], A[2]+.08, 0, DOOR+.08), (A[1], A[2], DOOR, DOOR+.08)):
                c = np.array([O+D*s0, O+D*s1, O+D*s0+N*.026]); lo, hi = c.min(0), c.max(0); M.box('trim', (lo[0],y0,lo[1]), (hi[0],y1,hi[1]))
            meta['doors'].append(dict(h=R3(pb[0]), o=R3(D), w=R3(N), L=round(float(A[2]-A[1]), 3), r=[A[0]['r']], open=0))
    # ---- open passages between rooms without a door: the two faces of the wall are joined at its end
    ends = [(e, P_, D_) for e in E for P_, D_ in ((e['a'], -e['d']), (e['b'], e['d']))]
    for n_, (e, P_, D_) in enumerate(ends):
        for f, Q_, G_ in ends[n_+1:]:
            g = Q_-P_; L_ = np.linalg.norm(g); p2, q2 = P_, Q_
            if e['r'] == f['r'] or not 5e-4 < L_ < .12: continue
            if e['n']@f['n'] < -.9 and D_@G_ > .9: o_ = D_      # both faces end here, facing away from each other
            elif abs(e['n']@f['n']) < .2 and L_ < .045: o_ = np.array([-g[1], g[0]])/L_; o_ = o_ if o_@(e['n']+f['n']) > 0 else -o_      # a corner
            else: continue
            m2 = (P_+Q_)/2
            if any(x['n']@o_ > .97 and abs((m2-x['a'])@x['n']) < .003 and .002 < (m2-x['a'])@x['d'] < x['L']-.002 for x in E): continue      # a wall is there already
            a_, b_ = (p2, q2) if np.array([-(q2-p2)[1], (q2-p2)[0]])@o_ < 0 else (q2, p2); M.wall(f"{e['r']}:caulk", a_, b_, 0, HIGH, lm=False)
    WINS = []
    for w in F.win:
        W = box(*w); 
        if not near.intersects(W): continue
        x0, y0_, x1, y1_ = w; hz = x1-x0 > y1_-y0_; T = min(x1-x0, y1_-y0_); L = max(x1-x0, y1_-y0_); c = np.array([(x0+x1)/2, (y0_+y1_)/2]); dv = np.array([1,0]) if hz else np.array([0,1])
        hs = hit(c-dv*L/2, c+dv*L/2, T/2+.12, .3); hs = [x for x in hs if x[3] < .02]
        if not hs: continue
        A = min(hs, key=lambda x: abs(x[3])); e, s0, s1, off = A; rt = rooms[e['r']][0]; wet = L < .95 or rt == 'toilet'; y0, y1 = (1.35, 2.3) if wet else (.08, 2.5)
        O, D, N = e['a'], e['d'], e['n']; g = off-T/2+.07+.012; pa = O+D*s0; pb = O+D*s1; ga = pa+N*g; gb = pb+N*g; r = f"{e['r']}:rev"; e['op'].append((s0, s1, y0, y1))
        bi = next((k for k, q in enumerate(bal) if L > 1.19 and not wet and q.distance(W) < .2 and q.intersection(W.buffer(.35)).area > .1*L), None)
        if bi is not None: y0 = .02; e['op'][-1] = (s0, s1, y0, y1)
        WINS.append(dict(e=e, s0=s0, s1=s1, y0=y0, y1=y1, g=g, pa=pa, pb=pb, ga=ga, gb=gb, r=r, wet=wet, bi=bi, door=bi is not None and rt in ('living', 'bed'), n=max(2, int(round((s1-s0)/1.0))), T=T))
    # ---- furniture: snap to walls, real sizes
    REAL = dict(bed=(0, 1.9), sofa=(0, .66), wardrobe=(0, .48), tvunit=(0, .3), wc=(.36, .58), basin=(.46, .35), walltv=(0, .06), fridge=(.6, .6), stove=(.6, .5), sink=(.62, .46), coffee=(0, 0), dining=(0, 0))
    placed = []; STAND = ('bed', 'sofa', 'wardrobe', 'tvunit', 'fridge')      # these stand in front of the skirting, not in it
    for f in furn:
        P = Point(f['x'], f['y']); ri = next((i for i, r in enumerate(rooms) if r[1].buffer(.12).contains(P)), None)
        if ri is None: continue
        k = f['k']; n = np.array(NV[f['d']], float) if f.get('d') else None; c = np.array([f['x'], f['y']]); along = f['w'] if (n is None or n[1]) else f['h']; deep = f['h'] if (n is None or n[1]) else f['w']
        rw, rd = REAL.get(k, (0, 0)); W_ = max(along, rw) if k in ('walltv',) else rw or along; D_ = rd or deep
        if k in ('coffee', 'dining'):
            placed.append(dict(k=k, r=ri, c=c, n=np.array([0, -1.]), w=f['w'], d=f['h'], seats=f.get('seats'), tables=f.get('tables'))); continue
        if k == 'sofa': W_ = max(W_, 1.0)
        if k == 'wc':       # the cistern belongs to the wall nearest one of its short ends
            wl = lambda n_: min([abs((e['a']-(c+n_*deep/2))@n_) for e in E if e['r'] == ri and e['n']@n_ < -.9 and -.05 <= (c-e['a'])@e['d'] <= e['L']+.05]+[9])
            if wl(-n) < wl(n)-.1: n = -n
        if k == 'bed' and W_ < 1: W_ = .92      # single bed
        back = c+n*deep/2; bx = [(e, (e['a']-back)@n) for e in E if e['r'] == ri and e['n']@n < -.9 and -.05 <= (c-e['a'])@e['d'] <= e['L']+.05]; bx = [x for x in bx if -.45 < x[1] < .45]
        if bx and k not in ('coffee',): e, g = min(bx, key=lambda x: abs(x[1])); back = back+n*g; s = (back-e['a'])@e['d']; m = W_/2+(.024 if k in STAND else .01); s = min(max(s, m), max(e['L']-m, m)) if e['L'] > W_ else e['L']/2; back = e['a']+e['d']*s; wall = e
        else: wall = None
        placed.append(dict(k=k, r=ri, c=back-n*(D_/2+(.015 if wall and k in STAND else 0)), n=n, w=W_, d=D_, wall=wall))
    def rect(p, m=0, front=0):
        n = p['n']; s = np.array([-n[1], n[0]]); c = p['c']; w, dd = p['w']/2+m, p['d']/2+m; return Polygon([c+s*w+n*dd, c-s*w+n*dd, c-s*w-n*(dd+front), c+s*w-n*(dd+front)])
    ring_ = sorted(((a*.02, b*.02) for a in range(-16, 17) for b in range(-16, 17)), key=lambda q: q[0]**2+q[1]**2)
    for q in placed:       # nothing sticks into a wall: smallest move that brings it inside
        if q['k'] in ('coffee', 'dining', 'walltv') or rooms[q['r']][1].buffer(.012).contains(rect(q)): continue
        c0 = q['c']; Rb = rooms[q['r']][1].buffer(.012); oth = [rect(o) for o in placed if o is not q and o['r'] == q['r'] and o['k'] in ('wc', 'basin', 'bed', 'wardrobe')]
        for strict in (1, 0):
            hit_ = next((d_ for d_ in ring_ if (lambda R_: Rb.contains(R_) and not (strict and any(R_.intersection(o).area > .004 for o in oth)))(translate(rect(q), *d_))), None)
            if hit_: q['c'] = c0+np.array(hit_); break
    LEAF = [LineString([q['h'], np.array(q['h'])+np.array(q['o'])*q['L']]).buffer(.045, cap_style=2) for q in meta['doors'] if q['open']]
    for q in [q for q in placed if q['k'] in ('basin', 'wc', 'bed', 'wardrobe', 'side')]:       # clear of open door leaves, and beds clear of wall offsets
        Rb = rooms[q['r']][1].buffer(.012); oth = [rect(o) for o in placed if o is not q and o['r'] == q['r'] and o['k'] != 'walltv']; c0 = q['c']; m_ = .01 if q['k'] == 'bed' else 0
        cost = lambda d_: (lambda R_: R_.difference(Rb).area*3+sum(R_.intersection(l_).area for l_ in LEAF)*5+sum(max(0, R_.intersection(o).area-.0005) for o in oth)*4)(translate(rect(q, m_), *d_)); base = cost((0, 0))
        if base > .001: b_ = min(ring_, key=lambda d_: cost(d_)+.02*np.hypot(*d_)); q['c'] = c0+np.array(b_)
    for q in [q for q in placed if q['k'] == 'walltv']:       # screen and shelf clear of the wardrobe beside them
        oth = [rect(o, .03) for o in placed if o['r'] == q['r'] and o['k'] in ('wardrobe', 'side', 'bed')]+[l_.buffer(.02) for l_ in LEAF]; sv = np.array([-q['n'][1], q['n'][0]]); c0, w0 = q['c'], q['w']; ok_ = lambda: not any(rect(q, 0, .0).union(translate(rect(q), *(-q['n']*.2))).union(translate(rect(q), *(q['n']*.2))).intersection(o).area > 1e-4 for o in oth) and rooms[q['r']][1].buffer(.08).contains(rect(q)); done = False
        for w_ in (w0, 1.1, .95):
            for dl in sorted(np.arange(-1.6, 1.61, .05), key=abs):
                q['w'], q['c'] = min(w0, w_), c0+sv*dl
                if ok_(): done = True; break
            if done: break
        if not done: q['w'], q['c'] = w0, c0; print('  walltv', meta['id'], vn, 'no free place'); placed = [p for p in placed if p is not q]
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
                    if gap < .3 and lat < a_['w']/2+.2: q['c'] = q['c']-a_['n']*(.3-gap)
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
    # ---- sliding doors to the balconies: the leaf with the clearest way through stands open
    def zone(w, i, d_in, d_out, m=.06): e = w['e']; pw = (w['s1']-w['s0'])/w['n']; A_, B_ = e['a']+e['d']*(w['s0']+i*pw+m), e['a']+e['d']*(w['s0']+(i+1)*pw-m); return Polygon([A_+e['n']*d_in, B_+e['n']*d_in, B_-e['n']*d_out, A_-e['n']*d_out])
    for w in WINS:
        if not w['door']: continue
        ri = w['e']['r']; mine = [p for p in placed if p['r'] == ri and p['k'] != 'walltv']; ov = [sum(rect(p).intersection(zone(w, i, .75, 0)).area for p in mine)+.001*abs(i-(w['n']-1)/2) for i in range(w['n'])]; w['open'] = int(np.argmin(ov)); Z_ = zone(w, w['open'], .7, 0)
        for p in sorted(mine, key=lambda p: p['w']):
            if p['k'] in ('bed', 'wardrobe', 'fridge'): continue      # beds and wardrobes stay where the plan draws them
            if rect(p).intersection(Z_).area < .01: continue
            sv = np.array([-p['n'][1], p['n'][0]]); c0, w0 = p['c'], p['w']; done = False
            for shrink in ((0, .15, .3, .45) if p['k'] in ('sofa', 'tvunit', 'coffee', 'dining') else (0,)):
                p['w'] = max(w0-shrink, .8 if p['k'] == 'sofa' else .5)
                for dl in sorted(np.arange(-1.2, 1.21, .05), key=abs):
                    p['c'] = c0+sv*dl; q = rect(p)
                    if rooms[ri][1].buffer(.03).contains(q) and q.intersection(Z_).area < .005 and not any(q.buffer(-.01).intersects(rect(o)) for o in mine if o is not p and any(o is z for z in placed)): done = True; break
                if done: break
            if not done:
                p['c'], p['w'] = c0, w0
                if p['k'] in ('sofa', 'coffee', 'dining') and sum(o['k'] == p['k'] for o in mine) > (p['k'] == 'sofa'): placed = [q for q in placed if q is not p]; 0 and print('  drop', meta['id'], vn, p['k'], 'at balcony door')
    thr = [LineString([h+np.array(q['w'])*.27, h+np.array(q['w'])*(q['L']-.27)]).buffer(.42, cap_style=2) for q in meta['doors'] if q['open'] for h in [np.array(q['h'])]]
    sthr = [LineString([zone(w, w['open'], .4, 0).centroid.coords[0], zone(w, w['open'], 0, w['T']+.95).centroid.coords[0]]).buffer(.17, cap_style=2) for w in WINS if w['door']]
    def reach(pl):
        ob = unary_union([rect(p).buffer(.15 if p['k'] in ('wardrobe', 'fridge') else .09) for p in pl if p['k'] != 'walltv']+[box(*c['b']).buffer(.09) for c in meta['counters']]+[LineString([q['h'], np.array(q['h'])+np.array(q['o'])*q['L']]).buffer(.15, cap_style=2) for q in meta['doors'] if q['open']]); fw = unary_union([rooms[0][1], rooms[1][1]]).buffer(-.2, join_style=2) if len(rooms) > 1 and rooms[1][0] == 'kitchen' else Polygon()
        g_ = unary_union([r[2].buffer(-.2, join_style=2) for r in rooms]+thr+[fw]).difference(ob); g_ = unary_union([g_]+[t_.intersection(U.buffer(.2)) for t_ in thr]+[t_.difference(ob) for t_ in sthr]+[b_.buffer(-.17, join_style=2) for b_ in bal]); C_ = [q for q in getattr(g_, 'geoms', [g_]) if q.area > .05]
        en = next((np.array(d_['h'])+np.array(d_['o'])*d_['L']/2-np.array(d_['w'])*0 for d_ in meta['doors'] if not d_['open']), None); m_ = min(C_, key=lambda q: q.distance(Point(*en))) if en is not None else max(C_, key=lambda q: q.area)
        return [i for i, r in enumerate(rooms) if m_.intersection(r[1]).area < min(.3, .1*r[1].area)]+[100+i for i, b_ in enumerate(bal) if m_.intersection(b_).area < .12 and any(w['door'] and w['bi'] == i for w in WINS)]
    lost = reach(placed); gone = []
    while lost:       # nothing may stand in the way of a room or a balcony
        cand = [p for k in ('coffee', 'sofa', 'dining', 'tvunit', 'fridge', 'wardrobe') for p in sorted((q for q in placed if q['k'] == k), key=lambda q: q['w']*q['d'])]; best = None
        for p in cand:
            l2 = reach([q for q in placed if q is not p])
            if len(l2) < len(lost): best = (p, l2); break
        if not best: break
        placed = [q for q in placed if q is not best[0]]; gone.append(best[0]['k']); lost = best[1]
    if gone: print('  route', meta['id'], vn, 'moved out', gone, 'still closed', [rooms[i][0] if i < 100 else 'balcony' for i in lost])
    obst = [rect(p) for p in placed]+[box(*c['b']) for c in meta['counters']]; swing = [Polygon([h, h+np.array(q['w'])*q['L'], h+(np.array(q['w'])+np.array(q['o']))*q['L']*.95, h+np.array(q['o'])*q['L']]) for q in meta['doors'] if q['open'] for h in [np.array(q['h'])]]
    swing += [zone(w, w['open'], .75, 0) for w in WINS if w['door']]
    for q in meta['doors']:
        if not q['open']: h = np.array(q['h']); swing.append(Polygon([h, h+np.array(q['o'])*q['L'], h+np.array(q['o'])*q['L']+np.array(q['w'])*1.0, h+np.array(q['w'])*1.0]))
    free = lambda ri, P, m=.02: rooms[ri][1].buffer(.012).contains(P) and not any(P.buffer(-m).intersects(o) for o in obst) and not any(P.buffer(-m).intersects(s) for s in swing)
    for p in list(placed):       # bedside tables
        if p['k'] == 'bed':
            n = p['n']; s = np.array([-n[1], n[0]])
            for sg in (-1, 1):
                for w_ in (.4, .34, .28):
                    q = dict(k='side', r=p['r'], n=n, w=w_, d=.36, c=p['c']+s*sg*(p['w']/2+w_/2+.03)+n*(p['d']/2-.18))
                    if free(p['r'], rect(q), .015): placed.append(q); obst.append(rect(q)); break
    gapz = [q for r_ in {r[2].wkt: r[2] for r in rooms}.values() for g_ in [r_.difference(unary_union([r[1].buffer(.012) for r in rooms]))] for q in getattr(g_, 'geoms', [g_]) if q.area > .02 and q.length > 1.2]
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
        elif t in ('living', 'bed'):      # loose pieces only where a decorator would put them
            whole = rooms[ri][2]; got = []; op_ln = [LineString([e['a']+e['d']*o[0], e['a']+e['d']*o[1]]) for e in E if e['r'] == ri for o in e['op'] if o[2] < .5]; dop = [l for l in op_ln if not any(l.distance(LineString([w['pa'], w['pb']])) < .02 for w in WINS)]
            def ok(q, m=.02, door=.4): return whole.buffer(.012).contains(q) and p.buffer(.012).contains(q) and not any(q.buffer(m).intersects(o) for o in obst) and not any(q.intersects(z) for z in swing) and all(q.distance(l) > door for l in dop) and all(q.distance(g) > door for g in gapz)
            def add(k, c, s_, r_=.2):
                if k == 'plant' and any(l_.distance(Point(*c)) < .5 for l_ in LEAF): return      # leaves would catch in the door
                got.append(c); obst.append(Point(*c).buffer(r_)); meta['items'].append(dict(k='spot', as_=k, r=ri, c=R3(c), s=[float(v) for v in s_]))
            if t == 'living':      # reading lamp: at the end of the sofa, back to the wall, leaning over the seat
                L_ = []
                for f in placed:
                    if f['r'] != ri or f['k'] != 'sofa' or f['wall'] is None: continue
                    n = f['n']; sv = np.array([-n[1], n[0]])
                    for sg in (-1, 1):
                        c = f['c']+sv*sg*(f['w']/2+.2)+n*(f['d']/2-.2); q = Point(*c).buffer(.17); wall_ = whole.exterior.distance(Point(*c))
                        if ok(q, .0) and wall_ < .3 and LineString([c, c+n*.4]).crosses(whole.exterior): back_ = c+n*wall_; hold = whole.exterior.buffer(.03).contains(LineString([back_-sv*.3, back_+sv*.3])); sides = sum(whole.exterior.distance(Point(*(c+np.array(v)*.27))) < .16 for v in ((1,0),(-1,0),(0,1),(0,-1))); (L_.append((sides*10+f['w'], tuple(c), -n-sv*sg)) if hold or sides > 1 else None)
                if L_: b_ = max(L_, key=lambda q: q[0]); add('lamp', np.array(b_[1]), np.sign(b_[2]), .18)
            C_ = []
            for c in cs:      # plant: a real corner, walls on both sides for at least 45 cm, clear of every opening
                qd = [(sx, sz) for sx in (-1, 1) for sz in (-1, 1) if whole.buffer(.01).contains(box(*sorted((c[0], c[0]+sx*.45))[:1], *sorted((c[1], c[1]+sz*.45))[:1], *sorted((c[0], c[0]+sx*.45))[1:], *sorted((c[1], c[1]+sz*.45))[1:]))]
                if len(qd) != 1 or whole.exterior.distance(Point(*c)) > .02: continue
                sx, sz = qd[0]
                if not (whole.exterior.buffer(.02).contains(LineString([c, c+[sx*.45, 0]])) and whole.exterior.buffer(.02).contains(LineString([c, c+[0, sz*.45]]))): continue
                v_ = c+np.array([sx*.27, sz*.27]); q = Point(*v_).buffer(.23)
                if ok(q, .0, .45) and all(np.linalg.norm(v_-g) > .8 for g in got): C_.append((min([q.distance(rect(f)) for f in placed if f['r'] == ri]+[3])*-.2+min([q.distance(z) for z in swing]+[2]), tuple(v_), (sx, sz)))
            if C_: b_ = max(C_, key=lambda q: q[0]); add('plant', np.array(b_[1]), b_[2], .2)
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
            tr = p.buffer(-.34, join_style=2).buffer(-.45, join_style=2).buffer(.45, join_style=2); tr = [q for q in getattr(tr, 'geoms', [tr]) if q.area > 1.2]; tray = unary_union(tr) if tr else Polygon()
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
        wk.append(rooms[ri][2].buffer(-.2, join_style=2))
    # ---- window joinery, sliding doors and balconies
    for w in WINS:
        e, s0, s1, y0, y1, g, pa, pb, ga, gb, r = (w[k] for k in ('e', 's0', 's1', 'y0', 'y1', 'g', 'pa', 'pb', 'ga', 'gb', 'r')); O, D, N = e['a'], e['d'], e['n']; f = .05; Lw = s1-s0
        q4 = orient(Polygon([pa, pb, gb, ga]), 1); M.poly(r, (0,y0,0), (1,0,0), (0,0,-1), scale(q4, 1, -1, origin=(0,0))); M.poly(r, (0,y1,0), (1,0,0), (0,0,1), q4); M.wall(r, pa, ga, y0, y1); M.wall(r, gb, pb, y0, y1)
        def bar(a_, b_, h0, h1, dep=.045, of=0): q = np.array([O+D*a_+N*(g+of), O+D*b_+N*(g+of), O+D*a_+N*(g+of+dep)]); lo, hi = q.min(0), q.max(0); M.box('frame', (lo[0],h0,lo[1]), (hi[0],h1,hi[1]))
        def pane(a_, b_, h0, h1, of=.02): M.wall('glass', O+D*b_+N*(g+of), O+D*a_+N*(g+of), h0, h1, lm=False)
        W_ = dict(r=e['r'], a=R3(pa), b=R3(pb), n=R3(N), y=[y0, y1], g=round(float(g), 3), wet=int(w['wet'])); bar(s0, s1, y1-f, y1); bar(s0, s0+f, y0, y1-f); bar(s1-f, s1, y0, y1-f)
        if w['door']:
            n, i = w['n'], w['open']; pw = Lw/n; j = i+1 if i+1 < n and (i == 0 or i+1 <= n-1 and i < n/2) else i-1; bar(s0, s1, y0, y0+.012, .09)
            for k in range(n):
                if k == i: continue
                a_, b_ = s0+k*pw, s0+(k+1)*pw; bar(a_-.012 if k else a_+f, b_+.012 if k < n-1 else b_-f, y0+.012, y0+.06, .03); pane(a_, b_, y0+.06, y1-f, .015)
                for x in (a_, b_):
                    if s0+.1 < x < s1-.1: bar(x-.022, x+.022, y0+.012, y1-f, .03)
            a_, b_ = s0+j*pw+(.03 if j > i else -.02), s0+(j+1)*pw+(.02 if j > i else -.03); a_, b_ = max(a_, s0+f), min(b_, s1-f); o_ = .045; bar(a_, a_+.045, y0+.012, y1-f, .035, o_); bar(b_-.045, b_, y0+.012, y1-f, .035, o_); bar(a_+.045, b_-.045, y0+.012, y0+.07, .035, o_); bar(a_+.045, b_-.045, y1-f-.05, y1-f, .035, o_); pane(a_+.045, b_-.045, y0+.07, y1-f-.05, o_+.017)
            W_.update(bal=w['bi'], open=[R3(O+D*(s0+i*pw)), R3(O+D*(s0+(i+1)*pw))], n_=n, i_=i)
        else:
            bar(s0+f, s1-f, y0, y0+f); nm = max(1, int(round(Lw/1.0))); pane(s0, s1, y0+f, y1-f)
            for i in range(1, nm): bar(s0+Lw*i/nm-.022, s0+Lw*i/nm+.022, y0+f, y1-f, .05)
        meta['windows'].append(W_)
    bob = []; SILL = [LineString([q['h'], np.array(q['h'])+np.array(q['w'])*q['L']]).buffer(.21, cap_style=2) for q in meta['doors'] if q.get('terrace')]
    for bi, p in enumerate(bal):
        ri = len(rooms)+bi; dw = [w for w in WINS if w['bi'] == bi]; dd = [w for w in dw if w['door']]; M.poly(f'{ri}:floor', (0,.016,0), (1,0,0), (0,0,-1), scale(p.buffer(.035, join_style=2).difference(unary_union([F.winp.buffer(.002, join_style=2)]+SILL)), 1, -1, origin=(0,0)), lm=False)
        w0 = max(dd or dw or WINS, key=lambda w: w['s1']-w['s0']); inn = w0['e']['n']
        SOLID_ = unary_union([F.walls, F.units]+[Polygon(o['p']) for o in BAL[vn] if o['area'] > 7 and not Polygon(o['p']).equals(p) and Polygon(o['p']).distance(p.centroid) > .5])
        if not dd: ln = {tuple(n): sum(np.linalg.norm(b_-a_) for a_, b_ in edges(orient(p, 1)) if np.array([(b_-a_)[1], -(b_-a_)[0]])@np.array(n) > .9*np.linalg.norm(b_-a_) and not LineString([(a_+b_)/2+np.array(n)*.35, (a_+b_)/2+np.array(n)*9]).intersects(SOLID_)) for n in NV.values()}; inn = -np.array(max(ln, key=ln.get), float)
        Z_ = [zone(w, w['open'], 0, w['T']+.85, -.02) for w in dd]+[LineString([np.array(q['h'])-np.array(q['w'])*0, np.array(q['h'])+np.array(q['w'])*q['L']]).buffer(.8) for q in meta['doors'] if q['open'] and LineString([q['h'], np.array(q['h'])+np.array(q['w'])*q['L']]).distance(p) < .3]; Zu = unary_union(Z_) if Z_ else Polygon(); mb = p.bounds; dep = min(mb[2]-mb[0], mb[3]-mb[1]); taken = []
        rail = [LineString([a, b]) for a, b in edges(orient(p, 1))]
        def put(k, w, d, want, m=.03, tries=1):
            best = None
            for nk, n in NV.items():
                n = np.array(n, float); W2, D2 = (w, d) if n[1] else (d, w)
                for x in np.arange(mb[0]+W2/2+m, mb[2]-W2/2-m+.001, .08):
                    for z in np.arange(mb[1]+D2/2+m, mb[3]-D2/2-m+.001, .08):
                        q = box(x-W2/2, z-D2/2, x+W2/2, z+D2/2)
                        if not p.buffer(-m+.005, join_style=2).contains(q) or q.intersects(Zu) or any(q.distance(t) < .05 for t in taken): continue
                        sc = want(np.array([x, z]), n, q)
                        if sc is not None and (best is None or sc > best[0]): best = (sc, x, z, n, q)
            if best:
                fr = p.buffer(-.17, join_style=2).difference(unary_union(taken+[best[4]]).buffer(.07)); fr = [q for q in getattr(fr, 'geoms', [fr]) if q.distance(Zu) < .05] if not Zu.is_empty else [fr]
                if fr and max(q.area for q in fr) > (.3*p.buffer(-.17, join_style=2).area if p.area < 7 else .9*p.buffer(-.17, join_style=2).difference(unary_union(taken+[best[4]]).buffer(.07)).area): taken.append(best[4]); meta['items'].append(dict(k=k, r=ri, c=R3(best[1:3]), n=R3(best[3]), w=round(w, 3), d=round(d, 3))); return True
            return False
        bd = lambda c, n, d: p.exterior.distance(Point(*(c+n*d/2))); far = lambda q: min(q.distance(Zu), 4) if not Zu.is_empty else 0
        if p.area > 7:
            put('lounge', 2.3, 1.75, lambda c, n, q: -9*bd(c, n, 1.75)+.3*far(q)+(1.5 if n@inn > .5 else 0)-1.2*p.exterior.distance(q)); 
            if p.area > 15: put('patio', 1.8, 1.8, lambda c, n, q: (min(p.exterior.distance(q), .5)+.35*min([q.distance(t) for t in taken]+[3])) if n[1] < 0 else None, .15)
            for _ in range(min(9, int(p.area/5))): put('planter', 1.15, .38, lambda c, n, q: -9*bd(c, n, .38)+.35*min([q.distance(t) for t in taken]+[3])+(.8 if n@inn < -.5 else 0))
        elif Zu.is_empty: pass
        elif dep > 1.12:
            put('bistro', 1.42, .62, lambda c, n, q: -9*bd(c, n, .62)+.5*far(q)+(2 if n@inn > .5 else 0)+(1 if abs(n@inn) < .5 else 0), .02); put('planter', .62, .3, lambda c, n, q: -9*bd(c, n, .3)+.3*far(q)-2*p.exterior.distance(q)+(.5 if n@inn < -.5 else 0), .02)
        else:
            put('planter', .5, .27, lambda c, n, q: -9*bd(c, n, .27)+.5*far(q)+(2 if abs(n@inn) < .5 else 0), .02)
        sol = unary_union([F.walls]+[r_[1] for r_ in rooms]); op_ = unary_union([box(*w_).buffer(.09, join_style=2) for w_ in F.win]+[LineString([q['h'], np.array(q['h'])+np.array(q['w'])*q['L']]).buffer(.24) for q in meta['doors'] if q['open']])
        SEG = []
        for a, b in edges(orient(p, 1)):       # plastered side walls, facing the balcony
            n_ = np.array([(b-a)[1], -(b-a)[0]])/np.linalg.norm(b-a); L_ = np.linalg.norm(b-a); k_ = max(1, int(round(L_/.05))); d_ = (b-a)/L_; st = [sol.contains(Point(*(a+d_*(i_+.5)/k_*L_+n_*.1))) and not op_.contains(Point(*(a+d_*(i_+.5)/k_*L_+n_*.03))) for i_ in range(k_)]; i_ = 0
            while i_ < k_:
                j_ = i_
                while j_ < k_ and st[j_] == st[i_]: j_ += 1
                if st[i_] and (j_-i_)*L_/k_ > .1: SEG += [(a+d_*i_/k_*L_-n_*.008, d_), (a+d_*j_/k_*L_-n_*.008, -d_)]; M.wall(f'{ri}:wall', a+d_*j_/k_*L_-n_*.008, a+d_*i_/k_*L_-n_*.008, 0, 2.72, lm=False)
                i_ = j_
        for w in dw:       # the wall between window frame and balcony wall, and a threshold over the joint of the two floors
            O, D, N, g = w['e']['a'], w['e']['d'], w['e']['n'], w['g']; mid = O+D*(w['s0']+w['s1'])/2
            for s_, o_ in ((w['s0'], -1), (w['s1'], 1)):
                C_ = O+D*(s_-o_*.007)+N*(g+.002); c_ = [(np.linalg.norm(V_-C_), V_, G_) for V_, G_ in SEG if (np.linalg.norm(V_-C_) < .36 or abs((V_-C_)@D) < .08 and np.linalg.norm(V_-C_) < .75) and (V_-C_)@N < -.02 and (V_-C_)@D*o_ > -.08 and G_@(D*o_-N) > .5]
                if c_: V_, G_ = min(c_, key=lambda x: x[0])[1:]; K_ = [C_, V_] if abs(G_@N) > .9 else [C_, C_+N*((V_-C_)@N), V_]
                else: K_ = [C_, C_-N*.09, C_-N*.09+D*o_*.062]      # a narrow pier between two windows
                for a, b in zip(K_, K_[1:]):
                    e_ = b-a; a, b = (a, b) if np.array([e_[1], -e_[0]])@(mid-N*.6-a) > 0 else (b, a); np.linalg.norm(e_) > 1e-3 and M.wall(f'{ri}:wall', a, b, 0, 2.72, lm=False)
            q = np.array([O+D*w['s0']+N*(g-.1), O+D*w['s1']+N*g]); lo, hi = q.min(0), q.max(0); M.box('frame', (lo[0], 0, lo[1]), (hi[0], .029, hi[1]))
            q = np.array([O+D*w['s0']+N*(g-.066)+D*.012, O+D*w['s1']+N*(g-.006)-D*.012]); lo, hi = q.min(0), q.max(0); M.box(f'{ri}:wall', (lo[0], w['y1']+.014, lo[1]), (hi[0], 2.915, hi[1]))      # solid lintel behind the facade: no sun through the joint between two storeys
        bob += taken; c = p.representative_point(); meta['rooms'].append(dict(t='balcony', h=2.7, c=R3((c.x, c.y)), m=R3((p.centroid.x, p.centroid.y)), b=R3(p.bounds), p=[R3(q) for q in p.exterior.coords[:-1]], a=round(p.area, 2), tray=0, out=R3(-inn), terrace=int(p.area > 7), ledge=int(not any(w['door'] and w['bi'] is not None and bal[w['bi']].intersection(p).area > .05 for w in WINS))))
    for q in placed:
        n = q['n']; r = dict(k=q['k'], r=q['r'], c=R3(q['c']), n=R3(n), w=round(float(q['w']), 3), d=round(float(q['d']), 3))
        if q.get('seats'): r['seats'] = q['seats'] if isinstance(q['seats'], int) else [R3(s[:2]) for s in q['seats']]
        if q.get('tables'): r['tables'] = q['tables']
        if q.get('wall') is not None: s = (q['c']-q['wall']['a'])@q['wall']['d']; r['side'] = R3((s-q['w']/2, q['wall']['L']-s-q['w']/2))
        meta['items'].append(r)
    # ---- walkable grid
    TALL_ = [rect(p).buffer(.15) for p in placed if p['k'] in ('wardrobe', 'fridge')]+[Point(*i['c']).buffer(.42 if i['as_'] == 'plant' else .34) for i in meta['items'] if i['k'] == 'spot']+[LineString([q['h'], np.array(q['h'])+np.array(q['o'])*q['L']]).buffer(.15, cap_style=2) for q in meta['doors'] if q['open']]      # eye level: keep the camera's near plane out of them
    solid = [o for p, o in zip(placed, obst) if p['k'] not in ('walltv',)]+obst[len(placed):]; W = unary_union(wk+thr); W = W.difference(unary_union([o.buffer(.09) for o in solid]+TALL_)); W = W.union(unary_union([t.intersection(U.buffer(.2)) for t in thr])) if thr else W
    fullw = unary_union([rooms[0][1], rooms[1][1]]).buffer(-.2, join_style=2) if len(rooms) > 1 and rooms[1][0] == 'kitchen' else Polygon(); W = W.union(fullw.difference(unary_union([o.buffer(.09) for o in solid]+TALL_)))
    W = unary_union([W]+[t_.difference(unary_union(solid).buffer(.06)) for t_ in sthr]+[b_.buffer(-.17, join_style=2).difference(unary_union(bob+[Polygon()]).buffer(.07)) for b_ in bal]); b0 = unary_union([U]+bal).bounds; g = .08; nx, nz = int((b0[2]-b0[0])/g)+2, int((b0[3]-b0[1])/g)+2; import shapely; X, Z = np.meshgrid(b0[0]+np.arange(nx)*g, b0[1]+np.arange(nz)*g); bits = shapely.contains_xy(W, X.ravel(), Z.ravel()); 
    from scipy.ndimage import label
    lb, k = label(bits.reshape(nz, nx)); main = np.argmax(np.bincount(lb.ravel())[1:])+1 if k else 0; sz2 = np.bincount(lb.ravel()); bits = (lb > 0) & (sz2[lb] > 45)
    meta['walk'] = dict(o=R3(b0[:2]), g=g, n=[nx, nz], b=base64.b64encode(np.packbits(bits.ravel())).decode())
    # ---- best standing view per room
    for ri, (t, p, _) in enumerate(rooms):
        q = p
        tall = [rect(f) for f in placed if f['r'] == ri and f['k'] in ('wardrobe', 'fridge')]+[Point(*i['c']).buffer(.3, 3) for i in meta['items'] if i['k'] == 'spot' and i['r'] == ri]+[rect(f, .02) for f in placed if f['r'] == ri and f['k'] == 'side']+[LineString([d_['h'], np.array(d_['h'])+np.array(d_['o'])*d_['L']]).buffer(.03, cap_style=2) for d_ in meta['doors'] if d_['open']]
        tall += [rect(f, .55) for f in placed if f['r'] == ri and f['k'] == 'walltv']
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
                for w in wins: v = w-c; l = np.linalg.norm(v); cs_ = v@dr[a]/max(l, .1); sc += (2.6 if t == 'living' else 1.5 if t == 'bed' else .9)*max(0, cs_-.5) if l > (.7 if t == 'toilet' else 1.2) else 0
                if t == 'living': sc -= 1.5*max(0, 1.8-tt[idx].min())+.9*max(0, 1.3-tt[np.arange(a-7, a+8) % 48].min())
                if t == 'living':      # the television wall in view, seen from the front rather than along it
                    for f in placed:
                        if f['r'] == ri and f['k'] == 'tvunit': v = f['c']-c; l = np.linalg.norm(v); sc += 2.6*max(0, v@dr[a]/max(l, .1)-.62)*min(1.4, max(0, v@f['n']/max(l, .1))*2.2)*(1 if 1.7 < l < 6 else .3)
                if t == 'bed':      # from the far corner, whole bed and window in one picture
                    for f in placed:
                        if f['r'] == ri and f['k'] == 'bed': v = f['c']-c; l = np.linalg.norm(v); sc += 2.4*max(0, v@dr[a]/max(l, .1)-.55)+1.5*min(l, 2.8)
                if best is None or sc > best[0]: best = (sc, c, a)
        if best is not None: a = best[2]*np.pi/24; meta['rooms'][ri]['view'] = R3((*best[1], np.arctan2(-np.cos(a), -np.sin(a))))      # camera yaw (looks along -z at 0)
    for bi, p in enumerate(bal):
        q = meta['rooms'][len(rooms)+bi]; o = np.array(q['out']); in_ = bits & shapely.contains_xy(p, X.ravel(), Z.ravel()).reshape(bits.shape); l_ = label(bits)[0]; in_ = in_ & (l_ == np.argmax(np.bincount(l_.ravel(), minlength=2)[1:])+1) if (in_ & (l_ == np.argmax(np.bincount(l_.ravel(), minlength=2)[1:])+1)).any() else in_; zz, xx = np.nonzero(in_)
        if len(xx): P_ = np.c_[X[zz, xx], Z[zz, xx]]; c = np.array(q['m']); lat = np.abs((P_-c)@np.array([-o[1], o[0]])); i = np.argmin(lat+.9*((P_-c)@o)); q['view'] = R3((*P_[i], np.arctan2(-o[0], -o[1])))
        else: q['view'] = R3((*q['c'], np.arctan2(-o[0], -o[1])))
    lab2, _ = label(bits); JJ, II = np.nonzero(lab2); P_ = np.c_[X[JJ, II], Z[JJ, II]]; md = next((q for q in meta['doors'] if not q['open']), None); L_ = lab2[JJ, II]; cnt = np.bincount(L_)
    if md: h_ = np.array(md['h'])+np.array(md['o'])*md['L']/2; o_ = np.argsort(np.linalg.norm(P_-h_, axis=1)); L0 = next(L_[i] for i in o_ if cnt[L_[i]] > 60); meta['entry'] = R3(P_[next(i for i in o_ if L_[i] == L0)])
    else: L0 = np.argmax(cnt)
    for ri, (q, p) in enumerate(zip(meta['rooms'], [r[1] for r in rooms]+bal)): q['go'] = int((shapely.contains_xy(p, P_[:,0], P_[:,1])&(L_ == L0)).sum() > 18)
    b0 = U.bounds; dens = M.pack(LM, pad=2); s, hs = PROBE; px, pz = int(np.ceil((b0[2]-b0[0])/s))+1, int(np.ceil((b0[3]-b0[1])/s))+1; meta['probe'] = dict(o=R3(b0[:2]), s=s, n=[px, pz], y=hs); meta['density'] = round(dens, 1); meta['b'] = R3(b0)
    parts = M.final()
    for a in parts.values(): k = np.abs(a['p'][:,1]-HIGH) < 1e-4; a['p'][k,1] = HIGH-.012      # clear of the slab above
    for k_, a in parts.items():
        if k_.endswith(':tray'): k = np.abs(a['p'][:,1]-LOW) < 1e-4; a['p'][k,1] = LOW+.06      # the hidden sides of a raised ceiling end above the lowered part, not on its face
    for ri in range(len(rooms)):
        a = parts.get(f'{ri}:rev')
        if a is not None:      # sides of the window openings: turned towards the opening, lit from the room's light volume
            t = a['i'].reshape(-1, 3); v_ = np.abs(a['n'][t][:,0,1]) < .1; q = t[v_].ravel()
            if v_.any(): parts[f'{ri}:jamb'] = dict(p=a['p'][q], n=-a['n'][q], uv=a['uv'][q], uv2=np.zeros((len(q), 2)), lm=np.zeros(len(q), bool), aux=a['aux'][q], i=np.arange(len(q)).reshape(-1, 3)[:, ::-1].ravel()); a['i'] = t[~v_].ravel()
        s_ = parts.get(f'{ri}:sill'); fl_ = [Polygon(x) for a in ([s_] if s_ is not None else []) for x in a['p'][a['i'].reshape(-1, 3)][:,:,[0,2]]]
        if fl_: [carve(parts[f'{o}:floor'], unary_union(fl_), -.01, .01, 1) for o in range(len(rooms))]
    fill_floor(parts, meta, rooms)
    parts = {k: a for k, a in parts.items() if len(a['i'])}; return dict(v=vn, i=ui, meta=meta, parts=parts, polys=[r[1] for r in rooms])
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
