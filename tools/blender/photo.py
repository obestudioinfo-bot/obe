"""Path-traced 360 degree pictures of a furnished home, taken from standing points (the tour projects them back onto the rooms).
usage: photo.py <dump without extension> <out dir> [--spots 0,1 | --persp] [--w 4096] [--spp 64]
The dump comes from tools/check/dump.cjs: exactly the meshes the tour shows. Light is kept in two layers, daylight and lamps, so the tour can still change the time of day."""
import bpy, sys, os, json, math, time, numpy as np
sys.path[:0] = [os.path.abspath(__file__+'/..'), os.path.abspath(__file__+'/../../build')]
import scene as SC
from mathutils import Vector, Matrix
ROOT = SC.ROOT; TEX = ROOT+'/public/tex/in/'; A = sys.argv[1:]; opt = lambda n, d: type(d)(A[A.index(n)+1]) if n in A else d
lin = lambda h: SC.C('#'+''.join(c*2 for c in h[1:]) if len(h) == 4 else h)
WARM = (1, .77, .53)
class PM(SC.Mat):
    def math(s, op, a, b=None, c=None):
        n = s.n('ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: s.l(v, n.inputs[i])
        return n.outputs[0]
IM = {}; EYE = 1.56
def img(n, data=False):
    k = n+str(data)
    if k not in IM: IM[k] = bpy.data.images.load(TEX+n+'.webp', check_existing=False); IM[k].colorspace_settings.name = 'Non-Color' if data else 'sRGB'
    return IM[k]
def material(s, ty, op, K={}):
    k = json.dumps([s, op])
    if k in K: return K[k]
    t, col, kind = s.get('t'), lin(s.get('c', '#ffffff')), s.get('k', ''); m = PM('m'); K[k] = m.m; r = s.get('r'); fab = t in ('linen', 'boucle', 'tweed', 'velvet', 'grass') or kind == 'rug'; b = m.b
    base = None
    if t:
        tx = m.n('ShaderNodeTexImage', image=img(t)); mx = m.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mx.inputs[0].default_value = 1; m.l(tx.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = col; base = mx.outputs[2]; m.l(base, b.inputs['Base Color'])
    else: m.set(Base_Color=col)
    rough = .14 if t and t[:2] == 'm_' else .22 if t and t[:2] == 't_' else .95 if fab else .55 if r is None else r
    if t and os.path.exists(TEX+t+'_n.webp'):       # normal xy and roughness share one picture
        nx = m.n('ShaderNodeTexImage', image=img(t+'_n', True)); sp = m.n('ShaderNodeSeparateColor'); m.l(nx.outputs[0], sp.inputs[0]); x, y = (m.math('MULTIPLY_ADD', sp.outputs[i], 2, -1) for i in (0, 1)); z = m.math('SQRT', m.math('MAXIMUM', m.math('SUBTRACT', 1, m.math('ADD', m.math('MULTIPLY', x, x), m.math('MULTIPLY', y, y))), .05)); cb = m.n('ShaderNodeCombineColor'); m.l(sp.outputs[0], cb.inputs[0]); m.l(sp.outputs[1], cb.inputs[1]); m.l(m.math('MULTIPLY_ADD', z, .5, .5), cb.inputs[2]); nm = m.n('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = .9 if fab else .8; m.l(cb.outputs[0], nm.inputs['Color']); m.l(nm.outputs[0], b.inputs['Normal']); m.l(m.math('MULTIPLY', sp.outputs[2], 1 if r is None else max(r, .3)), b.inputs['Roughness'])
    else:
        m.set(Roughness=rough)
        if t and t[:2] == 'm_': v = m.noise(1.7, 4); m.l(m.math('MULTIPLY_ADD', v, .10, .07 if t.startswith('m_tile') else .10), b.inputs['Roughness'])      # polished, with slightly uneven shine
        elif not t and r and r > .3: m.bump(m.noise(90, 3), .06, .002)
    if s.get('m'): m.set(Metallic=float(s['m']))
    if fab: m.set(Sheen_Weight=.35, Sheen_Roughness=.45, Specular_IOR_Level=.2); b.inputs['Sheen Tint'].default_value = [min(1, v*.6+.4) for v in col[:3]]+[1]
    if t and t[:2] in ('v_', 'f_'): m.set(Coat_Weight=.12, Coat_Roughness=.28)
    if t == 'paint' and (r or 1) >= .9: m.set(Specular_IOR_Level=.25)
    out = m.out.inputs['Surface']
    def mix(f, a, c): q = m.n('ShaderNodeMixShader'); q.inputs[0].default_value = f; m.l(a, q.inputs[1]); m.l(c, q.inputs[2]); m.l(q.outputs[0], out); return q.outputs[0]
    if kind in ('leaf', 'sheer', 'drape', 'shade'):
        tl = m.n('ShaderNodeBsdfTranslucent'); m.l(base, tl.inputs[0]) if base else setattr(tl.inputs[0], 'default_value', col); q = mix({'leaf': .35, 'sheer': .6, 'drape': .18, 'shade': .6}[kind], b.outputs[0], tl.outputs[0])
        if kind == 'sheer': tp = m.n('ShaderNodeBsdfTransparent'); mix(.2, q, tp.outputs[0])
    if kind == 'glass': tp = m.n('ShaderNodeBsdfTransparent'); tp.inputs[0].default_value = [v*.2+.8 for v in col[:3]]+[1]; gl = m.n('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = .02; fr = m.n('ShaderNodeFresnel'); fr.inputs[0].default_value = 1.45; q = mix(.1, tp.outputs[0], gl.outputs[0]); m.l(fr.outputs[0], q.node.inputs[0])
    if s.get('e') and kind != 'shade':       # strips and bulbs: the bright thing one sees; most of the light comes from the lamps below
        e = m.n('ShaderNodeEmission'); c = np.array(col[:3]); c = c/c.max(); e.inputs[0].default_value = (*c, 1); e.inputs[1].default_value = float(s['e'])*opt('--strip', 1.0); m.l(e.outputs[0], out)
    return m.m
PART = ('caulk', 'wall', 'feat', 'floor', 'ceil', 'tray', 'rev', 'jamb', 'sill'); ROOMS = (0, 2, 3, 4); KEEP = ('trim', 'cove', 'frame', 'door', *(f'{r}:{p}' for r in ROOMS for p in PART))
PAPER = {0: 'silk', 2: 'silk2', 3: 'silk3', 4: 'silk4'}; WALL = {**{f'{r}:{p}': m for r, m in PAPER.items() for p in ('caulk', 'wall', 'feat')}, '3:feat': 'blossom'}; WALLS = sorted(set(WALL.values()))
HDS = {0: (-5.72, 31.85, 2.72), 1: (-5.5, 36.1, .5), 12: (-5.55, 34.05, 2.25), 5: (-17.5, 36.5, -.95), 7: (-14.5, 32.3, -.6), 13: (-11.1, 36.9, .95)}      # standing points of the high-detail room, clear of its furniture
CFG = json.load(open(opt('--hd', '')+'.json')) if os.path.exists(opt('--hd', '')+'.json') else None      # a home furnished by hd_home.py brings its own rooms, wall coverings and standing points
if CFG: ROOMS = tuple(CFG['rooms']); KEEP = ('trim', 'cove', 'frame', 'door', *(f'{r}:{p}' for r in ROOMS for p in PART)); WALL = CFG['wall']; WALLS = sorted(set(WALL.values())); HDS = {}
def dropped(H): return [i for i, m in enumerate(H['M']) if m['room'] in ROOMS and m['n'] not in KEEP and not (m['s'] or {}).get('c') in ('#f3f1ec', '#ffe2ba')]      # what the high-detail furnishing of hd.py replaces
def build(D):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; H = json.load(open(D+'.json')); B = open(D+'.bin', 'rb').read(); y0 = H['y']; ty = dict(Float32Array='<f4', Uint32Array='<u4'); arr = lambda e: np.frombuffer(B, ty[e[2]], e[1], e[0])
    ax = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float); FL = sc.collection
    for g in ('day', 'lamp'): sc.view_layers[0].lightgroups.add(name=g)
    HD = opt('--hd', ''); gone = dropped(H) if HD else []
    if HD:
        with bpy.data.libraries.load(HD) as (a, b): b.objects = a.objects; b.materials = [*WALLS]
        for o in b.objects: FL.objects.link(o)
        silk = dict(zip(WALLS, b.materials))
    for i, m in enumerate(H['M']):
        s = m['s']
        if i in gone: continue
        if s is None or str(s.get('k', '')).startswith('halo') or m['n'] == 'pane': continue
        P = arr(m['p']).reshape(-1, 3); N = arr(m['nr']); N = N.reshape(len(P), -1)[:, :3]; I = arr(m['i']).reshape(-1, 3) if m['i'] else np.arange(len(P)).reshape(-1, 3); W = np.array(m['mat']).reshape(4, 4).T
        if len(P) < 60000:       # faces lying exactly in one another render black: every face group moves out by its own hair's breadth
            from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc; e = np.r_[I[:, [0, 1]], I[:, [1, 2]]]; lab = cc(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(P), len(P))), directed=False)[1]; P = P+N*(((lab*.618034+i*.37) % 1)*.0003)[:, None]
        P = (P@W[:3, :3].T+W[:3, 3]-[0, y0, 0])@ax.T; N = N@W[:3, :3].T@ax.T; me = bpy.data.meshes.new(m['n'] or 'x'); me.vertices.add(len(P)); me.vertices.foreach_set('co', P.astype('f4').ravel()); me.loops.add(I.size); me.loops.foreach_set('vertex_index', I.astype('i4').ravel()); me.polygons.add(len(I)); me.polygons.foreach_set('loop_start', np.arange(0, I.size, 3, dtype='i4'))
        if m['uv']: uv = me.uv_layers.new(name='uv'); uv.data.foreach_set('uv', (arr(m['uv']).reshape(-1, 2)*[1, -1]+[0, 1])[I.ravel()].astype('f4').ravel())
        me.polygons.foreach_set('use_smooth', np.ones(len(I), bool)); me.materials.append(silk[WALL[m['n']]] if HD and m['n'] in WALL else material(s, m['ty'], m['op'])); me.update(calc_edges=True); me.validate(); o = bpy.data.objects.new(m['n'] or str(s.get('t')), me); FL.objects.link(o)
        if s.get('e'): o.lightgroup = 'lamp'
    # lamps: a downlight for each fitting, soft-edged and warm; pendants and shades glow with small bulbs
    def lamp(kind, name, loc, e, size=.03, **k): l = bpy.data.lights.new(name, kind); l.energy = e; l.color = WARM if 'color' not in k else k['color']; l.shadow_soft_size = size; [setattr(l, a, v) for a, v in k.items() if a != 'color']; o = bpy.data.objects.new(name, l); o.location = (loc[0], -loc[1], loc[2]); o.lightgroup = 'lamp'; FL.objects.link(o); return o
    Lk = opt('--lamp', 1.0); RT = [r['t'] for r in H['meta']['rooms']]
    for r, x, z, y in H['meta']['lights']: lamp('SPOT', 'downlight', (x, z, y-.012), (34 if RT[r] != 'toilet' else 26)*Lk, .035, spot_size=1.75, spot_blend=.85)
    # the storeys around, ground and sky
    F = json.load(open(ROOT+'/public/model/flats.json')); vn = next((v for v, d in F['index'].items() if H['id'] in d.values()), 'typical'); X, b, at = SC.binfile('exterior.bin'); ext = {}
    for f in (-1, 0, 1, 2):
        for k, e in X[vn].items():
            if k in ('glass', 'bglass'): continue
            if k not in ext: g = PM('ext '+k).set(Base_Color=dict(white=(.72, .70, .66, 1), wall=(.27, .17, .10, 1), dark=(.05, .045, .04, 1), deck=(.4, .37, .33, 1)).get(k, (.12, .11, .10, 1)), Roughness=.8); q = SC.part(b, at, e); ext[k] = SC.mesh('ext', *q, g.m)
            o = bpy.data.objects.new('ext', ext[k]); o.location.z = f*2.95; FL.objects.link(o)
    g = PM('ground').set(Base_Color=(.07, .10, .035, 1), Roughness=1); SC.grid('ground', -600, 600, -600, 600, 300, g.m, FL, -30)
    W = bpy.data.worlds.new('w'); sc.world = W; W.use_nodes = True; W.lightgroup = 'day'; t = W.node_tree; bg = t.nodes['Background']; tc = t.nodes.new('ShaderNodeTexCoord'); sp = t.nodes.new('ShaderNodeSeparateXYZ'); rp = t.nodes.new('ShaderNodeValToRGB'); t.links.new(tc.outputs['Generated'], sp.inputs[0]); t.links.new(sp.outputs[2], rp.inputs[0]); e = rp.color_ramp.elements; e[0].position, e[0].color = 0, (1.0, .97, .93, 1); e[1].position, e[1].color = .7, (.62, .78, 1.0, 1); t.links.new(rp.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = opt('--sky', 5.0)
    # soft boxes in the windows help the light find its way in
    for w in H['meta']['windows']:
        a, c, n = (np.array(w[k], float) for k in 'abn'); L = np.linalg.norm(c-a); p = (a+c)/2-n*.16; l = bpy.data.lights.new('portal', 'AREA'); l.shape = 'RECTANGLE'; l.size = L; l.size_y = w['y'][1]-w['y'][0]; l.cycles.is_portal = True; o = bpy.data.objects.new('portal', l); o.location = (p[0], -p[1], sum(w['y'])/2); o.rotation_euler = Vector((n[0], -n[1], 0)).to_track_quat('-Z', 'Z').to_euler(); FL.objects.link(o)
    c = sc.cycles; sc.render.engine = 'CYCLES'; c.device = 'CPU'; c.samples = opt('--spp', 64); c.use_adaptive_sampling = False; c.use_denoising = False; c.max_bounces = 12; c.diffuse_bounces = opt('--db', 6); c.glossy_bounces = opt('--gb', 4); c.transmission_bounces = 10; c.transparent_max_bounces = 12; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6; c.blur_glossy = .6; c.use_light_tree = True; sc.render.use_persistent_data = True
    v = sc.view_layers[0]; v.use_pass_normal = True; v.cycles.denoising_store_passes = True; sc.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'; sc.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; sc.render.image_settings.color_depth = '16'; sc.render.image_settings.exr_codec = 'ZIP'; sc.render.use_compositing = False; return H
def bath(H, B, r, walk):
    """bathrooms are tight: stand where nothing is close to the eyes (their usual viewpoint is under the shower, next to its head and glass), facing the long way"""
    import shapely; from shapely.geometry import Polygon; from scipy.spatial import cKDTree; ty = dict(Float32Array='<f4', Uint32Array='<u4'); arr = lambda e: np.frombuffer(B, ty[e[2]], e[1], e[0]); P = []; g = Polygon(r['p']); rnd = np.random.default_rng(1); screen = False; x0, z0, x1, z1 = g.bounds
    for m in H['M']:
        if not m['s'] or str(m['s'].get('k', '')).startswith('halo'): continue
        p = arr(m['p']).reshape(-1, 3); I = arr(m['i']).reshape(-1, 3) if m['i'] else np.arange(len(p)).reshape(-1, 3); W = np.array(m['mat']).reshape(4, 4).T; t = (p@W[:3, :3].T+W[:3, 3]-[0, H['y'], 0])[I]; lo, hi = t.min(1), t.max(1); t = t[(hi[:, 1] > 1.2) & (lo[:, 1] < 2) & (hi[:, 0] > x0-.3) & (lo[:, 0] < x1+.3) & (hi[:, 2] > z0-.3) & (lo[:, 2] < z1+.3)]
        if not len(t): continue
        if m['s'].get('k') == 'glass': screen |= bool(shapely.contains_xy(g, t[..., 0].ravel(), t[..., 2].ravel()).any())      # a shower screen: stay on its other side
        n = np.clip(np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)*750, 3, 20000).astype(int); k = np.repeat(np.arange(len(t)), n); u = rnd.random((len(k), 2)); u = np.where(u.sum(1, keepdims=True) > 1, 1-u, u); q = t[k, 0]+(t[k, 1]-t[k, 0])*u[:, :1]+(t[k, 2]-t[k, 0])*u[:, 1:]; P.append(q[(q[:, 1] > 1.2) & (q[:, 1] < 2)])
    P = np.concatenate(P); v = np.array(r['view'][:2]); Q = walk[shapely.contains_xy(g, walk[:, 0], walk[:, 1])]; Q = Q[np.linalg.norm(Q-v, axis=1) > (.8 if screen else .4)]; d = cKDTree(P).query(np.c_[Q[:, 0], np.full(len(Q), EYE), Q[:, 1]])[0]; c = Q[d.argmax()]; e = P[:, [0, 2]]-c; a = np.round(np.arctan2(-e[:, 0], -e[:, 1])/(math.pi/60)).astype(int) % 120; near = np.full(120, 9.); np.minimum.at(near, a, np.linalg.norm(e, axis=1)); s = [np.minimum(near[(np.arange(-13, 14)+k) % 120], 2.2).mean() for k in range(120)]; y = int(np.argmax(s))*math.pi/60; return float(c[0]), float(c[1]), y-2*math.pi*(y > math.pi), float(d.max())
def spots(H, B):
    """standing points: the room's own viewpoint, and more of them in long rooms, all on the walkable floor"""
    import base64; w = H['meta']['walk']; bits = np.unpackbits(np.frombuffer(base64.b64decode(w['b']), 'u1'))[:w['n'][0]*w['n'][1]].reshape(w['n'][1], w['n'][0]); from scipy.ndimage import distance_transform_edt as edt; d = edt(np.pad(bits, 1))[1:-1, 1:-1]*w['g']; J, I = np.nonzero(bits); free = np.c_[w['o'][0]+I*w['g'], w['o'][1]+J*w['g']]; J, I = np.nonzero(d > .22); X = np.c_[w['o'][0]+I*w['g'], w['o'][1]+J*w['g']]; D = d[J, I]; out = []
    from shapely.geometry import Polygon, Point; import shapely
    for ri, r in enumerate(H['meta']['rooms']):
        if r['t'] == 'balcony' or not r.get('view'): continue
        v = r['view']
        if r['t'] == 'toilet': v = [round(q, 3) for q in bath(H, B, r, free)]
        out.append(dict(r=ri, x=v[0], z=v[1], yaw=v[2])); n = 3 if r['t'] == 'living' and r['a'] > 22 else 2 if r['a'] > 9.5 else 1; k = shapely.contains_xy(Polygon(r['p']), X[:, 0], X[:, 1])
        for _ in range(n-1):
            if not k.any(): break
            mine = np.array([[s['x'], s['z']] for s in out if s['r'] == ri]); dd = np.min(np.linalg.norm(X[k][:, None]-mine[None], axis=2), axis=1); q = dd+np.minimum(D[k], .6)*1.2; j = np.argmax(q)
            if dd[j] < 1.2: break
            out.append(dict(r=ri, x=round(float(X[k][j, 0]), 3), z=round(float(X[k][j, 1]), 3), yaw=v[2]))
    # and two more on the way between rooms, where the others leave the widest gaps
    for _ in range(2):
        dd = np.min(np.linalg.norm(X[:, None]-np.array([[s['x'], s['z']] for s in out])[None], axis=2), axis=1); ro = np.array([next((i for i, r in enumerate(H['meta']['rooms']) if r['t'] not in ('balcony', 'toilet') and shapely.contains_xy(Polygon(r['p']), *p)), -1) for p in X]); q = np.where(ro >= 0, dd+np.minimum(D, .6)*1.2, -1); j = int(np.argmax(q))
        if dd[j] < .9: break
        out.append(dict(r=int(ro[j]), x=round(float(X[j, 0]), 3), z=round(float(X[j, 1]), 3), yaw=0, mid=1))
    return out
def layers(f):
    import OpenEXR; C = OpenEXR.File(f).channels(); L = {}
    for k, c in C.items(): L[k] = c.pixels
    pick = lambda n: next((np.asarray(v)[..., :3] for k, v in L.items() if n in k and np.asarray(v).ndim == 3), None)
    def tri(n, s='RGB'):
        a = pick(n)
        return a if a is not None else np.stack([np.asarray(next(v for k, v in L.items() if n in k and k.endswith('.'+c))) for c in s], -1)
    return tri('Combined_day'), tri('Combined_lamp'), tri('Denoising Albedo'), tri('Denoising Normal', 'XYZ')
if __name__ == '__main__':
    D, out = A[0], A[1]; os.makedirs(out, exist_ok=True); t0 = time.time(); H = build(D); sc = bpy.context.scene; S = spots(H, open(D+'.bin', 'rb').read()); S = [{**s, **dict(zip(('x', 'z', 'yaw'), HDS[i]))} if '--hd' in A and i in HDS else s for i, s in enumerate(S)]; S = CFG.get('spots', S) if CFG else S; name = os.path.basename(D); json.dump(S, open(f'{out}/{name}_spots.json', 'w')); print('scene', round(time.time()-t0, 1), 's', len(S), 'spots', [(s['r'], s['x'], s['z']) for s in S], flush=True); from oidn import *
    cam = bpy.data.cameras.new('c'); co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co; cam.clip_start = .03; W = opt('--w', 4096); pick = [int(v) for v in opt('--spots', '').split(',')] if '--spots' in A else range(len(S))
    if '--cam' in A: S = [dict(zip(('x', 'z', 'yaw', 'pitch', 'fov'), map(float, c.split(',')))) for c in opt('--cam', '').split('/')]; pick = range(len(S)); A.append('--persp')      # x,z,yaw,pitch,fov/... : ordinary views for judging the look
    for i in pick:
        s = S[i]; t0 = time.time(); co.location = (s['x'], -s['z'], EYE); f = f'{out}/{name}_{i}'
        if '--persp' in A: cam.type = 'PERSP'; cam.angle = s.get('fov', 1.4); co.rotation_euler = (math.pi/2+s.get('pitch', -.12), 0, s['yaw']); sc.render.resolution_x, sc.render.resolution_y = W, W*9//16
        else: cam.type = 'PANO'; (setattr(cam, 'panorama_type', 'EQUIRECTANGULAR') if hasattr(cam, 'panorama_type') else setattr(cam.cycles, 'panorama_type', 'EQUIRECTANGULAR')); co.rotation_euler = (math.pi/2, 0, 0); sc.render.resolution_x, sc.render.resolution_y = W, W//2
        if '--border' in A: x0, y0, x1, y1 = map(float, opt('--border', '').split(',')); sc.render.use_border = True; sc.render.border_min_x, sc.render.border_max_x, sc.render.border_min_y, sc.render.border_max_y = x0, x1, 1-y1, 1-y0      # only a part of the picture (fractions from the top left), for repairs
        sc.render.filepath = f+'.exr'; bpy.ops.render.render(write_still=True); print(i, 'rendered', round(time.time()-t0, 1), 's', flush=True)
