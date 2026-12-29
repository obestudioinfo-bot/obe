"""High-detail furnishing of the A07 living and dining room for the photo tour: everything is modelled at full detail for Blender, and a light copy of the shapes goes to the live tour,
which wears the finished pictures. usage: hd.py <out.blend> <proxy prefix>
Plan coordinates: x, z as in the tour; in Blender X = x, Y = -z, Z = height."""
import bpy, bmesh, sys, os, math, json, numpy as np
sys.path[:0] = [os.path.abspath(__file__+'/..')]
import props as P, scene as SC
from props import cyl, lathe, pad, T, new, settle, pi
from mathutils import Vector, Matrix, noise
ROOT = SC.ROOT; TEX = ROOT+'/public/tex/in/'; rng = np.random.default_rng(7); C = lambda h: SC.C(h)
# ---------------------------------------------------------------- materials
class M(SC.Mat):
    def math(s, op, a, b=0., c=0.):
        n = s.n('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b, c)): (n.inputs.__getitem__(i).__setattr__('default_value', v) if isinstance(v, (int, float)) else s.l(v, n.inputs[i]))
        return n.outputs[0]
    def uv(s): return s.n('ShaderNodeTexCoord').outputs['UV']
    def tint(s, f, a, b, lo=.3, hi=.7): return s.ramp(f, [(lo, a[:3]), (hi, b[:3])])
    def base(s, c): s.l(c, s.b.inputs['Base Color']); return s
    def rough(s, f, lo, hi): s.l(s.math('MULTIPLY_ADD', f, hi-lo, lo), s.b.inputs['Roughness']); return s
    def bumps(s, *L):
        prev = None
        for h, d in L:
            x = s.n('ShaderNodeBump'); x.inputs['Strength'].default_value = 1; x.inputs['Distance'].default_value = d; s.l(h, x.inputs['Height'])
            if prev: s.l(prev, x.inputs['Normal'])
            prev = x.outputs[0]
        s.l(prev, s.b.inputs['Normal']); return s
MAT = {}; sh = lambda c, k: [min(1, v*k) for v in c[:3]]
def fabric(name, c, rough=.8, sheen=.5, crease=.0035, slub=.0006, var=.10, scale=9):
    m = M(name); c = C(c); f = m.noise(3.1, 4); w = m.noise(420, 2, .5, squash=(1, .25, 1)); m.base(m.mul(m.tint(f, sh(c, 1-var), sh(c, 1+var*.5)), m.ramp(w, [(.25, (.86,)*3), (.75, (1.0,)*3)]))); m.set(Roughness=rough, Sheen_Weight=sheen, Sheen_Roughness=.35, Specular_IOR_Level=.3)
    q = m.n('ShaderNodeTexNoise', noise_type='RIDGED_MULTIFRACTAL'); q.inputs['Scale'].default_value = scale; q.inputs['Detail'].default_value = 3; q.inputs['Distortion'].default_value = 1.2; m.l(m.pos, q.inputs['Vector']); m.bumps((q.outputs[0], crease*.35), (m.noise(scale*1.7, 3), crease), (w, slub)); MAT[name] = m.m; return m
def velvet(name, c):
    m = M(name); c = C(c); lw = m.n('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .35; patch = m.noise(6, 5, .6); k = m.math('ADD', m.math('MULTIPLY', lw.outputs[1], .55), m.math('MULTIPLY', patch, .7)); m.base(m.tint(k, sh(c, .55), sh(c, 1.5), .25, .85)); m.set(Roughness=.9, Sheen_Weight=1, Sheen_Roughness=.3); m.bumps((m.noise(10, 3), .004)); MAT[name] = m.m
def metal(name, c, r=.2): m = M(name).set(Base_Color=C(c), Metallic=1.); m.rough(m.noise(14, 5), r*.6, r*1.6); MAT[name] = m.m
def gloss(name, c, r=.25, coat=0, bump=0, sss=0):
    m = M(name).set(Base_Color=C(c), Coat_Weight=coat, Coat_Roughness=.05); m.rough(m.noise(9, 4), r*.7, r*1.4)
    if bump: m.bumps((m.noise(70, 4), bump))
    if sss: m.set(Subsurface_Weight=sss, Subsurface_Scale=.02); m.b.inputs['Subsurface Radius'].default_value = (1, .5, .25)
    MAT[name] = m.m
def leather(name, c): m = M(name); c = C(c); v = m.n('ShaderNodeTexVoronoi', feature='DISTANCE_TO_EDGE'); v.inputs['Scale'].default_value = 260; m.l(m.pos, v.inputs['Vector']); m.base(m.tint(m.noise(4, 5), sh(c, .86), sh(c, 1.05))); m.rough(m.noise(22, 4), .32, .55); m.set(Coat_Weight=.15, Coat_Roughness=.3); m.bumps((m.noise(8, 4), .003), (v.outputs[0], .0012)); MAT[name] = m.m
def wood(name, a, b, axis=1, r=.22, coat=.7):
    m = M(name); q = [14, 14, 14]; q[axis] = .9; f = m.noise(1.6, 9, .62, squash=q); g = m.noise(9, 8, .7, squash=[v*.9 for v in q]); w = m.n('ShaderNodeTexWave', wave_type='BANDS'); w.bands_direction = 'XYZ'[(axis+2) % 3]; w.inputs['Scale'].default_value = 3.2; w.inputs['Distortion'].default_value = 7; w.inputs['Detail'].default_value = 5; w.inputs['Detail Scale'].default_value = .8; mp = m.n('ShaderNodeMapping'); s = [1, 1, 1]; s[axis] = .12; mp.inputs['Scale'].default_value = s; m.l(m.pos, mp.inputs[0]); m.l(mp.outputs[0], w.inputs['Vector'])
    m.base(m.mul(m.tint(f, C(a), C(b), .32, .68), m.mul(m.ramp(w.outputs[0], [(0, (.62, .56, .52)), (.55, (1, 1, 1))]), m.ramp(g, [(.35, (.7, .68, .66)), (.6, (1, 1, 1))])))); m.rough(g, r*.8, r*1.5); m.set(Coat_Weight=coat, Coat_Roughness=.06); m.bumps((g, .0004)); MAT[name] = m.m
def stone(name, img, size, r=.1):
    m = M(name); tc = m.n('ShaderNodeMapping'); tc.inputs['Scale'].default_value = (1/size,)*3; m.l(m.pos, tc.inputs[0]); t = m.n('ShaderNodeTexImage', image=bpy.data.images.load(TEX+img+'.webp', check_existing=True), projection='BOX', projection_blend=.1, interpolation='Cubic'); m.l(tc.outputs[0], t.inputs[0]); m.base(m.mul(t.outputs[0], m.ramp(m.noise(30, 8, .7), [(.3, (.9, .9, .9)), (.6, (1, 1, 1))]))); m.rough(m.noise(3, 5), r*.5, r*1.6); MAT[name] = m.m
def glass(name, c=(1, 1, 1), r=0., ior=1.46, tint=.93):
    m = M(name); g = m.n('ShaderNodeBsdfGlass'); g.inputs['Color'].default_value = (*c, 1); g.inputs['Roughness'].default_value = r; g.inputs['IOR'].default_value = ior; t = m.n('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (*[v*tint for v in c], 1); lp = m.n('ShaderNodeLightPath'); k = m.math('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray']); x = m.n('ShaderNodeMixShader'); m.l(k, x.inputs[0]); m.l(g.outputs[0], x.inputs[1]); m.l(t.outputs[0], x.inputs[2]); m.l(x.outputs[0], m.out.inputs['Surface']); MAT[name] = m.m
def thin(name):       # blown glass seen as a skin: clear with bright edges
    m = M(name); t = m.n('ShaderNodeBsdfTransparent'); t.inputs[0].default_value = (.97, .975, .97, 1); g = m.n('ShaderNodeBsdfGlossy'); g.inputs['Roughness'].default_value = .01; fr = m.n('ShaderNodeLayerWeight'); fr.inputs[0].default_value = .22; x = m.n('ShaderNodeMixShader'); m.l(m.math('MINIMUM', m.math('MULTIPLY_ADD', fr.outputs[0], .8, .02), .75), x.inputs[0]); m.l(t.outputs[0], x.inputs[1]); m.l(g.outputs[0], x.inputs[2]); m.l(x.outputs[0], m.out.inputs['Surface']); MAT[name] = m.m
def emit(name, c, e): m = M(name); q = m.n('ShaderNodeEmission'); q.inputs[0].default_value = (*c, 1); q.inputs[1].default_value = e; m.l(q.outputs[0], m.out.inputs['Surface']); MAT[name] = m.m
def materials():
    fabric('cream', '#d9cfbd', .5, .45); fabric('cu_cream', '#e6dcc8', .42, .5, .004); fabric('cu_gold', '#ab8437', .38, .5, .004); fabric('cu_aqua', '#9fbdb6', .4, .5, .004); fabric('cu_taupe', '#9b8876', .45, .5, .004); fabric('napkin', '#eee9df', .85, .2, .003)
    fabric('blind', '#b5a999', .9, .2, .0016); velvet('vel', '#8d7570'); leather('lea_out', '#cfc3b2'); leather('lea_in', '#8d7760'); metal('brass', '#bd9b62', .24); metal('gold', '#c8a86c', .28); metal('steel', '#9a9a9a', .3); wood('walnut', '#4d3222', '#7d5539', 1); wood('walnut_v', '#4d3222', '#7d5539', 2); wood('leg', '#4b2f1f', '#6f4a31', 2, .3, .4)
    gloss('white', '#ece9e2', .3, .3); gloss('porcelain', '#f0eee8', .12, .8); gloss('aqua', '#8fc2bb', .14, .9); gloss('lacq', '#d8cfc0', .2, .8); gloss('plastic', '#eeeeea', .35); gloss('black', '#101012', .3, .3); gloss('screen', '#05060a', .05, 1); gloss('candle', '#d8c49a', .4, 0, 0, .3); gloss('wax', '#efe6d2', .5, 0, 0, .5); gloss('ceramic', '#e9e4da', .55, 0, .0015); gloss('terracotta', '#9a6349', .6, 0, .0015); gloss('soil', '#241a12', .9); gloss('mat', '#f3f1ec', .85); gloss('page', '#ebe4d4', .8)
    for i, c in enumerate(('#24413f', '#c7b89c', '#a34f34', '#2c2f3a', '#d9d2c4')): gloss(f'book{i}', c, .5, .1)
    stone('nero', 'm_nero', .9, .06); stone('calac', 'm_calacatta', 1.5, .07); glass('glass'); thin('thin'); glass('smoke', (.86, .82, .74)); glass('amber', (.95, .72, .30)); emit('warm', (1, .72, .38), 9); emit('flame', (1, .62, .22), 14)
    m = M('mirror').set(Base_Color=(.86, .87, .86, 1), Metallic=1., Roughness=.004); MAT['mirror'] = m.m
    m = M('leaf').set(Roughness=.42, Specular_IOR_Level=.5); isl = m.n('ShaderNodeNewGeometry').outputs['Random Per Island']; m.base(m.tint(isl, C('#2f4a22'), C('#6d8a3e'), 0, 1)); MAT['leaf'] = m.m; m = M('dry').set(Roughness=.95, Base_Color=C('#cbb089')); MAT['dry'] = MAT['stem'] = m.m; MAT['pot'] = MAT['ceramic']; MAT['dark'] = MAT['black']
    # crystal rods of the chandelier: clear, rippled, faintly lit from within
    m = M('crystal'); g = m.n('ShaderNodeBsdfGlass'); g.inputs['Roughness'].default_value = .06; g.inputs['IOR'].default_value = 1.5; bp = m.n('ShaderNodeBump'); bp.inputs['Distance'].default_value = .006; m.l(m.noise(38, 4), bp.inputs['Height']); m.l(bp.outputs[0], g.inputs['Normal']); e = m.n('ShaderNodeEmission'); e.inputs[0].default_value = (1, .74, .42, 1); e.inputs[1].default_value = 2.2; x = m.n('ShaderNodeMixShader'); x.inputs[0].default_value = .22; m.l(g.outputs[0], x.inputs[1]); m.l(e.outputs[0], x.inputs[2]); m.l(x.outputs[0], m.out.inputs['Surface']); MAT['crystal'] = m.m
    # wall covering: pale raw silk with long horizontal slubs
    m = M('silk'); a = m.noise(900, 3, .6, squash=(.02, .02, 1)); b = m.noise(120, 3, .6, squash=(.05, .05, 1)); m.base(m.mul(m.tint(m.noise(1.2, 4), C('#cbc0b4'), C('#d6ccc1')), m.mul(m.ramp(a, [(.3, (.9, .9, .9)), (.7, (1, 1, 1))]), m.ramp(b, [(.3, (.93, .93, .93)), (.7, (1, 1, 1))])))); m.set(Roughness=.62, Sheen_Weight=.2, Specular_IOR_Level=.35); m.bumps((b, .0008)); MAT['silk'] = m.m
    # drapes let some daylight through
    for n, c, tr, tp in (('drape', '#a99c8b', .28, 0), ('sheer', '#f4f0e6', .55, .35)):
        m = fabric(n, c, .85, .25, .001); t = m.n('ShaderNodeBsdfTranslucent'); t.inputs[0].default_value = C(c); x = m.n('ShaderNodeMixShader'); x.inputs[0].default_value = tr; m.l(m.b.outputs[0], x.inputs[1]); m.l(t.outputs[0], x.inputs[2]); o = x.outputs[0]
        if tp: q = m.n('ShaderNodeBsdfTransparent'); y = m.n('ShaderNodeMixShader'); y.inputs[0].default_value = tp; m.l(o, y.inputs[1]); m.l(q.outputs[0], y.inputs[2]); o = y.outputs[0]
        m.l(o, m.out.inputs['Surface'])
    # carved rug: colour comes with the mesh, wool grain on top
    m = M('rug'); a = m.n('ShaderNodeVertexColor', layer_name='c'); m.base(m.mul(a.outputs[0], m.ramp(m.noise(260, 4, .7), [(.25, (.6, .6, .6)), (.7, (1.08, 1.08, 1.08))]))); m.set(Roughness=1, Sheen_Weight=.6, Sheen_Roughness=.5, Specular_IOR_Level=.05); m.bumps((m.noise(240, 5, .75), .006)); MAT['rug'] = m.m
    # throw: two-tone herringbone, uv in metres
    m = M('throw'); s = m.n('ShaderNodeSeparateXYZ'); m.l(m.uv(), s.inputs[0]); u, v = s.outputs[0], s.outputs[1]; z = m.math('PINGPONG', u, .035); w = m.math('PINGPONG', m.math('ADD', v, z), .0065); st = m.math('GREATER_THAN', m.math('PINGPONG', u, .14), .07); k = m.math('MULTIPLY', w, 1/.0065); mx = m.n('ShaderNodeMix', data_type='RGBA'); m.l(st, mx.inputs[0]); mx.inputs[6].default_value = C('#7a4038'); mx.inputs[7].default_value = C('#a5766e'); m.base(m.mul(mx.outputs[2], m.ramp(k, [(.2, (.5, .48, .5)), (.7, (1.1, 1.1, 1.1))]))); m.set(Roughness=.95, Sheen_Weight=.7); m.bumps((k, .003)); MAT['throw'] = m.m
    def art(name, img, bump=0): m = M(name); t = m.n('ShaderNodeTexImage', image=bpy.data.images.load(TEX+img+'.webp', check_existing=True), interpolation='Cubic'); m.l(m.uv(), t.inputs[0]); m.base(m.mul(t.outputs[0], m.ramp(m.noise(55, 8, .8), [(.3, (.72, .7, .68)), (.65, (1.05, 1.05, 1.05))]), .8 if bump else .25)); m.set(Roughness=.45 if bump else .6); bump and m.bumps((m.noise(60, 8, .75, squash=(1, 1, .45)), bump)); MAT[name] = m.m
    globals()['art'] = art; art('art0', 'b3'); art('art1', 'b9'); art('canvas', 'a10', .004); art('art2', 'a7')
# ---------------------------------------------------------------- helpers
def tube(mat, pts, r, n=6):       # a round bar along a line, without twisting
    L = [Vector(p) for p in pts]; shut = (L[0]-L[-1]).length < 1e-6; v, f, a = [], [], None; m = len(L)
    for i, p in enumerate(L):
        t = ((L[(i+1) % (m-1)] if shut else L[min(i+1, m-1)])-(L[(i-1) % (m-1)] if shut else L[max(i-1, 0)])).normalized(); a = (a-t*a.dot(t)).normalized() if a else t.orthogonal().normalized(); b = t.cross(a); q = r[i] if isinstance(r, (list, tuple)) else r; v += [p+(a*math.cos(2*pi*k/n)+b*math.sin(2*pi*k/n))*q for k in range(n)]
    for i in range(m-1): f += [(i*n+k, i*n+(k+1) % n, (i+1)*n+(k+1) % n, (i+1)*n+k) for k in range(n)]
    if not shut and n > 5: f += [tuple(range(n))[::-1], tuple(range((m-1)*n, m*n))]
    return new('t', v, f, mat)
def box(*a, **k):       # bevelled, with truly flat faces: reflections stay straight
    o = P.box(*a, **k); m = o.modifiers.new('wn', 'WEIGHTED_NORMAL'); m.weight = 100; m.keep_sharp = True; return o
def at(x, z, rz, fn, y=0, **k):
    """builds a piece around its own origin (front to -Y) and puts it in the room"""
    old = set(bpy.data.objects); fn(**k); bpy.context.view_layer.update(); W = Matrix.Translation((x, -z, y)) @ Matrix.Rotation(rz, 4, 'Z')
    for o in set(bpy.data.objects)-old: o.matrix_world = W @ o.matrix_world
def uvquad(mat, w, h): o = new('q', [(-w/2, 0, -h/2), (w/2, 0, -h/2), (w/2, 0, h/2), (-w/2, 0, h/2)], [(0, 1, 2, 3)], mat, False); l = o.data.uv_layers.new(); [setattr(l.data[i], 'uv', c) for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; return o
def sub(o, n=1): m = o.modifiers.new('ss', 'SUBSURF'); m.levels = m.render_levels = n; return o
def cushion(mat, w, h, t, Mx, pipe, seed=0, p=2.1, cuts=30):
    """satin cushion inflated by the cloth solver, corners a little pulled in, with a corded edge"""
    n = cuts+2; bm = bmesh.new(); V = {}; r = np.random.default_rng(seed)
    for s in (1, -1):
        for i in range(n):
            for j in range(n):
                rim = i in (0, n-1) or j in (0, n-1); k = (i, j) if rim else (i, j, s)
                if k not in V: a, b = i/(n-1)*2-1, j/(n-1)*2-1; V[k] = bm.verts.new((a*w/2*(1+.012*(1-b*b)), b*h/2*(1+.012*(1-a*a)), 0 if rim else s*(.012*(1-a**4)*(1-b**4)+.003*r.normal())))
        for i in range(n-1):
            for j in range(n-1):
                q = [V[c] if c in V else V[(*c, s)] for c in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]
                try: bm.faces.new(q if s > 0 else q[::-1])
                except ValueError: pass
    bm.verts.index_update(); bm.normal_update(); rim = [V[c].index for c in [(i, 0) for i in range(n-1)]+[(n-1, j) for j in range(n-1)]+[(i, n-1) for i in range(n-1, 0, -1)]+[(0, j) for j in range(n-1, 0, -1)]]; me = bpy.data.meshes.new('cu'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('cu', me); bpy.context.collection.objects.link(o); o['m'] = mat; o.location.z = 60
    o = settle(o, 30, pressure=p, stiff=22, shear=9, bend=.3, q=8, mass=.2); z = np.array([v.co.z for v in o.data.vertices]); o.data.transform(Matrix.Diagonal((1, 1, t/max(1e-3, np.ptp(z)), 1))); L = [o.data.vertices[i].co.copy() for i in rim]; e = tube(pipe, L+[L[0]], .0042, 7); sub(o); o.matrix_world = Mx; e.matrix_world = Mx; return o
def lean(x, z, h, face, tilt=1.22, roll=0.): return Matrix.Translation((x, -z, h)) @ Matrix.Rotation(face, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'X') @ Matrix.Rotation(roll, 4, 'Z')
# ---------------------------------------------------------------- the lounge
def sofa():
    B = lambda mat, x0, x1, z0, z1, h0, h1, r=.03, s=4: box(mat, x1-x0, z1-z0, h1-h0, (x0+x1)/2, -(z0+z1)/2, h0, r, s)
    B('cream', -7.931, -7.138, 34.53, 36.598, .11, .27); B('cream', -7.15, -6.24, 35.94, 36.6, .11, .27); B('cream', -7.933, -7.73, 34.542, 36.602, .2, .74, .05, 6); B('cream', -7.75, -6.24, 36.44, 36.6, .2, .66, .05, 6); B('cream', -7.932, -7.13, 34.52, 34.67, .2, .58, .045, 6)
    for x, z in ((-7.86, 34.58), (-7.2, 34.58), (-7.2, 35.9), (-6.3, 36.0), (-6.3, 36.54), (-7.86, 36.54)): box('brass', .03, .03, .115, x, -z, 0, .003)
    for z0, z1 in ((34.675, 35.55), (35.555, 36.435)): sub(pad('cream', z1-z0-.006, .6, .17, T(-7.43, -(z0+z1)/2, .35, 0, 0, pi/2), .045, 17, .9))
    sub(pad('cream', .86, .49, .17, T(-6.68, -36.19, .35, 0, 0, pi), .045, 17, .9))
    f = pi/2; K = [('cu_cream', .50, .50, -7.62, 34.90, .66, f, 1.25, .04), ('cu_gold', .44, .44, -7.53, 35.10, .63, f+.18, 1.16, -.05), ('cu_cream', .5, .5, -7.62, 35.46, .66, f-.06, 1.24, .02), ('cu_aqua', .4, .4, -7.5, 35.62, .61, f-.2, 1.12, .06), ('cu_taupe', .5, .5, -7.6, 36.12, .66, f+.5, 1.22, -.04), ('cu_gold', .42, .42, -7.35, 36.30, .62, f+1.1, 1.18, .05), ('cu_cream', .48, .34, -6.86, 36.34, .58, pi-.05, 1.2, .02)]
    for i, (m, w, h, x, z, y, a, tl, ro) in enumerate(K): cushion(m, w, h, .17 if w > .45 else .15, lean(x, z, y, a, tl, ro), 'brass' if m == 'cu_cream' else 'cu_cream', i)
    # throw laid over the end of the day bed, falling down its front
    nu, nv, W, L = 70, 120, .42, 1.05; V, U = [], []
    for j in range(nv+1):
        s = j/nv*L
        for i in range(nu+1):
            u = (i/nu-.5)*W; fold = .010*noise.noise(Vector((u*9, s*2.2, 3.)))+.006*noise.noise(Vector((u*24, s*5, 8.))); top = .50; r = .05; a = max(0, s-top)
            if a <= 0: y, h = 36.44-s*1.0, .452+fold*.6+.004
            elif a < r*pi/2: q = a/r; y, h = 35.94-r*math.sin(q)+0., .452-r*(1-math.cos(q))+fold*.5
            else: g = a-r*pi/2; y, h = 35.885-fold*1.6-.012*math.sin(u*26+1)*min(1, g*4), .402-g
            V.append((-6.52+u*(1+.02*math.sin(s*7))+.02*(s-.5)*noise.noise(Vector((s*3, 1, 2))), -y, max(.012, h))); U.append((u, s))
    o = new('throw', V, [(j*(nu+1)+i, j*(nu+1)+i+1, (j+1)*(nu+1)+i+1, (j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)], 'throw'); l = o.data.uv_layers.new(); [setattr(l.data[k], 'uv', U[lp.vertex_index]) for k, lp in enumerate(o.data.loops)]; m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .009; m.offset = 1
    for i in range(0, nu+1, 2): p = Vector(V[nv*(nu+1)+i]); tube('throw', [p, p+Vector((.002, .003, -.02)), p+Vector((rng.normal()*.004, .002, -.045))], [.0022, .0026, .001], 5)
def book(w, d, h, i): box(f'book{i}', w, d, .003, 0, 0, 0, .001, 1); box('page', w-.008, d-.008, h-.006, .002, 0, .003, 0); box(f'book{i}', w, d, .003, 0, 0, h-.003, .001, 1); box(f'book{i}', .003, d, h, -w/2, 0, 0, .001, 1)
def books(L, y=0, a=0): 
    h = y
    for w, d, t, i, r in L: at(0, 0, a+r, book, h, w=w, d=d, h=t, i=i); h += t
def round_table(r, h):
    lathe('nero', [(0, h), (r-.012, h), (r-.004, h-.003), (r, h-.011), (r-.004, h-.02), (r-.012, h-.023), (0, h-.023)], 96); lathe('brass', [(r-.02, h-.024), (r-.02, h-.04), (r-.03, h-.04), (r-.03, h-.024)], 96)
    for k in range(3): a = k*2*pi/3+.4; tube('brass', [(math.cos(a)*(r-.035), math.sin(a)*(r-.035), h-.03), (math.cos(a)*(r*.62), math.sin(a)*(r*.62), h*.48), (math.cos(a)*(r-.02), math.sin(a)*(r-.02), .002)], .007, 10)
    tube('brass', [(math.cos(t)*r*.62, math.sin(t)*r*.62, h*.48) for t in np.linspace(0, 2*pi, 49)], .005, 8)
def tray(r): lathe('gold', [(0, .004), (r-.012, .004), (r-.004, .008), (r, .026), (r+.004, .028), (r+.004, .024), (r-.001, .004), (r-.01, 0), (0, 0)], 72)
def bowl(mat, r, h, t=.003): lathe(mat, [(0, .002), (r*.42, .002), (r*.5, .008), (r*.82, h*.45), (r, h), (r-t, h), (r*.82-t, h*.47), (r*.48, .012), (0, .009)], 56)
def candle(h, r=.03, holder=0):
    if holder: box('glass', .075, .075, .02, 0, 0, 0, .003); box('glass', .03, .03, holder-.03, 0, 0, .02, .002); box('glass', .06, .06, .012, 0, 0, holder-.011, .003)
    lathe('candle', [(0, holder+.002), (r, holder+.002), (r, holder+h-.006), (r-.004, holder+h), (r-.012, holder+h-.004), (0, holder+h-.006)], 40); tube('black', [(0, 0, holder+h-.006), (.001, 0, holder+h+.008)], .0008, 5)
def flute_vase(r, h, mat='ceramic'):
    n, m = 96, 26; V = []
    for j in range(m):
        t = j/(m-1); R = r*(.62+.75*math.sin(pi*min(1, t*.92+.1))**1.2)*(1 if t < .8 else 1-(t-.8)*1.6)
        for i in range(n): a = 2*pi*i/n; q = R+.004*math.cos(a*24+t*2.4)*(1 if .06 < t < .84 else 0); V.append((q*math.cos(a), q*math.sin(a), t*h))
    o = new('v', V, [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(m-1) for i in range(n)]+[tuple(range(n))[::-1]], mat); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .004; s.offset = -1
def branches(n, L, z0, seed):
    r = np.random.default_rng(seed); V, F = [], []
    for i in range(n):
        a = i*2.4+r.random(); s = .18+.3*r.random(); q = [Vector((math.cos(a)*s*L*t**1.4, math.sin(a)*s*L*t**1.4, z0+L*(.75+.35*r.random())*t+.01*math.sin(t*9+i))) for t in np.linspace(0, 1, 9)]; tube('stem', q, [.0026*(1-.75*k/8) for k in range(9)], 5)
        for k in range(34):
            t = .3+.7*r.random(); j = min(7, int(t*8)); p = q[j].lerp(q[j+1], t*8-j); d = Vector(r.normal(size=3)*[1, 1, .6]+[0, 0, .35]).normalized(); w = d.orthogonal().normalized(); nn = d.cross(w); l = .035+.03*r.random(); b = len(V)
            V += [p, p+d*l*.35+w*l*.2, p+d*l*.35-w*l*.2, p+d*l*.7+w*l*.17-nn*l*.05, p+d*l*.7-w*l*.17-nn*l*.05, p+d*l-nn*l*.12]; F += [(b, b+1, b+2), (b+1, b+3, b+4, b+2), (b+3, b+5, b+4)]
    new('lf', V, F, 'leaf')
def lounge():
    sofa(); at(-6.70, 35.12, 0, round_table, r=.30, h=.42); at(-6.33, 35.46, .5, round_table, r=.21, h=.34)
    at(-6.74, 35.06, 0, tray, .42, r=.13); at(-6.78, 35.02, .3, candle, .425, h=.09, r=.028); at(-6.70, 35.03, 0, bowl, .425, mat='aqua', r=.045, h=.04); at(-6.75, 35.12, 0, bowl, .425, mat='porcelain', r=.038, h=.035); at(-6.62, 35.27, .5, books, .42, L=[(.2, .15, .022, 1, 0), (.17, .12, .018, 0, .2)]); at(-6.33, 35.45, 0, bowl, .34, mat='amber', r=.09, h=.07)
    # rug: carved chevrons, hand-tufted
    x0, x1, z0, z1 = -7.4, -5.62, 34.36, 36.2; g = .0045; nx, nz = int((x1-x0)/g), int((z1-z0)/g); X, Z = np.meshgrid(np.linspace(x0, x1, nx+1), np.linspace(z0, z1, nz+1)); s = .148; u = (X-x0)/s; iu = np.floor(u); fu = u-iu; v = (Z-z0+np.where(iu % 2 == 0, fu, 1-fu)*s*.62)/.2; iv = np.floor(v); fv = v-iv; PAL = np.array([C(c)[:3] for c in ('#d8cfc2', '#c9beb2', '#b3aba4', '#8c8a89', '#cdb3a8', '#5f666b', '#dcd6cb', '#a39a92', '#c6a89c')]); hsh = (np.sin(iu*127.1+iv*311.7)*43758.5453) % 1; col = PAL[np.minimum(8, (hsh*9).astype(int))]
    e = np.minimum(np.minimum(fu, 1-fu)*s, np.minimum(fv, 1-fv)*.2*.85); r_ = np.random.default_rng(3); H = .013+.0022*r_.normal(size=X.shape).clip(-2, 2)-.007*np.exp(-(e/.005)**2)+.002*((hsh*7) % 1); H *= np.clip(np.minimum(np.minimum(X-x0, x1-X), np.minimum(Z-z0, z1-Z))/.008, 0, 1)**.5; col = col*(1-.45*np.exp(-(e/.005)**2))[..., None]*(1+.05*r_.normal(size=X.shape)[..., None])
    V = np.c_[X.ravel(), -Z.ravel(), H.ravel()+.001]; j, i = np.mgrid[0:nz, 0:nx]; a = (j*(nx+1)+i).ravel(); F = np.c_[a, a+nx+1, a+nx+2, a+1]; me = bpy.data.meshes.new('rug'); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype('f4').ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype('i4').ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 4, dtype='i4')); me.update(calc_edges=True); c = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.c_[col.reshape(-1, 3).clip(0, 1), np.ones(len(V))].astype('f4').ravel()); o = bpy.data.objects.new('rug', me); bpy.context.collection.objects.link(o); o['m'] = 'rug'
def mirror_wall():      # behind the sofa: three tall mirror panels in thin brass
    x = -7.955; z = np.linspace(34.575, 36.6, 4)
    for a, b in zip(z[:-1], z[1:]): box('mirror', .008, b-a-.003, 2.44, x+.012, -(a+b)/2, .15, .002, 1)
    for a in (z[0]-.008, z[-1]+.008): box('brass', .026, .016, 2.47, x+.013, -a, .14, .002)
    for h in (.135, 2.592): box('brass', .026, z[-1]-z[0]+.03, .016, x+.013, -(z[0]+z[-1])/2, h, .002)
def tv_wall():          # rz=-90: front to -x
    x = -4.902; Q = lambda mat, d, z0, z1, h0, h1, off=0, r=.003, s=2: box(mat, d, z1-z0, h1-h0, x-off-d/2, -(z0+z1)/2, h0, r, s)
    for k, (a, b) in enumerate(((34.5, 35.1), (35.103, 35.697), (35.7, 36.3))): Q('calac', .022, a, b, .14, 2.62)
    for a, b in ((34.24, 34.485), (36.315, 36.52)):
        n = 7; w = (b-a)/n
        for i in range(n): c = cyl('walnut_v', w*.52, w*.52, 2.48, x-.012, -(a+w*(i+.5)), .14, 20)
    for a in (34.232, 34.492, 36.308, 36.528): Q('brass', .034, a-.004, a+.004, .14, 2.62, 0, .001)
    Q('black', .03, 34.76, 36.04, .95, 1.68, .03, .006, 3); Q('screen', .002, 34.768, 36.032, .962, 1.672, .0605, .0005, 1); Q('black', .03, 35.1, 35.7, 1.1, 1.5, .0, .002)
    a, b, d = 34.6, 36.2, .34       # floating console: glossy walnut case, two cream fronts, an open shelf between them
    Q('walnut', d, a, b, .54, .565, .0, .004, 3); Q('walnut', d, a, b, .25, .272, 0, .004, 3); [Q('walnut', d, z-.011, z+.011, .272, .54, 0, .002) for z in (a+.011, 35.13, 35.67, b-.011)]; Q('walnut', .012, a, b, .26, .55, 0, .001)
    for z0, z1, kz in ((a+.026, 35.115, 35.06), (35.685, b-.026, 35.74)): Q('lacq', .018, z0, z1, .276, .536, d-.02, .003); k = lathe('brass', [(0, .012), (.012, .011), (.014, .006), (.012, 0)], 28); k.matrix_world = Matrix.Translation((x-d, -kz, .41)) @ Matrix.Rotation(-pi/2, 4, 'Y')
    Q('warm', .012, a+.05, b-.05, .244, .249, .06, 0)
    y = .565; at(-5.07, 34.74, 0, flute_vase, y, r=.062, h=.24); at(-5.07, 34.74, 0, branches, y, n=9, L=.42, z0=.2, seed=4)
    at(-5.08, 35.0, 1.5, books, y, L=[(.24, .17, .026, 0, 0), (.22, .16, .02, 4, .08), (.18, .13, .024, 2, -.12)]); at(-5.08, 35.0, .4, bowl, y+.07, mat='gold', r=.04, h=.03)
    at(-5.09, 35.36, 0, tray, y, r=.085); at(-5.12, 35.33, 0, candle, y+.004, h=.12, r=.027); at(-5.06, 35.39, 0, candle, y+.004, h=.075, r=.027)
    t = [(.075*math.cos(k), 0, .1+.075*math.sin(k)) for k in np.linspace(0, 2*pi, 65)]; at(-5.07, 35.62, 1.2, lambda: (tube('nero', t, .017, 20), box('brass', .07, .05, .02, 0, 0, 0, .002)), y)
    at(-5.07, 35.85, 0, flute_vase, y, r=.05, h=.11, mat='aqua'); at(-5.09, 36.03, -1.3, lambda: (box('brass', .13, .012, .17, 0, 0, 0, .002, 2, (-.16, 0, 0)), setattr(uvquad('art1', .11, .15), 'matrix_world', T(0, -.0115, .086, -.16))), y)
    at(-5.05, 35.28, 1.57, books, .272, L=[(.21, .15, .024, 3, 0), (.2, .15, .02, 1, .06), (.19, .14, .022, 0, -.05)]); at(-5.05, 35.54, 0, bowl, .272, mat='terracotta', r=.06, h=.07)
def ac():
    n = 20; prof = [(0, 0), (-.13, 0), (-.175, .03), (-.195, .09), (-.198, .2), (-.18, .265), (-.12, .29), (0, .29)]; o = new('ac', [(x*.86, p, q) for x in (-.5, .5) for p, q in prof], [(i, i+1, i+9, i+8) for i in range(7)]+[tuple(range(8))[::-1], tuple(range(8, 16))], 'plastic', False); b = o.modifiers.new('b', 'BEVEL'); b.width = .012; b.segments = 4
    box('black', .74, .045, .012, 0, -.15, .014, .002, 1, (-.6, 0, 0)); box('plastic', .73, .05, .005, 0, -.165, .012, .002, 1, (-.75, 0, 0)); box('steel', .05, .002, .012, .33, -.199, .16, 0)
def switch(n=4):
    box('plastic', .04+n*.024, .009, .088, 0, -.0045, -.044, .004, 3); box('plastic', .02+n*.024, .004, .062, 0, -.0105, -.031, .002, 2)
    for i in range(n): box('white', .021, .006, .044, (i-(n-1)/2)*.0245, -.0125, -.022, .002, 2, (.09*(1 if i % 3 else -1), 0, 0))
def curtains():
    def folds(mat, x0, x1, z, h0, h1, n, amp, seed, thick=0):
        nu, nv = int(n*14), 44; V = []; r = np.random.default_rng(seed); ph = r.random(8)*6
        for j in range(nv+1):
            t = j/nv; h = h1+(h0-h1)*t
            for i in range(nu+1):
                u = i/nu; a = 2*pi*n*(u+.018*math.sin(u*9+ph[0])+.012*math.sin(u*23+ph[1])*t); k = amp*(.72+.28*math.sin(u*13+ph[2]))*(.75+.35*t); V.append((x0+(x1-x0)*u+.006*math.sin(a*2+t*2)+.01*t*math.sin(u*7+ph[3]), -(z+k*math.sin(a)+.25*k*math.sin(2*a+ph[4]+t*1.6)+.006*math.sin(t*5+u*31)), h))
        o = new('dr', V, [(j*(nu+1)+i, (j+1)*(nu+1)+i, (j+1)*(nu+1)+i+1, j*(nu+1)+i+1) for j in range(nv) for i in range(nu)], mat); return o
    folds('drape', -7.93, -7.42, 36.675, .012, 2.66, 7, .028, 1); folds('drape', -5.2, -4.93, 36.675, .012, 2.66, 4, .028, 2); folds('sheer', -7.44, -6.62, 36.705, .02, 2.16, 12, .018, 3)
    # fabric blind, half drawn up in soft folds
    nu, V = 60, []; pr = [(0, 2.66)]+[(-.004-.002*k, 2.6-.05*k) for k in range(6)]+[q for f in range(4) for q in ((-.03-.008*f, 2.30-.045*f), (-.052-.008*f, 2.262-.045*f), (-.03-.006*f, 2.236-.045*f), (-.012, 2.27-.045*f-.02))]+[(-.02, 2.06), (-.02, 2.045)]
    for d, h in pr: V += [(-7.93+3.0*i/nu, -(36.735+d*.8+.0025*noise.noise(Vector((i*.4, h*30, 1)))), h+.004*noise.noise(Vector((i*.23, h*20, 5)))-.006*math.sin(pi*((i/nu*3) % 1))*(h < 2.3)) for i in range(nu+1)]
    o = new('blind', V, [(j*(nu+1)+i, (j+1)*(nu+1)+i, (j+1)*(nu+1)+i+1, j*(nu+1)+i+1) for j in range(len(pr)-1) for i in range(nu)], 'blind'); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .003; sub(o)
    tube('white', [(-7.2, -36.6, 2.6), (-7.2, -36.6, 1.3)], .0012, 5); lathe('brass', [(0, 0), (.005, .003), (.004, .02), (0, .024)], 12, -7.2, -36.6, 1.28)
# ---------------------------------------------------------------- the dining side
def tub_chair():
    nu, nv = 40, 14
    def shell(R, mat, inner):
        V = []
        for j in range(nv+1):
            t = j/nv
            for i in range(nu+1):
                a = (i/nu*2-1)*2.02; top = .44+.36*(math.cos(a*.5)**1.6)*(1-.0*t)+.06; h = .40+(top-.40)*t; r = R+(.055 if not inner else .045)*t**1.3; V.append((r*math.sin(a)*1.0, r*math.cos(a)*.98+.02*t*math.cos(a), h))
        return V
    o_, i_ = shell(.255, 0, 0), shell(.222, 0, 1); F = [(j*(nu+1)+i, j*(nu+1)+i+1, (j+1)*(nu+1)+i+1, (j+1)*(nu+1)+i) for j in range(nv) for i in range(nu)]; sub(new('so', o_, [f[::-1] for f in F], 'lea_out')); sub(new('si', i_, F, 'lea_in'))
    e = lambda L: [Vector(L[nv*(nu+1)+i]) for i in range(nu+1)]; A, B = e(o_), e(i_); rim = [(p+q)/2+Vector((0, 0, .002)) for p, q in zip(A, B)]; tube('lea_out', rim, .0185, 14)
    for s, k in ((0, 0), (1, nu)): lo = [(Vector(o_[j*(nu+1)+k])+Vector(i_[j*(nu+1)+k]))/2 for j in range(nv+1)]; tube('lea_out', lo, .0175, 12)
    lathe('lea_out', [(0, .375), (.235, .375), (.262, .39), (.268, .42), (.262, .44), (.2, .445), (0, .445)], 56); s = lathe('lea_in', [(0, .485), (.12, .487), (.19, .48), (.215, .462), (.217, .44), (.2, .43), (0, .43)], 56); tube('lea_out', [(.217*math.cos(t), .217*math.sin(t), .452) for t in np.linspace(0, 2*pi, 57)], .003, 6)
    lathe('leg', [(0, .352), (.225, .352), (.238, .358), (.238, .37), (.225, .376), (0, .376)], 48)
    for sx in (-1, 1):
        for sy in (-1, 1): tube('leg', [(sx*.165, sy*.165, .37), (sx*.205, sy*.215, .003)], [.021, .011], 14)
def cutlery(kind):
    if kind == 'knife': tube('gold', [(0, -.1, .004), (0, -.02, .005), (0, .0, .004)], [.0045, .0055, .004], 8); box('gold', .016, .115, .0016, .001, .056, .003, .0007, 1)
    else:
        tube('gold', [(0, -.1, .003), (0, -.02, .005), (0, .035, .008), (0, .05, .006)], [.0055, .0035, .003, .004], 8)
        if kind == 'fork': box('gold', .022, .022, .0018, 0, .058, .005, .001, 1); [tube('gold', [(x, .066, .006), (x, .09, .0045), (x, .112, .008)], [.0018, .0017, .0009], 6) for x in (-.0085, -.0028, .0028, .0085)]
        else: o = lathe('gold', [(0, 0), (.012, .001), (.019, .006), (.018, .0066), (.011, .0025), (0, .0015)], 24); o.data.transform(Matrix.Diagonal((1, 1.45, 1, 1))); o.matrix_world = Matrix.Translation((0, .077, .003))
def wine(s=1.): lathe('thin', [(0, .002), (.033*s, .002), (.034*s, .0035), (.012*s, .006), (.0038*s, .014), (.0034*s, .085*s), (.008*s, .095*s), (.03*s, .115*s), (.04*s, .145*s), (.038*s, .175*s), (.031*s, .21*s), (.0305*s, .211*s)], 40)
def setting(small=0):
    lathe('gold', [(0, 0), (.13, 0), (.155, .003)]+[(.156+.001*(k % 2), .005+.001*k) for k in range(3)]+[(.15, .0075)]+[(.15-.006*k, .006+.0008*(k % 2)) for k in range(1, 6)]+[(0, .005)], 80)
    lathe('porcelain', [(0, .008), (.07, .008), (.085, .011), (.128, .02), (.13, .0215), (.128, .023), (.085, .0145), (.07, .012), (0, .012)], 72); tube('gold', [(.1295*math.cos(t), .1295*math.sin(t), .0218) for t in np.linspace(0, 2*pi, 65)], .0011, 5)
    lathe('porcelain', [(0, .0135), (.055, .0135), (.066, .017), (.098, .026), (.1, .0275), (.098, .029), (.066, .0205), (.055, .017), (0, .017)], 64); tube('gold', [(.0995*math.cos(t), .0995*math.sin(t), .0278) for t in np.linspace(0, 2*pi, 65)], .001, 5)
    at(0, 0, 0, bowl, .0175, mat='aqua', r=.058, h=.048)
    if small: at(.165, 0, 0, cutlery, 0, kind='spoon'); return      # round table for three
    at(-.185, 0, .02, cutlery, 0, kind='fork'); at(-.215, -.004, -.02, cutlery, 0, kind='fork'); at(.18, 0, 0, cutlery, 0, kind='knife'); at(.208, 0, .03, cutlery, 0, kind='spoon')
    # rolled napkin in a ring
    V = []; n, m = 26, 22
    for j in range(m):
        t = j/(m-1); w = .012+.02*abs(t-.42)**.8
        for i in range(n): a = 2*pi*i/n; q = w*(1+.22*math.sin(a*3+t*5)+.1*math.sin(a*7)); V.append((q*math.cos(a)*1.25, (t-.42)*.2, .017+q*math.sin(a)*.6))
    at(.0, -.005, .55, lambda: (sub(new('n', V, [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(m-1) for i in range(n)]+[tuple(range(n))[::-1], tuple(range((m-1)*n, m*n))], 'napkin')), tube('aqua', [(.02*math.cos(t), 0, .017+.0165*math.sin(t)) for t in np.linspace(0, 2*pi, 33)], .0035, 8)), .062)
    at(.12, -.215, 0, wine); at(.2, -.19, 0, wine, s=.86)
def table():
    w, d, r = 1.86, .92, .2; n = 14; O = [(sx*(w/2-r)+r*math.cos(a), sy*(d/2-r)+r*math.sin(a)) for sx, sy, a0 in ((1, 1, 0), (-1, 1, pi/2), (-1, -1, pi), (1, -1, 3*pi/2)) for a in np.linspace(a0, a0+pi/2, n)]; k = len(O)
    def slab(mat, L):
        V = [(x*(1+(e/(w/2))), y*(1+(e/(d/2))), h) for e, h in L for x, y in O]; new('sl', V, [(j*k+i, j*k+(i+1) % k, (j+1)*k+(i+1) % k, (j+1)*k+i) for j in range(len(L)-1) for i in range(k)]+[tuple(range(k))[::-1], tuple(range((len(L)-1)*k, len(L)*k))], mat, False)
    slab('calac', [(-.012, .722), (-.003, .725), (0, .732), (0, .74), (-.003, .747), (-.010, .75)]); slab('brass', [(-.03, .706), (-.022, .708), (-.022, .72), (-.026, .722)])
    for s in (-1, 1):
        for i in range(30): a = 2*pi*i/30; cyl('walnut_v', .0195, .0195, .69, s*.42+.17*math.cos(a), .17*math.sin(a), .02, 10)
        lathe('brass', [(0, 0), (.2, 0), (.205, .004), (.205, .016), (.2, .02), (0, .02)], 60, s*.42)
def frame(w, h, art, aw, ah, canvas=0):
    if canvas: box('page', w, .035, h, 0, -.0175, -h/2, .003); o = uvquad(art, w-.002, h-.002); o.location.y = -.0355; [box('black', *s, .003) for s in ((w+.03, .045, .014, 0, -.0225, h/2), (w+.03, .045, .014, 0, -.0225, -h/2-.014), (.014, .045, h, w/2+.007, -.0225, -h/2), (.014, .045, h, -w/2-.007, -.0225, -h/2))]; return
    box('mat', w, .01, h, 0, -.012, -h/2, 0); o = uvquad(art, aw, ah); o.location.y = -.0174; [box('page', *s, .001) for s in ((aw+.016, .004, .008, 0, -.018, ah/2), (aw+.016, .004, .008, 0, -.018, -ah/2-.008), (.008, .004, ah, aw/2+.004, -.018, -ah/2), (.008, .004, ah, -aw/2-.004, -.018, -ah/2))]
    [box('black', *s, .003) for s in ((w+.024, .032, .02, 0, -.016, h/2-.004), (w+.024, .032, .02, 0, -.016, -h/2-.016), (.02, .032, h, w/2+.002, -.016, -h/2), (.02, .032, h, -w/2-.002, -.016, -h/2))]
def chandelier(cx, cz):
    lathe_ = box('brass', 1.0, .3, .03, cx, -cz, 2.69, .012, 4); r = np.random.default_rng(11)
    for i in range(24):
        x, y = -.44+.88*(i+.5)/24, (r.random()-.5)*.22; L = .28+.42*math.exp(-((i-11.5)/7)**2)+.12*r.random(); w = .016+.008*r.random(); tw = r.random()*3; V, n = [], 26; z0 = 2.62
        for j in range(n+1):
            t = j/n; a = tw+t*.9; q = w*(1-.45*max(0, t-.8)/.2)*(1+.12*math.sin(j*1.7+i))
            V += [(cx+x+math.cos(a+k*pi/2)*q*(1 if k % 2 else .38), -(cz+y)+math.sin(a+k*pi/2)*q*(1 if k % 2 else .38), z0-L*t) for k in range(4)]
        new('cr', V, [(j*4+k, j*4+(k+1) % 4, (j+1)*4+(k+1) % 4, (j+1)*4+k) for j in range(n) for k in range(4)]+[(3, 2, 1, 0), tuple(n*4+k for k in range(4))], 'crystal', False); tube('brass', [(cx+x, -(cz+y), 2.7), (cx+x, -(cz+y), 2.6)], .0016, 5)
    for x in (-.32, 0, .32): l = bpy.data.lights.new('ch', 'POINT'); l.energy = 9; l.color = (1, .74, .47); l.shadow_soft_size = .05; o = bpy.data.objects.new('ch', l); o.location = (cx+x, -cz, 2.18); o.lightgroup = 'lamp'; bpy.context.collection.objects.link(o)
def dining():
    cx, cz = -7.55, 32.36; at(cx, cz, 0, table); S = [(cx+dx, cz+s*.60, 0 if s < 0 else pi) for dx in (-.58, 0, .58) for s in (-1, 1)]+[(cx-1.08, cz, pi/2), (cx+1.08, cz, -pi/2)]
    for x, z, a in S:       # the chair's back is at +Y in its own frame: away from the table
        dx, dz = x-cx, z-cz; end = abs(dz) < .01; j = rng.normal()*.05; rz = (0 if dz < 0 else pi) if not end else (pi/2 if dx < 0 else -pi/2); at(x+rng.normal()*.008, z, rz+j, tub_chair); px, pz = (cx+math.copysign(.93-.21, dx), cz) if end else (x, cz+math.copysign(.46-.19, dz)); at(px, pz, rz, setting, .75)
    for x, h in ((-.2, .1), (0, .17), (.2, .07)): at(cx+x, cz, .3, candle, .75, h=.1, r=.03, holder=h)
    chandelier(cx, cz)
    for x in (-8.32, -6.95): at(x, 31.187, 0, frame, 1.52, w=.78, h=.88, art='art0' if x < -8 else 'art1', aw=.36, ah=.42)
    at(-9.166, 32.3, pi/2, frame, 1.5, w=1.05, h=1.05, art='canvas', aw=0, ah=0, canvas=1); at(-4.902, 32.7, -pi/2, frame, 1.52, w=1.0, h=.8, art='art2', aw=.62, ah=.5)
def skirting(D, name='0:skirt'):
    """moulded skirting along the walls in place of the plain one"""
    H = json.load(open(D+'.json')); B = open(D+'.bin', 'rb').read(); m = next(q for q in H['M'] if q['n'] == name); arr = lambda e: np.frombuffer(B, dict(Float32Array='<f4', Uint32Array='<u4')[e[2]], e[1], e[0]); p = arr(m['p']).reshape(-1, 3); I = arr(m['i']).reshape(-1, 3); from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    e = np.r_[I[:, [0, 1]], I[:, [1, 2]]]; lab = cc(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(p), len(p))), directed=False)[1]; N = arr(m['nr']).reshape(len(p), -1)
    for k in range(lab.max()+1):
        q, nn = p[lab == k], N[lab == k].mean(0); lo, hi = q.min(0), q.max(0)
        if abs(nn[1]) > .3 or hi[1]-lo[1] < .05 or max(hi[0]-lo[0], hi[2]-lo[2]) < .02: continue
        ax = 0 if abs(nn[2]) > .5 else 2; s = np.sign(nn[2 if ax == 0 else 0])
        for g, h0, h1, rr in ((.010, 0, .075, .004), (.005, .075, .105, .003), (.001, .105, .13, .004)):
            g += (k*.618 % 1)*.0012; w = hi[ax]-lo[ax]+2*g; c = (lo+hi)/2; c[2 if ax == 0 else 0] += s*(g-.012)/2; d = .012+g; box('white', *((w, d) if ax == 0 else (d, w)), h1-h0+(k*.37 % 1)*.0008, c[0], -c[2], h0, rr, 3)
def main(out, prox, D):
    P.reset(); materials(); only = os.environ.get('ONLY')
    if only: import hd_bed; hd_bed.more_materials(); [getattr(hd_bed, q)() for q in only.split(',')]; finish(out, prox); return
    MAT['silk'].use_fake_user = True; lounge(); mirror_wall(); tv_wall(); curtains(); dining(); skirting(D); at(-4.902, 33.3, -pi/2, ac, 2.18); at(-4.902, 34.12, -pi/2, switch, 1.2, n=5); at(-4.902, 34.12, -pi/2, switch, .35, n=2); at(-9.166, 33.32, pi/2, switch, 1.2, n=3)
    import hd_bed; hd_bed.build(D); finish(out, prox)
def finish(out, prox):
    [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == 'MESH' and o['m'] == '_']
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        [o.modifiers.remove(m) for m in list(o.modifiers) if m.type in ('COLLISION', 'CLOTH')]; o.data.materials.clear(); o.data.materials.append(MAT[o['m']])
        if o['m'] in ('warm', 'flame', 'crystal', 'led', 'opal', 'bulb', 'ring'): o.lightgroup = 'lamp'
        if o['m'] in ('glass', 'smoke', 'amber', 'crystal'): bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.to_mesh(o.data); bm.free()
    bpy.data.use_autopack = False; bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); proxy(prox)
