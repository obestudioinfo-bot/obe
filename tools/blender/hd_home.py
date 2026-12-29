"""High-detail furnishing of any home from its own plan: every sofa, bed, wardrobe, table and screen stands where model/flats.json has it, modelled in the quality of hd.py and dressed in that home's
own scheme (LIV, BED). usage: hd_home.py <home, e.g. 11A05 as dumped> <out.blend> <proxy prefix>  -> also <out.blend>.json: rooms, wall coverings"""
import hd, hd_bed
from hd import *
from hd_bed import *
from PIL import Image
# ---------------------------------------------------------------- finishes by colour
def F(kind, c, c2=None):
    n = kind+c[1:]+(c2[1:] if c2 else '')
    if n in MAT: return n
    if kind == 'cu': fabric(n, c, .45, .5, .004)
    elif kind == 'up': fabric(n, c, .72, .45, .0018)
    elif kind == 'bc': fabric(n, c, .95, .7, .006, .002, .12, 26)      # looped wool
    elif kind == 've': velvet(n, c)
    elif kind == 'le': leather(n, c)
    elif kind == 'bl': fabric(n, c, .9, .2, .0016)
    elif kind == 'gl': gloss(n, c, .3, .3)
    elif kind == 'ce': gloss(n, c, .2, .6, .0008)
    elif kind == 'sk': hd_bed.silk(n, c, c2)
    elif kind in ('qz', 'qd', 'qx'): hd_bed.quilt(n, c, dict(qz='zig', qd='dia', qx='cross')[kind], .5)
    elif kind == 'th': hd_bed.throw(n, c, c2)
    elif kind == 'dr':
        m = fabric(n, c, .85, .25, .001); t = m.n('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value = C(c); x = m.n('ShaderNodeMixShader'); x.inputs[0].default_value = .28; m.l(m.b.outputs[0], x.inputs[1]); m.l(t.outputs[0], x.inputs[2]); m.l(x.outputs[0], m.out.inputs['Surface'])
    elif kind == 'pl':       # hand-trowelled lime plaster
        m = M(n); a = m.noise(1.1, 7, .65); b = m.noise(7, 6, .7, squash=(1, 1, 1.6)); m.base(m.mul(m.tint(a, sh(C(c), .86), sh(C(c), 1.07), .3, .7), m.ramp(b, [(.3, (.93,)*3), (.7, (1.04,)*3)]))); m.rough(b, .55, .85); m.set(Specular_IOR_Level=.3); m.bumps((b, .0016), (m.noise(40, 4), .0004)); MAT[n] = m.m; m.m.use_fake_user = True
    return n
def paper(img, size=1.3):       # printed wall covering with a fine woven ground
    n = f'wp_{img}'
    if n in MAT: return n
    m = M(n); mp = m.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1/size,)*3; m.l(m.pos, mp.inputs[0]); t = m.n('ShaderNodeTexImage', image=bpy.data.images.load(TEX+img+'.webp', check_existing=True), projection='BOX', interpolation='Cubic'); m.l(mp.outputs[0], t.inputs[0]); w = m.noise(420, 3, .6, squash=(.2, .2, 1)); m.base(m.mul(t.outputs[0], m.ramp(w, [(.3, (.9,)*3), (.7, (1.,)*3)]))); m.set(Roughness=.7, Specular_IOR_Level=.3); m.bumps((w, .0005)); m.m.use_fake_user = True; MAT[n] = m.m; return n
def bloom(c):       # the blossom paper of A07 on another ground
    n = 'blossom'+c[1:]
    if n in MAT: return n
    f = f'{CACHE}/{n}.png'
    if not os.path.exists(f): a = np.asarray(Image.open(CACHE+'/blossom.png').convert('RGB'), 'f4'); g = np.array((180, 200, 204), 'f4'); k = np.clip(np.linalg.norm(a-g, axis=-1)/46, 0, 1)[..., None]; Image.fromarray((a*k+np.array([int(c[i:i+2], 16) for i in (1, 3, 5)], 'f4')*(1-k)).astype('u1')).save(f)
    m = M(n); mp = m.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1/2.4,)*3; m.l(m.pos, mp.inputs[0]); t = m.n('ShaderNodeTexImage', image=bpy.data.images.load(f), projection='BOX', interpolation='Cubic'); m.l(mp.outputs[0], t.inputs[0]); m.base(t.outputs[0]); m.set(Roughness=.7, Specular_IOR_Level=.3); m.bumps((m.noise(300, 3), .0004)); m.m.use_fake_user = True; MAT[n] = m.m; t.image.pack(); return n
WOOD = dict(walnut=('#4d3222', '#7d5539', .22, .7), oak=('#94744f', '#a98660', .32, .25), ash=('#b29a78', '#c9b492', .36, .2), ebony=('#1f1814', '#3a2c23', .2, .8), teak=('#6d4524', '#99683c', .28, .4), smoke=('#4b423a', '#6d6258', .3, .3))
def wd(w, up=1):       # grain upright (up=1) or lying
    n = f'wd_{w}{up}'
    if n not in MAT: a, b, r, c = WOOD[w]; wood(n, a, b, 2 if up else 0, r, c)
    return n
def st(s):
    n = 'st_'+s
    if n not in MAT: stone(n, 'm_'+s, 1.5, .07)
    return n
def pic(i):
    n = 'pic_'+i
    if n not in MAT: hd.art(n, i, .004 if i[0] == 'a' else 0)
    return n
def cane():
    if 'cane' in MAT: return 'cane'
    m = M('cane'); mp = m.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1/.16,)*3; m.l(m.pos, mp.inputs[0]); L = []
    for k in ('cane', 'cane_n'): t = m.n('ShaderNodeTexImage', image=bpy.data.images.load(TEX+k+'.webp', check_existing=True), projection='BOX', interpolation='Cubic'); m.l(mp.outputs[0], t.inputs[0]); L.append(t)
    m.base(L[0].outputs[0]); m.set(Roughness=.6); g = m.n('ShaderNodeRGBToBW'); m.l(L[0].outputs[0], g.inputs[0]); m.bumps((g.outputs[0], .0015)); MAT['cane'] = m.m; return 'cane'
def bronze(): m = M('bronze').set(Base_Color=(.62, .55, .47, 1), Metallic=1., Roughness=.01); MAT['bronze'] = m.m; emit('ring', (1, .80, .55), 5)
def only(a, b, fn, *A, **k):       # the same piece in another material: a -> b
    old = set(bpy.data.objects); fn(*A, **k); [o.__setitem__('m', dict(zip(a, b)).get(o['m'], o['m'])) for o in set(bpy.data.objects)-old if 'm' in o]
# ---------------------------------------------------------------- the plan
rz = lambda n: math.atan2(-n[0], -n[1])       # turns a piece's back (+Y) to the wall that n points at
ex = lambda n: np.array((math.cos(rz(n)), -math.sin(rz(n))))      # its own +X on the plan
class Room:
    def __init__(s, H, i): s.H, s.i = H, i; s.r = H['meta']['rooms'][i]; s.p = np.array(s.r['p'], float); s.it = [q for q in H['meta']['items'] if q['r'] == i]; s.win = [w for w in H['meta']['windows'] if w['r'] == i and not w['wet'] and w['y'][0] < .5]; s.doors = [d for d in H['meta']['doors'] if i in d['r']]; s.used = []
    def all(s, k): return [q for q in s.it if q['k'] == k]
    def ray(s, c, n):       # how far the room reaches from c along n
        c, n = np.array(c, float), np.array(n, float); t = np.array((-n[1], n[0])); best = 1e9
        for a, b in zip(s.p, np.roll(s.p, -1, 0)):
            u, v = (a-c)@t, (b-c)@t
            if (u > 1e-6) == (v > 1e-6) or abs(u-v) < 1e-9: continue
            q = (a-c)@n+((b-c)@n-(a-c)@n)*u/(u-v)
            if 0 < q < best: best = q
        return best
    def edges(s):       # straight walls: start, direction, length, outward normal
        area = sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(s.p, np.roll(s.p, -1, 0))); sg = 1 if area > 0 else -1; L = []
        for a, b in zip(s.p, np.roll(s.p, -1, 0)):
            d = b-a; l = np.linalg.norm(d)
            if l > .5: d = d/l; L.append((a, d, l, np.array((d[1], -d[0]))*sg))
        return L
    def boxes(s, high=False):       # what stands or hangs against the walls: x0, z0, x1, z1
        B = []
        for q in s.it:
            if 'w' not in q or (high and q['k'] != 'wardrobe'): continue
            w, d = (q['w'], q['d']) if abs(q['n'][1]) > .5 else (q['d'], q['w']); e = .08 if q['k'] == 'side' else .03; B.append((q['c'][0]-w/2-e, q['c'][1]-d/2-e, q['c'][0]+w/2+e, q['c'][1]+d/2+e))
        for w in s.win: a, b = np.minimum(w['a'], w['b']), np.maximum(w['a'], w['b']); B.append((*(a-.16), *(b+.16)))
        for d in s.doors:
            h, o, w = (np.array(d[k], float) for k in 'how')
            if high: continue
            for v, g in ((o, .1), (w, .3)): e = h+v*d['L']; t = np.abs(np.array((v[1], v[0])))*g+np.abs(v)*.13; B.append((*(np.minimum(h, e)-t), *(np.maximum(h, e)+t)))      # the leaf as it stands open, and the doorway through the wall
        return B+s.used
    def free(s, need, high=False):       # open stretches of wall: length, middle, normal
        B, out = s.boxes(high), []
        for a, d, l, n in s.edges():
            t = np.arange(.05, l-.05, .02); q = a+d*t[:, None]-n*.05; ok = np.ones(len(t), bool)
            for x0, z0, x1, z1 in B: ok &= ~((q[:, 0] > x0) & (q[:, 0] < x1) & (q[:, 1] > z0) & (q[:, 1] < z1))
            e = np.flatnonzero(np.diff(np.r_[0, ok, 0]))
            for i, j in zip(e[::2], e[1::2]):
                if (j-i)*.02 >= need: out.append(((j-i)*.02, a+d*(t[i]+t[j-1])/2, n))
        return sorted(out, key=lambda v: -v[0])
    def mark(s, c, n, w, d=.1): t = np.abs(ex(n))*w/2+np.abs(np.array(n, float))*d; c = np.array(c); s.used.append((*(c-t), *(c+t)))
