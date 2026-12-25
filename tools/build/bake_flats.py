"""Cycles light bake of the flats. usage: bake_flats.py <spp> <id ...>   -> public/light/flats/<id>_{sky,lamp}.webp + <id>.probe.bin"""
import sys, os, pickle, time, numpy as np, bpy, json
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from common import *; from oidn import *; import shapely
from shapely.geometry import LineString
SPP = int(sys.argv[1]); ids = sys.argv[2:]; BK = pickle.load(open(ROOT+'/.cache/'+os.environ.get('PKL', 'flats')+'.pkl', 'rb')); EX = pickle.load(open(ROOT+'/.cache/exterior.pkl', 'rb')); OUT = ROOT+'/public/light/flats'; os.makedirs(OUT, exist_ok=True)
ALB = dict(floor=(.42,.36,.30), wall=(.72,.70,.67), feat=(.45,.40,.36), splash=(.6,.59,.57), ceil=(.84,.84,.83), tray=(.84,.84,.83), rev=(.75,.74,.72), sill=(.5,.47,.43), skirt=(.7,.7,.68), trim=(.55,.5,.45), frame=(.1,.1,.1), furn=(.45,.42,.38), door=(.5,.42,.34), dark=(.15,.15,.16), white=(.78,.77,.76), ext=(.4,.39,.37), cloth=(.6,.58,.54))
R = 1024
def scene(): 
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = False; c.max_bounces = 7; c.diffuse_bounces = 6; c.glossy_bounces = 0; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 8; sc.render.threads_mode = 'AUTO'; return sc
def bake_one(fid):
    t0 = time.time(); B = BK[fid]; M = B['meta']; sc = scene(); imgs = {}; mats = {}
    for n, s in (('lm', R), ('pb', 256)): i = imgs[n] = bpy.data.images.new(n, s, s, float_buffer=True, alpha=True); i.colorspace_settings.name = 'Non-Color'
    def mat(m, im=None):
        k = m+(im or '')
        if k in mats: return mats[k]
        X = mats[k] = bpy.data.materials.new(k); X.use_nodes = True; nt = X.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial')
        if m == 'cove': d = nt.nodes.new('ShaderNodeEmission'); d.name = 'em'; d.inputs[0].default_value = (1,1,1,1); d.inputs[1].default_value = 0
        else: d = nt.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (*ALB.get(m, (.5,.5,.5)), 1)
        nt.links.new(d.outputs[0], o.inputs[0])
        if im: t = nt.nodes.new('ShaderNodeTexImage'); t.image = imgs[im]; t.select = True; nt.nodes.active = t
        return X
    def obj(name, items, im=None):
        V, F, U, MI, ms, off = [], [], [], [], [], 0
        for m, p, i, uv in items:
            if m not in ms: ms.append(m)
            V.append(np.c_[p[:,0], -p[:,2], p[:,1]]); F.append(np.asarray(i).reshape(-1,3)+off); U.append(uv[np.asarray(i).ravel()]); MI.append(np.full(len(F[-1]), ms.index(m))); off += len(p)
        V, F, U, MI = map(np.concatenate, (V, F, U, MI)); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel()); me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32))
        for m in ms: me.materials.append(mat(m, im))
        me.polygons.foreach_set('material_index', MI.astype(np.int32)); l = me.uv_layers.new(name='lm'); l.data.foreach_set('uv', U.astype(np.float32).ravel()); me.update(); me.validate(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
    tgt, ctx = [], []
    for k, a in B['parts'].items():
        s = k.split(':')[-1]
        if s == 'glass': continue
        it = (s, a['p'], a['i'], a['uv2'])
        if a['lm'].all(): tgt.append(it)
        elif a['lm'].any(): f = a['i'].reshape(-1,3); q = a['lm'][f[:,0]]; tgt.append((s, a['p'], f[q], a['uv2'])); ctx.append((s, a['p'], f[~q], a['uv2']))
        else: ctx.append(it)
    T = obj('target', tgt, 'lm')
    # furniture stand-ins (contact shadows, light blocking)
    bx = []
    def obox(c, n, w, d, y0, y1, m='furn'):
        n = np.array(n, float); s = np.array([-n[1], n[0]]); c = np.array(c, float); q = [c+s*a*w/2+n*b*d/2 for a, b in ((-1,-1),(1,-1),(1,1),(-1,1))]; p = np.array([[v[0], y, v[1]] for y in (y0, y1) for v in q]); f = [0,1,2,0,2,3,4,6,5,4,7,6]
        for i in range(4): j = (i+1) % 4; f += [i,j,j+4,i,j+4,i+4]
        bx.append((m, p, np.array(f), np.zeros((8,2))))
    lamps = []
    for i in M['items']:
        k = i['k']; c = np.array(i['c'], float); n = np.array(i.get('n', (0,-1)), float); w, d = i.get('w', .4), i.get('d', .4); s = np.array([-n[1], n[0]])
        if k == 'bed': obox(c, n, w, d, .14, .5); obox(c+n*(d/2-.05), n, w, .08, 0, .86)
        elif k == 'sofa': obox(c, n, w, d, .1, .42); obox(c+n*(d/2-.12), n, w, .22, .42, .78); [obox(c+s*e*(w/2-.09), n, .17, d, .42, .6) for e in (-1,1)]
        elif k == 'wardrobe': obox(c, n, w, d, 0, 2.35)
        elif k == 'tvunit': obox(c, n, w, d, .15, .5)
        elif k == 'walltv': obox(c, n, w, .05, 1.0, 1.7, 'dark')
        elif k == 'side': obox(c, n, w, d, .1, .5); lamps.append((*c, .85, 5, .06))
        elif k == 'coffee': obox(c, n, w, d, .3, .38)
        elif k == 'dining': tw, td = w*.62, d*.62; obox(c, n, tw, td, .7, .76); obox(c, n, .2, .2, 0, .7)
        elif k == 'wc': obox(c, n, w, d, 0, .42)
        elif k == 'basin': obox(c, n, w, d, .5, .85); q = c+n*(d/2-.12); lamps.append((*q, 1.95, 7, .05))
        elif k == 'fridge': obox(c, n, w, d, 0, 1.8)
    for q in M['counters']:
        b = q['b']; c = ((b[0]+b[2])/2, (b[1]+b[3])/2); obox(c, (0,-1), b[2]-b[0], b[3]-b[1], 0, .9, 'white')
    for q in M['doors']:
        h, o, wd = (np.array(q[z], float) for z in 'how'); 
        obox(h+o*q['L']/2, (-o[1], o[0]) , q['L'], .04, .01, 2.08, 'door')
    for q in M['windows']:       # drawn curtains
        if q['wet']: continue
        a, b, n = (np.array(q[z], float) for z in 'abn'); u = (b-a)/np.linalg.norm(b-a); [obox(p+n*.09, n, .36, .06, .02, 2.45, 'cloth') for p in (a+u*.12, b-u*.12)] if M['rooms'][q['r']]['t'] != 'kitchen' else None
    C1 = obj('ctx', ctx+[b for b in bx], None)
    # storey above/below and the rest of the tower
    v = B['v']; bb = M['b']; items = []
    for f in (-1, 0, 1):
        for m, a in EX[v].items():
            if m in ("glass", "alu", "bglass", "brail"): continue
            p = a['p']+[0, f*FH, 0]; t = a['i'].reshape(-1,3); c = p[t].mean(1); k = (c[:,0] > bb[0]-3.5) & (c[:,0] < bb[2]+3.5) & (c[:,2] > bb[1]-3.5) & (c[:,2] < bb[3]+3.5)
            if M['rooms'][0]['t'] == 'hall': own_p = unary_union(B['polys']).buffer(.06); k &= ~(shapely.contains_xy(own_p, c[:,0], c[:,2]) & (np.ptp(p[t][:,:,1], axis=1) < .3))      # slabs of the shell inside a lobby or its stairwell
            if k.any(): items.append(('white' if m == 'white' else 'ext', p, t[k], np.zeros((len(p),2))))
    from mesh import Mesh; from shapely.geometry import box as sb; F = Floor(v); fp = unary_union([F.walls, F.units, F.winp]).buffer(.3).buffer(-.3).simplify(.1); X = Mesh(); own = sb(bb[0]-.3, bb[1]-.3, bb[2]+.3, bb[3]+.3)
    for y0, y1, g in ((-14, -FH, fp), (-FH, 2*FH, fp.difference(own)), (2*FH, 17, fp)): X.prism('ext', g, y0, y1, lm=False)
    for a in X.final().values(): items.append(('ext', a['p'], a['i'], np.zeros((len(a['p']),2))))
    obj('tower', items)
    # irradiance probes: one tiny quad per direction, one 2x2 texel island each
    pb = M['probe']; polys = unary_union([p.buffer(.02) for p in B['polys']]); s = .004; P, I, UV, own_ = [], [], [], []; DIR = np.array([[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]], float); k = 0; nx, nz = pb['n']; furn = [b for b in bx]
    val = np.zeros((nz, len(pb['y']), nx), bool)
    for iz in range(nz):
        for iy, y in enumerate(pb['y']):
            for ix in range(nx):
                x, z = pb['o'][0]+ix*pb['s'], pb['o'][1]+iz*pb['s']
                if not polys.buffer(-.05).contains(Point(x, z)):
                    q = polys.buffer(-.09); c = shapely.shortest_line(q, Point(x, z)); 
                    if c.length > .36: continue
                    x, z = c.coords[0]
                rh = next((r['h'] for r in M['rooms'] if r['b'][0] <= x <= r['b'][2] and r['b'][1] <= z <= r['b'][3]), 2.5); y = min(y, rh-.08); val[iz, iy, ix] = True
                for di, D in enumerate(DIR):
                    u = np.array([0,1,0.]) if abs(D[1]) < .5 else np.array([1,0,0.]); w = np.cross(D, u); c = np.array([x, y, z])+D*s; a = [c-u*s*.8-w*s*.8, c+u*s*.8-w*s*.8, c+u*s*.8+w*s*.8, c-u*s*.8+w*s*.8]
                    o = len(P); P += a; I += [o,o+1,o+2,o,o+2,o+3]; tx, ty = k % 128, k//128; UV += [((tx+.02)/128, (ty+.02)/128), ((tx+.98)/128, (ty+.02)/128), ((tx+.98)/128, (ty+.98)/128), ((tx+.02)/128, (ty+.98)/128)]; own_.append((iz, iy, ix, di)); k += 1
    assert k <= 128*128, k
    PR = obj('probe', [('white', np.array(P), np.array(I), np.array(UV))], 'pb'); PR.visible_diffuse = PR.visible_shadow = PR.visible_camera = PR.visible_glossy = False
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); bg = nt.nodes.new('ShaderNodeBackground'); wo = nt.nodes.new('ShaderNodeOutputWorld'); tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -.06; mr.inputs[2].default_value = .06; mr.inputs[3].default_value = .3; mr.inputs[4].default_value = 1
    nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], bg.inputs[1]); nt.links.new(bg.outputs[0], wo.inputs[0]); bg.inputs[0].default_value = (1,1,1,1)
    from mathutils import Vector
    LS = []
    for q in M['windows']:
        a, b, n = (np.array(q[z], float) for z in 'abn'); c = (a+b)/2+n*(q['g']-.01); L = bpy.data.lights.new('port', 'AREA'); L.shape = 'RECTANGLE'; L.size = float(np.linalg.norm(b-a)); L.size_y = q['y'][1]-q['y'][0]; L.cycles.is_portal = True; o = bpy.data.objects.new('port', L); o.location = (c[0], -c[1], sum(q['y'])/2); o.rotation_euler = Vector((n[0], -n[1], 0)).to_track_quat('-Z', 'Z').to_euler(); sc.collection.objects.link(o)
    def light(kind, x, z, y, e, r=.05, spot=None):
        L = bpy.data.lights.new('l', kind); L.energy = e; L.shadow_soft_size = r
        if spot: L.spot_size = spot; L.spot_blend = .6
        o = bpy.data.objects.new('l', L); o.location = (x, -z, y); o.hide_render = True; sc.collection.objects.link(o); LS.append(o)
    for r, x, z, h in M['lights']: light('SPOT', x, z, h-.03, 26 if M['rooms'][r]['t'] in ('living', 'bed') else 34, .035, 1.75)
    if M['rooms'][0]['t'] == 'hall':
        for r, x, z, h in M['lights']: light('POINT', x, z, 2.0, 17, .16)
    for x, z, y, e, r in lamps: light('POINT', x, z, y, e, r)
    for r in M['rooms']:
        if r['t'] == 'living': light('POINT', *r['m'], 2.05, 16, .16)
    for i in M['items']:
        if i['k'] == 'dining': light('POINT', *i['c'], 1.75, 14, .14)
    # hidden light strips: under and over the television unit, along its stone panel, beside the headboard, inside and under the wardrobe
    def strip(p, face, long, L_, e):
        L = bpy.data.lights.new('l', 'AREA'); L.shape = 'RECTANGLE'; L.size = L_; L.size_y = .03; L.energy = e; o = bpy.data.objects.new('l', L); t = lambda v: Vector((v[0], -v[2], v[1])); o.location = t(p); z = -t(face).normalized(); x = t(long).normalized(); y = z.cross(x); from mathutils import Matrix; o.matrix_world = Matrix.Translation(t(p)) @ Matrix((x, y, z)).transposed().to_4x4(); o.hide_render = True; sc.collection.objects.link(o); LS.append(o)
    RP = [Polygon(r['p']) for r in M['rooms']]
    for i in M['items']:
        if i['k'] not in ('tvunit', 'bed', 'wardrobe', 'side'): continue
        n = np.array(i['n'], float); s = np.array([-n[1], n[0]]); c = np.array(i['c'], float); w, d = i['w'], i['d']; P3 = lambda a, y, z: (c[0]+s[0]*a+n[0]*z, y, c[1]+s[1]*a+n[1]*z); V3 = lambda v: (v[0], 0, v[1]); q = RP[i['r']]
        def run(sg):
            x = w/2
            while x < 1.7 and q.contains(Point(*(c+s*sg*(x+.05)+n*(d/2-.06)))) and not q.contains(Point(*(c+s*sg*(x+.05)+n*(d/2+.09)))): x += .05
            return x
        if i['k'] == 'tvunit':
            strip(P3(0, .175, -d/2+.08), (0,-1,0), V3(s), w-.1, 7); strip(P3(0, .53, d/2-.03), (0,1,0), V3(s), w-.06, 5); p = min(run(1), run(-1), 1.0)
            for g in (-1, 1): strip(P3(g*(p+.01), 1.35, d/2-.045), V3(s*g*.8-n*.6), (0,1,0), 2.3, 4.5)
        elif i['k'] == 'bed':
            for g in (-1, 1):
                if run(g) > w/2+.12: strip(P3(g*(w/2+.01), 1.75, d/2-.04), V3(s*g*.8-n*.6), (0,1,0), 1.7, 4)
        elif i['k'] == 'wardrobe': strip(P3(0, .05, -d/2-.01), (-n[0]*.5,-1,-n[1]*.5), V3(s), w-.06, 3); strip(P3(0, 1.4, -d/2-.03), V3(-n), (0,1,0), 1.9, 3)
        else: strip(P3(0, .24, -d/2+.05), (0,-1,0), V3(s), w-.04, 1.5)
    b = sc.render.bake; b.use_clear = True; b.target = 'IMAGE_TEXTURES'; res = {}
    def run(o, n):
        [x.select_set(False) for x in list(bpy.context.selected_objects)]; bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT','INDIRECT'}, margin=0); im = imgs[n]; s = im.size[0]; a = np.empty(s*s*4, np.float32); im.pixels.foreach_get(a); return a.reshape(s, s, 4)
    raw = {}
    for l in ('sky', 'lamp'):
        if l == 'lamp':
            nt.links.remove(bg.inputs[1].links[0]); bg.inputs[1].default_value = 0; [setattr(o, 'hide_render', False) for o in LS]; mats['cove'].node_tree.nodes['em'].inputs[1].default_value = 5.5; [bpy.data.objects.remove(o) for o in list(sc.objects) if o.name.startswith('port')]
        a = run(T, 'lm'); m = a[..., 3] > .5; lum = np.nan_to_num(a[..., :3].mean(-1)); o = denoise_charts(lum, m, soft=1.6 if M['rooms'][0]['t'] == 'hall' else 0); save(f'{OUT}/{fid}_{l}.webp', o, 1.5 if l == 'sky' else 4, 92); res[l] = float(np.median(o[m])), float(np.percentile(o[m], 99)); raw[l] = run(PR, 'pb')[..., :3].mean(-1)
    # ambient cube -> L1 SH-ish (mean + gradient), 4 bytes per light, invalid cells filled from neighbours
    cube = np.zeros((2, nz, len(pb['y']), nx, 6), np.float32)
    for li, l in enumerate(('sky', 'lamp')):
        a = raw[l]
        for k, (iz, iy, ix, di) in enumerate(own_): ty, tx = divmod(k, 128); cube[li, iz, iy, ix, di] = a[ty*2:ty*2+2, tx*2:tx*2+2].mean()
    ix_ = distance_transform_edt(~val, sampling=(1, 1.2, 1), return_distances=False, return_indices=True); cube = cube[:, ix_[0], ix_[1], ix_[2]]
    c = np.sqrt(np.clip(cube/np.array([1.5, 4.])[:, None, None, None, None], 0, 1)); np.round(c*255).astype(np.uint8).tofile(f'{OUT}/{fid}.probe.bin'); print('BAKED', fid, f'{time.time()-t0:.0f}s', {k: tuple(round(x, 3) for x in v) for k, v in res.items()}, 'probes', len(own_)//6, flush=True)
for f in ids: bake_one(f)
