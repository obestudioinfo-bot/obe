"""Podium, full-height portal frames, roof, shopfront, landscaped deck and site."""
import numpy as np, math, random
from shapely.geometry import Polygon, box, LineString, Point
from shapely.geometry.polygon import orient
from shapely.affinity import scale, translate
from shapely.ops import unary_union
from common import *
from mesh import Mesh
D3 = PODIUM; flip = lambda g: scale(g, 1, -1, origin=(0,0)); rnd = random.Random(7)
def flat(M, m, poly, y, lm=True): M.poly(m, (0,y,0), (1,0,0), (0,0,-1), flip(poly), lm)
def rrect(x0, y0, x1, y1, r, q=10): return box(x0+r, y0+r, x1-r, y1-r).buffer(r, quad_segs=q)

def podium_outline():
    P = [(-18.27,38.41),(-18.27,-26.9)]
    P += [(-15.27-3*math.cos(a), -26.9-3*math.sin(a)) for a in np.linspace(.1, math.pi/2, 9)]
    P += [(-14.0,-29.98),(-13.25,-30.1),(-12.48,-30.32),(-11.68,-30.69),(-10.95,-31.18),(-10.32,-31.79),(-9.8,-32.5),(-9.42,-33.3),(-9.2,-34.2),(-9.1,-35.0)]
    P += [(-6.3-2.75*math.cos(a), -35.0-2.68*math.sin(a)) for a in np.linspace(.15, math.pi/2, 9)]
    P += [(15.7+2.6*math.sin(a), -35.08-2.6*math.cos(a)) for a in np.linspace(0, math.pi/2, 9)]+[(18.3,38.41)]
    return P

def resample(P, st):
    P = np.array(P, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; n = int(s[-1]/st)+1; t = np.linspace(0, s[-1], n)
    return np.c_[np.interp(t, s, P[:,0]), np.interp(t, s, P[:,1])], t

def ribbons(M):
    P, s = resample(podium_outline(), .5); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:,None]; n = np.c_[d[:,1], -d[:,0]]
    if Polygon(P).contains(Point(P[20]+n[20]*.3)): n = -n
    ss = lambda x: np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
    def wave(per, ph, duty=.5, tr=.17):
        u = ((s+ph)/per)%1; return ss(u/tr)*(1-ss((u-duty)/tr))
    p, q, r = wave(31, 4), wave(27, 15, .42), wave(36, 9, .55)
    b1 = 4.25+1.0*p; b2 = b1+.55+.75*q*(1-.4*p); b3 = np.maximum(7.05+.95*r, b2+.8); b4 = np.minimum(b3+.6+.7*wave(33, 22), 9.45)
    X = lambda off, y: np.c_[P[:,0]+n[:,0]*off, y, P[:,1]+n[:,1]*off]
    E = np.full(len(s), 1.0); out = .42; back = .02
    for lo, hi in ((3.45*E, b1), (b2, b3), (b4, 10.75*E)):
        a, b = X(out, lo), X(out, hi); fl = np.dot(np.cross(a[1]-a[0], b[0]-a[0]), [n[0,0],0,n[0,1]]) < 0
        M.strip('white', a, b, flip=fl); M.strip('white', X(back, lo), a, flip=fl); M.strip('white', b, X(back, hi), flip=fl)
    for y in (b1, b3): M.strip('led', X(out+.012, y-.07), X(out+.012, y-.005), lm=False, flip=fl)
    M.strip('dark', X(-.7, 3.5*E), X(-.7, 9.5*E), flip=fl)
    # vertical slats behind the openings
    Q, t = resample(P, .34)
    for i in range(1, len(Q)-1):
        k = min(len(s)-1, int(t[i]/s[1])); nn = n[k]; dd = np.array([-nn[1], nn[0]])*.035
        for y0, y1 in ((b1[k]-.4, b2[k]+.4), (b3[k]-.4, b4[k]+.4)):
            c = [Q[i]-dd+nn*.02, Q[i]+dd+nn*.02, Q[i]+dd-nn*.16, Q[i]-dd-nn*.16]
            M.prism('slat', Polygon(c), y0, y1, top=False, bot=False, lm=False)
    return Polygon(P).buffer(0)

