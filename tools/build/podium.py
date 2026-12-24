"""Car parks, shops and entrance lobbies (basement, ground, 1st, 2nd floor) from data/podium.json, in the format of the flats.
-> public/model/podium/<level>.bin, public/model/podium.json, .cache/podium.pkl"""
import sys, json, pickle, base64, os, numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, box
from shapely.geometry.polygon import orient
from shapely.affinity import scale, translate
from shapely.ops import unary_union
from scipy.ndimage import label
from mesh import Mesh, write_bin
ROOT = os.path.abspath(__file__).rsplit('/', 3)[0]; D = json.load(open(ROOT+'/data/podium.json')); R3 = lambda v: [round(float(x), 3) for x in v]; CUT = 2.7
G = lambda L: unary_union([Polygon(q['o'], q['h']).buffer(0) for q in L]) if L else Polygon(); parts = lambda g: [p for p in getattr(g, 'geoms', [g]) if p.geom_type == 'Polygon' and p.area > .05]
HT = dict(B=dict(park=3.25), G=dict(park=3.5, shop=3.75, lobby=3.4), **{'1': dict(park=2.6, shop=4.85, corridor=2.75), '2': dict(park=2.55)}); PROBE = (1.05, (.25, 1.1, 1.95)); LM = 2048
flip = lambda p: scale(p, 1, -1, origin=(0, 0))
def rects(q, m=0):
    n = np.array(q['n'], float); s = np.array([-n[1], n[0]]); c = np.array(q['c'], float); w, d = q['w']/2+m, q['d']/2+m; return Polygon([c+s*w+n*d, c-s*w+n*d, c-s*w-n*d, c+s*w-n*d])
