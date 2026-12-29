"""The three bedrooms of A07 in high detail (see hd.py): beds with quilted covers let fall by the cloth solver, lit wardrobes behind glass, lamps, rugs, curtains and the small things of a lived-in room."""
from hd import *
import hd
from PIL import Image, ImageDraw, ImageFilter
CACHE = ROOT+'/.cache/hd'; os.makedirs(CACHE, exist_ok=True)
def blossom(f, n=2048):
    """our own wallpaper: slender branches with pale flowers and small birds on misty blue; repeats every 2.4 m"""
    r = np.random.default_rng(21); k = 2; im = Image.new('RGB', (n*k, n*k), '#b4c8cc'); d = ImageDraw.Draw(im); S = n*k
    def each(P, fn):
        for ox in (-S, 0, S):
            for oy in (-S, 0, S): fn([(x+ox, y+oy) for x, y in P])
    def flower(x, y, s, a0):
        for l in range(5):
            a = a0+l*2*pi/5; c = (x+math.cos(a)*s*.62, y+math.sin(a)*s*.62); P = []
            for t in np.linspace(0, 2*pi, 22): q = s*.56*(1+.12*math.sin(t*3+l)); u, v = q*math.cos(t)*1.12, q*math.sin(t)*.82; P.append((c[0]+u*math.cos(a)-v*math.sin(a), c[1]+u*math.sin(a)+v*math.cos(a)))
            g = int(r.integers(228, 248)); each(P, lambda Q: (d.polygon(Q, fill=(g, g-6, g-14)), d.line(Q+[Q[0]], fill=(150, 142, 138), width=3)))
            for w in (-.25, 0, .25): each([(x+math.cos(a+w)*s*.2, y+math.sin(a+w)*s*.2), (x+math.cos(a+w)*s*.85, y+math.sin(a+w)*s*.85)], lambda Q: d.line(Q, fill=(178, 168, 164), width=2))
        for l in range(9): a = r.random()*7; q = s*(.12+.2*r.random()); each([(x, y), (x+math.cos(a)*q, y+math.sin(a)*q)], lambda Q: (d.line(Q, fill=(120, 84, 60), width=3), d.ellipse((Q[1][0]-5, Q[1][1]-5, Q[1][0]+5, Q[1][1]+5), fill=(196, 140, 62))))
    def leaf(x, y, a, s): P = [(x, y)]+[(x+math.cos(a)*s*t-math.sin(a)*w*s*.24*math.sin(pi*t), y+math.sin(a)*s*t+math.cos(a)*w*s*.24*math.sin(pi*t)) for w in (1, -1) for t in (np.linspace(.1, 1, 9) if w > 0 else np.linspace(1, .1, 9))]; c = [(104, 124, 112), (126, 140, 120), (88, 108, 104)][int(r.integers(3))]; each(P, lambda Q: d.polygon(Q, fill=c)); each([P[0], P[9]], lambda Q: d.line(Q, fill=(72, 88, 82), width=2))
    def branch(x, y, a, L, w, dep):
        P = [(x, y)]
        for i in range(int(L/40)):
            a += r.normal()*.16-.03*math.sin(a); x, y = x+math.cos(a)*40, y+math.sin(a)*40; P.append((x, y)); q = w*(1-i/(L/40)*.7); each(P[-2:], lambda Q: (d.line(Q, fill=(96, 78, 70), width=max(2, int(q))), d.ellipse((Q[1][0]-q/2, Q[1][1]-q/2, Q[1][0]+q/2, Q[1][1]+q/2), fill=(96, 78, 70))))
            z = r.random()
            if z < .2 and i > 2: leaf(x, y, a+r.choice((-1, 1))*(.6+r.random()*.6), 90+70*r.random())
            elif z < .38 and i > 3: fl.append((x+r.normal()*30, y+r.normal()*30, 52+38*r.random(), r.random()*6))
            elif z < .47 and dep: branch(x, y, a+r.choice((-1, 1))*(.5+.5*r.random()), L*.5, q*.6, dep-1)
    fl = []; [branch(S*x, S*y, a, S*.62, 20, 2) for x, y, a in ((.08, .98, -1.1), (.55, .9, -1.35), (.9, .5, -1.9), (.3, .45, -.5), (.75, .1, -1.2))]
    for q in fl: flower(*q)
    for x, y, s, c in ((.24, .3, 1, (168, 92, 58)), (.7, .62, -1, (62, 116, 120)), (.52, .15, 1, (190, 146, 72))):       # little birds
        X, Y = x*S, y*S; e = lambda P, f: each([(X+s*u*2.4, Y+v*2.4) for u, v in P], lambda Q: d.polygon(Q, fill=f)); e([(math.cos(t)*42, math.sin(t)*20+6*math.cos(t)) for t in np.linspace(0, 2*pi, 30)], c); e([(38+math.cos(t)*17, -12+math.sin(t)*15) for t in np.linspace(0, 2*pi, 24)], tuple(int(v*.75) for v in c)); e([(52, -14), (72, -9), (52, -7)], (60, 50, 44)); e([(-34, -2), (-96, 16), (-90, 26), (-30, 12)], tuple(int(v*.6) for v in c)); e([(12, -6), (-52, -58), (-64, -40), (-20, 8)], tuple(int(v*.65) for v in c)); e([(math.cos(t)*24+6, math.sin(t)*9+13) for t in np.linspace(0, 2*pi, 20)], (228, 208, 176)); e([(43+math.cos(t)*2.6, -15+math.sin(t)*2.6) for t in np.linspace(0, 2*pi, 10)], (20, 18, 18))
    im.resize((n, n), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.5)).save(f)