def portal(M, ax, s0, s1, face, n, y0, y1, dout=.18, din=1.25, th=.34, R=1.7, led=True, crown=True, sign=False, inner_led=False):
    """rounded portal in a facade plane. ax: 'x' or 'z' = direction the facade runs"""
    N = np.array([0,0,n] if ax == 'x' else [n,0,0], float); U = np.cross([0,1,0], N)      # U x Y = N
    sg = U[0] if ax == 'x' else U[2]; a, b = sorted((s0*sg, s1*sg)); O = N*(face if ax == 'x' else face)*n
    prof = lambda i: unary_union([box(a+i, y0, b-i, y1-R), rrect(a+i, y1-2.2*R, b-i, y1-i, max(R-i, .2))])
    pf = prof(0).difference(prof(th))
    if th > 0: pf = pf.difference(box(a+th, y0-1, b-th, y0+.02))
    M.poly('white', O+N*dout, U, (0,1,0), pf); M.poly('white', O-N*din, -U, (0,1,0), scale(pf, -1, 1, origin=(0,0)))
    def contour(i):
        c = [(a+i, y0)]+[(a+i+(max(R-i,.2))*(1-math.cos(t)), y1-i-max(R-i,.2)*(1-math.sin(t))) for t in np.linspace(0, math.pi/2, 9)]
        c += [(b-i-(max(R-i,.2))*(1-math.sin(t)), y1-i-max(R-i,.2)*(1-math.cos(t))) for t in np.linspace(0, math.pi/2, 9)]+[(b-i, y0)]
        return np.array(c)
    P3 = lambda c, off: O+N*off+c[:,:1]*U+c[:,1:]*np.array([0,1.,0])
    co, ci = contour(0), contour(th)
    M.strip('white', P3(co, -din), P3(co, dout), flip=True); M.strip('white', P3(ci, -din), P3(ci, dout), flip=False)
    if led:
        for i, w in ((th*.5, .07),):
            r = prof(i).difference(prof(i+w)).difference(box(-99, y0-1, 99, y0+.02)); M.poly('led', O+N*(dout+.012), U, (0,1,0), r, lm=False)
    if crown:
        yb = ROOF+1.1; x = a+th+.25; t0 = y1-th
        def bx(m, u0, u1, h0, h1, d0, d1, lm=False):
            p, q = O+U*u0-N*d0, O+U*u1-N*d1; lo, hi = np.minimum(p, q), np.maximum(p, q); M.box(m, (lo[0],h0,lo[2]), (hi[0],h1,hi[2]), lm)
        if sign:
            M.quad('signglass', O+U*(a+th)-N*.35+np.array([0,ROOF+.1,0]), U, (0,1,0), b-a-2*th, t0-ROOF-.1, lm=False)
        else:
            while x < b-th-.3:
                for _ in range(rnd.choice((3,4,5,7))):
                    if x > b-th-.2: break
                    bx('slat', x, x+.09, yb-.9, t0+.02, .45, .7); x += .24
                x += rnd.choice((.35,.6,.9))
    return dict(ax=ax, s0=s0, s1=s1, face=face, n=n, y1=y1)

def roof(M):
    F = Floor('typical'); g = F.slab.union(F.walls).union(F.winp); g = clean(unary_union([Polygon(p.exterior) for p in getattr(g, 'geoms', [g])]).buffer(.9, join_style=2).buffer(-.9, join_style=2))
    g = unary_union([Polygon(p.exterior) for p in getattr(g, 'geoms', [g])]).buffer(-.35, join_style=2).buffer(.15, join_style=2)
    M.prism('white', g.buffer(.12, join_style=2), ROOF-SLAB, ROOF+.05, top=False)
    flat(M, 'rooftile', g, ROOF+.05); ring = g.difference(g.buffer(-.18, join_style=2)); M.prism('wall', ring, ROOF+.05, ROOF+1.15, top='white', bot=False)
    for z0, z1 in ((10.4, 25.6), (-26.4, -11.0)):
        c = unary_union([box(.9, z0, 5.4, z1), box(.9, (z0+z1)/2 if z0 > 0 else z0, 7.4, z1 if z0 > 0 else (z0+z1)/2)])
        M.prism('wall', c, ROOF, ROOF+3.6, top=False, bot=False); o = c.buffer(1.3, join_style=2); o = o.buffer(-.6).buffer(.6, quad_segs=6); M.prism('white', o, ROOF+3.6, ROOF+3.95)
    rn = g.buffer(-1.5)
    return g