SKIP = {'flame', 'led', 'steel', *(f'cl{i}' for i in range(10))}      # mostly behind the wardrobe glass, which carries their picture
def proxy(prox, budget=150000):
    """a light copy for the tour: only shapes, the pictures bring everything else"""
    dg = bpy.context.evaluated_depsgraph_get(); L = [o for o in bpy.data.objects if o.type == 'MESH' and o['m'] not in SKIP]; V, I, n = [], [], 0; tot = {}
    for o in L:
        k = o['m']; f = len(o.data.polygons); [setattr(m, 'levels', 0) for m in o.modifiers if m.type == 'SUBSURF']; thin = k in ('leaf', 'dry', 'stem')
        if k == 'rug':
            a = np.array(o.bound_box); lo, hi = a.min(0), a.max(0); V.append(np.array([(lo[0], lo[1], .008), (hi[0], lo[1], .008), (hi[0], hi[1], .008), (lo[0], hi[1], .008)])); I.append(np.array([(0, 1, 2), (0, 2, 3)])+n); n += 4; continue
        big = max(o.dimensions); want = 110 if big < .16 else 320 if big < .6 else 1100; want = 44 if k == 'white' else want; r = min(1, want/max(1, f*2)); 
        if r < .9 and not thin: m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = max(r, .015)
    dg.update()
    for o in L:
        if o['m'] == 'rug': continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); me.calc_loop_triangles(); v = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', v); t = np.empty(len(me.loop_triangles)*3, int); me.loop_triangles.foreach_get('vertices', t); V.append(v.reshape(-1, 3)); I.append(t.reshape(-1, 3)+n); n += len(me.vertices); tot[o['m']] = tot.get(o['m'], 0)+len(t)//3; bpy.data.meshes.remove(me)
    V = np.concatenate(V)[:, [0, 2, 1]]*[1, 1, -1]; I = np.concatenate(I); lo, hi = V.min(0), V.max(0); q = np.round((V-lo)/(hi-lo)*65535).astype('<u2'); open(prox+'.bin', 'wb').write(np.c_[q, np.zeros(len(q), '<u2')].astype('<u2').tobytes()+I.astype('<u4').tobytes()); json.dump(dict(n=len(V), t=len(I), lo=lo.tolist(), hi=hi.tolist()), open(prox+'.json', 'w')); print('proxy', len(V), 'verts', len(I), 'tris', sorted(tot.items(), key=lambda a: -a[1])[:12])
if __name__ == '__main__': sys.modules['hd'] = sys.modules['__main__']; main(*sys.argv[1:4])