def more_materials():
    def silk(name, a, b): m = M(name); q = m.noise(900, 3, .6, squash=(.02, .02, 1)); w = m.noise(120, 3, .6, squash=(.05, .05, 1)); m.base(m.mul(m.tint(m.noise(1.2, 4), C(a), C(b)), m.mul(m.ramp(q, [(.3, (.9,)*3), (.7, (1.,)*3)]), m.ramp(w, [(.3, (.93,)*3), (.7, (1.,)*3)])))); m.set(Roughness=.62, Sheen_Weight=.2, Specular_IOR_Level=.35); m.bumps((w, .0008)); MAT[name] = m.m; m.m.use_fake_user = True
    silk('silk2', '#c6bcb5', '#d2c9c2'); silk('silk3', '#bccacc', '#c9d5d6'); silk('silk4', '#cfcdbf', '#dad8cc'); silk('ivory', '#d8d2c6', '#e2dcd1')
    globals()['silk'] = silk
    f = CACHE+'/blossom.png'; os.path.exists(f) or blossom(f); m = M('blossom'); mp = m.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1/2.4,)*3; m.l(m.pos, mp.inputs[0]); t = m.n('ShaderNodeTexImage', image=bpy.data.images.load(f), projection='BOX', interpolation='Cubic'); m.l(mp.outputs[0], t.inputs[0]); m.base(t.outputs[0]); m.set(Roughness=.7, Specular_IOR_Level=.3); m.bumps((m.noise(300, 3), .0004)); m.m.use_fake_user = True; MAT['blossom'] = m.m; t.image.pack()
    fabric('sheet', '#efebe2', .8, .2, .003, .0004, .04, 7); fabric('duvet', '#e9e3d7', .75, .25, .004, .0004, .05, 6); fabric('pil_mauve', '#b9a5a8', .5, .5, .003); fabric('pil_sand', '#c4ae90', .55, .5, .003); fabric('pil_teal', '#2c5f69', .5, .5, .003); fabric('pil_rust', '#8f5740', .55, .5, .003); fabric('pil_sage', '#8f9c80', .6, .5, .003); fabric('board', '#b7a791', .7, .5, .0015); velvet('board_v', '#9c8a80'); velvet('rose', '#a9656a'); fabric('board_s', '#a4a690', .8, .4, .0015); fabric('ottoman', '#c9bda8', .8, .4, .002); wood('oakl', '#94744f', '#a98660', 2, .32, .25); wood('oakh', '#94744f', '#a98660', 0, .32, .25)
    # knitted, corded cushion
    m = fabric('cord', '#cdbfae', .85, .6, .002); s = m.n('ShaderNodeSeparateXYZ'); m.l(m.n('ShaderNodeTexCoord').outputs['Object'], s.inputs[0]); m.bumps((m.math('PINGPONG', s.outputs[0], .006), .5))
    def uv2(m): s = m.n('ShaderNodeSeparateXYZ'); m.l(m.uv(), s.inputs[0]); return s.outputs[0], s.outputs[1]
    def quilt(name, c, kind, rough=.45, sheen=.45):
        m = M(name); u, v = uv2(m); P, mt = lambda x, a: m.math('PINGPONG', x, a), m.math; base = m.tint(m.noise(3, 4), sh(C(c), .93), sh(C(c), 1.04))
        if kind == 'zig': k = P(mt('ADD', v, P(u, .045)), .028); h = mt('POWER', mt('MULTIPLY', k, 1/.028), .5)
        elif kind == 'dia': a, b = P(mt('ADD', u, v), .055), P(mt('SUBTRACT', u, v), .055); h = mt('POWER', mt('MULTIPLY', mt('MINIMUM', a, b), 1/.055), .45)
        else:       # small stitched crosses in two threads on squares
            a, b = P(u, .09), P(v, .09); h = mt('POWER', mt('MULTIPLY', mt('MINIMUM', a, b), 1/.09), .4); fu, fv = P(mt('ADD', u, .0), .0225), P(v, .0225); arm = lambda p, q: mt('MULTIPLY', mt('LESS_THAN', p, .0018), mt('LESS_THAN', q, .0065)); x = mt('MAXIMUM', arm(fu, fv), arm(fv, fu)); wn = m.n('ShaderNodeTexWhiteNoise', noise_dimensions='2D'); cb = m.n('ShaderNodeCombineXYZ'); fl = lambda q: mt('ROUND', mt('MULTIPLY', q, 1/.045)); m.l(fl(u), cb.inputs[0]); m.l(fl(v), cb.inputs[1]); m.l(cb.outputs[0], wn.inputs[0]); th = m.ramp(wn.outputs[0], [(.0, C('#d9b24c')[:3]), (.45, C('#d9b24c')[:3]), (.46, C('#d0703c')[:3]), (.72, C('#d0703c')[:3]), (.73, C('#e6ddc8')[:3])]); mx = m.n('ShaderNodeMix', data_type='RGBA'); m.l(x, mx.inputs[0]); m.l(base, mx.inputs[6]); m.l(th, mx.inputs[7]); base = mx.outputs[2]
        m.base(m.mul(base, m.ramp(h, [(0, (.62,)*3), (.4, (1.,)*3)]))); m.set(Roughness=rough, Sheen_Weight=sheen); m.bumps((h, .009), (m.noise(12, 3), .003)); MAT[name] = m.m
    globals()['quilt'] = quilt
    quilt('q_champ', '#c9b697', 'zig', .4); quilt('q_teal', '#214c57', 'cross', .7); quilt('q_ivory', '#d9d2c1', 'dia', .6)
    def throw(name, a, b, s=.035):
        m = M(name); u, v = uv2(m); z = m.math('PINGPONG', u, s); w = m.math('PINGPONG', m.math('ADD', v, z), .0065); st = m.math('GREATER_THAN', m.math('PINGPONG', v, .2), .1); k = m.math('MULTIPLY', w, 1/.0065); mx = m.n('ShaderNodeMix', data_type='RGBA'); m.l(st, mx.inputs[0]); mx.inputs[6].default_value = C(a); mx.inputs[7].default_value = C(b); m.base(m.mul(mx.outputs[2], m.ramp(k, [(.2, (.5, .48, .5)), (.7, (1.1,)*3)]))); m.set(Roughness=.95, Sheen_Weight=.7); m.bumps((k, .003)); MAT[name] = m.m
    globals()['throw'] = throw
    throw('th_grey', '#8d8178', '#a99c90'); throw('th_mauve', '#7d454c', '#8e7391'); throw('th_rust', '#8f4d33', '#b27b58')
    m = fabric('shade', '#efe3cb', .9, .2, .0006); t = m.n('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value = C('#f3e2c2'); x = m.n('ShaderNodeMixShader'); x.inputs[0].default_value = .62; m.l(m.b.outputs[0], x.inputs[1]); m.l(t.outputs[0], x.inputs[2]); m.l(x.outputs[0], m.out.inputs['Surface'])
    m = M('smokeglass'); t = m.n('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (.90, .875, .845, 1); g = m.n('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .008; fr = m.n('ShaderNodeLayerWeight'); x = m.n('ShaderNodeMixShader'); m.l(m.math('MULTIPLY_ADD', m.math('POWER', fr.outputs[1], 5.), .8, .035), x.inputs[0]); m.l(t.outputs[0], x.inputs[1]); m.l(g.outputs[0], x.inputs[2]); m.l(x.outputs[0], m.out.inputs['Surface']); MAT['smokeglass'] = m.m
    emit('led', (1, .74, .42), 11); emit('opal', (1, .82, .6), 3.2); emit('bulb', (1, .76, .46), 16); gloss('rosewood', '#4a2016', .12, .9); gloss('gun', '#26231f', .3, .2); MAT['gun'] = MAT['gun']
    for i, c in enumerate(('#e9e4d8', '#c8b79c', '#5d6b70', '#a9a093', '#2f3440', '#d7c3b4', '#8a5a48', '#7d8a78', '#f0ece4', '#b48e5a')): fabric(f'cl{i}', c, .85, .3, .003, .0006, .06, 12)
# ---------------------------------------------------------------- pieces, all with their back to +Y
def gsheet(mat, w, d, x, y, z, nx, ny, amp, seed): o = P.sheet(mat, w, d, x, y, z, nx, ny, amp, seed); l = o.data.uv_layers.new(); [setattr(l.data[k], 'uv', ((lp.vertex_index % (nx+1))/nx*w, (lp.vertex_index//(nx+1))/ny*d)) for k, lp in enumerate(o.data.loops)]; return o
def ray(x, y): bpy.context.view_layer.update(); h = bpy.context.scene.ray_cast(bpy.context.evaluated_depsgraph_get(), (x, y, 1.6), (0, 0, -1)); return h[1].z if h[0] else 0
def bed(cover, throw, euro, small, w=1.656, d=1.9, head=None):
    hb = d/2; B = [box(head or 'board', w-.03, d-.12, .26, 0, .02, .07, .03, 4)]; [box('gun', .05, .05, .07, sx*(w/2-.12), sy*(d/2-.16), 0, .004) for sx in (-1, 1) for sy in (-1, 1)]
    mt = sub(box('sheet', w-.1, d-.16, .25, 0, -.01, .32, .07, 6), 1); top = .57; P.collide(mt); P.collide(B[0]); g = box('_', 6, 6, .02, 0, 0, -.021, 0); P.collide(g)
    q = gsheet(cover, w+.62, 1.72, 0, -d/2+.86-.26, top+.05, 84, 64, .016, 3); q = settle(q, 58, mass=.3, stiff=40, shear=16, bend=.7, air=1.5, dist=.01, q=9)
    for v in q.data.vertices: v.co.x = math.copysign(min(abs(v.co.x), w/2+.012+.03*math.tanh(max(0, abs(v.co.x)-w/2-.012)/.05)), v.co.x); v.co.y = max(v.co.y, -(d/2+.045)); v.co.z = max(v.co.z, .06)
    P.solid(q, .014); sub(q); P.collide(q, .01)
    f = gsheet('sheet', w+.5, .42, 0, d/2-.60, top+.09, 80, 18, .008, 6); f = settle(f, 46, mass=.3, stiff=40, shear=16, bend=.7, dist=.011, q=8)
    for v in f.data.vertices: v.co.x = math.copysign(min(abs(v.co.x), w/2+.03), v.co.x)
    P.solid(f, .016); sub(f); P.collide(f, .01)
    t = gsheet(throw, w+.56, .56, .02, -d/2+.42, top+.13, 84, 26, .012, 9); t = settle(t, 52, mass=.22, stiff=30, shear=9, bend=.25, dist=.012, q=8); one = w < 1.2      # a single bed carries half the cushions
    for v in t.data.vertices: v.co.x = math.copysign(min(abs(v.co.x), w/2+.06), v.co.x)
    P.solid(t, .008); sub(t); py = d/2-.36; k = 0
    for i, x in enumerate((0.,) if one else (-w/4+.02, w/4-.02)): cushion('sheet', .7, .46, .2, T(x, py-.02, top+.12, .42), 'sheet', 20+i, 1.9); cushion('sheet', .68, .45, .19, T(x*1.02, py-.12, top+.23, .85, 0, .05*(1-2*i)), 'sheet', 23+i, 1.9)
    for i, x in enumerate((.02,) if one else (-.42, .0, .42) if len(euro) > 2 else (-.31, .31)): cushion(euro[i], .5, .5, .17, T(x, py-.27, top+.26, 1.08, 0, .07*(i-1)), euro[i], 30+i, 2.)
    for i, (m, x, a, b) in enumerate([(small[0][0], -.04, *small[0][2:])] if one else small): cushion(m, a, b, .13, T(x, py-.44-.03*i, top+.16+b*.12, 1.0, 0, .1*(-1)**i), 'brass' if m == 'pil_sand' else m, 40+i, 2.)
    bpy.data.objects.remove(g)
def bedtray():
    z = ray(.2, -.12)+.004
    def f(): box('black', .38, .26, .012, 0, 0, 0, .004); [box('black', *s, .003) for s in ((.38, .012, .03, 0, .124, 0), (.38, .012, .03, 0, -.124, 0), (.012, .26, .03, .184, 0, 0), (.012, .26, .03, -.184, 0, 0))]; at(-.09, .02, 0, lathe, .012, mat='porcelain', prof=[(0, .001), (.05, .001), (.07, .012), (.068, .013), (.05, .004), (0, .004)], n=48); at(-.09, .02, 0, bowl, .016, mat='aqua', r=.04, h=.055); at(.07, -.05, 0, lathe, .012, mat='thin', prof=[(0, .001), (.03, .001), (.034, .02), (.034, .1), (.028, .13), (.03, .15)], n=40); at(.11, .06, .4, books, .012, L=[(.13, .09, .016, 3, 0)])
    at(.2, .12, .35, f, z)
def garment(m, L, x, y, h, seed):
    """a shirt or dress on its hanger, seen edge-on: sloping shoulders, sleeves, loose folds"""
    r = np.random.default_rng(seed); n, k = 40, 26; V = []; w = .175+.02*r.random(); ph = r.random(6)*6; dress = L > 1.02
    for j in range(k+1):
        t = j/k; s = w*(.93+.16*t*(1.6 if dress else .6)-.05*math.sin(pi*min(1, t*2))); th = .008+.02*min(1, t/.12)*(1+.5*t)
        for i in range(n):
            a = 2*pi*i/n; q = abs(math.sin(a)); drop = .015+.075*q**1.15*(1-t)**6; fold = min(1, t*3)*(.009*math.sin(math.sin(a)*11+ph[0]+t*1.5)+.006*math.sin(math.sin(a)*23+ph[1])); V.append((x+math.cos(a)*th+fold+.006*math.sin(t*4+ph[2]), y+math.copysign(q**.8, math.sin(a))*s, h-drop-(L-.03)*t+.008*math.sin(a*3+ph[3])*(t > .97)))
    F = [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(k) for i in range(n)]+[tuple(range(n))[::-1], tuple(range(k*n, k*n+n))]; new('g', V, F, m)
    if not dress:
        for e in (-1, 1): q = .5+.1*r.random(); tube(m, [(x+.002, y+e*(w*.86), h-.085), (x+.012*math.sin(ph[4]), y+e*(w+.018), h-.17), (x+.018*math.sin(ph[5]), y+e*(w+.022), h-.34), (x+.014, y+e*(w+.008), h-q)], [.022, .034, .03, .026], 14)
        tube(m, [(x+.016*math.cos(a), y+.045*math.sin(a), h-.012+.01*math.sin(a)) for a in np.linspace(0, 2*pi, 25)], .009, 8)
    tube('steel', [(x, y, h-.01), (x, y, h+.02), (x, y+.012, h+.034), (x, y, h+.045), (x, y-.012, h+.036)], .0016, 6)
def stack(cols, w=.27, d=.2): 
    for i, c in enumerate(cols): sub(pad(c, w, d, .042, T(0, 0, .022+i*.041, 0, 0, .04*math.sin(i*5)), .018, 11, 1.4, 12))
def bag(m='lea_in'): sub(pad(m, .27, .11, .2, T(0, 0, .1), .03, 9, .9, 10)); tube('gold', [(-.08+.16*t, 0, .19+.11*math.sin(pi*t)) for t in np.linspace(0, 1, 15)], .004, 8); box('gold', .03, .004, .02, 0, -.06, .13, .002)
def shoe(m):
    n, k = 20, 12; V = []
    for j in range(k+1):
        t = j/k; w = .026+.016*math.sin(pi*min(1, t*1.05))+.004*(t < .3); h = .055*(1-t)**.7+.022
        for i in range(n): a = 2*pi*i/n; V.append((w*math.cos(a)*(1 if t < .98 else .3), -.12+.24*t if t < .98 else .125, max(.0, h*(.5+.5*math.sin(a)))))
    new('sh', V, [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(k) for i in range(n)]+[tuple(range(n)), tuple(range(k*n, k*n+n))[::-1]], m)
def wardrobe(W=1.806, D=.5, H=2.42, wd='walnut_v', seed=0):
    r = np.random.default_rng(seed); f, b = -D/2, D/2; box(wd, W, .012, H, 0, b-.006, 0, 0); [box(wd, .02, D, H, s*(W/2-.01), 0, 0, .002) for s in (-1, 1)]; box(wd, W, D, .06, 0, 0, 0, .002); box(wd, W, D, .03, 0, 0, H-.03, .002); box(wd, .02, D-.04, H-.1, 0, .02, .06, .001); c = W/4-.005
    for s in (-1, 1):
        x0 = s*W/4; tube('gold', [(x0-W/4+.02, .02, 2.13), (x0+W/4-.02, .02, 2.13)], .01, 12); box(wd, W/2-.03, D-.05, .02, x0, .02, 2.21, .002); box(wd, W/2-.03, D-.05, .02, x0, .02, .60, .002); box(wd, W/2-.03, D-.05, .02, x0, .02, .33, .002)
        n = 9 if s < 0 else 7; X = np.linspace(x0-W/4+.07, x0+W/4-(.07 if s < 0 else .2), n); [garment(f'cl{int(r.integers(10))}', r.uniform(.78, 1.18) if s < 0 else r.uniform(.7, .95), x+r.normal()*.006, .02, 2.12, int(r.integers(999))) for x in X]
        for e in (x0-W/4+.022, x0+W/4-.022): box('led', .006, .008, H-.12, e, f+.05, .075, 0)
    at(-W/4-.2, 0, 0, stack, .62, cols=['cl0', 'cl8', 'cl1']); at(-W/4+.17, 0, 0, stack, .62, cols=['cl5', 'cl0']); at(W/4-.18, 0, .1, bag, .62); at(W/4+.2, 0, 0, stack, .62, cols=['cl2', 'cl7', 'cl9']); at(-W/4-.17, 0, 0, stack, .35, cols=['cl9', 'cl5', 'cl8']); at(-W/4+.18, 0, -.1, bag, .35, m='lea_out'); at(W/4, 0, 0, stack, .35, cols=['cl4', 'cl2'], w=.3)
    for i, x in enumerate((-.7, -.58, -.3, -.18, .2, .32, .6, .72)): at(x, .02+.0, .05*(-1)**i, shoe, .06, m=('lea_in', 'cl4', 'black', 'cl8')[i//2])
    for x, w, h, m in ((-W/4-.18, .3, .13, 'cl1'), (-W/4+.2, .28, .1, 'cl8'), (W/4-.15, .34, .12, 'lea_out'), (W/4+.23, .24, .1, 'cl2')): box(m, w, .3, h, x, .03, 2.23, .008, 3)
    dw = W/4        # four framed glass doors
    for i in range(4):
        x = -W/2+dw*(i+.5); y = f-.004; box('smokeglass', dw-.036, .005, H-.05, x, y, .03, 0); [box('gun', .02, .022, H-.01, x+s*(dw/2-.011), y, .005, .002) for s in (-1, 1)]; [box('gun', dw-.004, .022, .022, x, y, h, .002) for h in (.005, H-.027)]; box('gold', .012, .022, .3, x+(dw/2-.028)*(1 if i % 2 == 0 else -1), y-.02, .98, .004)
def light(x, y, z, e, s=.04): l = bpy.data.lights.new('b', 'POINT'); l.energy = e; l.color = (1, .74, .47); l.shadow_soft_size = s; o = bpy.data.objects.new('b', l); o.location = (x, y, z); bpy.context.collection.objects.link(o); o.lightgroup = 'lamp'; o['m'] = '_'
def lamp(r=.15, h=.42, body='ceramic', form=0):
    if form == 0: lathe(body, [(0, 0), (.05, 0), (.055, .01), (.085, .06), (.09, .1), (.07, .17), (.03, .21), (.018, .225), (0, .225)], 48)
    elif form == 1: box('nero', .1, .1, .02, 0, 0, 0, .003); [lathe(body, [(0, k), (.045-.004*i, k), (.05-.004*i, k+.025), (.045-.004*i, k+.05), (0, k+.05)], 40) for i, k in enumerate((.02, .07, .12, .17))]
    else: tube('gold', [(0, 0, .01), (0, 0, .24)], .008, 12); lathe('gold', [(0, 0), (.07, 0), (.07, .008), (.012, .014), (0, .014)], 48)
    tube('gold', [(0, 0, .22), (0, 0, h+.012)], .004, 8); z = h-.2; o = lathe('shade', [(r, z), (r*.78, z+.2)], 72); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .0015; [tube('gold', [(q*math.cos(a), q*math.sin(a), k) for a in np.linspace(0, 2*pi, 49)], .0018, 6) for q, k in ((r, z), (r*.78, z+.2))]; lathe('gold', [(0, h+.006), (.008, h+.012), (.01, h+.02), (.006, h+.03), (0, h+.032)], 20); [tube('gold', [(0, 0, h-.004), (r*.77*math.cos(a), r*.77*math.sin(a), h-.002)], .0012, 5) for a in (0, 2.1, 4.2)]; lathe('bulb', [(0, z+.05), (.018, z+.062), (.024, z+.085), (.015, z+.11), (0, z+.115)], 20); light(0, 0, z+.085, 5, .03)
def stand(w, d=.36, h=.46, m='walnut'):
    box(m, w, d, .022, 0, 0, h-.022, .005, 3); box(m, w, d, .016, 0, 0, .14, .004); [box(m, .016, d, h-.16, s*(w/2-.008), 0, .15, .002) for s in (-1, 1)]; box(m, w-.03, .01, h-.17, 0, d/2-.01, .15, 0); box('lacq', w-.038, .016, .15, 0, -d/2+.012, h-.178, .004); box('brass', min(.12, w*.4), .012, .008, 0, -d/2-.004, h-.106, .003); [box('brass', .016, .016, .14, sx*(w/2-.02), sy*(d/2-.02), 0, .002) for sx in (-1, 1) for sy in (-1, 1)]; at(0, 0, .1, books, .158, L=[(min(.2, w-.06), .15, .022, 1, 0), (min(.18, w-.07), .13, .02, 3, .1)])
def clock(): t = [(.045*math.cos(k), 0, .05+.045*math.sin(k)) for k in np.linspace(0, 2*pi, 49)]; tube('gold', t, .006, 10); o = lathe('mat', [(0, .002), (.042, .002), (.042, -.002), (0, -.002)], 40); o.matrix_world = T(0, 0, .05, pi/2); box('black', .002, .002, .03, 0, -.004, .05, 0); box('black', .02, .002, .002, .01, -.004, .05, 0)
def reeds(): lathe('amber', [(0, 0), (.026, 0), (.028, .006), (.028, .06), (.012, .072), (.011, .085)], 32); [tube('dry', [(0, 0, .01), (.035*math.cos(a), .035*math.sin(a), .21)], .0014, 5) for a in np.linspace(0, 5.6, 7)]
def picture(img='art0', w=.13, h=.17): box('brass', w, .012, h, 0, 0, 0, .002, 2, (-.16, 0, 0)); uvquad(img, w-.02, h-.02).matrix_world = T(0, -.0115, h/2, -.16)
def tv(w=1.1): h = w*.565; box('black', w, .03, h, 0, -.045, 0, .005, 3); box('screen', w-.014, .002, h-.014, 0, -.0608, .007, .0005, 1); box('black', .4, .03, .3, 0, -.015, h/2-.15, .002)
def shelf(L, d=.2, m='walnut', seed=1):        # slim floating console, rounded front, open middle
    box(m, L, d, .022, 0, -d/2, .24, .008, 4); box(m, L, d, .022, 0, -d/2, 0, .008, 4); box(m, L-.02, .01, .24, 0, -.006, .01, 0); [box(m, .016, d-.012, .22, x, -d/2, .021, .002) for x in (-L/2+.01, -L*.17, L*.17, L/2-.01)]
    for s in (-1, 1):
        n = 18; W = L/2-L*.17-.03; [cyl(m if m != 'walnut' else 'walnut_v', W/n*.52, W/n*.52, .218, s*(L*.17+.016+W*(i+.5)/n), -d+.016, .022, 12) for i in range(n)]
    box('led', L-.1, .006, .004, 0, -.03, -.006, 0); at(-L*.4, .1, 0, flute_vase, .262, r=.045, h=.19); at(-L*.4, .1, 0, branches, .262, n=7, L=.3, z0=.16, seed=seed); at(-L*.2, .1, .08, books, .262, L=[(.21, .15, .022, 1, 0), (.18, .13, .02, 4, .1)]); at(-L*.2, .1, .2, bowl, .304, mat='gold', r=.035, h=.025); at(L*.02, .1, 0, candle, .262, h=.07, r=.028, holder=.07); at(L*.11, .11, 0, candle, .262, h=.09, r=.026); at(L*.26, .1, -.15, picture, .262); at(L*.4, .1, 0, flute_vase, .262, r=.045, h=.1, mat='terracotta' if seed % 2 else 'aqua'); at(-.02, .11, .05, books, .022, L=[(.2, .14, .024, 0, 0), (.19, .13, .02, 2, .07), (.17, .12, .02, 1, -.08)])
def window(L, op, wide=.5, slim=.24, sheer=.75, blind='blind', drape='drape', top=2.66):
    """drapes left and right, a sheer beside the wide stack, a fabric blind above; op: the side (+1/-1) of the balcony door, kept free"""
    def folds(mat, a, b, y, h1, n, amp, seed):
        a, b = sorted((a, b)); nu, nv = int(n*14), 44; V = []; r = np.random.default_rng(seed); ph = r.random(8)*6
        for j in range(nv+1):
            t = j/nv; h = h1+(.012-h1)*t
            for i in range(nu+1): u = i/nu; q = 2*pi*n*(u+.018*math.sin(u*9+ph[0])+.012*math.sin(u*23+ph[1])*t); k = amp*(.72+.28*math.sin(u*13+ph[2]))*(.75+.35*t); V.append((a+(b-a)*u+.006*math.sin(q*2+t*2)+.008*t*math.sin(u*7+ph[3]), y+k*math.sin(q)+.25*k*math.sin(2*q+ph[4]+t*1.6)+.005*math.sin(t*5+u*31), h))
        return new('dr', V, [(j*(nu+1)+i, (j+1)*(nu+1)+i, (j+1)*(nu+1)+i+1, j*(nu+1)+i+1) for j in range(nv) for i in range(nu)], mat)
    e = L/2-.015; s = -op; folds(drape, s*e, s*(e-wide), -.085, top, wide*14, .026, 1); folds(drape, op*e, op*(e-slim), -.085, top, slim*14, .026, 2); folds('sheer', s*(e-wide+.03), s*(e-wide-sheer), -.05, 2.16, sheer*14, .016, 3); nu, V = 60, []
    pr = [(.0, top)]+[(.004+.002*k, 2.6-.05*k) for k in range(6)]+[q for f in range(4) for q in ((.03+.004*f, 2.30-.045*f), (.05+.004*f, 2.262-.045*f), (.03+.003*f, 2.236-.045*f), (.012, 2.25-.045*f))]+[(.02, 2.06), (.02, 2.045)]
    for d, h in pr: V += [(-e+2*e*i/nu, -(.012+d*.6+.002*noise.noise(Vector((i*.4, h*30, 1)))), h+.004*noise.noise(Vector((i*.23, h*20, 5)))-.006*math.sin(pi*((i/nu*3) % 1))*(h < 2.3)) for i in range(nu+1)]
    o = new('blind', V, [(j*(nu+1)+i, j*(nu+1)+i+1, (j+1)*(nu+1)+i+1, (j+1)*(nu+1)+i) for j in range(len(pr)-1) for i in range(nu)], blind); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .003; sub(o)
def rug(x0, x1, z0, z1, fn, g=.005):
    nx, nz = int((x1-x0)/g), int((z1-z0)/g); X, Z = np.meshgrid(np.linspace(x0, x1, nx+1), np.linspace(z0, z1, nz+1)); r = np.random.default_rng(4); col, h = fn(X-x0, Z-z0, x1-x0, z1-z0); H = .009+.0016*r.normal(size=X.shape).clip(-2, 2)+h; H *= np.clip(np.minimum(np.minimum(X-x0, x1-X), np.minimum(Z-z0, z1-Z))/.008, 0, 1)**.5; col = col*(1+.06*r.normal(size=X.shape)[..., None]); V = np.c_[X.ravel(), -Z.ravel(), H.ravel()+.001]; j, i = np.mgrid[0:nz, 0:nx]; a = (j*(nx+1)+i).ravel(); F = np.c_[a, a+nx+1, a+nx+2, a+1]; me = bpy.data.meshes.new('rug'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype('i4').ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype='i4')); me.update(calc_edges=True); c = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.c_[col.reshape(-1, 3).clip(0, 1), np.ones(len(V))].astype('f4').ravel()); o = bpy.data.objects.new('rug', me); bpy.context.collection.objects.link(o); o['m'] = 'rug'
def fbm(X, Z, s, seed, oct=5, ax=1., az=1.):
    from scipy.ndimage import zoom, map_coordinates; r = np.random.default_rng(seed); o = np.zeros_like(X); a = 1
    for k in range(oct): G = r.random((64, 64)); f = s*2**k; o += a*map_coordinates(G, [(Z*f*az) % 63, (X*f*ax) % 63], order=1); a *= .55
    return (o-o.min())/np.ptp(o)
rgb = lambda c: np.array(C(c)[:3])
def lerp(a, b, k): return rgb(a)*(1-k[..., None])+rgb(b)*k[..., None]
def rug_faded(X, Z, W, D): k = np.clip((fbm(X, Z, 3.2, 1)-.42)*5, 0, 1)*np.clip((fbm(X, Z, 26, 2, 3)-.3)*4, 0, 1); c = lerp('#d9d1c2', '#a88d62', k*.85); e = np.minimum(np.minimum(X, W-X), np.minimum(Z, D-Z)); b = ((e > .09) & (e < .115))[..., None]; return c*(1-.35*b), .002*(1-k)-.002*b[..., 0]
def rug_weave(X, Z, W, D):
    a = fbm(X, Z, 5, 3, 5, .35, 3.); b = fbm(X, Z, 5, 4, 5, 3., .35); c = lerp('#c9c3ba', '#7d8fa6', np.clip((a-.45)*5, 0, 1)); q = np.clip((b-.52)*7, 0, 1)*np.clip((a-.3)*5, 0, 1); c = c*(1-q[..., None])+rgb('#8a5f74')*q[..., None]; q = np.clip((fbm(X, Z, 4, 5, 5, 2.5, .5)-.62)*9, 0, 1)*np.clip((b-.35)*4, 0, 1); c = c*(1-q[..., None])+rgb('#c2662f')*q[..., None]; q = np.clip((fbm(X, Z, 4, 8, 5, .5, 2.5)-.62)*9, 0, 1); return c*(1-q[..., None])+rgb('#ddd6c6')*q[..., None], .0015*np.sign(np.sin(Z*900))
def rug_lines(X, Z, W, D): w = Z+.05*np.sin(X*3.1)+.035*np.sin(X*7.3+1)+.05*fbm(X, Z, 1.5, 6, 2); f = (w/.13) % 1; l = np.exp(-(np.minimum(f, 1-f)*.13/.007)**2); return lerp('#d8d3c4', '#7f8a6e', l*.95), .003-.005*l
def globes():
    lathe('brass', [(0, 0), (.13, 0), (.135, -.006), (.13, -.022), (0, -.026)], 64)
    for k, (a, r, z) in enumerate(((.3, .085, .16), (2.4, .1, .24), (4.5, .09, .2))): x, y = r*math.cos(a), r*math.sin(a); tube('brass', [(x*.7, y*.7, -.02), (x, y, -z+.05)], .004, 8); R = .055; lathe('opal', [(R*math.sin(t), -z+R*math.cos(t)-0.) for t in np.linspace(0, pi, 22)], 36, x, y); lathe('brass', [(0, -z+.056), (.02, -z+.055), (.02, -z+.045), (0, -z+.044)], 24, x, y); light(x*3, y*3, -z-.1, 4, .06)
def channel(mat, w, H, x, seed, y0=.12, dep=.062):
    """one upholstered channel: full in the middle, tight at the seams, with a few soft pulls in the cloth"""
    n, k = 18, 60; V = []; s = seed*3.7
    for j in range(k+1):
        t = j/k; e = min(1, min(t, 1-t)*H/.05)**.5
        for i in range(n+1): u = i/n*2-1; b = (1-abs(u)**2.6)**.5*e; V.append((x+u*w/2, -.012-(dep-.012)*b*(1+.05*noise.noise(Vector((u*2+s, t*7, s))))-.0015*b*noise.noise(Vector((u*9, t*26, s))), y0+t*H))
    return new('ch', V, [(j*(n+1)+i, j*(n+1)+i+1, (j+1)*(n+1)+i+1, (j+1)*(n+1)+i) for j in range(k) for i in range(n)], mat)
def panel(W, H, n, mat, trim='brass'):     # upholstered wall panel behind the bed
    for i in range(n): channel(mat, W/n-.0015, H, -W/2+W/n*(i+.5), i)
    box(trim, W+.02, .05, .012, 0, -.026, .12+H+.004, .002); [box(trim, .01, .05, H+.02, s*(W/2+.005), -.026, .12, .002) for s in (-1, 1)]
def flutes(W, H, mat='oakl'):
    n = int(W/.046); [cyl(mat, W/n*.5, W/n*.5, H, -W/2+W/n*(i+.5), -.01, .13, 20) for i in range(n)]; box('oakh', W+.03, .045, .03, 0, -.022, .13+H, .004); box('led', W-.06, .006, .004, 0, -.012, .13+H+.031, 0)
# ---------------------------------------------------------------- the rooms
def room2():        # champagne and mauve grey
    e = -pi/2; at(-15.06, 35.86, e, panel, W=2.26, H=1.2, n=11, mat='board'); at(-16.045, 35.901, e, lambda: (bed('q_champ', 'th_grey', ['pil_mauve', 'pil_sand', 'pil_mauve'], [('cord', -.3, .42, .3), ('pil_sand', .2, .46, .28)]), bedtray()), 0)
    at(-15.33, 34.845, e, stand, w=.4); at(-15.3, 34.84, 0, lamp, .46, r=.17, h=.5, body='porcelain', form=0); at(-15.44, 34.74, e+.4, clock, .46); at(-15.32, 36.865, e, stand, w=.25, d=.32); at(-15.27, 36.86, 0, lamp, .46, r=.12, h=.44, body='porcelain', form=2); at(-15.42, 36.86, 0, reeds, .46)
    at(-17.19, 33.70, 0, wardrobe, W=1.806, wd='walnut_v', seed=3); at(-18.117, 35.6, pi/2, tv, 1.0, w=1.12); at(-18.117, 35.6, pi/2, shelf, .46, L=1.5, d=.2, seed=4); at(-18.117, 34.62, pi/2, ac, 2.18)
    at(-16.589, 37.108, pi, window, L=3.05, op=1, wide=.46, sheer=.95); rug(-17.35, -15.75, 34.72, 36.98, rug_faded); at(-16.3, 35.4, 0, globes, 2.72); at(-15.06, 34.52, e, switch, 1.1, n=3); at(-14.4, 33.443, 0, frame, 1.5, w=.55, h=.7, art='art2', aw=.3, ah=.3)
def room3():        # blossom paper, teal and rose
    at(-13.73, 29.98, 0, lambda: (panel(1.72, .98, 6, 'board_v', 'gold'))); at(-13.73, 30.965, 0, lambda: (bed('q_teal', 'th_mauve', ['pil_mauve', 'pil_mauve'], [('cord', -.2, .44, .32), ('pil_teal', .24, .36, .36)], head='board_v'), at(-.35, .1, -.3, books, ray(-.35, -.1)+.004, L=[(.25, .2, .01, 0, 0), (.22, .22, .008, 2, .3), (.2, .15, .012, 1, -.2)])))
    at(-12.72, 30.18, 0, stand, w=.3, h=.48, m='walnut'); at(-12.72, 30.14, 0, lamp, .48, r=.13, h=.44, form=1, body='aqua'); at(-14.69, 30.18, 0, stand, w=.24, d=.34, h=.48, m='walnut'); at(-14.69, 30.12, 0, lamp, .48, r=.11, h=.42, form=1, body='aqua')
    at(-14.01, 33.095, pi, wardrobe, W=1.806, wd='walnut_v', seed=8); at(-14.937, 31.64, pi/2, window, L=3.3, op=-1, wide=.42, sheer=1.1, blind='ivory'); rug(-14.6, -12.45, 31.2, 32.45, rug_weave); at(-13.4, 31.7, 0, globes, 2.72)
    def arm(): old = set(bpy.data.objects); tub_chair(); [o.__setitem__('m', 'rose') for o in set(bpy.data.objects)-old if o['m'] in ('lea_out', 'lea_in')]
    at(-12.2, 30.42, .75, arm); [at(-11.871, z, -pi/2, frame, h, w=.34, h=.42, art=a, aw=.2, ah=.24) for z, h, a in ((30.28, 1.5, 'art0'), (30.72, 1.5, 'art1'))]; at(-11.871, 30.55, -pi/2, ac, 2.18); at(-11.871, 32.25, -pi/2, switch, 1.15, n=3)
def room4():        # sage and ivory, fluted oak
    e = pi/2; at(-13.606, 36.306, e, flutes, W=2.3, H=1.16); at(-13.575, 36.306, e, lambda: [channel('board_s', .3985, .44, -.8+.4*(i+.5), i, .62, .1) for i in range(4)]); at(-12.61, 36.306, e, lambda: (bed('q_ivory', 'th_rust', ['pil_sage', 'cu_cream', 'pil_sage'], [('pil_rust', .0, .5, .3)], head='board_s'), bedtray()))
    at(-13.38, 35.24, e, stand, w=.38, m='oakh'); at(-13.42, 35.24, 0, lamp, .46, r=.16, h=.46, body='terracotta', form=0); at(-13.27, 35.33, e, clock, .46); at(-13.4, 37.265, e, stand, w=.24, d=.32, m='oakh'); at(-13.42, 37.26, 0, lamp, .46, r=.115, h=.42, form=2)
    at(-12.679, 34.70, 0, wardrobe, W=1.806, wd='oakl', seed=12); at(-10.567, 36.2, -pi/2, tv, 1.0, w=1.0); at(-10.567, 36.2, -pi/2, shelf, .46, L=1.35, d=.2, m='oakh', seed=9); at(-10.567, 35.95, -pi/2, ac, 2.2); at(-12.0865, 37.504, pi, window, L=3.03, op=-1, wide=.44, sheer=.95, blind='ivory'); rug(-13.0, -11.42, 35.15, 37.2, rug_lines); at(-12.2, 36.0, 0, globes, 2.72); at(-11.0, 34.53, pi, switch, 1.15, n=2) if 0 else None
    at(-13.606, 34.99, e, switch, 1.1, n=2)
def build(D):
    more_materials(); room2(); room3(); room4(); [skirting(D, f'{r}:skirt') for r in (2, 3, 4)]