SHOPX = [round(-18.27+(x-292)*.0746, 3) for x in (292,335,382,429,472,514,584,627,669,739,782)]
def shopfront(M):
    Z = 38.75; x0, x1, top = -19.0, 19.0, 10.45; R = 2.3
    out = unary_union([box(x0, 0, x1, top-R), rrect(x0, top-3*R, x1, top, R)]); inn = unary_union([box(x0+.32, -1, x1-.32, top-R), rrect(x0+.32, top-3*R, x1-.32, top-.32, R-.32)])
    M.poly('white', (0,0,Z+.12), (1,0,0), (0,1,0), out.difference(inn)); op = []
    for i in range(10):
        a, b = SHOPX[i]+.22, SHOPX[i+1]-.22
        if i == 0: a -= .1
        op += [(i, 0, box(a, .12, b, 3.95)), (i, 1, box(a, 5.15, b, 8.85))]
    plate = inn.intersection(box(-30, 0, 30, 30))
    clip = rrect(x0+1.0, -9, x1-1.0, 9.0, R-.7)
    op = [(i, l, o.intersection(clip)) for i, l, o in op]
    M.poly('marble', (0,0,Z), (1,0,0), (0,1,0), plate.difference(unary_union([o for _,_,o in op])), uvs=1)
    for i, l, o in op:
        a, y0, b, y1 = o.bounds
        M.poly('shop', (0,0,Z-.75), (1,0,0), (0,1,0), o, lm=False, uvo=(a, y0), aux=(b-a, y1-y0, i+10*l, 0))
        r = np.array(orient(o, 1).exterior.coords); q = np.c_[r, np.zeros(len(r))]
        M.strip('marble', q+[0,0,Z-.75], q+[0,0,Z], flip=False, smooth=False)
        for t in np.arange(a, b+.01, (b-a)/max(1, round((b-a)/1.5))): M.box('alu', (t-.03, y0, Z-.75), (t+.03, y1 if a+.3 < t < b-.3 else min(y1, 8.2), Z-.66), skip='z-')
        M.box('alu', (a, y0+2.6, Z-.75), (b, y0+2.68, Z-.66), skip='z-')
    for l, y in ((0, 4.05), (1, 8.98)): M.quad('signs%d' % l, (-17.6, y, Z+.03), (1,0,0), (0,1,0), 35.2, .92, lm=False)
    # returns between the frame and the building
    c = np.array([(x0, 0)]+[(x0+R*(1-math.cos(t)), top-R*(1-math.sin(t))) for t in np.linspace(0, math.pi/2, 10)]+[(x1-R*(1-math.sin(t)), top-R*(1-math.cos(t))) for t in np.linspace(0, math.pi/2, 10)]+[(x1, 0)])
    P3 = lambda z: np.c_[c, np.full(len(c), z)]
    M.strip('white', P3(38.2), P3(Z+.12), flip=True)
    M.box('wall', (-18.2, 0, 27), (18.2, 3.6, 37.9), True, skip='y-,y+,z+'); M.box('dark', (-18.2,9.5,37.0),(18.2,10.4,38.3), skip='y-')
    M.box('plinth', (-18.9, 0, 37.9), (18.9, .12, 40.0), True, skip='y-')

