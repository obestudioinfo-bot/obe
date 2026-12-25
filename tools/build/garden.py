"""The amenity deck on the 3rd floor, laid out from the 3rd floor plan. Every rectangle below is read off the drawing:
px(...) takes positions on a 230 dpi crop of page 5 (clip 165,130) and returns metres."""
import numpy as np, math, json, base64, shapely
from shapely.geometry import Polygon, box, Point, LineString
from shapely.geometry.polygon import orient
from shapely.ops import unary_union
from shapely.affinity import scale
from common import *
D = PODIUM; k_ = 230/72
fx = lambda x: (x/k_+165-420.4)/13.62; fz = lambda y: (y/k_+130-553.5)/13.62; ln = lambda v: v/k_/13.62
px = lambda a, b, c, d: box(fx(a), fz(b), fx(c), fz(d))
def flat(M, m, poly, y, lm=True): M.poly(m, (0,y,0), (1,0,0), (0,0,-1), scale(poly, 1, -1, origin=(0,0)), lm)
def garden(M, S, P, IN=Polygon()):
    ob = []; B = lambda m, r, y0, y1, lm=True: M.box(m, (r.bounds[0], D+y0, r.bounds[1]), (r.bounds[2], D+y1, r.bounds[3]), lm, 'y-' if y0 < .02 else '')
    cyl = lambda m, x, z, r, y0, y1, q=8, lm=False: M.prism(m, Point(x, z).buffer(r, quad_segs=q), D+y0, D+y1, bot=None if y0 > .1 else False, lm=lm)
    court = P.buffer(-.02)
    big, kid, rim = px(40,693,274,1124), px(40,528,274,681), px(28,515,287,1137)
    wood = unary_union([px(28,440,377,515), px(287,515,345,1142), px(28,1137,384,1220), px(28,1220,345,1270)]); jog = unary_union([px(390,440,455,2255), px(377,130,468,440), px(377,440,525,515), px(455,1776,935,1842), px(377,2255,468,2480), px(290,2205,555,2255), px(340,1466,390,1556), px(165,1950,390,2020), px(455,920,501,1010), px(455,1466,501,1556)])
    lawn = unary_union([px(501,826,889,1730), px(856,853,935,985)]); senior = px(65,1350,346,1697); senior = senior.buffer(-ln(30)).buffer(ln(30), quad_segs=6)
    green = unary_union([px(28,1310,390,1733), px(28,1772,390,1950), px(28,2020,390,2205), px(28,57,370,115), px(28,115,237,225), px(475,135,595,190), px(602,135,856,190), px(655,190,862,281), px(783,441,915,470), px(856,470,915,555)]).difference(unary_union([senior, jog]))
    zula, stage, kids = px(501,515,856,663).union(px(525,470,856,515)), px(501,663,856,800), unary_union([px(462,1848,856,2218), px(783,2140,915,2255)]); temple = px(22,1912,138,2058)
    pond = unary_union([Point(fx(x), fz(y)).buffer(ln(r), quad_segs=10) for x, y, r in ((207,2140,38), (250,2122,40), (292,2110,55))]).buffer(.35).buffer(-.35)
    voids = [unary_union([px(237,115,370,225), px(45,225,370,433), px(165,433,290,470)]), unary_union([px(475,205,655,288), px(475,288,915,433), px(862,190,915,288), px(560,433,783,465)]), px(45,2262,370,2475), px(475,2262,915,2400)]
    feats = unary_union([rim, wood, jog, lawn, green, zula, stage, kids, temple, senior, pond.buffer(.2)]+voids)
    kids = kids.difference(jog); flat(M, 'dtile', court.difference(feats).difference(IN), D); flat(M, 'wood', wood, D+.03); flat(M, 'path', jog.difference(wood).difference(IN), D+.012); flat(M, 'lawn', lawn.difference(IN), D+.035); flat(M, 'lawn', green.difference(pond.buffer(.2)).difference(IN), D+.03); flat(M, 'stone', zula.difference(jog), D+.014); flat(M, 'rubber', kids, D+.015); flat(M, 'dtile', senior, D+.045)
    for v in voids: M.prism('white', v.difference(v.buffer(-.14, join_style=2)), D, D+1.0, bot=False); flat(M, 'dark', v.buffer(-.14, join_style=2), D+.02, lm=False); ob.append(v)
    homes = unary_union([G(r['p']) for u in PLAN['podium']['units'] for r in u['rooms']]+[Polygon(b['p']) for b in BAL['podium']]).buffer(.16, join_style=2); ring = court.difference(court.buffer(-.28)).difference(box(.9,-60,40,60)).difference(homes); M.prism('white', ring, D, D+.34, bot=False); mid = court.buffer(-.14).exterior.difference(box(.9,-60,40,60)).difference(homes); M.prism('brail', mid.buffer(.03, cap_style=2), D+1.14, D+1.19, lm=False)
    for l in getattr(mid, 'geoms', [mid]):
        c = np.array(l.simplify(.02).coords)
        for a, b in zip(c[:-1], c[1:]):
            L = np.linalg.norm(b-a); m = max(1, round(L/1.4)); u = (b-a)/max(L, 1e-6)
            for e in range(m):
                if L > .2: M.wall('bglass', a+u*(L*e/m+.012), a+u*(L*(e+1)/m-.012), D+.34, D+1.14, lm=False)
    0
    # pools
    M.prism('stone', rim.difference(big).difference(kid), D, D+.14, bot=False)
    for p, dep in ((big, 1.0), (kid, .5)):
        c = np.array(orient(p, 1).exterior.coords)
        for a, b in zip(c[:-1], c[1:]): M.wall('pooltile', b, a, D-dep, D)
        flat(M, 'pooltile', p, D-dep); flat(M, 'water', p, D+.07, lm=False)
    for i, (a, b, c, d) in enumerate(((88,693,226,759), (108,693,207,740), (127,693,187,720))): M.prism('pooltile', px(a,b,c,d), D-1+i*.24, D-.76+i*.24, bot=False, lm=False)
    ob.append(rim)
    # planters
    for a, b, c, d, tr in ((345,520,390,1140,'palm'), (455,520,501,920,0), (455,1010,501,1466,'small'), (455,1556,501,1776,0), (28,1270,345,1310,0), (501,1730,888,1776,'small'), (28,1733,390,1770,0)):
        r = px(a, b, c, d); q = r.bounds; w, l = q[2]-q[0], q[3]-q[1]; M.prism('stone', r.difference(r.buffer(-.1, join_style=2)), D, D+.42, bot=False); flat(M, 'lawn', r.buffer(-.1, join_style=2), D+.36, lm=False); S['hedge'].append(((q[0]+q[2])/2, D+.36, (q[1]+q[3])/2, w-.16, l-.16, .42)); ob.append(r)
        n = max(1, int(max(w, l)//3.4))
        for i in range(n):
            t = (i+.5)/n; x, z = (q[0]+w*t, (q[1]+q[3])/2) if w > l else ((q[0]+q[2])/2, q[1]+l*t)
            if tr: S[tr].append((float(x), D+.36, float(z), .62 if tr == 'palm' else .72))
            S['shrub'].append((float(x+(1.3 if w > l else 0)), D+.36, float(z+(0 if w > l else 1.3)), .55, 1))
    # loungers under umbrellas by the pool
    for x in (95, 188, 280): S['lounger'].append((fx(x), D+.03, fz(1208), 0)); ob.append(px(x-17,1163,x+17,1252)); X, Z = fx(x-30), fz(1212); cyl('teak', X, Z, .025, .03, 2.35, 3); M.strip('white', np.array([[X+1.05*math.cos(t), D+2.12, Z+1.05*math.sin(t)] for t in np.linspace(0, 2*math.pi, 13)]), np.array([[X, D+2.5, Z]]*13)+np.array([[.01*math.cos(t), 0, .01*math.sin(t)] for t in np.linspace(0, 2*math.pi, 13)]), lm=False, flip=True); M.strip('white', np.array([[X+1.05*math.cos(t), D+2.11, Z+1.05*math.sin(t)] for t in np.linspace(0, 2*math.pi, 13)]), np.array([[X+.01*math.cos(t), D+2.49, Z+.01*math.sin(t)] for t in np.linspace(0, 2*math.pi, 13)]), lm=False)
    # zula court: two swing frames
    for (x0, y0), (x1, y1), seats in (((530,597), (668,597), [(555,597,0), (597,597,0), (640,597,0)]), ((785,497), (785,637), [(785,522,1.57), (785,566,1.57), (785,612,1.57)])):
        a, b = np.array([fx(x0), fz(y0)]), np.array([fx(x1), fz(y1)]); d = (b-a)/np.linalg.norm(b-a); n = np.array([-d[1], d[0]]); M.prism('teak', LineString([a, b]).buffer(.06, cap_style=2), D+2.35, D+2.47, lm=False)
        for e in (a, b):
            for s in (-1, 1): p0, p1 = e+n*s*.85, e+n*s*.06; M.strip('teak', np.array([[p0[0]-.05, D, p0[1]], [p0[0]+.05, D, p0[1]]]), np.array([[p1[0]-.05, D+2.4, p1[1]], [p1[0]+.05, D+2.4, p1[1]]]), lm=False); M.strip('teak', np.array([[p0[0]-.05, D, p0[1]], [p0[0]+.05, D, p0[1]]]), np.array([[p1[0]-.05, D+2.4, p1[1]], [p1[0]+.05, D+2.4, p1[1]]]), lm=False, flip=True); M.prism('teak', Point(p0).buffer(.07, quad_segs=2), D, D+.5, bot=False, lm=False)
        for x, y, r in seats:
            X, Z = fx(x), fz(y); S['egg'].append((X, D+.28, Z, r))
            0
        ob.append(LineString([a, b]).buffer(.8, cap_style=3))
    # stage with timber canopy
    B('wood', stage, 0, .45); [B('wood', px(*r), 0, .22) for r in ((501,800,608,826), (749,800,856,826), (608,800,749,813))]; q = stage.bounds; ob += [stage.buffer(.03), px(501,800,856,828)]
    for x in (q[0]+.15, (q[0]+q[2])/2, q[2]-.3):
        for z in (q[1]+.15, q[3]-.3): M.box('teak', (x, D+.45, z), (x+.14, D+3.1, z+.14))
    for z in (q[1]+.15, q[3]-.3): M.box('teak', (q[0], D+3.1, z), (q[2], D+3.26, z+.14))
    for x in np.arange(q[0]+.1, q[2], .42): M.box('teak', (x, D+3.26, q[1]-.1), (x+.06, D+3.4, q[3]+.1))
    # senior citizen area: kerb, six benches round a tree
    M.prism('stone', senior.buffer(.12).difference(senior).difference(jog.buffer(.02)), D, D+.12, bot=False); c = Point(fx(203), fz(1524)); M.prism('stone', c.buffer(1.05, quad_segs=10).difference(c.buffer(.9, quad_segs=10)), D+.045, D+.5, bot=False); flat(M, 'lawn', c.buffer(.9, quad_segs=10), D+.42, lm=False); S['small'].append((c.x, D+.4, c.y, 1.0)); S['shrub'].append((c.x+.4, D+.4, c.y+.3, .5, 1)); ob.append(c.buffer(1.05))
    def bench(r, back, y=.045):
        q = r.bounds; hz = q[2]-q[0] > q[3]-q[1]; n = 5
        for i in range(n):
            t0, t1 = (i+.08)/n, (i+.92)/n; w, l = q[2]-q[0], q[3]-q[1]; M.box('teak', (q[0]+(0 if hz else w*t0), D+y+.4, q[1]+(l*t0 if hz else 0)), (q[2]-(0 if hz else w*(1-t1)), D+y+.44, q[3]-(l*(1-t1) if hz else 0)))
        for e in (.08, .86): M.box('bollard', (q[0]+((q[2]-q[0])*e if hz else .04), D+y, q[1]+(.04 if hz else (q[3]-q[1])*e)), (q[0]+((q[2]-q[0])*e+.07 if hz else q[2]-q[0]-.04), D+y+.4, q[1]+(q[3]-q[1]-.04 if hz else (q[3]-q[1])*e+.07)))
        for h in (.58, .72, .86):
            a = {'n': (q[0], q[1], q[2], q[1]+.03), 's': (q[0], q[3]-.03, q[2], q[3]), 'w': (q[0], q[1], q[0]+.03, q[3]), 'e': (q[2]-.03, q[1], q[2], q[3])}[back]; M.box('teak', (a[0], D+y+h, a[1]), (a[2], D+y+h+.09, a[3]))
        ob.append(r)
    for r, b in (((84,1397,110,1485),'w'), ((162,1371,249,1395),'n'), ((301,1397,327,1485),'e'), ((84,1562,110,1650),'w'), ((162,1651,249,1675),'s'), ((301,1562,327,1650),'e')): bench(px(*r), b)
    # meditation lawn: platform and stepping stones
    B('wood', px(110,1800,235,1905), 0, .16); ob.append(px(110,1800,235,1905)); [flat(M, 'stone', Point(fx(x), fz(1853)).buffer(.27, quad_segs=5), D+.05) for x in range(262, 392, 32)]
    for x, y in ((50,1800), (60,1880), (300,1795), (270,1925)): S['shrub'].append((fx(x), D, fz(y), .75, 2)); ob.append(Point(fx(x), fz(y)).buffer(.5))
    S['small'].append((fx(330), D, fz(1812), .8)); ob.append(Point(fx(330), fz(1812)).buffer(.3))
    # temple
    q = temple.bounds; cx, cz = (q[0]+q[2])/2+.12, (q[1]+q[3])/2; T_ = lambda h: box(cx-h, cz-h, cx+h, cz+h); M.prism('granite', T_(1.6), D, D+.42, bot=False); M.prism('granite', box(cx+1.6, cz-.7, cx+2.05, cz+.7), D, D+.21, bot=False); ob += [T_(1.6), box(cx+1.5, cz-.7, cx+2.1, cz+.7)]
    for sx in (-1, 1):
        for sz in (-1, 1): X, Z = cx+sx*1.22, cz+sz*1.22; M.prism('white', box(X-.16, Z-.16, X+.16, Z+.16), D+.42, D+.62, bot=False); cyl('white', X, Z, .11, .62, 2.35, 4, True); M.prism('white', box(X-.17, Z-.17, X+.17, Z+.17), D+2.35, D+2.5)
    M.prism('white', T_(1.5), D+2.5, D+2.68); M.prism('white', T_(1.32), D+2.68, D+2.82, bot=False)
    for i in range(9): h = 1.12*math.cos(i/9*1.45)**.8; M.prism('white', T_(h), D+2.82+i*.2, D+2.82+(i+1)*.2-.03, bot=False); M.prism('white', T_(h*.9), D+2.82+(i+1)*.2-.03, D+2.82+(i+1)*.2, bot=False, top=False)
    M.prism('granite', T_(.42), D+.42, D+.95, bot=False); M.prism('white', box(cx-1.3, cz-1.2, cx-1.2, cz+1.2), D+.42, D+2.5, bot=False); cyl('playroof', cx, cz, .09, 4.6, 4.95, 4); S['idol'] = [(cx, D+.95, cz)]
    # fish pond
    M.prism('stone', pond.buffer(.2).difference(pond), D, D+.2, bot=False); flat(M, 'pooltile', pond, D+.02); flat(M, 'water', pond, D+.13, lm=False); ob.append(pond.buffer(.22))
    for x, y, s in ((122,2100,1.0), (110,2185,.85), (356,2165,.8)): S['small'].append((fx(x), D, fz(y), s)); ob.append(Point(fx(x), fz(y)).buffer(.3))
    for x, y in ((160,2075), (180,2195), (240,2185), (345,2060), (60,2090), (70,2160)): S['shrub'].append((fx(x), D, fz(y), .6, 1)); ob.append(Point(fx(x), fz(y)).buffer(.35))
    # children's play area
    ed = kids.exterior.buffer(.06, cap_style=2, join_style=2).difference(px(515,1830,600,1870)).difference(px(470,2200,560,2240)); M.prism('stone', ed.intersection(kids.buffer(.07)), D, D+.16, bot=False)
    X, Z = fx(723), fz(2010)
    for dx, dz in ((0,0), (-1.5,-.6), (1.55,-.95)):
        for a in (-.55,.55):
            for b in (-.55,.55): M.prism('playpost', Point(X+dx+a, Z+dz+b).buffer(.05, quad_segs=2), D, D+(2.7 if dx == 0 else 2.2), bot=False, lm=False)
        h = 1.25 if dx == 0 else .95; M.box('playgreen', (X+dx-.6, D+h-.08, Z+dz-.6), (X+dx+.6, D+h, Z+dz+.6)); t = 2.7 if dx == 0 else 2.2; A = np.array([[X+dx-.75,D+t-.1,Z+dz-.75],[X+dx,D+t+.55,Z+dz-.75],[X+dx+.75,D+t-.1,Z+dz-.75]]); M.strip('playroof', A, A+[0,0,1.5], lm=False, smooth=False); M.strip('playroof', A, A+[0,0,1.5], lm=False, flip=True, smooth=False)
        for s in (-1, 1): M.box('playpost', (X+dx-.6, D+h+.45, Z+dz+s*.58-.02), (X+dx+.6, D+h+.5, Z+dz+s*.58+.02))
    M.box('playgreen', (X-1.0,D+1.02,Z-.75), (X-.55,D+1.08,Z+.0)); M.box('playgreen', (X+.55,D+1.02,Z-.95), (X+1.0,D+1.08,Z-.2))
    def slide(a, d, L, h, w=.55):
        a, d = np.array(a, float), np.array(d, float)/np.linalg.norm(d); n = np.array([-d[1], d[0]]); t = np.linspace(0, 1, 12); y = D+.16+(h-.16)*(1-(t*t*(3-2*t))); c = a+d*(t*L)[:,None]; l, r = c-n*w/2, c+n*w/2; A, B_ = np.c_[l[:,0], y, l[:,1]], np.c_[r[:,0], y, r[:,1]]
        for f in (True, False): M.strip('playgreen', A, B_, lm=False, flip=f); M.strip('playroof', A, A+[0,.2,0], lm=False, flip=f); M.strip('playroof', B_, B_+[0,.2,0], lm=False, flip=f)
        ob.append(LineString([a, a+d*L]).buffer(w/2+.1, cap_style=2))
    slide((X, Z+.6), (0,1), 2.6, 1.25); slide((X-2.1, Z-.9), (-.8,.6), 1.9, .95); slide((X+1.55, Z-1.55), (.2,-1), 1.7, .95); ob.append(box(X-2.2, Z-1.6, X+2.25, Z+.7))
    for i in range(6): M.box('playpost', (X-.3, D+.18+i*.19, Z-.72-(5-i)*.09), (X+.3, D+.22+i*.19, Z-.66-(5-i)*.09))
    sx, z0, z1 = fx(508), fz(1945), fz(2060); M.prism('playpost', box(sx-.04, z0, sx+.04, z1), D+2.1, D+2.18, lm=False); ob.append(box(sx-.75, z0-.1, sx+.75, z1+.1))
    for z in (z0, z1): [M.strip('playpost', np.array([[sx+s*.7, D, z-.04], [sx+s*.7, D, z+.04]]), np.array([[sx, D+2.14, z-.04], [sx, D+2.14, z+.04]]), lm=False, flip=f) for s in (-1,1) for f in (True, False)]
    for z in (z0+(z1-z0)*.28, z0+(z1-z0)*.72): M.box('playroof', (sx-.1, D+.48, z-.25), (sx+.1, D+.52, z+.25)); [M.box('bollard', (sx-.008, D+.5, z+e-.008), (sx+.008, D+2.1, z+e+.008)) for e in (-.22,.22)]
    for x, y in ((514,2158), (626,2170)): X, Z = fx(x), fz(y); cyl('playroof', X, Z, .69, .1, .16, 8); cyl('playpost', X, Z, .05, 0, .95, 3); cyl('playgreen', X, Z, .24, .9, .95, 5); ob.append(Point(X, Z).buffer(.75)); [M.box('playpost', (X+.6*math.cos(a)-.018, D+.16, Z+.6*math.sin(a)-.018), (X+.6*math.cos(a)+.018, D+.8, Z+.6*math.sin(a)+.018)) for a in np.arange(6)*math.pi/3]
    # trees over the far green corners, low lights along the track
    for x, y in ((90,90), (150,80), (215,75), (90,170), (150,165)): S['small'].append((fx(x), D, fz(y), .95)); ob.append(Point(fx(x), fz(y)).buffer(.3))
    for x, y in ((530,160), (700,165), (780,230), (885,505)): S['small'].append((fx(x), D, fz(y), .7)); S['shrub'].append((fx(x)+.6, D, fz(y), .7, 1)); ob.append(Point(fx(x), fz(y)).buffer(.7))
    LT = [(x, y) for y in range(560, 2200, 205) for x in (396, 449)]
    for x, y in LT: M.box('bollard', (fx(x)-.04, D, fz(y)-.04), (fx(x)+.04, D+.6, fz(y)+.04))
    S['deckl'] = [(fx(x), D+.62, fz(y), 0) for x, y in LT]
    # ---- walking and viewpoints
    ground = unary_union([wood, jog, lawn, green, zula, kids, senior.buffer(.13)]).buffer(.05, join_style=2); inner = court.buffer(-.55); WK = ground.buffer(-.18, join_style=2).intersection(inner).difference(unary_union(ob).buffer(.22)); WK = max(getattr(WK, 'geoms', [WK]), key=lambda g: g.area)
    b = WK.bounds; g = .12; n = [int((b[2]-b[0])/g)+2, int((b[3]-b[1])/g)+2]; xx, zz = np.meshgrid(b[0]+np.arange(n[0])*g, b[1]+np.arange(n[1])*g); bits = shapely.contains_xy(WK, xx.ravel(), zz.ravel())
    Z_ = [('Swimming pool', "17′6″ × 32′3″", (315,1180), (150,820), px(28,690,384,1270)), ('Kids’ pool', "17′6″ × 11′6″", (322,478), (150,640), px(28,440,377,690)), ('Zula court', "26′9″ × 14′6″", (838,650), (600,545), zula), ('Stage', "26′9″ × 12′0″", (680,1050), (680,740), px(501,663,935,1110)), ('Lawn', "29′6″ × 68′0″", (560,975), (760,1600), px(501,1110,935,1730)), ('Senior citizens’ area', "20′3″ × 25′0″", (366,1512), (190,1524), px(28,1310,390,1733)), ('Meditation area', "26′9″ × 15′6″", (372,1850), (120,1845), px(28,1733,390,1950)), ('Temple', '', (330,1986), (80,1985), px(22,1950,300,2035)), ('Fish pond', "26′9″ × 13′9″", (372,2040), (240,2135), px(28,2035,390,2205)), ('Kids’ play area', "29′6″ × 25′0″", (556,1885), (735,2060), kids), ('Jogging track', '', (422,2120), (424,700), jog)]
    rooms = []
    for nm, sz, a, t, p in Z_:
        P_ = np.array([fx(a[0]), fz(a[1])]); W_ = np.c_[xx.ravel(), zz.ravel()][bits]; v = W_[np.argmin(np.linalg.norm(W_-P_, axis=1))]; dd = np.array([fx(t[0]), fz(t[1])])-v; q = p if p.geom_type == 'Polygon' else p.convex_hull
        rooms.append(dict(t='zone', name=nm, sub=sz, p=[[round(e, 2) for e in c] for c in orient(q, 1).exterior.coords[:-1]], view=[round(float(v[0]), 2), round(float(v[1]), 2), round(float(math.atan2(-dd[0], -dd[1])), 3)], go=1, off=round(float(np.linalg.norm(v-P_)), 2)))
    return dict(y=D, rooms=rooms, walk=dict(o=[round(b[0], 3), round(b[1], 3)], g=g, n=n, b=base64.b64encode(np.packbits(bits)).decode()))
def courts():
    g = .15; WK = unary_union([box(-14.6,-54.4,23.9,-43.6), box(-15.0,-43.7,24,-41.2)]).difference(unary_union([box(4.3,-54,5.2,-44)])); WK = box(-14.2,-54.0,23.5,-41.4); b = WK.bounds; n = [int((b[2]-b[0])/g)+1, int((b[3]-b[1])/g)+1]; bits = np.ones(n[0]*n[1], bool)
    r = lambda nm, a, p, t: dict(t='zone', name=nm, sub='Ground level', p=[list(c) for c in p.exterior.coords[:-1]], view=[a[0], a[1], round(math.atan2(-(t[0]-a[0]), -(t[1]-a[1])), 3)], go=1)
    return dict(y=.05, rooms=[r('Multipurpose court', (-1, -43.4), box(-14,-54.6,4,-41), (-7, -50)), r('Box cricket', (6.8, -44.0), box(4,-54.6,24,-41), (17, -50.5))], walk=dict(o=[b[0], b[1]], g=g, n=n, b=base64.b64encode(np.packbits(bits)).decode()))