def build(lv):
    d = D[lv]; M = Mesh(); H = HT[lv]; walls, core, out = G(d['walls']), G(d['core']), G(d['outline']); lob, void = G(d['lobby']), G(d['void']); ramp = box(*d['ramp']); stairs = [box(*q) for q in d['stairs']]
    rooms = []       # shops first: overlapping boxes resolve to the smaller room
    for s in d['shops']: rooms.append(dict(t='shop', p=max(parts(G(s['p'])), key=lambda q: q.area), no=s['no'], area=s['area'], dim=s['dim']))
    for q in sorted(parts(lob), key=lambda q: q.centroid.y): rooms.append(dict(t='lobby', p=q, no='B' if q.centroid.y < 0 else 'A'))
    F = sorted(parts(G(d['free'])), key=lambda q: -q.area)
    for i, q in enumerate(F): rooms.append(dict(t='corridor' if lv == '1' and i else 'park', p=q))
    rooms.sort(key=lambda r: dict(shop=0, lobby=1, corridor=2, park=3)[r['t']]); meta = dict(id='P'+lv, rooms=[], items=[], lights=[], windows=[], doors=[], counters=[], tubes=[]); portals = []; EDG = []; V_ = []
    wb = walls.buffer(.02); others = unary_union([r['p'] for r in rooms if r['t'] in ('shop', 'lobby')]) if d['shops'] else Polygon(); corr = unary_union([r['p'] for r in rooms if r['t'] == 'corridor']) if lv == '1' else Polygon()
    for ri, r in enumerate(rooms):
        p = orient(r['p'].simplify(.03), 1); r['p'] = p; t = r['t']; h = H[t]; r['h'] = h; M.poly(f'{ri}:floor', (0,0,0), (1,0,0), (0,0,-1), flip(p)); M.poly(f'{ri}:ceil', (0,h,0), (1,0,0), (0,0,1), p); glazed = []
        for ring in [p.exterior, *p.interiors]:
            c = np.array(ring.coords)
            for a, b in zip(c[:-1], c[1:]):
                L = np.linalg.norm(b-a)
                if L < .02: continue
                u = (b-a)/L; n = np.array([-u[1], u[0]])       # into the room
                k = max(1, int(np.ceil(L/.25))); kinds = []
                for i in range(k):
                    q = Point(a+u*L*(i+.5)/k); o = Point(np.array(q.coords[0])-n*.12)
                    near = wb.distance(q) < .22 or any(s.distance(q) < .2 for s in stairs) or core.distance(q) < .15
                    if t == 'park': z = 'wall' if near and ramp.distance(q) > .3 else 'para' if ramp.distance(q) < .35 else 'skip' if others.distance(q) < .3 else 'wall' if not void.is_empty and void.distance(q) < .3 else 'skip' if not corr.is_empty and corr.distance(q) < .3 else {'B': 'wall', 'G': 'kerb'}.get(lv, 'para')
                    elif near: z = 'wall'
                    elif t == 'corridor': z = 'skip' if others.distance(q) < .3 else 'glass'
                    else: z = 'glass'
                    kinds.append(z)
                i = 0
                while i < k:
                    j = i
                    while j < k and kinds[j] == kinds[i]: j += 1
                    s0, s1, z = L*i/k, L*j/k, kinds[i]; i = j; A, B = a+u*s0, a+u*s1; q3 = lambda v, y: (v[0], y, v[1])
                    def wall(y0, y1, nm='wall'):
                        for lo, hi, g in ((y0, min(y1, CUT), nm), (max(y0, CUT), y1, 'tray')):
                            if hi-lo > .01: M.quad(f'{ri}:{g}', q3(A, lo), (u[0],0,u[1]), (0,1,0), s1-s0, hi-lo, True, (s0, lo))
                    if z == 'wall':
                        wall(0, h); EDG.append((A, B))
                        if t in ('lobby', 'corridor', 'shop'): c_ = np.array([A, B, A+n*.014]); M.box(f'{ri}:skirt', (c_[:,0].min(), 0, c_[:,1].min()), (c_[:,0].max(), .1, c_[:,1].max()), skip='y-')
                    elif z in ('para', 'kerb'):
                        y = 1.05 if z == 'para' else .14; EDG.append((A, B)); wall(0, y); w2 = LineString([A-n*.14, B-n*.14]).buffer(.14, cap_style=2, join_style=2); M.poly(f'{ri}:sill', (0,y,0), (1,0,0), (0,0,-1), flip(w2)); M.quad(f'{ri}:wall', q3(B-n*.28, -.2 if lv in '12' else 0), (-u[0],0,-u[1]), (0,1,0), s1-s0, y+(.2 if lv in '12' else 0), True)
                        if ramp.distance(Point((A+B)/2)) < .35 and lv in '12': pass
                        elif lv != 'B': wall(h-.32, h)
                    elif z == 'glass' and s1-s0 > .3: glazed.append((A, B, u, n, s1-s0))
                    elif z == 'glass': wall(0, h)
        # shopfronts and lobby glazing
        r['front'] = None
        for g in glazed:
            A, B, u, n, L = g; mid = (A+B)/2; EDG.append((A, B)); street = t == 'shop' and mid[1] > 37; door = L > 1.9 and ((t == 'shop' and (street if lv == 'G' else not street)) or t == 'lobby'); hd = min(h, 3.1) if t == 'shop' else h; ns = max(1, round(L/1.5)); xs = [L*i/ns for i in range(ns+1)]
            if door: dw = min(1.7, L-.3); m = L/2; xs = sorted({0, L, *[x for x in xs if abs(x-m) > dw/2+.35], m-dw/2, m+dw/2}); o_ = np.array(LineString([mid-n*.75, mid+n*.75]).coords); portals.append(LineString(o_).buffer(dw/2-.2, cap_style=2))
            def bar(s0, s1, y0, y1, dep=.06): c_ = np.array([A+u*s0, A+u*s1, A+u*s0-n*dep]); M.box('frame', (c_[:,0].min(), y0, c_[:,1].min()), (c_[:,0].max(), y1, c_[:,1].max()))
            for s0, s1 in zip(xs[:-1], xs[1:]):
                op = door and abs((s0+s1)/2-L/2) < .05; y0 = 2.45 if op else .06
                if not op: bar(s0, s1, 0, .06)
                bar(s0, s1, 2.45, 2.51)
                if y0 < 2: M.quad('glass', (B-u*(L-s1)-n*.03)[[0]].tolist()+[.06]+(B-u*(L-s1)-n*.03)[[1]].tolist(), (-u[0],0,-u[1]), (0,1,0), s1-s0, 2.39, False)
                if hd > 2.6: M.quad('glass', (B-u*(L-s1)-n*.03)[[0]].tolist()+[2.51]+(B-u*(L-s1)-n*.03)[[1]].tolist(), (-u[0],0,-u[1]), (0,1,0), s1-s0, hd-2.57, False)
            for x in xs: bar(max(0, x-.025), min(L, x+.025), 0, hd)
            bar(0, L, hd-.06, hd)
            if h > hd: M.quad(f'{ri}:tray', (A[0], hd, A[1]), (u[0],0,u[1]), (0,1,0), L, h-hd, True)
            meta['windows'].append(dict(r=ri, a=R3(A), b=R3(B), n=R3(n), y=[.06, round(hd, 2)], g=0, wet=1))
            if t == 'shop' and (door or r['front'] is None): r['front'] = dict(c=R3(mid), n=R3(n), w=round(L, 2), y=round(hd, 2), door=int(door))
        if t == 'shop' and r['front']:       # wall racks, islands, till
            f = r['front']; n = np.array(f['n']); s = np.array([-n[1], n[0]]); c0 = np.array(f['c']); e = np.array(p.exterior.coords)-c0; xs = e@s; zs = e@n; dep = zs.max(); x0, x1 = xs.min(), xs.max(); put = lambda k, x, z, w, dd, nn, **o: meta['items'].append(dict(k=k, r=ri, c=R3(c0+s*x+n*z), n=R3(nn), w=round(float(w), 3), d=round(float(dd), 3), **o)); wl = lambda x, z: Point(c0+s*x+n*z)
            f['dep'] = round(float(dep), 2)
            for sg, xw in ((-1, x0), (1, x1)):
                ok = [z for z in np.arange(1.7, dep-1.75, .1) if p.buffer(.01).contains(wl(xw-sg*.05, z)) and p.buffer(.01).contains(wl(xw-sg*.45, z))]; runs = []
                for z in ok:
                    if runs and z-runs[-1][1] < .15: runs[-1][1] = z
                    else: runs.append([z, z])
                for a_, b_ in runs:
                    m = int((b_-a_)//1.2)
                    for i in range(m): put('rack', xw-sg*.21, a_+1.2*(i+.5)+((b_-a_)-1.2*m)/2, 1.18, .42, s*sg, i=i, m=m)
            W = x1-x0; ni = max(1, int((dep-5.2)//2.2)); cols = [0] if W < 4.6 else [-W*.17, W*.17]
            for i in range(ni):
                for xx in cols:
                    z = 2.6+i*2.2
                    if p.contains(wl(xx+(x0+x1)/2, z)): put('isle', xx+(x0+x1)/2, z, .7, 1.25, n, i=i)
            bz = dep-1.35; put('till', (x0+x1)/2+W*.1, bz, min(1.7, W*.5), .55, n)
            for i in range(max(3, int(dep//1.5))):
                for xx in ((x0+x1)/2-W*.24, (x0+x1)/2+W*.24):
                    z = .7+i*(dep-1.2)/max(2, int(dep//1.5)-1)
                    if p.buffer(-.2).contains(wl(xx, z)): meta['lights'].append([ri, *R3(c0+s*xx+n*z), h])
        if t in ('lobby', 'corridor'):
            b = p.bounds
            for x in np.arange(b[0]+.9, b[2], 1.8):
                for z in np.arange(b[1]+.9, b[3], 1.8):
                    if p.buffer(-.4).contains(Point(x, z)): meta['lights'].append([ri, *R3((x, z)), h])
            if t == 'lobby':
                z = p.representative_point(); big_ = max(parts(p.buffer(-1.6, join_style=2)), key=lambda q: q.area); q = big_.centroid; meta['items'] += [dict(k='desk', r=ri, c=R3((q.x+.4, q.y-.6 if r['no'] == 'B' else q.y+.2)), n=[0, -1], w=2.4, d=.7), dict(k='lsofa', r=ri, c=R3((q.x+2.1 if r['no'] == 'A' else q.x-.9, q.y+1.6 if r['no'] == 'B' else q.y-1.5)), n=[0, 1], w=2.1, d=.85)]
    # ---- car park: bays, cars, columns, tubes, pipes
    P = unary_union([r['p'] for r in rooms if r['t'] == 'park']); pi = len(rooms)-1; h = H['park']; bays = [box(*b) for b in d['bays']]; solid = unary_union([core, *stairs, ramp, *bays, *[box(*b) for b in d['bikes']], others]); L_ = []; rs = np.random.default_rng(7+ord(lv))
    for b, B in zip(d['bays'], bays):
        L_.append(B.buffer(-.02, join_style=2).difference(B.buffer(-.10, join_style=2))); w, dd = b[2]-b[0], b[3]-b[1]; cx, cz = (b[0]+b[2])/2, (b[1]+b[3])/2; hz = w > dd
        ends = [(b[0]-1.3, cz), (b[2]+1.3, cz)] if hz else [(cx, b[1]-1.3), (cx, b[3]+1.3)]; fr = [P.contains(Point(e)) and not solid.contains(Point(e)) for e in ends]; k = 1 if fr[1] and not fr[0] else 0 if fr[0] and not fr[1] else int(rs.random() < .5)
        yaw = {(1,0): np.pi, (1,1): 0, (0,0): np.pi/2*-1, (0,1): np.pi/2}[(int(hz), k)]
        if rs.random() < .86: meta['items'].append(dict(k='car', r=pi, c=R3((cx, cz)), y=round(float(yaw), 4), v=int(rs.integers(3)), col=int(rs.integers(9)), n=[0, 1], w=round(w, 2), d=round(dd, 2)))
        s = np.array([1, 0]) if hz else np.array([0, 1]); e = np.array([cx, cz])-s*(1 if k else -1)*((w if hz else dd)/2-.55); a = np.array([-s[1], s[0]])*.75; c_ = np.array([e-a-s*.07, e+a+s*.07]); M.box('stop', (c_[:,0].min(), 0, c_[:,1].min()), (c_[:,0].max(), .1, c_[:,1].max()), skip='y-')
    for b in d['bikes']: L_.append(box(*b).buffer(-.02).difference(box(*b).buffer(-.07))); meta['items'].append(dict(k='bike', r=pi, c=R3(((b[0]+b[2])/2, (b[1]+b[3])/2)), y=round(float(np.pi/2 if b[3]-b[1] > b[2]-b[0] else 0), 3), col=int(rs.integers(9)), n=[0, 1], w=round(b[2]-b[0], 2), d=round(b[3]-b[1], 2)))
    free = P.buffer(-.4).difference(unary_union([B.buffer(1.0) for B in bays]+[others.buffer(1.5)])); AR = Polygon([(-1.1,-.08),(.35,-.08),(.35,-.32),(1.1,0),(.35,.32),(.35,.08),(-1.1,.08)]); done = []
    for z in np.arange(-34, 34, 1.0):
        for x in np.arange(-21, 21.5, 1.0):
            q = Point(x, z); 
            if not free.contains(q.buffer(1.2)) or any(np.hypot(x-a, z-b) < 9 for a, b in done): continue
            lx = [free.buffer(.5).intersection(LineString([(x-9*c, z-9*s), (x+9*c, z+9*s)])).length for c, s in ((1,0),(0,1))]; done.append((x, z)); g = AR if lx[0] > lx[1] else shapely.affinity.rotate(AR, 90, origin=(0,0)); L_.append(translate(g, x, z))
    M.poly('line', (0,.006,0), (1,0,0), (0,0,-1), flip(unary_union(L_).intersection(P)), lm=False)
    cols = []
    for b in d['bays']:
        for x, z in ((b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3])):
            for dx, dz in ((.28,.0),(-.28,.0),(0,.42),(0,-.42),(.28,.42),(-.28,.42),(.28,-.42),(-.28,-.42)):
                q = box(x+dx-.2, z+dz-.35, x+dx+.2, z+dz+.35)
                if P.contains(q) and not any(q.intersection(B.buffer(-.12)).area > .001 for B in bays) and all(np.hypot(x+dx-a, z+dz-c) > 6.2 for a, c in cols): cols.append((x+dx, z+dz)); break
    for x, z in cols: M.box(f'{pi}:col', (x-.2, 0, z-.35), (x+.2, h, z+.35), True, 'y-,y+'); M.box('hazard', (x-.206, .02, z-.356), (x+.206, 1.1, z+.356), False, 'y-,y+')
    for z in np.arange(-36, 37, 5.4):
        for x in np.arange(-20.4, 21, 5.1):
            q = box(x-.75, z-.06, x+.75, z+.06)
            if P.buffer(-.3).contains(q): meta['tubes'].append([round(float(x), 2), round(float(z), 2)]); M.box('housing', (x-.78, h-.09, z-.075), (x+.78, h-.045, z+.075)); M.quad('tube', (x-.74, h-.098, z-.05), (1,0,0), (0,0,1), 1.48, .1, False)
    for x, r_, m in ((-13.7, .06, 'pipe'), (-13.3, .04, 'pipe2'), (10.6, .05, 'pipe'), (15.6, .16, 'duct')):
        ln = LineString([(x, -40), (x, 40)]).intersection(P.buffer(-.25))
        for l in getattr(ln, 'geoms', [ln]):
            if l.length > 3: a, b = sorted((l.coords[0][1], l.coords[-1][1])); y = h-.2-r_*1.2; M.box(m, (x-r_, y-r_, a), (x+r_, y+r_, b))
    # ---- ramps, stairs, lifts, wall tops
    x0, z0, x1, z1 = d['ramp']; xm = (x0+x1)/2; up = lambda xa, ya, xb, yb: (M.strip('ramp', [(xa, ya, z1), (xb, yb, z1)], [(xa, ya, z0), (xb, yb, z0)], lm=False, flip=xb < xa), [M.strip('ramp', [(xa, ya, z), (xb, yb, z)], [(xa, -.02, z), (xb, -.02, z)], lm=False, flip=f) for z in (z0+.01, z1-.01) for f in (True, False)])
    down = lambda a, b: [M.quad('ramp', (a, .008, z1), (1,0,0), (0,0,-1), b-a, z1-z0, False), M.poly('line', (0,.014,0), (1,0,0), (0,0,-1), flip(unary_union([translate(scale(AR, -1.3, 1.3, origin=(0,0)), a+(b-a)*k, (z0+z1)/2) for k in (.3, .7)])), lm=False)]
    base = unary_union([out, *[r['p'] for r in rooms], *stairs, walls]).buffer(.6, join_style=2).buffer(-.6, join_style=2); base = unary_union([Polygon(q.exterior) for q in parts(unary_union([base, box(-18.1, 10, 18.1, 37.5)]) if lv in 'G1' else base)]); M.poly('stair', (0,-.012,0), (1,0,0), (0,0,-1), flip(base), lm=False)
    if lv == 'B': up(x0, .0, x1, h-.05)
    elif lv == 'G': up(x0, .0, xm, 2.6); down(xm, x1)
    elif lv == '1': up(x0, .0, xm, 2.45); down(xm, x1)
    else: down(x0, x1)
    for q in d['stairs']:
        x0, z0, x1, z1 = q; M.poly('stair', (0,.01,0), (1,0,0), (0,0,-1), flip(box(*q)), lm=False); zm = (z0+z1)/2; n = 9
        for i in range(n): a = x0+1.0+i*.28; y = (i+1)*.15; M.box('stair', (a, 0, z0+.12), (a+.28, y, zm-.08)); M.box('stair', (a, 0, zm+.08), (a+.28, 2.7-y, z1-.12))
    M.poly('cap', (0, min(h, CUT)+.004, 0), (1,0,0), (0,0,-1), flip(walls.simplify(.01)), lm=False)
    lifts = core.difference(walls.buffer(.02)); M.poly('stair', (0,.012,0), (1,0,0), (0,0,-1), flip(lifts), lm=False)
    # ---- walking, viewpoints
    obs = [rects(q) if q['k'] not in ('car', 'bike') else box(q['c'][0]-q['w']/2+.3, q['c'][1]-q['d']/2+.3, q['c'][0]+q['w']/2-.3, q['c'][1]+q['d']/2-.3) for q in meta['items']]+[box(x-.2, z-.35, x+.2, z+.35) for x, z in cols]
    W = unary_union([r['p'].buffer(-.24) for r in rooms]+portals+([box(-23.4, 38.6, 23.4, 41.6), box(-23.0, -34, -18.8, 41), box(18.9, -36, 23.2, 41), P.buffer(1.2).difference(unary_union([walls.buffer(.25), others.buffer(.3)]))] if lv == 'G' else [])+([translate(q, 0, 0) for q in []])).difference(unary_union([o.buffer(.2) for o in obs]+[ramp.buffer(.3), *[s.buffer(.2) for s in stairs], core.buffer(.18)]))
    if lv == '1':       # corridor <-> car park
        c_ = next(r['p'] for r in rooms if r['t'] == 'corridor'); pass
    b0 = (-24.2, -39, 24.2, 42); g = .1; nx, nz = int((b0[2]-b0[0])/g)+2, int((b0[3]-b0[1])/g)+2; X, Z = np.meshgrid(b0[0]+np.arange(nx)*g, b0[1]+np.arange(nz)*g); bits = shapely.contains_xy(W, X.ravel(), Z.ravel()).reshape(nz, nx); lb, k = label(bits); sz = np.bincount(lb.ravel()); bits = (lb > 0) & (sz[lb] > 120)
    meta['walk'] = dict(o=R3(b0[:2]), g=g, n=[nx, nz], b=base64.b64encode(np.packbits(bits.ravel())).decode()); EA = np.array([e[0] for e in EDG]+[a for o in obs for a in np.array(o.exterior.coords)[:-1]]); EB = np.array([e[1] for e in EDG]+[a for o in obs for a in np.array(o.exterior.coords)[1:]])-EA
    for ri, r in enumerate(rooms):
        p = r['p']; in_ = bits & shapely.contains_xy(p.buffer(-.35), X.ravel(), Z.ravel()).reshape(bits.shape); zz, xx = np.nonzero(in_); best = None
        if r['t'] == 'shop' and r['front']: f = r['front']; n = np.array(f['n']); c = np.array(f['c'])+n*.75; view = (*c, np.arctan2(-n[0], -n[1]))
        else:
            for i in range(0, len(xx), max(1, len(xx)//260)):
                c = np.array([X[zz[i], xx[i]], Z[zz[i], xx[i]]]); a = np.arange(32)*np.pi/16; dr = np.c_[np.cos(a), np.sin(a)]; den = dr[:,None,0]*EB[None,:,1]-dr[:,None,1]*EB[None,:,0]; den = np.where(abs(den) < 1e-9, 1e-9, den); w_ = EA-c; tt = (w_[None,:,0]*EB[None,:,1]-w_[None,:,1]*EB[None,:,0])/den; uu = (w_[None,:,0]*dr[:,None,1]-w_[None,:,1]*dr[:,None,0])/den; tt = np.where((tt > 0) & (uu >= 0) & (uu <= 1), tt, 40).min(1)
                for j in range(32):
                    sc = np.minimum(tt[np.arange(j-4, j+5) % 32], 16).mean()+.4*min(tt[j], 24)-4*max(0, 1.4-tt[np.arange(j-5, j+6) % 32].min())
                    if best is None or sc > best[0]: best = (sc, c, a[j])
            view = (*best[1], np.arctan2(-np.cos(best[2]), -np.sin(best[2]))) if best else (*p.representative_point().coords[0], 0)
        q = p.representative_point(); e = dict(t=r['t'], h=r['h'], c=R3((q.x, q.y)), m=R3((q.x, q.y)), b=R3(p.bounds), p=[R3(v) for v in p.exterior.coords[:-1]], a=round(p.area, 1), tray=0, view=R3(view))
        for k_ in ('no', 'area', 'dim', 'front'):
            if r.get(k_) is not None: e[k_] = r[k_]
        meta['rooms'].append(e)
    b1 = out.union(unary_union([r['p'] for r in rooms])).bounds; dens = M.pack(LM, pad=2); s, hs = PROBE; meta['probe'] = dict(o=R3(b1[:2]), s=s, n=[int(np.ceil((b1[2]-b1[0])/s))+1, int(np.ceil((b1[3]-b1[1])/s))+1], y=hs); meta['b'] = R3(b1); meta['bays'] = len(d['bays']); meta['bikes'] = len(d['bikes']); pt = M.final(); os.makedirs(ROOT+'/public/model/podium', exist_ok=True); write_bin(f'{ROOT}/public/model/podium/P{lv}.bin', dict(flat=pt))
    print(lv, 'texel/m %.1f' % dens, 'rooms', [(r['t'], r.get('no')) for r in rooms][-6:], len(rooms), 'cols', len(cols), 'tubes', len(meta['tubes']), 'lights', len(meta['lights']), 'items', len(meta['items']), 'tris', sum(len(a['i'])//3 for a in pt.values())); return dict(meta=meta, parts=pt, polys=[r['p'] for r in rooms])
if __name__ == '__main__':
    R = {'P'+l: build(l) for l in 'BG12'}; json.dump({k: v['meta'] for k, v in R.items()}, open(ROOT+'/public/model/podium.json', 'w'), separators=(',', ':'), default=float); pickle.dump(R, open(ROOT+'/.cache/podium.pkl', 'wb'))