def deck(M, S, P):
    pool = box(-15.6,-12.5,-11.4,8.5); wood = box(-17.0,-14.2,-10.9,9.8); lawn = box(-7.6,-11.6,-1.3,10.2); path = box(-9.9,-19.2,-7.9,19.2)
    rub = Point(-13.6,14.6).buffer(3.9, quad_segs=12); court = P.buffer(-.02)
    flat(M, 'dtile', court.difference(unary_union([pool, wood, lawn, path, rub])), D3)
    flat(M, 'wood', wood.difference(pool), D3+.02); flat(M, 'lawn', lawn, D3+.06); flat(M, 'path', path, D3+.012); flat(M, 'rubber', rub, D3+.015)
    M.prism('white', court.difference(court.buffer(-.4)), 9.7, 10.75, top='white', bot=False)
    # pool basin, raised rim
    M.prism('stone', pool.buffer(.3, join_style=2).difference(pool), D3, D3+.42, bot=False)
    c = [(-15.6,-12.5),(-15.6,8.5),(-11.4,8.5),(-11.4,-12.5),(-15.6,-12.5)]
    for a, b in zip(c[:-1], c[1:]): M.wall('pooltile', b, a, D3-.9, D3+.42) if False else M.wall('pooltile', a, b, D3-.9, D3+.42)
    flat(M, 'pooltile', pool, D3-.9); flat(M, 'water', pool, D3+.33, lm=False)
    # spill wall + planters with palms
    M.quad('spill', (-11.09,D3,8.5), (0,0,-1), (0,1,0), 21, .4, lm=False)
    for z in (-11.4,-6.7,-2.0,2.7,7.4):
        M.box('stone', (-11.0,D3,z-1.05), (-9.95,D3+.75,z+1.05), True, 'y-'); S['palm'].append((-10.5,D3+.7,z,.62)); S['shrub'].append((-10.5,D3+.75,z,.8,2))
    for z0, z1 in ((-19,-14.6),(-14.2,9.8),(10.3,19)):
        M.box('stone', (-17.85,D3,z0), (-17.05,D3+.6,z1), True, 'y-')
        S['hedge'].append((-17.45,D3+.6,(z0+z1)/2,.8,z1-z0,1.0))
    for z in np.arange(-12,9,5.2): S['small'].append((-17.4,D3+.5,float(z),.8))
    # cabanas
    for z in (-5.2, 3.6):
        M.box('wood', (-1.5,D3,z-1.9), (.7,D3+.16,z+1.9), True, 'y-')
        for zz in (z-1.8, z+1.7): M.box('teak', (.45,D3+.1,zz), (.57,D3+2.7,zz+.12)); M.box('teak', (-1.6,D3+2.62,zz), (.6,D3+2.76,zz+.12))
        for i in range(12): M.box('teak', (-1.7+i*.2,D3+2.76,z-2.05), (-1.62+i*.2,D3+2.88,z+2.05))
        for i in range(14): M.box('teak', (.5,D3+.16,z-1.75+i*.26), (.56,D3+2.62,z-1.68+i*.26))
        S['egg'] += [(-.6,D3+.16,z-.8,-1.9), (-.6,D3+.16,z+.8,-1.25)]; S['vine'].append((-.6,D3+2.95,z,2.2,4.2))
        M.box('stone', (-1.4,D3,z+2.1), (.6,D3+.7,z+3.3), True, 'y-'); S['shrub'].append((-.4,D3+.7,z+2.7,.8,2)); S['small'].append((-.4,D3+.6,z+2.7,.75))
    for z in (-10.8, 9.4): M.box('stone', (-1.2,D3,z-.9), (.7,D3+.7,z+.9), True, 'y-'); S['palm'].append((-.3,D3+.6,z,.6)); S['shrub'].append((-.3,D3+.7,z,.9,2))
    # temple pavilion
    tx, tz = -4.6, 14.6
    disc = Point(tx,tz).buffer(2.5, quad_segs=14); M.prism('granite', disc, D3, D3+.22, bot=False); M.prism('stone', Point(tx,tz).buffer(.95, quad_segs=10), D3+.22, D3+1.25, bot=False); M.prism('granite', Point(tx,tz).buffer(1.08, quad_segs=10), D3+1.25, D3+1.33)
    arc = LineString([(tx+2.35*math.cos(t), tz+2.35*math.sin(t)) for t in np.linspace(-.6, 1.9, 16)]).buffer(.09, cap_style=2); M.prism('stone', arc, D3+.22, D3+3.3, top=False, bot=False)
    M.prism('stone', disc.buffer(.15), D3+3.3, D3+3.5); [M.prism('teak', Point(tx-1.9,tz+q).buffer(.06, quad_segs=3), D3+.22, D3+3.3, top=False, bot=False) for q in (-1.2,1.2)]
    S['idol'] = [(tx,D3+1.33,tz)]
    # children's play
    px, pz = -13.6, 14.6
    for dx in (-.7,.7):
        for dz in (-.7,.7): M.prism('playpost', Point(px+dx,pz+dz).buffer(.07, quad_segs=3), D3, D3+2.6, bot=False)
    M.box('playgreen', (px-.8,D3+1.1,pz-.8), (px+.8,D3+1.2,pz+.8)); 
    A = np.array([[px-1,D3+2.5,pz-1],[px,D3+3.4,pz-1],[px+1,D3+2.5,pz-1]]); M.strip('playroof', A, A+[0,0,2], flip=False, smooth=False); M.strip('playroof', A-[0,.05,0], A+[0,-.05,2], flip=True, smooth=False)
    t = np.linspace(0,1,10); A = np.c_[px+.8+2.4*t, D3+1.15-1.0*(t*t*(3-2*t)), np.full(10,pz-.35)]
    for fl in (True, False): M.strip('playgreen', A, A+[0,0,.7], flip=fl)
    for q in (0,.7): B = A+[0,0,q]; [M.strip('playroof', B, B+[0,.25,0], flip=fl) for fl in (True,False)]
    # lounge / seating
    for z in (-15.4,): 
        for x in (-4.5,-2.0): M.box('stone', (x-.9,D3,z-.9), (x+.9,D3+.45,z+.9), True, 'y-'); 
    M.box('stone', (-7.4,D3,-18.6), (.4,D3+.6,-17.9), True, 'y-'); S['hedge'].append((-3.5,D3+.6,-18.25,7.8,.7,.6))
    for x, z in ((-16,17.6),(-7,17.8),(-1,17.6),(-13,-17.4),(-8.6+1.6,-14)): S['small'].append((x,D3,z,.9)); S['shrub'].append((x,D3+.05,z,.7,1))
    for z in np.arange(-10,10,4.0): M.box('bollard', (-7.8,D3,z), (-7.68,D3+.5,z+.12))
    S['lounger'] = [(-16.4,D3+.02,z,1.57) for z in (-9,-6,3,6)]
    # terrace planters along the long facade
    for z0, z1 in ((-34,-28),(-27.5,-12.5),(-11.5,11.3),(12.5,28)):
        M.box('white', (17.3,D3,z0), (17.95,D3+.55,z1), True, 'y-'); S['hedge'].append((17.6,D3+.55,(z0+z1)/2,.6,z1-z0,.7))

