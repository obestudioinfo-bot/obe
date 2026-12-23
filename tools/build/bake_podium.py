"""Cycles light bake of the car parks and shops. usage: bake_podium.py <spp> <PB|PG|P1|P2 ...> -> public/light/podium/ (same encoding as the flats)"""
import sys, os, pickle, time, numpy as np, bpy, json
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from common import *; from oidn import *; import shapely
from shapely.geometry import LineString, box as sbox
SPP = int(sys.argv[1]); ids = sys.argv[2:]; BK = pickle.load(open(ROOT+'/.cache/podium.pkl', 'rb')); OUT = ROOT+'/public/light/podium'; os.makedirs(OUT, exist_ok=True)
ALB = dict(floor=(.42,.36,.30), wall=(.72,.70,.67), feat=(.45,.40,.36), splash=(.6,.59,.57), ceil=(.84,.84,.83), tray=(.84,.84,.83), rev=(.75,.74,.72), sill=(.5,.47,.43), skirt=(.7,.7,.68), trim=(.55,.5,.45), frame=(.1,.1,.1), furn=(.45,.42,.38), door=(.5,.42,.34), dark=(.15,.15,.16), white=(.78,.77,.76), ext=(.4,.39,.37), cloth=(.6,.58,.54))
ALB.update(sill=(.6,.6,.6), col=(.7,.7,.7), line=(.8,.8,.8), hazard=(.5,.4,.1), pipe=(.6,.1,.08), pipe2=(.1,.4,.2), duct=(.6,.6,.62), stop=(.5,.4,.1), housing=(.8,.8,.8), ramp=(.25,.25,.26), stair=(.4,.4,.4), cap=(.2,.2,.2), car=(.35,.35,.36), out=(.22,.2,.18)); ALB['floor'] = (.36,.36,.36)
R = 2048; PQ = 512
def scene(): 
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles; c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = False; c.max_bounces = 7; c.diffuse_bounces = 6; c.glossy_bounces = 0; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 8; sc.render.threads_mode = 'AUTO'; return sc
def bake_one(fid):
    t0 = time.time(); B = BK[fid]; M = B['meta']; sc = scene(); imgs = {}; mats = {}
    for n, s in (('lm', R), ('pb', PQ)): i = imgs[n] = bpy.data.images.new(n, s, s, float_buffer=True, alpha=True); i.colorspace_settings.name = 'Non-Color'
    def mat(m, im=None):
        k = m+(im or '')
        if k in mats: return mats[k]
        X = mats[k] = bpy.data.materials.new(k); X.use_nodes = True; nt = X.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial')
        if m == 'tube': d = nt.nodes.new('ShaderNodeEmission'); d.name = 'em'; d.inputs[0].default_value = (1,1,1,1); d.inputs[1].default_value = 0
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
        k = i['k']; c = np.array(i['c'], float); n = np.array(i['n'], float); w, d = i['w'], i['d']
        if k == 'car': obox(c, (0,1), w-.55, d-.55, .3, .85, 'car'); obox(c, (0,1), (w-.55)*.72, (d-.55)*.72, .85, 1.42, 'car')
        elif k == 'bike': obox(c, (0,1), w*.5, d*.5, .25, .9, 'car')
        elif k == 'rack': obox(c, n, w, d, .02, .1)      # open shelving: only the plinth blocks light
        elif k == 'isle': obox(c, n, w, d, .05, .85)
        elif k in ('till', 'desk'): obox(c, n, w, d, 0, 1.02)
        elif k == 'lsofa': obox(c, n, w, d, .1, .55)
    C1 = obj('ctx', ctx+[b for b in bx], None)
    # ground around, storeys above
    bb = M['b']; y0 = dict(PB=0, PG=0, P1=-4.2, P2=-6.95)[fid]; hh = max(r['h'] for r in M['rooms']); own = unary_union([p.buffer(.3) for p in B['polys']]); from mesh import Mesh; X = Mesh(); X.poly('out', (0, y0-.05, 0), (1,0,0), (0,0,-1), sbox(-120,-120,120,120), lm=False) if fid != 'PB' else None; X.prism('ext', own.simplify(.1), hh+.12, hh+12, lm=False)
    obj('tower', [('out' if m == 'out' else 'ext', a['p'], a['i'], np.zeros((len(a['p']),2))) for m, a in X.final().items()])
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
                    o = len(P); P += a; I += [o,o+1,o+2,o,o+2,o+3]; tx, ty = k % (PQ//2), k//(PQ//2); UV += [((tx+.02)/(PQ/2), (ty+.02)/(PQ/2)), ((tx+.98)/(PQ/2), (ty+.02)/(PQ/2)), ((tx+.98)/(PQ/2), (ty+.98)/(PQ/2)), ((tx+.02)/(PQ/2), (ty+.98)/(PQ/2))]; own_.append((iz, iy, ix, di)); k += 1
    assert k <= (PQ//2)**2, k
    PR = obj('probe', [('white', np.array(P), np.array(I), np.array(UV))], 'pb'); PR.visible_diffuse = PR.visible_shadow = PR.visible_camera = PR.visible_glossy = False
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); bg = nt.nodes.new('ShaderNodeBackground'); wo = nt.nodes.new('ShaderNodeOutputWorld'); tc = nt.nodes.new('ShaderNodeTexCoord'); sx = nt.nodes.new('ShaderNodeSeparateXYZ'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -.06; mr.inputs[2].default_value = .06; mr.inputs[3].default_value = .3; mr.inputs[4].default_value = 1
    nt.links.new(tc.outputs['Generated'], sx.inputs[0]); nt.links.new(sx.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], bg.inputs[1]); nt.links.new(bg.outputs[0], wo.inputs[0]); bg.inputs[0].default_value = (1,1,1,1)
    from mathutils import Vector
    LS = []
    def light(kind, x, z, y, e, r=.05, spot=None):
        L = bpy.data.lights.new('l', kind); L.energy = e; L.shadow_soft_size = r
        if spot: L.spot_size = spot; L.spot_blend = .6
        o = bpy.data.objects.new('l', L); o.location = (x, -z, y); o.hide_render = True; sc.collection.objects.link(o); LS.append(o)
    for r, x, z, h in M['lights']: light('SPOT', x, z, h-.03, 70 if h > 4 else 44, .05, 2.1)
    b = sc.render.bake; b.use_clear = True; b.target = 'IMAGE_TEXTURES'; res = {}
    def run(o, n):
        [x.select_set(False) for x in list(bpy.context.selected_objects)]; bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT','INDIRECT'}, margin=0); im = imgs[n]; s = im.size[0]; a = np.empty(s*s*4, np.float32); im.pixels.foreach_get(a); return a.reshape(s, s, 4)
    raw = {}
    for l in ('sky', 'lamp'):
        if l == 'lamp':
            nt.links.remove(bg.inputs[1].links[0]); bg.inputs[1].default_value = 0; [setattr(o, 'hide_render', False) for o in LS]; mats['tube'].node_tree.nodes['em'].inputs[1].default_value = 34; [bpy.data.objects.remove(o) for o in list(sc.objects) if o.name.startswith('port')]
        a = run(T, 'lm'); m = a[..., 3] > .5; lum = np.nan_to_num(a[..., :3].mean(-1)); o = denoise_charts(lum, m); save(f'{OUT}/{fid}_{l}.webp', o, 1.5 if l == 'sky' else 4, 92); res[l] = float(np.median(o[m])), float(np.percentile(o[m], 99)); res[l+'_p99'] = (float(np.percentile(lum[m], 99)),); raw[l] = run(PR, 'pb')[..., :3].mean(-1)
    # ambient cube -> L1 SH-ish (mean + gradient), 4 bytes per light, invalid cells filled from neighbours
    cube = np.zeros((2, nz, len(pb['y']), nx, 6), np.float32)
    for li, l in enumerate(('sky', 'lamp')):
        a = raw[l]
        for k, (iz, iy, ix, di) in enumerate(own_): ty, tx = divmod(k, PQ//2); cube[li, iz, iy, ix, di] = a[ty*2:ty*2+2, tx*2:tx*2+2].mean()
    ix_ = distance_transform_edt(~val, sampling=(1, 1, 1), return_distances=False, return_indices=True); cube = cube[:, ix_[0], ix_[1], ix_[2]]
    c = np.sqrt(np.clip(cube/np.array([1.5, 4.])[:, None, None, None, None], 0, 1)); np.round(c*255).astype(np.uint8).tofile(f'{OUT}/{fid}.probe.bin'); print('BAKED', fid, f'{time.time()-t0:.0f}s', {k: tuple(round(x, 3) for x in v) for k, v in res.items()}, 'probes', len(own_)//6, flush=True)
for f in ids: bake_one(f)