def on(c, wn, off, fn, y=0, /, **k): at(c[0]-wn[0]*off, c[1]-wn[1]*off, rz(wn), fn, y, **k)       # off: how far in front of the wall
# ---------------------------------------------------------------- lounge pieces, backs to +Y
def sofa2(s, L1, L2, mat, cu, thr, pipe, D=.79, D2=.68, form=0):
    """corner sofa: long run along the wall, short run towards the room; the corner is at 0,0 and s says on which side"""
    X = lambda a, b: sorted((s*a, s*b))
    def B(m, x0, x1, y0, y1, h0, h1, r=.03, q=4): a, b = X(x0, x1); return box(m, b-a, y1-y0, h1-h0, (a+b)/2, (y0+y1)/2, h0, r, q)
    top = .74 if form != 1 else .70; arm = .15 if form != 2 else .09
    B(mat, 0, L1, -D, 0, .11, .27); B(mat, 0, D2, -L2, -D+.012, .11, .27); B(mat, .002, L1-.002, -.2, -.002, .2, top, .05, 6); B(mat, .002, .18, -L2+.004, -.19, .2, top-.06, .05, 6); B(mat, L1-arm, L1-.001, -D-.012, -.004, .2, .58 if form != 2 else .62, .045, 6)
    if form == 1:
        n = max(6, int(L1/.17)); [channel(mat, (L1-.2-arm)/n-.0015, .30, s*(.2+(L1-.2-arm)/n*(i+.5)), i, .42, .05).data.transform(Matrix.Translation((0, -.195, 0))) for i in range(n)]
    for x, y in ((.07, -.07), (L1-.07, -.07), (L1-.07, -D+.06), (D2+.05, -D+.06), (D2-.06, -L2+.06), (.07, -L2+.06)):
        if form == 2: lathe('leg', [(0, 0), (.012, 0), (.02, .115), (0, .115)], 16, s*x, y)
        else: box('brass', .03, .03, .115, s*x, y, 0, .003)
    a, b = .19, L1-arm-.004; n = 2 if b-a < 1.9 else 3; w = (b-a)/n
    for i in range(n): sub(pad(mat, w-.006, D-.19, .17, T(s*(a+w*(i+.5)), -(D+.19)/2, .35), .045, 17, .9))
    d = L2-D-.004; sub(pad(mat, d, D2-.18, .17, T(s*(D2+.18)/2, -D-.002-d/2, .35, 0, 0, pi/2), .045, 17, .9))
    K = [(cu[0], .5, .5, .34, .32, 1.25, .1), (cu[1], .44, .44, .58, .37, 1.16, -.08), (cu[0], .5, .5, L1-.42, .31, 1.24, -.06), (cu[2], .42, .42, L1-.66, .39, 1.14, .1)]+([(cu[1], .48, .48, L1/2+.06, .31, 1.24, .03)] if L1 > 1.95 else [])
    for i, (m, cw, ch, x, y, tl, ro) in enumerate(K): cushion(m, cw, ch, .17 if cw > .45 else .15, T(0, 0, 0) @ lean(s*x, y, .665 if cw > .45 else .625, 0, tl, s*ro), pipe, i)
    cushion(cu[2], .46, .36, .15, lean(s*.31, L2-.32, .59, s*pi/2, 1.18, .04), pipe, 9)
    def over():       # throw across the short run, falling down its front
        nu, nv, W, L = 60, 110, .42, 1.02; V, U = [], []
        for j in range(nv+1):
            q = j/nv*L
            for i in range(nu+1):
                u = (i/nu-.5)*W; f = .010*noise.noise(Vector((u*9, q*2.2, 3.+L1)))+.006*noise.noise(Vector((u*24, q*5, 8.))); t = .46; r = .05; g = max(0, q-t)
                if g <= 0: y, h = t+r-q, .452+f*.6+.004
                elif g < r*pi/2: e = g/r; y, h = r-r*math.sin(e), .456-r*(1-math.cos(e))+f*.5
                else: e = g-r*pi/2; y, h = -f*1.6-.012*math.sin(u*26+1)*min(1, e*4), .406-e
                V.append((u*(1+.02*math.sin(q*7))+.02*(q-.5)*noise.noise(Vector((q*3, 1, 2))), y-.006, max(.012, h))); U.append((u, q))
        o = new('throw', V, [(j*(nu+1)+i, j*(nu+1)+i+1, (j+1)*(nu+1)+i+1, (j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)], thr); l = o.data.uv_layers.new(); [setattr(l.data[k], 'uv', U[lp.vertex_index]) for k, lp in enumerate(o.data.loops)]; m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .009; m.offset = 1
        for i in range(0, nu+1, 2): p = Vector(V[nv*(nu+1)+i]); tube(thr, [p, p+Vector((.002, .003, -.02)), p+Vector((rng.normal()*.004, .002, -.045))], [.0022, .0026, .001], 5)
    at(s*(D2+.004), L2-.33, s*pi/2, over)
def drum(r, h, top, wood):       # fluted drum with a stone top
    n = int(2*pi*r*.86/.034); [cyl(wood, .0165, .0165, h-.045, r*.86*math.cos(2*pi*i/n), r*.86*math.sin(2*pi*i/n), .02, 12) for i in range(n)]; cyl(wood, r*.86, r*.86, h-.05, 0, 0, .021, 64); lathe('brass', [(0, 0), (r*.88, 0), (r*.89, .004), (r*.89, .016), (r*.88, .02), (0, .02)], 72)
    lathe(top, [(0, h-.028), (r-.012, h-.028), (r-.003, h-.024), (r, h-.014), (r-.003, h-.004), (r-.012, h), (0, h)], 96)
def slabtable(r, h, top, wood): lathe(top, [(0, h-.034), (r-.014, h-.034), (r-.003, h-.028), (r, h-.017), (r-.003, h-.005), (r-.014, h), (0, h)], 96); [lathe(wood, [(0, 0), (.045, 0), (.052, .006), (.052, h-.036), (0, h-.036)], 36, r*.52*math.cos(a), r*.52*math.sin(a)) for a in (.5, 2.6, 4.7)]
def coffee(kind, top, wood, W, D, cer, seed):       # W across the sofa's front
    y = W/2-.27; f = dict(nest=lambda r, h: only(('nero',), (top,), round_table, r, h), drum=lambda r, h: drum(r, h, top, wood), slab=lambda r, h: slabtable(r, h, top, wood))[kind]; at(-y*.62, 0, 0, f, r=.285, h=.4); at(W/2-.205, .02, .7, f, r=.2, h=.33)
    c = -y*.62; r = np.random.default_rng(seed); at(c-.03, -.03, 0, tray, .4, r=.13); at(c-.07, -.07, .3, candle, .405, h=.09, r=.028); at(c+.02, -.06, 0, bowl, .405, mat=cer, r=.045, h=.04); at(c-.02, .04, 0, bowl, .405, mat='porcelain', r=.038, h=.035)
    at(c+.13, .12, .5, books, .4, L=[(.2, .15, .022, int(r.integers(5)), 0), (.17, .12, .018, int(r.integers(5)), .2)]); (at(W/2-.2, .02, 0, bowl, .33, mat='amber', r=.09, h=.07) if seed % 2 else (at(W/2-.2, .02, 0, flute_vase, .33, r=.055, h=.16, mat=cer), at(W/2-.2, .02, 0, branches, .33, n=6, L=.3, z0=.13, seed=seed)))
def tvwall(W, kind, wood, top, cer, L=1.6, seed=1, panel_=1):
    Q = lambda m, d, x0, x1, h0, h1, off=0, r=.003, q=2: box(m, x1-x0, d, h1-h0, (x0+x1)/2, -off-d/2, h0, r, q); e = W/2
    if panel_:
        if kind == 'stone':       # slabs between fluted timber
            f = min(.26, max(0, e-.9)); a = e-f; [Q(top, .022, x0+.0015, x1-.0015, .14, 2.62) for x0, x1 in zip(np.linspace(-a, a, 4)[:-1], np.linspace(-a, a, 4)[1:])]
            if f > .08: n = int(f/.034); w = f/n; [cyl(wd(wood), w*.52, w*.52, 2.48, s*(a+w*(i+.5)), -.012, .14, 20) for i in range(n) for s in (-1, 1)]
            [Q('brass', .034, x-.004, x+.004, .14, 2.62, 0, .001) for x in (-e-.004, -a, a, e+.004)]
        elif kind == 'flute': n = int(W/.044); w = W/n; [cyl(wd(wood), w*.51, w*.51, 2.48, -e+w*(i+.5), -.012, .14, 20) for i in range(n)]; [Q('brass', .036, x-.004, x+.004, .14, 2.62, 0, .001) for x in (-e-.004, e+.004)]
        elif kind == 'plank':       # calm veneer panels with shadow gaps, lit from behind
            [Q(wd(wood), .03, x0+.003, x1-.003, .14, 2.60, .012, .002) for x0, x1 in zip(np.linspace(-e, e, 5)[:-1], np.linspace(-e, e, 5)[1:])]; [Q('ring', .006, s*e-.004, s*e+.004, .16, 2.58, .004, 0) for s in (-1, 1)]
        elif kind == 'niche':       # stone field with an arched-shelf column at one side
            a = -e+min(.46, max(0, W-1.55)); Q(top, .024, a, e, .14, 2.62)
            if a > -e+.25:
                Q(wd(wood), .012, -e, a-.004, .14, 2.62, 0, 0); [Q(wd(wood), .16, x-.009, x+.009, .14, 2.62, 0, .002) for x in (-e+.009, a-.013)]
                for i, h in enumerate((.14, .62, 1.06, 1.5, 1.94, 2.38, 2.602)): Q(wd(wood, 0), .16, -e+.018, a-.022, h, h+.018, 0, .002); (0 < i < 6) and Q('ring', .005, -e+.03, a-.034, h-.004, h, .02, 0)
                m = (-e+a)/2; at(m, .085, 0, flute_vase, .638, r=.04, h=.15, mat=cer); at(m, .09, .1, books, 1.078, L=[(.2, .12, .024, 0, 0), (.18, .11, .02, 4, .05)]); at(m, .09, 0, bowl, 1.122, mat='gold', r=.035, h=.03); at(m-.02, .08, -.1, picture, 1.518, img=pic('b1')); at(m, .085, 0, bowl, 1.958, mat='terracotta', r=.07, h=.09)
    o = .03 if panel_ else 0; Q('black', .03, -.64, .64, .95, 1.68, o+.012, .006, 3); Q('screen', .002, -.632, .632, .962, 1.672, o+.0425, .0005, 1); Q('black', .03, -.3, .3, 1.1, 1.5, 0, .002)
    a, b, d = -L/2, L/2, .33; u, v = wd(wood, 0), wd(wood); Q(u, d, a, b, .54, .565, 0, .004, 3); Q(u, d, a, b, .25, .272, 0, .004, 3); g = L*.17; [Q(v, d, x-.011, x+.011, .272, .54, 0, .002) for x in (a+.011, -g, g, b-.011)]; Q(u, .012, a, b, .26, .55, 0, .001)
    for x0, x1, k in ((a+.026, -g-.015, -g-.07), (g+.015, b-.026, g+.07)):
        if seed % 2: Q('lacq', .018, x0, x1, .276, .536, d-.02, .003); o = lathe('brass', [(0, .012), (.012, .011), (.014, .006), (.012, 0)], 28); o.matrix_world = Matrix.Translation((k, -d, .41)) @ Matrix.Rotation(pi/2, 4, 'X')
        else: n = int((x1-x0)/.03); w = (x1-x0)/n; [cyl(v, w*.52, w*.52, .26, x0+w*(i+.5), -d+.012, .276, 12) for i in range(n)]
    Q('ring', .012, a+.05, b-.05, .244, .249, .06, 0); y = .565; q = L/1.6; at(-.64*q, .17, 0, flute_vase, y, r=.06, h=.23, mat=cer if seed % 3 else 'ceramic'); at(-.64*q, .17, 0, branches, y, n=9, L=.42, z0=.2, seed=seed)
    at(-.38*q, .18, .05, books, y, L=[(.24, .17, .026, seed % 5, 0), (.22, .16, .02, (seed+2) % 5, .08), (.18, .13, .024, (seed+3) % 5, -.12)]); at(-.38*q, .18, .4, bowl, y+.07, mat='gold', r=.04, h=.03); at(-.04, .2, 0, candle, y, h=.12, r=.027); at(.05, .15, 0, candle, y, h=.075, r=.027)
    t = [(.075*math.cos(k), 0, .1+.075*math.sin(k)) for k in np.linspace(0, 2*pi, 65)]; at(.25*q, .17, .1, lambda: (tube('nero', t, .017, 20), box('brass', .07, .05, .02, 0, 0, 0, .002)), y); at(.47*q, .17, 0, flute_vase, y, r=.05, h=.11, mat=cer); at(.66*q, .19, -.15, picture, y, img=pic('b9' if seed % 2 else 'b4')); at(-.1, .17, .05, books, .272, L=[(.21, .15, .024, 3, 0), (.2, .15, .02, 1, .06), (.19, .14, .022, 0, -.05)]); at(.14, .17, 0, bowl, .272, mat='terracotta', r=.06, h=.07)
def behind(W, kind, wood, th):       # the wall behind the sofa
    if kind == 'mirror': 
        x = np.linspace(-W/2, W/2, 4); [box('mirror', b-a-.003, .008, 2.44, (a+b)/2, -.012, .15, .002, 1) for a, b in zip(x[:-1], x[1:])]; [box('brass', .016, .026, 2.47, s*(W/2+.008), -.013, .14, .002) for s in (-1, 1)]; [box('brass', W+.03, .026, .016, 0, -.013, h, .002) for h in (.135, 2.592)]
    elif kind == 'flute': n = int(W/.06); w = W/n; [cyl(wd(wood), w*.5, w*.5, 1.26, -W/2+w*(i+.5), -.004, .13, 16) for i in range(n)]; box(wd(wood, 0), W+.02, .05, .026, 0, -.025, 1.39, .003); box('ring', W-.06, .006, .004, 0, -.014, 1.418, 0)
    elif kind == 'three': [at((i-1)*min(.56, W/3.2), 0, 0, frame, 1.58, w=.44, h=.6, art=pic(a), aw=.24, ah=.24) for i, a in enumerate(th[:3])]
    elif kind == 'big': at(0, 0, 0, frame, 1.58, w=min(1.25, W-.4), h=min(1.0, W-.5), art=pic(th[0]), aw=0, ah=0, canvas=1)
    elif kind == 'pair': [at(s*.42, 0, 0, frame, 1.58, w=.66, h=.86, art=pic(th[(s+1)//2]), aw=.36, ah=.36) for s in (-1, 1)]
    elif kind == 'suns':      # brass rings of different size
        for x, z, r in ((-.42, 1.66, .27), (.0, 1.5, .2), (.34, 1.74, .31), (.02, 1.95, .14)):
            for q in (r, r*.72, r*.44): tube('brass', [(x+q*math.cos(t), -.018, z+q*math.sin(t)) for t in np.linspace(0, 2*pi, 73)], .006, 8)
            o = lathe('gold', [(0, .008), (r*.24, .006), (r*.25, 0)], 40); o.matrix_world = Matrix.Translation((x, -.014, z)) @ Matrix.Rotation(pi/2, 4, 'X')
def plant(h=1.35, pot='ceramic', seed=1): lathe(pot, [(0, 0), (.1, 0), (.115, .01), (.145, .16), (.15, .27), (.142, .275), (.135, .25), (0, .25)], 56); branches(13, h-.3, .25, seed); [tube('stem', [(0, 0, .24), (.02*math.cos(a), .02*math.sin(a), .5)], .006, 6) for a in (0, 2, 4)]
def chair2(seat, wood):       # slender timber frame with a padded seat and a curved back rail
    for sx in (-1, 1): tube(wood, [(sx*.2, -.2, .003), (sx*.19, -.19, .44)], [.011, .015], 12); tube(wood, [(sx*.205, .21, .003), (sx*.2, .19, .43), (sx*.205, .235, .8)], [.011, .015, .012], 12); tube(wood, [(sx*.19, -.19, .42), (sx*.2, .19, .42)], .011, 10)
    [tube(wood, [(-.19, y, .42), (.19, y, .42)], .011, 10) for y in (-.19, .19)]; sub(pad(seat, .44, .44, .07, T(0, 0, .465), .03, 11, 1.1)); n = 24; V = []
    for j, (h, k) in enumerate(((.62, 0), (.66, .4), (.74, .5), (.79, 0))):
        for i in range(n+1): a = (i/n-.5)*1.25; V.append((.34*math.sin(a), .34*math.cos(a)-.075-.02*k, h))
    o = new('bk', V, [(j*(n+1)+i, (j+1)*(n+1)+i, (j+1)*(n+1)+i+1, j*(n+1)+i+1) for j in range(3) for i in range(n)], seat); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .035; m.offset = 0; sub(o, 2)
def dine(seats, top, wood, chair, cer, lampkind, seed):       # long side along X
    w, d = {8: (1.86, .9), 6: (1.7, .82)}.get(seats, (.92, .92))
    if seats < 6: at(0, 0, 0, drum_table, r=.44, top=top, wood=wood); S = [(math.cos(a)*.5, math.sin(a)*.5, a) for a in ((.35, pi/2, pi-.35) if seats == 3 else (0, pi/2, pi, 3*pi/2))]
    else: only(('calac', 'walnut_v'), (top, wd(wood)), at, 0, 0, 0, lambda: scaled(table, w/1.86, d/.92)); S = [(x, s*(d/2+.08), None) for x in (-.565, 0, .565) for s in (-1, 1)]+([(s*(w/2+.13), 0, 'e') for s in (-1, 1)] if seats == 8 else [])
    for x, z, a in S:
        if a is None: t = 0 if z < 0 else pi; px, pz = x, math.copysign(d/2-.18, z)
        elif a == 'e': t = pi/2 if x < 0 else -pi/2; px, pz = math.copysign(w/2-.2, x), 0
        else: t = math.atan2(-math.cos(a), -math.sin(a)); px, pz = x*.27/.5, z*.27/.5
        c, kind = chair; at(x, z, t+rng.normal()*.04, (lambda: only(('lea_out', 'lea_in'), c, tub_chair)) if kind == 'tub' else (lambda: chair2(c[1], wd(wood)))); only(('aqua',), (cer,), at, px, pz, t, setting, .75, small=int(seats < 6))
    if seats >= 6 and seed % 2: [at(x, 0, .3, candle, .75, h=.1, r=.03, holder=h) for x, h in ((-.2, .1), (0, .17), (.2, .07))]
    else: at(0, 0, 0, flute_vase, .75, r=.055, h=.17, mat=cer); at(0, 0, 0, branches, .75, n=7, L=.3, z0=.14, seed=seed+3)
    pendant(lampkind, w)
def scaled(fn, sx, sy):
    old = set(bpy.data.objects); fn(); bpy.context.view_layer.update()
    for o in set(bpy.data.objects)-old: W = o.matrix_world.copy(); t = W.translation.copy(); (o.data.transform(Matrix.Diagonal((sx, sy, 1, 1)) @ W), setattr(o, 'matrix_world', Matrix())) if max(o.dimensions) > .5 else setattr(o, 'matrix_world', Matrix.Translation((t.x*(sx-1), t.y*(sy-1), 0)) @ W)
def drum_table(r, top, wood): cyl(wd(wood), .17, .17, .7, 0, 0, .02, 48); n = 32; [cyl(wd(wood), .017, .017, .68, .172*math.cos(2*pi*i/n), .172*math.sin(2*pi*i/n), .02, 12) for i in range(n)]; lathe('brass', [(0, 0), (.25, 0), (.255, .004), (.255, .014), (.2, .022), (0, .022)], 72); lathe(top, [(0, .72), (r-.014, .72), (r-.003, .726), (r, .735), (r-.003, .746), (r-.012, .75), (0, .75)], 112)
def pendant(kind, w):
    if kind == 'crystal': chandelier(0, 0); return
    if kind == 'bar':       # opal globes on a brass bar
        L = min(1.2, w*.75); box('brass', .5, .07, .02, 0, 0, 2.7, .006, 3); [tube('brass', [(x, 0, 2.7), (x, 0, 1.86)], .003, 6) for x in (-.2, .2)]; tube('brass', [(-L/2, 0, 1.86), (L/2, 0, 1.86)], .009, 12)
        for i in range(5): x = -L/2+L*i/4; z = 1.86+(.085 if i % 2 else -.085); R = .062 if i % 2 else .075; lathe('opal', [(R*math.sin(t), z+R*math.cos(t)) for t in np.linspace(0, pi, 24)], 40, x, 0); lathe('brass', [(0, 1.852), (.018, 1.852), (.018, 1.868), (0, 1.868)], 20, x, 0)
        [light(x, 0, 1.7, 9, .06) for x in (-.35, 0, .35)]
    elif kind == 'rings':       # two tilted rings of light
        for R, z, tl in ((min(.42, w*.3), 1.95, .1), (min(.28, w*.2), 2.14, -.16)):
            M_ = Matrix.Translation((0, 0, z)) @ Matrix.Rotation(tl, 4, 'X') @ Matrix.Rotation(tl*.7, 4, 'Y'); a = np.linspace(0, 2*pi, 97)
            for m, r, h in (('brass', .011, .012), ('ring', .008, -.006)): o = tube(m, [(R*math.cos(t), R*math.sin(t), h) for t in a], r, 10); o.matrix_world = M_
            for t in (0, 2.1, 4.2): p = M_ @ Vector((R*math.cos(t), R*math.sin(t), .012)); tube('steelw', [p, (0, 0, 2.7)], .0008, 4)
        lathe('brass', [(0, 2.68), (.06, 2.68), (.065, 2.685), (.065, 2.72), (0, 2.72)], 40); [light(.25*math.cos(t), .25*math.sin(t), 1.84, 9, .08) for t in (0, 2.1, 4.2)]
    else:       # three pleated linen shades
        L = min(1.1, w*.62); box('brass', .6, .08, .02, 0, 0, 2.7, .006, 3)
        for i, z in enumerate((1.82, 1.9, 1.82)):
            x = (i-1)*L/2; n = 96; r0, r1, h = .15, .085, .19; V = [((r0+(r1-r0)*t)*(1+.018*(k % 2))*math.cos(2*pi*k/n)+x, (r0+(r1-r0)*t)*(1+.018*(k % 2))*math.sin(2*pi*k/n), z+h*t) for t in (0, .5, 1) for k in range(n)]; o = new('sd', V, [(j*n+k, j*n+(k+1) % n, (j+1)*n+(k+1) % n, (j+1)*n+k) for j in range(2) for k in range(n)], 'shade'); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .0015; tube('black', [(x, 0, z+h), (x*.5, 0, 2.7)], .002, 5); lathe('bulb', [(0, z+.06), (.02, z+.075), (.026, z+.1), (.015, z+.13), (0, z+.135)], 20, x, 0); light(x, 0, z+.09, 9, .03)
# ---------------------------------------------------------------- bedroom pieces
def solid_wardrobe(kind, W, w, front, seed, D=.5, H=2.42):
    v, f = wd(w), -D/2; box(v, W, D-.03, H, 0, .015, 0, .002); dw = W/4; box('black', W-.01, .012, H-.01, 0, f+.026, .005, 0); m = F('gl', front) if front[0] == '#' else front
    for i in range(4):
        x = -W/2+dw*(i+.5); mid = i in (1, 2); z0, h = .05, H-.056
        if kind == 'flute' and mid: n = int((dw-.004)/.026); q = (dw-.004)/n; box(v, dw-.004, .014, h, x, f+.012, z0, .001); [cyl(v, q*.5, q*.5, h, x-(dw-.004)/2+q*(k+.5), f+.006, z0, 12) for k in range(n)]
        elif kind == 'mirror' and mid: box('bronze', dw-.03, .006, h-.026, x, f+.006, z0+.013, .001, 1); [box('brass', .013, .02, h, x+s*(dw/2-.0085), f+.01, z0, .001) for s in (-1, 1)]; [box('brass', dw-.004, .02, .013, x, f+.01, z, .001) for z in (z0, z0+h-.013)]
        elif kind == 'cane' and mid is False or kind == 'cane': [box(v, .05, .02, h, x+s*(dw/2-.027), f+.01, z0, .002) for s in (-1, 1)]; [box(v, dw-.104, .02, t, x, f+.01, z, .002) for z, t in ((z0, .3), (z0+h*.62, .05), (z0+h-.05, .05))]; box(cane(), dw-.1, .006, h-.3, x, f+.012, z0+.28, 0)
        else: box(m, dw-.004, .02, h, x, f+.01, z0, .002); [box(m, dw-.09, .006, a, x, f-.001, b, .002) for a, b in ((h*.6-.06, z0+.05), (h*.4-.07, z0+h*.6+.02))] if kind != 'mirror' else None
        box('gold', .012, .02, .36, x+(dw/2-.03)*(1 if i % 2 == 0 else -1), f-.014, .92, .004)
def head(kind, W, c, wood, w):       # behind the bed; W: how far it may run, w: the bed itself
    n = max(5, round(W/.2))
    if kind == 'channel': panel(W, 1.18, n, c)
    elif kind == 'tall': panel(min(W, w+.12), 1.45, round((w+.12)/.29), c, 'gold')
    elif kind == 'slat': flutes(W, 1.14, wd(wood)); [channel(c, .3985*w/1.656-.003, .44, (-.6+.4*i)*w/1.656, i, .62, .1) for i in range(4)]
    elif kind == 'grid':
        a, b = max(3, round(W/.42)), 3; [box(c, W/a-.003, .06, .4-.003, -W/2+W/a*(i+.5), -.03, .13+.4*j, .026, 6) for i in range(a) for j in range(b)]; box('brass', W+.02, .05, .01, 0, -.026, 1.332, .002); [box('brass', .01, .05, 1.21, s*(W/2+.005), -.026, .13, .002) for s in (-1, 1)]
    elif kind == 'arch':       # softly padded arch with a corded edge
        e = (w+.1)/2; H = 1.42; R = .5 if w > 1.2 else .4; P_ = [(-e, .12)]+[(-e+R-R*math.cos(t), H-R+R*math.sin(t)) for t in np.linspace(0, pi/2, 20)]+[(e-R+R*math.sin(t), H-R+R*math.cos(t)) for t in np.linspace(0, pi/2, 20)]+[(e, .12)]; k = len(P_); mid = Vector((0, .75)); V = []
        for off, y in ((0, 0), (0, -.045), (.012, -.062), (.04, -.074), (.12, -.08)): V += [(x-math.copysign(min(off, abs(x)), x), y, min(z, H-off) if z > .2 else z) for x, z in P_]
        new('ar', V, [(j*k+i, j*k+i+1, (j+1)*k+i+1, (j+1)*k+i) for j in range(4) for i in range(k-1)]+[tuple(range(4*k, 5*k))], c); tube('brass', [(x*1.004, -.05, z) for x, z in P_], .005, 8)
        [tube(c, [(x, -.0815, .5), (x, -.0815, H-.1)], .0035, 6) for x in np.linspace(-e*.6, e*.6, 5)]
    elif kind == 'cane':
        v, u = wd(wood), wd(wood, 0); H = 1.18; a = max(3, round(W/.6)); box(u, W, .04, .05, 0, -.02, .13+H-.05, .006, 3); box(u, W, .04, .3, 0, -.02, .13, .004); [box(v, .045, .04, H-.34, -W/2+.0225+(W-.045)*i/a, -.02, .42, .004) for i in range(a+1)]; box(cane(), W-.05, .008, H-.36, 0, -.016, .43, 0)
    elif kind == 'plank':       # lying boards with a lit upper edge and two hung pads
        u = wd(wood, 0); [box(u, W, .032, .273, 0, -.016, .13+.277*j, .003) for j in range(4)]; box('ring', W-.06, .006, .004, 0, -.012, 1.242, 0); [box(c, w/2-.05, .07, .42, s*(w/4), -.067, .58, .03, 6) for s in (-1, 1)]; [box('le_str', .03, .078, .5, s*(w/4+q*.2), -.0665, .54, .002) for s in (-1, 1) for q in (-1, 1)] if 0 else None
    elif kind == 'rolls':       # four full rolls, one above the other
        for j in range(4): o = channel(c, .285, W, 0, j+3, -W/2, .085); o.matrix_world = T(0, 0, .28+.287*j, 0, pi/2, 0)
        [box('brass', .012, .09, 1.16, s*(W/2+.006), -.045, .13, .002) for s in (-1, 1)]
def lamp2(kind, r, h, cer):
    if kind == 'hang': tube('black', [(0, 0, 2.64-.46), (0, 0, .72)], .0025, 6); lathe('opal', [(.07*math.sin(t), .62+.07*math.cos(t)) for t in np.linspace(0, pi, 28)], 44); lathe('brass', [(0, .725), (.026, .72), (.03, .685), (0, .684)], 28); light(0, 0, .5, 4, .06); return
    lamp(r=r, h=h, body=cer, form=dict(gourd=0, stack=1, stem=2)[kind])
def fan_light(kind):
    if kind == 'globes': globes()
    elif kind == 'disc': lathe('brass', [(0, 0), (.25, 0), (.25, -.05), (.24, -.055), (.235, -.05)], 72); lathe('opal', [(.236, -.048), (.2, -.062), (0, -.066)], 72); [light(.12*math.cos(a), .12*math.sin(a), -.16, 4, .09) for a in (0, 2.1, 4.2)]
    elif kind == 'halo': [tube(m, [(.27*math.cos(t), .27*math.sin(t), z) for t in np.linspace(0, 2*pi, 97)], q, 10) for m, q, z in (('brass', .012, -.13), ('ring', .009, -.147))]; [tube('brass', [(.27*math.cos(a), .27*math.sin(a), -.12), (.04*math.cos(a), .04*math.sin(a), 0)], .003, 6) for a in (0, 2.1, 4.2)]; lathe('brass', [(0, 0), (.06, 0), (.06, -.02), (0, -.022)], 40); [light(.2*math.cos(a), .2*math.sin(a), -.24, 4, .09) for a in (0, 2.1, 4.2)]
# rugs in two colours
def rg(kind, a, b):
    def faded(X, Z, W, D): k = np.clip((fbm(X, Z, 3.2, 1)-.42)*5, 0, 1)*np.clip((fbm(X, Z, 26, 2, 3)-.3)*4, 0, 1); e = np.minimum(np.minimum(X, W-X), np.minimum(Z, D-Z)); q = ((e > .09) & (e < .115))[..., None]; return lerp(a, b, k*.85)*(1-.35*q), .002*(1-k)-.002*q[..., 0]
    def lines(X, Z, W, D): w = Z+.05*np.sin(X*3.1)+.035*np.sin(X*7.3+1)+.05*fbm(X, Z, 1.5, 6, 2); f = (w/.13) % 1; l = np.exp(-(np.minimum(f, 1-f)*.13/.007)**2); return lerp(a, b, l*.95), .003-.005*l
    def dia(X, Z, W, D): p = np.abs(((X+Z*.6)/.34) % 1-.5)*.34; q = np.abs(((X-Z*.6)/.34) % 1-.5)*.34; l = np.exp(-(np.minimum(p, q)/.008)**2)*np.clip(fbm(X, Z, 9, 2, 3)*2.2-.2, .3, 1); return lerp(a, b, l), .004-.004*l+.0015*np.sin(X*700)
    def check(X, Z, W, D): h = (np.sin(np.floor(X/.24)*127.1+np.floor(Z/.24)*311.7)*43758.5453) % 1; e = np.minimum(np.abs((X/.24) % 1-.5)-.5, np.abs((Z/.24) % 1-.5)-.5); l = np.exp(-(np.minimum(.5-np.abs((X/.24) % 1-.5), .5-np.abs((Z/.24) % 1-.5))*.24/.005)**2); return lerp(a, b, (h > .5)*(.35+.65*((h*7) % 1)))*(1-.35*l[..., None]), -.005*l+.0015*((h*3) % 1)
    def arcs(X, Z, W, D): s = .46; j = np.floor(Z/s); u = (X/s+(j % 2)*.5) % 1-.5; q = np.hypot(u*s, (Z/s-j)*s); f = (q/.058) % 1; l = np.exp(-(np.minimum(f, 1-f)*.058/.006)**2); return lerp(a, b, l*.9), .004-.005*l
    def border(X, Z, W, D): e = np.minimum(np.minimum(X, W-X), np.minimum(Z, D-Z)); q = ((e > .1) & (e < .2)).astype(float); return lerp(a, b, q)*(1+.05*np.sin(X*420)[..., None]), .001*np.sign(np.sin(Z*700))
    return rug_weave if kind == 'weave' else dict(faded=faded, lines=lines, dia=dia, check=check, arcs=arcs, border=border)[kind]
def rug_at(R, c, hx, hz, fn, keep=.05): a = [min(h, R.ray(c, n)-keep) for h, n in ((hx, (-1, 0)), (hx, (1, 0)), (hz, (0, -1)), (hz, (0, 1)))]; rug(c[0]-a[0], c[0]+a[1], c[1]-a[2], c[1]+a[3], fn)
# ---------------------------------------------------------------- schemes. LIV: wall, feature wall, sofa, form, cushions, throw, tv wall, wood, stone, coffee, behind the sofa, art, chairs, pendant, rug, drape, ceramics
LIV = {
 'A05': dict(wall=('#cfc6b6', '#d9d1c3'), sofa=('ve', '#5f6b52'), form=1, cu=('#d8cbb2', '#a5673f', '#c9a86a'), th=('#8f4d33', '#b27b58'), tv='flute', wood='teak', stone='traver', cof='drum', wallkind='three', art=('b1', 'b9', 'b6', 'a8'), chair=('le', '#b8875c', '#8a5a3a'), lampk='shades', rug=('dia', '#ddd3c0', '#7a6a52'), dr='#b39a78', cer='#9c5b3c'),
 'A06': dict(wall=('#c3c8c9', '#cfd4d4'), sofa=('up', '#c9ccca'), form=0, cu=('#e8e5dc', '#35506b', '#8fa7b8'), th=('#35506b', '#8fa3b4'), tv='niche', wood='smoke', stone='statuario', cof='slab', wallkind='big', art=('a10', 'b2', 'a4', 'a16'), chair=('ve', '#54687a', '#6b8093'), lampk='rings', rug=('faded', '#d5d6d3', '#6f8296'), dr='#8e979d', cer='#4f6f8c'),
 'A01': dict(wall=('#d6cbbd', '#e0d6c9'), sofa=('bc', '#e2dacb'), form=2, cu=('#efe8da', '#c4785a', '#e0b9a0'), th=('#b8674b', '#d9a287'), tv='plank', wood='oak', stone='rosa', cof='slab', wallkind='suns', art=('b8', 'a9', 'b4', 'a0'), chair=('bc', '#d9cdb8', '#d9cdb8', 'frame'), lampk='bar', rug=('arcs', '#e3dac9', '#b98a70'), dr='#c9b59b', cer='#c4785a'),
 'A02': dict(wall=('#bfc4b6', '#cbcfc2'), sofa=('le', '#8a5d3b'), form=0, cu=('#e4dcc8', '#4a5a3c', '#c2a15c'), th=('#4a5a3c', '#8a9672'), tv='stone', wood='walnut', stone='verde', cof='nest', wallkind='pair', art=('a2', 'a14', 'b6', 'a20'), chair=('ve', '#3f5240', '#566b55'), lampk='bar', rug=('border', '#cfc6b0', '#5c6a4c'), dr='#8c8c72', cer='#5f7a55'),
 'A03': dict(wall=('#d3cdc4', '#ddd8d0'), sofa=('up', '#b9a48a'), form=0, cu=('#ece6da', '#2f3b44', '#b5894f'), th=('#3d4a52', '#8b9499'), tv='stone', wood='oak', stone='grey', cof='drum', wallkind='big', art=('a7', 'b0', 'a13', 'b5'), chair=('up', '#b9a48a', '#b9a48a'), lampk='bar', rug=('lines', '#d9d3c8', '#5a6066'), dr='#a29888', cer='#2f3b44'),
 'A04': dict(wall=('#d8c9c0', '#e2d5cd'), sofa=('ve', '#8b4a4d'), form=1, cu=('#e7d6cb', '#5a2f35', '#c9a06a'), th=('#5a2f35', '#a5766e'), tv='niche', wood='ebony', stone='rosa', cof='nest', wallkind='three', art=('a3', 'a15', 'a21', 'b7'), chair=('ve', '#8b4a4d', '#8b4a4d'), lampk='bar', rug=('faded', '#dccfc4', '#8b5a58'), dr='#a58a80', cer='#8b4a4d'),
 'A08': dict(wall=('#c9c4ba', '#d5d0c7'), sofa=('up', '#5b6166'), form=2, cu=('#d9d4c9', '#c08a3e', '#1f2a33'), th=('#c08a3e', '#dcb878'), tv='plank', wood='walnut', stone='nero', cof='slab', wallkind='mirror', art=('a5', 'a11', 'b3', 'a17'), chair=('le', '#33302d', '#6b4a30'), lampk='shades', rug=('check', '#cdc7ba', '#6d6a64'), dr='#8a8379', cer='#c08a3e'),
 'A09': dict(wall=('#c8d0cc', '#d4dbd7'), sofa=('bc', '#d9dcd4'), form=0, cu=('#eef0ea', '#2c6166', '#8bb3ad'), th=('#2c6166', '#86aaa6'), tv='flute', wood='ash', stone='calacatta', cof='drum', wallkind='pair', art=('a4', 'a16', 'b8', 'a22'), chair=('bc', '#dfe0d8', '#dfe0d8', 'frame'), lampk='rings', rug=('arcs', '#dfe0d8', '#6f9691'), dr='#9fadA6'.lower(), cer='#2c6166'),
 'B01': dict(wall=('#d9cfbd', '#e3dacb'), sofa=('ve', '#b98a3e'), form=1, cu=('#f0e7d3', '#2b3a55', '#d9b36a'), th=('#2b3a55', '#6d7d99'), tv='stone', wood='walnut', stone='nero', cof='nest', wallkind='big', art=('a6', 'a12', 'b3', 'a0'), chair=('ve', '#2b3a55', '#3c4d6c'), lampk='crystal', rug=('dia', '#e0d6c2', '#2b3a55'), dr='#a99a7c', cer='#2b3a55'),
 'B02': dict(wall=('#cdbfb4', '#d8ccc2'), sofa=('up', '#a58f7f'), form=0, cu=('#ebe1d6', '#7b5a4a', '#c8a18a'), th=('#7b5a4a', '#b3917e'), tv='niche', wood='oak', stone='beige', cof='slab', wallkind='flute', art=('b2', 'b7', 'a1', 'b5'), chair=('le', '#a5806a', '#a5806a'), lampk='shades', rug=('lines', '#dcd0c4', '#8b6a58'), dr='#a08c7d', cer='#7b5a4a'),
 'B03': dict(wall=('#bcc6cc', '#c8d1d6'), sofa=('ve', '#3c5670'), form=2, cu=('#dfe6e8', '#c9793f', '#8aa8bb'), th=('#c9793f', '#e0ab80'), tv='plank', wood='oak', stone='calacatta', cof='drum', wallkind='suns', art=('a22', 'a10', 'b0', 'a4'), chair=('le', '#c08a5c', '#c08a5c', 'frame'), lampk='bar', rug=('faded', '#d6dadb', '#4a6580'), dr='#8296a3', cer='#c9793f'),
 'B04': dict(wall=('#cfcabd', '#dad5c9'), sofa=('le', '#c8b8a0'), form=2, cu=('#f0eadd', '#6f7f5f', '#a9b48f'), th=('#6f7f5f', '#a9b48f'), tv='stone', wood='ash', stone='beige', cof='drum', wallkind='flute', art=('b6', 'a8', 'a14', 'b1'), chair=('up', '#8f9c80', '#8f9c80'), lampk='rings', rug=('check', '#ddd6c6', '#9aa587'), dr='#a8a48c', cer='#6f7f5f'),
 'B05': dict(wall=('#c9bfb2', '#d5ccc0'), sofa=('ve', '#2f5a55'), form=1, cu=('#e9dfcd', '#b5533a', '#cfa75e'), th=('#b5533a', '#d99578'), tv='niche', wood='walnut', stone='verde', cof='nest', wallkind='mirror', art=('a11', 'a17', 'a23', 'b9'), chair=('ve', '#b5533a', '#c46a50'), lampk='crystal', rug=('dia', '#d9cfbd', '#2f5a55'), dr='#9c8c74', cer='#b5533a'),
 'B06': dict(wall=('#d7d2c6', '#e1ddd2'), sofa=('bc', '#cfc3ae'), form=2, cu=('#f0eadd', '#9a8f3e', '#d8cf9a'), th=('#8d8a4a', '#c5c08c'), tv='plank', wood='ash', stone='traver', cof='slab', wallkind='pair', art=('b8', 'b9', 'a14', 'a20'), chair=('up', '#cfc3ae', '#cfc3ae'), lampk='bar', rug=('arcs', '#e2dac8', '#a59a5e'), dr='#b8ab8c', cer='#8d8a4a'),
 'B07': dict(wall=('#c4bfc4', '#d0ccd0'), sofa=('ve', '#6d5f7a'), form=1, cu=('#e4dfe4', '#3a3346', '#b9a5c0'), th=('#4b4159', '#9b8dab'), tv='flute', wood='smoke', stone='statuario', cof='drum', wallkind='big', art=('a21', 'a1', 'b7', 'a13'), chair=('ve', '#6d5f7a', '#6d5f7a'), lampk='bar', rug=('border', '#d6d0d4', '#6d5f7a'), dr='#93899a', cer='#6d5f7a'),
 'B08': dict(wall=('#d2c4b2', '#ddd1c1'), sofa=('up', '#d8cdbb'), form=0, cu=('#f1eadd', '#1f3d3a', '#b8925a'), th=('#1f3d3a', '#668480'), tv='niche', wood='teak', stone='calacatta', cof='nest', wallkind='three', art=('a17', 'a12', 'a5', 'a23'), chair=('le', '#d3c3ab', '#a07a52'), lampk='shades', rug=('weave', '#ddd3c2', '#1f3d3a'), dr='#a8947a', cer='#1f3d3a'),
 'B09': dict(wall=('#c0c3bd', '#cccfc9'), sofa=('up', '#8d9189'), form=1, cu=('#e6e6df', '#a34f34', '#d9b48a'), th=('#a34f34', '#cc8c70'), tv='flute', wood='oak', stone='grey', cof='slab', wallkind='mirror', art=('a0', 'a18', 'b1', 'a6'), chair=('bc', '#e0dccf', '#e0dccf', 'frame'), lampk='rings', rug=('lines', '#d3d3cb', '#6d5148'), dr='#93958a', cer='#a34f34')}
# BED: wall, feature behind the bed, headboard + its cloth, cover, throw, cushions, wood, wardrobe + front, lamp, rug, drape, ceiling light, ceramics
Bd = lambda wall, feat, h, hc, cov, th, cu, wood, wr, front, lampk, rug, dr, ceil, cer: dict(wall=wall, feat=feat, head=h, hc=hc, cov=cov, th=th, cu=cu, wood=wood, wr=wr, front=front, lamp=lampk, rug=rug, dr=dr, ceil=ceil, cer=cer)
BED = {
 'A05:2': Bd(('#d3c7b6', '#ddd2c3'), 'paper:p_palm', 'cane', ('cu', '#d8cbb2'), ('qd', '#ded6c4'), ('#6f7f5f', '#a9b48f'), ('#8f9c80', '#e4dcc8', '#a5673f'), 'teak', 'cane', 'teak', 'gourd', ('dia', '#ddd3c0', '#7f8a6e'), '#b39a78', 'globes', '#6f7f5f'),
 'A05:3': Bd(('#cdbdb0', '#d8cabf'), 'pl:#b98f78', 'arch', ('ve', '#a5673f'), ('qz', '#d9c3b0'), ('#8f4d33', '#b27b58'), ('#c98f70', '#ecdfd0', '#8f4d33'), 'walnut', 'flute', '#d9cbb8', 'stack', ('arcs', '#e0d2c2', '#b27b58'), '#b09480', 'disc', '#a5673f'),
 'A06:2': Bd(('#b9c2c9', '#c6ced4'), 'paper:p_navy', 'channel', ('ve', '#35506b'), ('qd', '#dfe2e2'), ('#35506b', '#8fa3b4'), ('#8fa7b8', '#e8e5dc', '#c2a15c'), 'smoke', 'mirror', '#c9ced1', 'hang', ('faded', '#d5d8d8', '#5f7890'), '#7f8c97', 'halo', '#4f6f8c'),
 'A06:3': Bd(('#cdcac4', '#d8d5d0'), 'wall', 'plank', ('up', '#8a8f91'), ('qx', '#5b6a75'), ('#c9ccca', '#eceae4'), ('#c9ccca', '#8a8f91', '#d9a45c'), 'oak', 'glass', '', 'stem', ('check', '#d4d2cb', '#7f8c94'), '#9a9c9a', 'globes', '#8a8f91'),
 'A01:2': Bd(('#dccfc4', '#e6dbd1'), 'bloom:#e2c9bd', 'rolls', ('ve', '#c08a7a'), ('qz', '#ead9cc'), ('#b8674b', '#d9a287'), ('#d9a99a', '#f0e6da', '#b8674b'), 'oak', 'glass', '', 'gourd', ('faded', '#e6dace', '#c9998a'), '#cbb3a2', 'globes', '#c4785a'),
 'A01:3': Bd(('#d9d3c4', '#e3ded1'), 'paper:p_diamond', 'slat', ('up', '#d8cbb2'), ('qd', '#e9e4d6'), ('#a08a68', '#cdb995'), ('#cdb995', '#efe9db', '#7d8a63'), 'ash', 'flute', '#e6dfd0', 'hang', ('lines', '#e3dccb', '#a08a68'), '#c4b494', 'disc', '#a08a68'),
 'A02:2': Bd(('#b7c0ae', '#c4ccbb'), 'paper:p_leaf', 'tall', ('ve', '#3f5240'), ('qx', '#3b4f3c'), ('#c2a15c', '#dcc48c'), ('#8f9c80', '#e4dcc8', '#c2a15c'), 'walnut', 'glass', '', 'stem', ('border', '#cfc9b2', '#4a5a3c'), '#878b6e', 'halo', '#5f7a55'),
 'A02:3': Bd(('#cfc5b2', '#dad1c0'), 'pl:#a8a07c', 'grid', ('le', '#9a6a42'), ('qd', '#d9cfb8'), ('#4a5a3c', '#8a9672'), ('#a5673f', '#e4dcc8', '#4a5a3c'), 'teak', 'mirror', '#cfc5b2', 'stack', ('weave', '#d3c8b0', '#7a6a48'), '#a1977a', 'globes', '#9a6a42'),
 'A03:2': Bd(('#cbc8c2', '#d6d3ce'), 'paper:p_block', 'channel', ('up', '#6a7076'), ('qz', '#cfcdc6'), ('#3d4a52', '#8b9499'), ('#8b9499', '#eceae4', '#b5894f'), 'walnut', 'mirror', '#d3cfc7', 'stem', ('lines', '#d6d2c9', '#5a6066'), '#97938b', 'halo', '#2f3b44'),
 'A04:2': Bd(('#d9c8c2', '#e3d4cf'), 'paper:p_blush', 'arch', ('ve', '#8b4a4d'), ('qd', '#ecdcd4'), ('#5a2f35', '#a5766e'), ('#c08a86', '#f0e4dc', '#8b4a4d'), 'ebony', 'flute', '#dccbc4', 'gourd', ('faded', '#e0d0c8', '#a86a68'), '#b1948c', 'globes', '#8b4a4d'),
 'A08:2': Bd(('#c6c0b4', '#d2ccc1'), 'pl:#8a8379', 'plank', ('le', '#5a4332'), ('qx', '#3f4850'), ('#c08a3e', '#dcb878'), ('#c08a3e', '#d9d4c9', '#5b6166'), 'walnut', 'glass', '', 'hang', ('check', '#cbc4b5', '#5b6166'), '#857d70', 'halo', '#c08a3e'),
 'A08:3': Bd(('#d8cfb8', '#e2dac6'), 'paper:p_ochre', 'cane', ('up', '#d8cfb8'), ('qz', '#e6dcc0'), ('#b5812f', '#dcb878'), ('#d9b36a', '#f1ead8', '#7d8a63'), 'oak', 'flute', '#e6dfcc', 'gourd', ('dia', '#e2d9c2', '#b5812f'), '#c2ab78', 'disc', '#c08a3e'),
 'A09:2': Bd(('#bdcbc8', '#cad6d3'), 'bloom:#c3d3cd', 'grid', ('ve', '#2c6166'), ('qd', '#e3e8e3'), ('#2c6166', '#86aaa6'), ('#8bb3ad', '#eef0ea', '#d0a66a'), 'ash', 'mirror', '#d3dbd7', 'stem', ('arcs', '#dfe3dc', '#6f9691'), '#95a8a3', 'globes', '#2c6166'),
 'A09:3': Bd(('#cfd2c8', '#dadcd3'), 'paper:p_stripe', 'rolls', ('bc', '#d9dcd4'), ('qz', '#d3dbd2'), ('#7d8f86', '#b5c2b8'), ('#a9b8ac', '#f0f0e8', '#c98f70'), 'oak', 'cane', 'oak', 'stack', ('lines', '#dcdfd5', '#7d8f86'), '#a9b0a2', 'halo', '#7d8f86'),
 'B01:2': Bd(('#cdbf9e', '#d8ccae'), 'paper:p_fan', 'tall', ('ve', '#b98a3e'), ('qx', '#2b3a55'), ('#b98a3e', '#dcb878'), ('#d9b36a', '#f0e7d3', '#2b3a55'), 'walnut', 'glass', '', 'stem', ('dia', '#e0d6c2', '#2b3a55'), '#a08f62', 'halo', '#2b3a55'),
 'B01:3': Bd(('#cfc8bd', '#dad4ca'), 'pl:#5d6880', 'slat', ('up', '#a7b0bf'), ('qd', '#e6e2d8'), ('#2b3a55', '#6d7d99'), ('#6d7d99', '#efe9dd', '#c79a4e'), 'teak', 'flute', '#d8d2c6', 'hang', ('border', '#d9d3c6', '#5d6880'), '#8c8f98', 'disc', '#2b3a55'),
 'B02:2': Bd(('#c9b8ad', '#d5c6bc'), 'wall', 'grid', ('le', '#a5806a'), ('qz', '#ddcfc4'), ('#7b5a4a', '#b3917e'), ('#c8a18a', '#ebe1d6', '#7b5a4a'), 'smoke', 'mirror', '#cbbdb2', 'gourd', ('faded', '#dbcec4', '#9b7a68'), '#a18d80', 'globes', '#7b5a4a'),
 'B02:3': Bd(('#d9cdb9', '#e3d9c8'), 'paper:p_palm', 'arch', ('bc', '#e6dcc8'), ('qd', '#e9e2d2'), ('#8d9a6e', '#bcc6a0'), ('#a9b48f', '#f1eadb', '#c8a18a'), 'ash', 'cane', 'ash', 'stack', ('arcs', '#e3d9c6', '#8d9a6e'), '#b8a88a', 'disc', '#8d9a6e'),
 'B03:2': Bd(('#b9c6cf', '#c6d2da'), 'paper:p_bluedia', 'rolls', ('ve', '#3c5670'), ('qx', '#d9e0e2'), ('#c9793f', '#e0ab80'), ('#8aa8bb', '#eef1f0', '#c9793f'), 'oak', 'glass', '', 'hang', ('faded', '#d6dcde', '#5b7b96'), '#8a9daa', 'globes', '#c9793f'),
 'B04:2': Bd(('#c4c9b6', '#d0d4c3'), 'bloom:#cdd2bd', 'channel', ('up', '#8f9c80'), ('qd', '#e6e5d6'), ('#6f7f5f', '#a9b48f'), ('#a9b48f', '#f0eadd', '#c9a06a'), 'ash', 'flute', '#dcdccc', 'gourd', ('check', '#dcd9c8', '#9aa587'), '#a3a488', 'halo', '#6f7f5f'),
 'B04:3': Bd(('#d8cdbf', '#e2d9cd'), 'pl:#c9ad90', 'plank', ('up', '#cbb79c'), ('qz', '#e6d9c6'), ('#a07a52', '#cba67c'), ('#cba67c', '#f0e8da', '#6f7f5f'), 'teak', 'glass', '', 'stem', ('dia', '#e2d8c6', '#a07a52'), '#b9a184', 'globes', '#a07a52'),
 'B05:2': Bd(('#c2b6a8', '#cec4b7'), 'paper:p_leaf', 'grid', ('ve', '#2f5a55'), ('qz', '#d8ccb8'), ('#b5533a', '#d99578'), ('#cfa75e', '#e9dfcd', '#2f5a55'), 'walnut', 'mirror', '#c9beb0', 'stem', ('faded', '#d6cbb9', '#2f5a55'), '#96866e', 'halo', '#b5533a'),
 'B05:3': Bd(('#d6c4b8', '#e0d1c6'), 'bloom:#dcc3b2', 'cane', ('up', '#d9c8b6'), ('qd', '#ecdfd2'), ('#b5533a', '#d99578'), ('#d99578', '#f1e6da', '#8c9a78'), 'oak', 'glass', '', 'gourd', ('arcs', '#e2d4c6', '#b5533a'), '#bb9f8c', 'globes', '#b5533a'),
 'B05:4': Bd(('#cad3d6', '#d6dde0'), 'paper:p_bluedia', 'arch', ('ve', '#c79a4e'), ('qx', '#35506b'), ('#c79a4e', '#e3c68e'), ('#e3c68e', '#eef0ee', '#35506b'), 'ash', 'flute', '#dfe3e2', 'hang', ('check', '#d9dddc', '#7f97a8'), '#9aa8ae', 'disc', '#c79a4e'),
 'B06:2': Bd(('#d6d0b8', '#e0dbc6'), 'pl:#b0a868', 'cane', ('bc', '#dcd3bd'), ('qz', '#e9e4d0'), ('#8d8a4a', '#c5c08c'), ('#c5c08c', '#f2eedd', '#a5673f'), 'ash', 'mirror', '#e0dac6', 'stack', ('arcs', '#e2dcc6', '#8d8a4a'), '#b8ac80', 'globes', '#8d8a4a'),
 'B07:2': Bd(('#c5bccb', '#d1c9d6'), 'bloom:#cfc3d6', 'rolls', ('ve', '#6d5f7a'), ('qd', '#e4dce6'), ('#4b4159', '#9b8dab'), ('#b9a5c0', '#efe9f0', '#4b4159'), 'smoke', 'glass', '', 'gourd', ('faded', '#dad2dc', '#7d6e8b'), '#9a8ca3', 'halo', '#6d5f7a'),
 'B08:2': Bd(('#c5cbbf', '#d1d6cb'), 'paper:p_fan', 'channel', ('up', '#c9b795'), ('qx', '#1f3d3a'), ('#b8925a', '#dcc094'), ('#b8925a', '#f1eadd', '#1f3d3a'), 'teak', 'glass', '', 'hang', ('border', '#d8d3c0', '#1f3d3a'), '#a3957a', 'globes', '#1f3d3a'),
 'B08:3': Bd(('#dbc8b6', '#e5d5c5'), 'paper:p_fan2', 'tall', ('ve', '#b8694f'), ('qd', '#efe0d2'), ('#b8694f', '#dba08a'), ('#dba08a', '#f3e8dc', '#7d8a63'), 'oak', 'flute', '#eadccd', 'gourd', ('lines', '#e6d7c6', '#b8694f'), '#c2a58c', 'disc', '#b8694f'),
 'B09:2': Bd(('#bfc0b8', '#cbccc5'), 'pl:#6f746a', 'slat', ('up', '#b9bcb2'), ('qz', '#d6d6cc'), ('#a34f34', '#cc8c70'), ('#cc8c70', '#e6e6df', '#4d5249'), 'oak', 'glass', '', 'stack', ('weave', '#d3d3cb', '#6d5148'), '#8e9086', 'halo', '#a34f34'),
 'B09:3': Bd(('#d3cabd', '#ded6ca'), 'paper:p_ochre', 'plank', ('le', '#b5814f'), ('qd', '#e6ddcd'), ('#6d5148', '#a58374'), ('#d9b48a', '#efe8da', '#a34f34'), 'walnut', 'cane', 'walnut', 'stem', ('dia', '#ddd4c4', '#a34f34'), '#ab9c86', 'globes', '#a34f34')}
def wallmat(k, base):
    if k == 'wall': return base
    a, b = k.split(':'); return paper(b) if a == 'paper' else bloom(b) if a == 'bloom' else F('pl', b)
# ---------------------------------------------------------------- rooms
def windows(R, S):
    for w in R.win:
        a, b, n = (np.array(w[k], float) for k in 'abn'); L = np.linalg.norm(b-a); m = (a+b)/2; o = np.mean(w['open'], 0) if w.get('open') else b; op = 1 if (o-m)@ex(-n) > 0 else -1; wide = .5 if L > 2.9 else .42; at(*m, rz(-n), window, L=L, op=op, wide=wide, sheer=min(1.0, L*.62-wide), drape=F('dr', S['dr']), blind=F('bl', S['wall'][1]))
def small(R, S, arts, big, many):
    """pictures, air conditioner and switches on the walls that are left"""
    V = R.free(.95, True); beds = R.all('bed'); behind_ = beds[0]['n'] if beds else None; V = [v for v in V if behind_ is None or v[2]@np.array(behind_) < .9] or V
    if V: l, c, n = V[0]; on(c, n, 0, ac, 2.18)
    for d in R.doors[:1 if R.r['t'] == 'bed' else 2]:
        p = np.array(d['h'])+np.array(d['w'])*(d['L']+.22); E = [(abs((p-a)@n), a+u*np.clip((p-a)@u, 0, l), n) for a, u, l, n in R.edges() if -.02 < (p-a)@u < l+.02]
        if E:
            k, c, n = min(E, key=lambda e: e[0])
            if k < .25 and not any(x0 < c[0]-n[0]*.05 < x1 and z0 < c[1]-n[1]*.05 < z1 for x0, z0, x1, z1 in R.used+[b for b in R.boxes(True)]): on(c, n, 0, switch, 1.12, n=3)
    for k, (l, c, n) in enumerate(R.free(.9)[:many]):
        a = arts[k % len(arts)]
        if a[0] == 'a' and l > 1.25: on(c, n, 0, frame, 1.5, w=big, h=big*.86, art=pic(a), aw=0, ah=0, canvas=1)
        elif l > 1.5: [on(c+ex(n)*s*.36, n, 0, frame, 1.52, w=.5, h=.66, art=pic(q), aw=.27, ah=.27) for s, q in ((-1, a), (1, arts[(k+1) % len(arts)]))]
        else: on(c, n, 0, frame, 1.52, w=.56, h=.72, art=pic(a), aw=.3, ah=.3)
def living(R, S, seed):
    so = sorted(R.all('sofa'), key=lambda q: -q['w']); m, q = so[:2]; n1, n2 = np.array(m['n'], float), np.array(q['n'], float); c1, c2 = np.array(m['c']), np.array(q['c']); w1, w2 = c1@n1+R.ray(c1, n1), c2@n2+R.ray(c2, n2); win = any(abs(np.array(w['n'])@n2) > .5 for w in R.win); glass_ = any(abs(np.array(w['n'])@n1) > .5 and abs(np.array(w['a'])@n1-w1) < .3 for w in R.win); dec = S['wallkind'] if not glass_ else ''
    b1 = w1-(.03 if dec != 'flute' else .06)-(.13 if glass_ else 0); b2 = min(c2@n2+q['d']/2, w2-(.155 if win else .03)); L1 = b2-(c1@n2-m['w']/2)+.06; L2 = b1-(c2@n1-q['w']/2); co = n1*b1+n2*b2; s = 1 if ex(n1)@n2 < 0 else -1
    k, c = S['sofa']; at(*co, rz(n1), sofa2, s=s, L1=L1, L2=L2, mat=F(k, c), cu=[F('cu', v) for v in S['cu']], thr=F('th', *S['th']), pipe=F('cu', S['cu'][0]), form=S['form']); mid = n1*w1+n2*(b2-L1/2)
    if dec: on(mid, n1, 0, behind, W=L1 if dec in ('mirror', 'flute') else min(L1, 1.9), kind=dec, wood=S['wood'], th=S['art']); R.mark(mid, n1, L1+.1)
    cf = R.all('coffee')[0]; cc = np.array(cf['c']); W = max(cf['w'], cf['d']); a = 0 if cf['w'] > cf['d'] else pi/2; at(*cc, a, coffee, kind=S['cof'], top=st(S['stone']), wood=wd(S['wood']), W=W, D=min(cf['w'], cf['d']), cer=F('ce', S['cer']), seed=seed); rug_at(R, cc, *((1.05, .92) if a == 0 else (.92, 1.05)), rg(*S['rug']))
    t = R.all('tvunit')[0]; n = np.array(t['n'], float); c = np.array(t['c']); d = R.ray(c, n); wl = c+n*d; e = ex(n); reach = []
    for g in (e, -e): v = R.ray(wl-n*.06, g); reach.append(v-(.17 if any(abs(np.array(w['n'])@g) > .5 and abs((np.array(w['a'])-wl)@g-v) < .3 for w in R.win) else .03))
    for D in R.doors:      # stop before a door in the same wall
        h, o = np.array(D['h'], float), np.array(D['w'], float)
        for v in (h, h+o*D['L']):
            if abs((v-wl)@n) < .3: u = (v-wl)@e; reach[0 if u > 0 else 1] = min(reach[0 if u > 0 else 1], abs(u)-.12)
    half = min(1.15, *reach); print('tv wall', round(half*2, 2), 'reach', [round(v, 2) for v in reach], flush=True); on(wl, n, 0, tvwall, W=2*half, kind=S['tv'], wood=S['wood'], top=st(S['stone']), cer=F('ce', S['cer']), L=min(1.6, 2*half-.12), seed=seed, panel_=half > .72); R.mark(wl, n, 2*half+.1)
    for D in R.all('dining'):
        c = np.array(D['c'], float); long = 0 if D['w'] >= D['d'] else pi/2; ch = S['chair']; cols = (F(ch[0], ch[1]), F(ch[0], ch[2]))
        if D['seats'] < 6: g = max(((R.ray(c, v), v) for v in ((1, 0), (-1, 0), (0, 1), (0, -1))), key=lambda v: -v[0])[1]; long = rz(-np.array(g, float))+pi; c = c+np.array(g, float)*(R.ray(c, g)-.47)
        at(*c, long, dine, seats=D['seats'], top=st(S['stone']), wood=S['wood'], chair=(cols, 'frame' if len(ch) > 3 else 'tub'), cer=F('ce', S['cer']), lampkind=S['lampk'], seed=seed); R.tables = getattr(R, 'tables', [])+[c]
    if not R.all('dining'): at(*cc, 0, fan_light, 2.71, kind=('globes', 'disc', 'halo')[seed % 3])
    for p in R.all('spot'):
        if p['as_'] == 'plant': at(*p['c'], 0, plant, h=1.5, pot=F('ce', S['cer']), seed=seed)
    windows(R, S); small(R, S, S['art'], .95, 4); base = F('sk', *S['wall']); return base, base
def bedroom(R, S, seed):
    b = R.all('bed')[0]; n = np.array(b['n'], float); c = np.array(b['c'], float); d = R.ray(c, n); wl = c+n*d; w = b['w']; e = ex(n); r = [R.ray(wl-n*.1, g)-(.17 if any(abs(np.array(q['n'])@g) > .5 and abs((np.array(q['a'])-wl)@g-R.ray(wl-n*.1, g)) < .3 for q in R.win) else .03) for g in (e, -e)]; W = max(w+.04, min(2.32, 2*min(r))); hc = F(*S['hc'])
    q = max(0, b['d']/2-(d-.085))*0; deep = .085 if S['head'] in ('arch', 'rolls', 'plank') else .065; off = .95+deep; B = wl-n*off; on(wl, n, 0, head, W=W, kind=S['head'], c=hc, wood=S['wood'], w=w); cu = [F('cu', v) for v in S['cu']]; cov = F(*S['cov']); th = F('th', *S['th'])
    at(*B, rz(n), lambda: (bed(cov, th, [cu[0], cu[1], cu[0]] if seed % 2 else [cu[0], cu[0]], [(cu[1] if seed % 2 == 0 else 'cord', -.24, .44, .31), (cu[2], .22, .42, .34)] if seed % 3 else [(cu[2], .0, .52, .3)], w=w, head=hc), bedtray() if seed % 2 and w > 1.2 else at(-.2, .1, -.3, books, ray(-.2, -.1)+.004, L=[(.25, .2, .01, seed % 5, 0), (.22, .2, .008, (seed+2) % 5, .3), (.2, .15, .012, (seed+1) % 5, -.2)]))); R.mark(wl, n, W+.1)
    for k, s in enumerate(R.all('side')):
        p = np.array(s['c'], float); sg = np.sign((p-wl)@e); lo = w/2+.035; hi = r[0 if sg > 0 else 1]-(.0 if r[0 if sg > 0 else 1] < 9 else 0); m = min(s['w'], hi-lo-.01)
        if m < .15: continue
        u = lo+m/2 if hi-lo < s['w']+.06 else abs((p-wl)@e); P0 = wl+e*sg*u-n*.23; on(P0+n*.0, n, 0, stand, w=m, d=.34, m=wd(S['wood'], 0)); at(*P0, 0, lamp2, .46, kind=S['lamp'], r=min(.165, m/2-.004), h=.48 if m > .3 else .43, cer=F('ce', S['cer']))
        if m > .3: g = P0-e*sg*(m/2-.07)-n*.1; at(*(g if S['lamp'] != 'hang' else P0-n*.05), rz(n)+.4, clock if seed % 2 else reeds, .46)
    for q in R.all('wardrobe'):
        a = np.array(q['n'], float); g = np.array(q['c'], float); D = R.ray(g, a); g = g+a*(D-.255); (at(*g, rz(a), wardrobe, W=q['w'], wd=wd(S['wood']), seed=seed) if S['wr'] == 'glass' else at(*g, rz(a), solid_wardrobe, kind=S['wr'], W=q['w'], w=S['wood'], front=S['front'] if S['front'][0] == '#' else wd(S['front']), seed=seed))
    for q in R.all('walltv'):
        a = np.array(q['n'], float); g = np.array(q['c'], float); g = g+a*R.ray(g, a); u = ex(a); av = 2*min(R.ray(g-a*.05, u), R.ray(g-a*.05, -u))-.4; gap = R.ray(B, -n)-.95; on(g, a, 0, tv, 1.0, w=min(1.12, max(.9, q['w']+.15))); R.mark(g, a, 1.5)
        if gap > 1.0: on(g, a, 0, shelf, .46, L=min(1.45, max(1.0, av)), d=.2, m=wd(S['wood'], 0), seed=seed)
    for p in R.all('spot'): p['as_'] == 'plant' and at(*p['c'], 0, plant, h=1.4, pot=F('ce', S['cer']), seed=seed+5)
    f = B-n*.45; hx, hz = (W/2+.12, .82) if abs(n[1]) > .5 else (.82, W/2+.12); rug_at(R, f, hx, hz, rg(*S['rug'])); at(*(B-n*.15), 0, fan_light, 2.71, kind=S['ceil']); windows(R, S); small(R, S, [('b0', 'b8', 'a7'), ('b9', 'b2', 'a8'), ('b4', 'b1', 'a9'), ('b6', 'b3', 'a10'), ('b7', 'b5', 'a1')][seed % 5], .7, 2); base = F('sk', *S['wall']); return base, wallmat(S['feat'], base)
if __name__ == '__main__':
    D, out, prox = sys.argv[1:4]; H = json.load(open(D+'.json')); u = os.path.basename(D)[-3:]; P.reset(); materials(); more_materials(); bronze(); MAT['steelw'] = MAT['steel']; WALL, rooms = {}, []; only_ = os.environ.get('ONLY'); names = sorted(LIV)
    for i, r in enumerate(H['meta']['rooms']):
        if r['t'] not in ('living', 'bed') or only_ and str(i) not in only_.split(','): continue
        R = Room(H, i); seed = names.index(u)*3+i; print('room', i, r['t'], flush=True); a, b = living(R, LIV[u], seed) if r['t'] == 'living' else bedroom(R, BED[f'{u}:{i}'], seed); rooms.append(i); WALL.update({f'{i}:{p}': a for p in ('caulk', 'wall')}); WALL[f'{i}:feat'] = b
        try: skirting(D, f'{i}:skirt')
        except StopIteration: pass
    finish(out, prox); json.dump(dict(rooms=rooms, wall=WALL), open(out+'.json', 'w')); print('done', flush=True)
