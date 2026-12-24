"""Lift lobbies with lifts and staircases for the four plans (data/lobby.json) -> public/model/flats/L*.bin, public/model/lobby.json, .cache/lobby.pkl"""
import json, pickle, base64, shapely, math, numpy as np
from common import *; from mesh import Mesh, write_bin
from shapely.geometry.polygon import orient
from shapely.affinity import scale
LOB = json.load(open(ROOT+'/data/lobby.json')); R3 = lambda v: [round(float(x), 3) for x in v]; DH = 2.16; HH, HT = 2.58, 2.72
def edges(p): c = np.array(orient(p, 1).exterior.coords); return [(a, b) for a, b in zip(c[:-1], c[1:]) if np.linalg.norm(b-a) > .02]
def square(p):
    """walls drawn a few millimetres out of true become exactly parallel to the axes"""
    c = np.array(p.exterior.coords)[:-1]
    for _ in range(3):
        for i in range(len(c)):
            j = (i+1) % len(c); d = np.abs(c[j]-c[i])
            for a in (0, 1):
                if d[a] < .035 and d[1-a] > .3: c[i][a] = c[j][a] = round((c[i][a]+c[j][a])/2, 3)
    return Polygon(c).buffer(0)
big = lambda g: max(getattr(g, 'geoms', [g]), key=lambda p: p.area)
def lobby(v, w):
    L = LOB[v][w]; F = Floor(v); M = Mesh(); C = L['cells']; pl = lambda c: square(Polygon(c['p']).buffer(0)); halls = sorted([pl(c) for c in C if c['t'] == 'hall'], key=lambda p: -p.area); st = [c for c in C if c['t'] == 'stair']; lifts = [pl(c) for c in C if c['t'] == 'lift']; fl = [pl(c) for c in C if c['t'] == 'firelift']
    st.sort(key=lambda c: abs(pl(c).centroid.y)); rooms = [('hall', halls[0])]+[('hall', h) for h in halls[1:]]+[('stair', pl(c)) for c in st]; D = []; seen = {}
    for q in L['doors']:
        l = LineString([q['a'], q['b']]); k = 'flat' if q['u'] else 'lift' if any(l.distance(p) < .15 for p in lifts) else 'fire' if any(l.distance(p) < .15 for p in fl) else 'stair' if any(l.distance(pl(c)) < .15 for c in st) else 'open'
        if k == 'flat':
            if halls[0].distance(l) > .3 or any(np.allclose(sorted([q['a'], q['b']]), sorted([o['a'], o['b']]), atol=.05) for o in D): continue
            ap = lambda: unary_union([G(r['p']) for u in F.d['units'] if u['wing']+u['no'] == q['u'] for r in u['rooms']]).distance(l.interpolate(.5, normalized=True))
            if q['u'] in seen and seen[q['u']][1] <= ap(): q['u'] = None
            elif q['u'] in seen: seen[q['u']][0]['u'] = None
            if q['u']: seen[q['u']] = (q, ap())
        q['k'] = k; q['l'] = l; D.append(q)
    meta = dict(id='', rooms=[], doors=[], ld=[], windows=[], items=[], counters=[], lights=[], ext=[]); U = unary_union([r[1] for r in rooms])
    open_x = None
    for ri, (t, p) in enumerate(rooms):
        lo_, hi_ = (0, HH) if t == 'hall' else (-1.62, 4.35)
        for a, b in edges(p):
            Le = np.linalg.norm(b-a); d = (b-a)/Le; n = np.array([-d[1], d[0]]); H = []; feat = False
            for q in D:
                s = sorted([(np.array(q['a'])-a)@d, (np.array(q['b'])-a)@d]); off = [abs((np.array(q[e])-a)@n) for e in 'ab']; s = [max(s[0], 0), min(s[1], Le)]
                if max(off) < .2 and s[1]-s[0] > .5:
                    if t == 'stair' and q['k'] != 'stair': continue
                    H.append((s[0], s[1], 0, DH, q)); feat |= q['k'] in ('lift', 'fire')
                    if ri == 0 and q['k'] in ('flat', 'lift') or q['k'] == 'fire' and t == 'hall': c = a+d*(s[0]+s[1])/2; meta['ld'].append(dict(k=q['k'], u=q['u'], c=R3(c), n=R3(n), w=round(float(s[1]-s[0]), 3), r=ri))
                    elif q['k'] in ('stair', 'open') and t == 'hall': meta['ld'].append(dict(k='arch', u=None, c=R3(a+d*(s[0]+s[1])/2), n=R3(n), w=round(float(s[1]-s[0]), 3), r=ri))
            if t == 'hall': a, b = a+n*.006, b+n*.006      # clear of the building walls behind the finish
            if v == 'podium' and ri == 0 and abs(d[0]) < .02 and abs(a[0]-2.737) < .05 and Le > 2: H = [(.25, Le-.25, 0, 2.3, dict(k='garden'))]; meta['garden'] = R3((a+b)/2); a, b = a+n*.012, b+n*.012      # clear of the outside wall behind it
            if t == 'stair':
                for wi, wn in enumerate(F.win):
                    if abs(d[0]) > .02 or wn[2]-wn[0] > wn[3]-wn[1] or abs((wn[0]+wn[2])/2-a[0]) > .3: continue
                    s = sorted([(wn[1]-a[1])*d[1], (wn[3]-a[1])*d[1]]); s = [max(s[0], 0), min(s[1], Le)]
                    if s[1]-s[0] < .5: continue
                    H.append((s[0], s[1], .95, 2.35, dict(k='win'))); meta['ext'].append(wi+1); pa, pb = a+d*s[0], a+d*s[1]; g = -.1; M.wall('glass', pb+n*g, pa+n*g, 1.0, 2.3, lm=False); meta['windows'].append(dict(r=ri, a=R3(pa), b=R3(pb), n=R3(n), y=[.95, 2.35], g=g, wet=1))
                    nm = max(1, round((s[1]-s[0])/1.0))
                    for i in range(nm+1): e = a+d*(s[0]+(s[1]-s[0])*i/nm); M.box('frame', (e[0]+n[0]*g-.03, .95, e[1]-.03), (e[0]+n[0]*g+.03, 2.35, e[1]+.03))
                    for y in (.95, 2.3): M.box('frame', (a[0]+n[0]*g-.03, y, min(pa[1], pb[1])), (a[0]+n[0]*g+.03, y+.05, max(pa[1], pb[1])))
                    q4 = orient(Polygon([pa, pb, pb+n*g, pa+n*g]), 1); M.poly(f'{ri}:rev', (0,.95,0), (1,0,0), (0,0,-1), scale(q4, 1, -1, origin=(0,0)))
            nm_ = f"{ri}:{'feat' if feat and t == 'hall' else 'wall'}"; xs = sorted({0, Le, *[x for h in H for x in h[:2]]})
            for s0, s1 in zip(xs[:-1], xs[1:]):
                y = lo_
                for h in sorted((h for h in H if h[0] <= s0+1e-6 and h[1] >= s1-1e-6), key=lambda h: h[2])+[(0, 0, hi_, hi_)]:
                    y1 = max(y, h[2]) if h[2] > 0 or t == 'hall' else 0
                    if s1-s0 > .004 and y1-y > .004: o = a+d*s0; M.quad(nm_, (o[0], y, o[1]), (d[0],0,d[1]), (0,1,0), s1-s0, y1-y, True, (s0-Le/2, y), (Le, hi_, 0, ri))
                    y = max(y1, h[3])
                if t == 'hall' and not any(h[0] <= s0+1e-6 and h[1] >= s1-1e-6 for h in H) and s1-s0 > .02: q = np.array([a+d*s0, a+d*s1, a+d*s0+n*.014]); lo, hi = q.min(0), q.max(0); M.box(f'{ri}:skirt', (lo[0],0,lo[1]), (hi[0],.1,hi[1]), skip='y-')
        if t == 'hall':
            fl_ = scale(p, 1, -1, origin=(0,0)); M.poly(f'{ri}:floor', (0,0,0), (1,0,0), (0,0,-1), fl_); tr = p.buffer(-.3, join_style=2).buffer(-.3, join_style=2).buffer(.3, join_style=2); tr = big(tr) if not tr.is_empty and p.area > 8 else Polygon(); M.poly(f'{ri}:ceil', (0,HH,0), (1,0,0), (0,0,1), p.difference(tr))
            if not tr.is_empty:
                o = orient(tr.buffer(.11, join_style=2), 1); tr = orient(tr, 1); M.poly(f'{ri}:tray', (0,HT,0), (1,0,0), (0,0,1), o); [M.wall(f'{ri}:ceil', b, a, HH, HH+.05) for a, b in edges(tr)]; [M.wall(f'{ri}:tray', b, a, HH, HT) for a, b in edges(o)]
                M.poly(f'{ri}:ceil', (0,HH+.05,0), (1,0,0), (0,0,-1), scale(o.difference(tr), 1, -1, origin=(0,0)), lm=False); M.poly('cove', (0,HH+.056,0), (1,0,0), (0,0,-1), scale(tr.buffer(.075, join_style=2).difference(tr.buffer(.04, join_style=2)), 1, -1, origin=(0,0)), lm=False)
            b_ = p.bounds; core = p.buffer(-.5, join_style=2) if p.area > 8 else p.buffer(-.4); H_ = HT if p.area > 8 else HH
            for x in np.arange(b_[0]+.3, b_[2], .1):
                for z in np.arange(b_[1]+.3, b_[3], .1):
                    if core.contains(Point(x, z)) and all(math.hypot(x-q[1], z-q[2]) > 1.75 for q in meta['lights']): meta['lights'].append([ri, *R3((x, z)), H_])
        else:
            c = st[ri-len(halls)]; b_ = p.bounds; xl, xr = c['x']; zm = c['z']; dr = next(q for q in D if q['k'] == 'stair' and p.distance(q['l']) < .15); dz = q_z = np.mean([dr['a'][1], dr['b'][1]]); up = (b_[1], zm-.05) if abs(dz-(b_[1]+zm)/2) < abs(dz-(b_[3]+zm)/2) else (zm+.05, b_[3]); dn = (zm+.05, b_[3]) if up[0] == b_[1] else (b_[1], zm-.05); n_ = 7; T = (xr-xl)/n_; r_ = FH/2/(n_+1); land = box(xr, b_[1], b_[2], b_[3]).intersection(p); flp = lambda q: scale(q, 1, -1, origin=(0,0)); nm = f'{ri}:floor'
            M.poly(nm, (0,0,0), (1,0,0), (0,0,-1), flp(land)); M.poly(f'{ri}:ceil', (0,HT,0), (1,0,0), (0,0,1), land); M.wall(f'{ri}:wall', (xr, b_[1]), (xr, b_[3]), HT, FH) if False else None
            for y in (-FH/2, FH/2): M.poly(nm, (0,y,0), (1,0,0), (0,0,-1), flp(box(b_[0], b_[1], xl, b_[3]))); M.poly(f'{ri}:ceil', (0,y-.16,0), (1,0,0), (0,0,1), box(b_[0], b_[1], xl, b_[3])); 
            M.poly(f'{ri}:ceil', (0,4.35,0), (1,0,0), (0,0,1), p.difference(land)); 0
            def flight(y0, sg, z0, z1, x0):          # sg -1: climbs towards the window
                P = [(x0, y0)]
                for k in range(n_+1):
                    x = x0+sg*k*T; y = y0+(k+1)*r_; (M.quad(nm, (x, y-r_, z1), (0,0,-1), (0,1,0), z1-z0, r_) if sg < 0 else M.quad(nm, (x, y-r_, z0), (0,0,1), (0,1,0), z1-z0, r_)); P.append((x, y))
                    if k < n_: x2 = x+sg*T; M.poly(nm, (0,y,0), (1,0,0), (0,0,-1), flp(box(min(x, x2), z0, max(x, x2), z1))); P.append((x2, y))
                x1 = x0+sg*n_*T; y1 = y0+(n_+1)*r_; P += [(x1, y1-.16), (x0, y0-.1)]; prof = Polygon(P).buffer(0); zc = z1 if z1 < zm else z0
                if zc < zm: M.poly(f'{ri}:wall', (0,0,zc), (1,0,0), (0,1,0), prof)
                else: M.poly(f'{ri}:wall', (0,0,zc), (-1,0,0), (0,1,0), scale(prof, -1, 1, origin=(0,0)))
                A, B_ = np.array([[x0, y0-.1, z0], [x1, y1-.16, z0]]), np.array([[x0, y0-.1, z1], [x1, y1-.16, z1]]); M.strip(f'{ri}:ceil', A, B_, flip=sg < 0, smooth=False)
                zr = zc+(-.04 if zc < zm else .04); bar((x0, y0+.95, zr), (x1, y1+.78, zr), .022)
                for k in range(0, n_*2+1, 1): x = x0+sg*(k+.5)*T/2; yb = y0+(int((k+.5)/2)+1)*r_; bar((x, yb, zr), (x, y0+.95+(y1-y0-.17)*((k+.5)/(2*n_)), zr), .007, 4)
            def bar(p_, q_, r, m=6):
                p_, q_ = np.array(p_, float), np.array(q_, float); d = q_-p_; Ln = np.linalg.norm(d); d /= Ln; u = np.cross(d, (0,0,1.)) if abs(d[2]) < .9 else np.array([1.,0,0]); u /= np.linalg.norm(u); w_ = np.cross(d, u); a_ = np.arange(m+1)*2*math.pi/m; c_ = (np.cos(a_)[:,None]*u+np.sin(a_)[:,None]*w_)*r; M.strip('rail', p_+c_, q_+c_, lm=False, flip=True)
            gap = (zm-.05, zm+.05)
            for z0, z1 in (dn, gap): M.quad(f'{ri}:wall', (xl, FH/2-.16, z1), (0,0,-1), (0,1,0), z1-z0, .16)      # edge of the half landing, where no riser meets it
            for z0, z1 in (up, gap): M.quad(f'{ri}:wall', (xr, -.2, z0), (0,0,1), (0,1,0), z1-z0, .2); M.quad(f'{ri}:wall', (xr, HT, z0), (0,0,1), (0,1,0), z1-z0, FH-HT)
            flight(0, -1, *up, xr); flight(-FH/2, 1, *dn, xl); flight(FH/2, 1, *dn, xl)
            bar((xr-.02, .95, dn[0]+.03 if dn[0] > zm else dn[1]-.03), (xr-.02, 0, dn[0]+.03 if dn[0] > zm else dn[1]-.03), .022); meta['lights'] += [[ri, *R3(((xr+b_[2])/2, zm)), HT]]
            meta.setdefault('stairs', []).append(dict(r=ri, up=R3((xr, sum(up)/2)), dn=R3((xr, sum(dn)/2))))
        c = big(p.buffer(-.3)).representative_point(); meta['rooms'].append(dict(t=t, h=HT if t == 'hall' else 4.3, c=R3((c.x, c.y)), m=R3((c.x, c.y)), b=R3(p.bounds), p=[R3(q) for q in p.exterior.coords[:-1]], a=round(p.area, 2), tray=0))
    # ---- plants beside the lifts and at corridor ends
    dl = [LineString([q['a'], q['b']]).buffer(.75) for q in D]; got = []
    for a, b in edges(rooms[0][1]):
        Le = np.linalg.norm(b-a); d = (b-a)/Le; n = np.array([-d[1], d[0]])
        for s in (.3, Le-.3):
            if Le < .7: continue
            c = a+d*s+n*.27; q = Point(*c).buffer(.25)
            if rooms[0][1].buffer(.01).contains(q) and not any(q.intersects(x) for x in dl) and all(np.linalg.norm(c-g) > 3.2 for g in got) and rooms[0][1].buffer(-.82, join_style=2).buffer(.95).contains(Point(*c)): got.append(c); meta['items'].append(dict(k='spot', r=0, c=R3(c), s=[1, 1]))
    # ---- walking
    thr = [LineString([np.array(q['l'].centroid.coords[0])+np.array(o)*.6, np.array(q['l'].centroid.coords[0])-np.array(o)*.6]).buffer(.26, cap_style=2) for q in D if q['k'] in ('stair', 'open') for o in [((np.array(q['b'])-np.array(q['a']))/np.linalg.norm(np.array(q['b'])-np.array(q['a'])))[::-1]*[1, -1]]]
    lands = [box(c['x'][1]+.05, *pl(c).bounds[1:]).buffer(-.25, join_style=2) if False else box(c['x'][1]+.05, pl(c).bounds[1], pl(c).bounds[2], pl(c).bounds[3]).buffer(-.24, join_style=2) for c in st]; W = unary_union([h.buffer(-.26, join_style=2) for h in halls]+lands+[t_.intersection(U.buffer(.2)) for t_ in thr]).difference(unary_union([Point(*g).buffer(.3) for g in got]+[Polygon()]))
    b0 = U.bounds; g = .08; nx, nz = int((b0[2]-b0[0])/g)+2, int((b0[3]-b0[1])/g)+2; X, Z = np.meshgrid(b0[0]+np.arange(nx)*g, b0[1]+np.arange(nz)*g); bits = shapely.contains_xy(W, X.ravel(), Z.ravel()); meta['walk'] = dict(o=R3(b0[:2]), g=g, n=[nx, nz], b=base64.b64encode(np.packbits(bits)).decode()); Pw = np.c_[X.ravel(), Z.ravel()][bits]
    def view(at, to): v_ = Pw[np.argmin(np.linalg.norm(Pw-np.array(at), axis=1))]; q = np.array(to)-v_; return R3((*v_, math.atan2(-q[0], -q[1])))
    lc = [np.array(q['c']) for q in meta['ld'] if q['k'] == 'lift']; m = np.mean(lc, 0); sd = -1 if w == 'A' else 1; H0 = meta['rooms'][0]; stp = [q for q in D if q['k'] == 'stair']; H0['view'] = view((7.35, min(q[1] for q in lc)-1.6 if w == 'A' else max(q[1] for q in lc)+1.6), (5.7, m[1])); H0['name'] = 'Lift lobby'
    for i, r in enumerate(meta['rooms']):
        if r['t'] == 'stair': s = next(q for q in meta['stairs'] if q['r'] == i); b_ = r['b']; r['view'] = view((b_[2]-.35, (b_[1]+b_[3])/2), (s['up'][0]-1.2, s['up'][1])); r['name'] = 'Staircase '+str(i-len(halls)+1)
        elif i: r['go'] = 0
    far = -9 if v != 'podium' else -9; zc = 29 if w == 'A' else -29; arm = rooms[0][1].intersection(box(-30, zc-1.6, 4.5, zc+1.6)); q = arm.bounds; meta['rooms'].append(dict(t='hall', virt=1, name='Corridor', h=HT, c=R3((-3, zc)), m=R3((-3, zc)), b=R3(q), p=[], a=0, tray=0, view=view((5.2, zc), (-8, zc))))
    for r in meta['rooms']: r.setdefault('go', 1)
    M.pack(1024, pad=2); s = .6; hs = (.2, .9, 1.7, 2.4); px, pz = int(np.ceil((b0[2]-b0[0])/s))+1, int(np.ceil((b0[3]-b0[1])/s))+1; meta['probe'] = dict(o=R3(b0[:2]), s=s, n=[px, pz], y=hs); meta['density'] = round(M.density, 1); meta['b'] = R3(b0); return dict(v=v, meta=meta, parts=M.final(), polys=[r[1] for r in rooms])
if __name__ == '__main__':
    out, bake = {}, {}
    for v in ('typical', 'podium', 'refuge', 'top'):
        for w in 'AB': r = lobby(v, w); fid = 'L'+w+dict(typical='y', podium='p', refuge='r', top='t')[v]; r['meta']['id'] = fid; out[fid] = r['meta']; bake[fid] = r; write_bin(f'{ROOT}/public/model/flats/{fid}.bin', dict(flat=r['parts'])); m = r['meta']; print(fid, m['density'], [(q['t'], q.get('name'), q.get('view')) for q in m['rooms']], [(q['k'], q['u']) for q in m['ld']], 'plants', len(m['items']), 'lights', len(m['lights']), 'win', m['ext'], m.get('garden'))
    json.dump(out, open(ROOT+'/public/model/lobby.json', 'w'), separators=(',', ':'), default=float); pickle.dump(bake, open(ROOT+'/.cache/lobby.pkl', 'wb'))