def site(M, S, P):
    plot = Polygon([(-24.4,42.4),(24.6,42.4),(24.6,-55),(-15.4,-55),(-15.4,-36.2),(-24.4,-36.2)])
    courtA = box(-13.4,-54,2.8,-44.6); courtB = box(5.6,-53,22.6,-45.6); front = box(-24.4,38.4,24.6,42.4); green = box(-15.4,-55,24.6,-43.4)
    flat(M, 'paver', plot.difference(unary_union([front, green])), .02); flat(M, 'mosaic', front, .025); flat(M, 'lawn', green.difference(unary_union([courtA, courtB])), .03); flat(M, 'court', courtA, .04); flat(M, 'turf', courtB, .04)
    L = [LineString([(-13.4+m,-54+m) , (2.8-m,-54+m),(2.8-m,-44.6-m),(-13.4+m,-44.6-m),(-13.4+m,-54+m)]) for m in (.9,)]+[LineString([(-5.3,-53.1),(-5.3,-45.5)]), Point(-5.3,-49.3).buffer(1.5).exterior, LineString([(-12.5,-51.6),(-8.6,-51.6),(-8.6,-47),(-12.5,-47)]), LineString([(1.9,-51.6),(-2,-51.6),(-2,-47),(1.9,-47)])]
    flat(M, 'line', unary_union([l.buffer(.05, cap_style=2) for l in L]), .055, lm=False)
    # boundary wall (open at the two gates)
    ring = LineString([(-18.9,42.2),(-19.3,42.2)]); edge = LineString([(-24.4,42.2),(-24.4,-36.2),(-15.4,-36.2),(-15.4,-55),(24.6,-55),(24.6,42.2)])
    M.prism('wall', edge.buffer(.12, join_style=2, cap_style=2), 0, 1.7, top='white', bot=False)
    for z in np.arange(-33, 38, 5.6):
        S['column'].append((-23.5,0,float(z),1)); S['column'].append((23.7,0,float(z),1))
        S['shrub'].append((-23.6,0,float(z)+2.6,.8,1)); S['shrub'].append((23.8,0,float(z)+2.6,.8,1))
    for x in np.arange(-14, 24.5, 3.1): S['palm'].append((float(x),0,-54.3,.8))
    for z in np.arange(-53, -44, 3): S['palm'].append((-14.8,0,float(z),.75)); S['palm'].append((24,0,float(z),.75))
    # gates: three curved ribs + green wall sign
    for sd in (-1, 1):
        for k in range(3):
            z = 41.3-k*.75; o = [(sd*18.9, 5.9-k*.0)]
            c = np.array([(19.0,6.2),(21.8,6.2)]+[(21.8+1.5*math.sin(t), 4.7+1.5*math.cos(t)) for t in np.linspace(.15, math.pi/2, 9)]+[(23.3,0)]); c[:,0] = c[:,0]*1.0
            g = LineString([(sd*x, y) for x, y in c]).buffer(.2, cap_style=2); M.poly('granite', (0,0,z), (1,0,0), (0,1,0), g, lm=False); M.poly('granite', (0,0,z-.35), (-1,0,0), (0,1,0), scale(g, -1, 1, origin=(0,0)), lm=False)
            e = np.array(orient(g, 1).exterior.coords); q = np.c_[e, np.zeros(len(e))]; M.strip('granite', q+[0,0,z-.35], q+[0,0,z], lm=False, flip=True)
        a, b = sorted((sd*23.6, sd*27.6)); M.box('marble', (a,0,41.0), (b,5.0,41.5), True, 'y-'); M.quad('greensign', (a+.35,.6,41.53), (1,0,0), (0,1,0), 3.3, 3.9, lm=False)
        a, b = sorted((sd*19.0, sd*23.2)); [M.box('alu', (a,.12+i*.2,41.0), (b,.22+i*.2,41.05)) for i in range(9)]
        S['shrub'] += [(sd*25.6,0,42.2,1.0,3)]
    # stilt columns, parked cars
    for z in np.arange(-34, 26, 6.2):
        for x in (-17.4,-11.2,17.4,11.4): 
            if P.buffer(-.4).contains(Point(x, z)): M.box('wall', (x-.25,0,z-.5), (x+.25,3.5,z+.5), True, 'y-,y+')
    M.box('dark', (.9,0,-27), (6,3.5,26.7), True, 'y-,y+'); flat(M, 'concrete', P.intersection(box(-30,-60,30,27)), .03)
    M.poly('soffit', (0,3.45,0), (1,0,0), (0,0,1), P)
    for z in np.arange(-31.5, 24, 6.2):
        for x, r in ((-15.4,1.57),(15.4,-1.57)):
            if rnd.random() < .72: S['car'].append((x,.03,float(z)+rnd.uniform(-1.3,1.3),r,rnd.randrange(6)))
    # road, kerbs, median, markings
    road = box(-230,45.0,230,69.0); near = box(-60,45.0,60,69.0); med = box(-230,56.2,230,57.6).difference(box(-12,55,12,59)).difference(box(-88,55,-76,59))
    side = box(-90,-160,-78,45).union(box(-230,-172,230,-160)); far = unary_union([road.difference(near), side])
    flat(M, 'asphalt', near, .0); flat(M, 'asphalt2', far, .0, lm=False)
    walk = unary_union([box(-60,42.4,60,45), box(-60,69,60,72)]).difference(box(-90,40,-78,45)); M.prism('kerb', walk, 0, .16, bot=False)
    walk2 = unary_union([box(-230,42.4,-60,45), box(60,42.4,230,45), box(-230,69,-60,72), box(60,69,230,72)]).difference(box(-90,40,-78,45)); M.prism('kerb', walk2, 0, .16, bot=False, lm=False)
    M.prism('kerb', med, 0, .28, bot=False, lm=False)
    for a, b in ((-60,-12.5),(12.5,60)): S['hedge'].append(((a+b)/2,.28,56.9,b-a,1.0,.75))
    mk = []
    for z in (49.6, 53.0, 60.8, 64.6): mk += [box(x, z-.07, x+3, z+.07) for x in np.arange(-229, 226, 7.5)]
    for z in (45.35, 55.8, 58.0, 68.65): mk.append(box(-229, z-.06, 229, z+.06))
    for z0, z1 in ((45.6,56),(57.8,68.4)): mk += [box(-10+0, z, -6, z+.5) for z in np.arange(z0, z1, 1.05)]
    mk += [box(-84.07, z, -83.93, z+3) for z in np.arange(-158, 42, 7.5)]
    flat(M, 'line', unary_union(mk), .012, lm=False)
    big = Point(0,0).buffer(900, quad_segs=12).difference(unary_union([plot, road, side, box(-230,42.4,230,45), box(-230,69,230,72)])); flat(M, 'terrain', big, -.03, lm=False)
    for x in np.arange(-55, 60, 13.5): S['street'].append((float(x),.16,71,1)); S['street'].append((float(x)+6,.16,43.4,1)) if abs(x+6) > 31 else None
    for x in np.arange(-52, 60, 26): S['lamp'].append((float(x),.16,69.6,3.1416)); 
    for x, z, r in ((-31,51.4,0),(9,48,0),(29,54.4,0),(-15,62.7,3.1416),(41,66.5,3.1416),(-48,59.4,3.1416),(-3.5,47.6,0)): S['car'].append((x,.01,z,r,rnd.randrange(6)))

def build():
    M = Mesh(); T = Mesh(); S = {k: [] for k in 'palm shrub hedge small egg vine column street lamp car lounger'.split()}
    P = ribbons(M); top = ROOF+4.6; y0 = 9.75; port = []
    A = lambda *a, **k: port.append(portal(M, *a, **k))
    # road front
    A('x', -18.32, -7.86, 38.42, 1, 10.3, top-.3); A('x', -4.95, 6.79, 38.42, 1, 10.3, top+.5, sign=True); A('x', 9.7, 18.34, 38.42, 1, 10.3, top+.9)
    # long (right hand) facade
    A('z', 11.5, 28.7, 15.0, 1, y0, top); A('z', -11.66, 11.4, 14.2, 1, y0, top+.3); A('z', -28.7, -12.8, 15.0, 1, y0, top); A('z', 34.3, 38.5, 18.29, 1, y0, top+.9, led=False)
    # courtyard
    A('z', -8.5, 8.2, .95, -1, y0, top); A('x', -18.32, -.72, 18.6, -1, y0, top); A('x', -12.25, -5.8, 18.45, -1, y0, ROOF-1.2, crown=False, th=.22)
    A('x', -18.32, -.72, -18.95, 1, y0, top); A('x', -12.25, -5.8, -18.8, 1, y0, ROOF-1.2, crown=False, th=.22)
    # rear
    A('x', -9.33, -6.25, -38.4, -1, y0, top+.4); A('x', -.75, 7.52, -37.9, -1, y0, top); A('x', 12.7, 18.34, -37.9, -1, y0, top+.4)
    # west gable ends
    A('z', 34.6, 38.5, -18.29, -1, y0, top-.3, led=True)
    roof(M); shopfront(M)
    # the first deck stays in the atlas (so the baked light keeps its layout) but is not exported; garden.py draws the deck from the plan
    cnt = lambda: {m: sum(len(i) for i in g['i']) for m, g in M.g.items()}; c0 = cnt(); old = {k: [] for k in S}; deck(M, old, P); M.drop = {m: (c0.get(m, 0), n) for m, n in cnt().items() if n > c0.get(m, 0)}
    site(T, S, P); M.P = P
    return M, T, S, port
if __name__ == '__main__':
    M, T, S, p = build()
    for n, m, z in (('struct', M, 4096), ('site', T, 2048)): d = m.pack(z); f = m.final(); print(n, 'texel/m %.1f' % d, {k: len(v['i'])//3 for k, v in f.items()})
    print({k: len(v) for k, v in S.items()})
