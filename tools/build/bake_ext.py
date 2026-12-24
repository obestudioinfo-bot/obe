"""Cycles light bake for the exterior. usage: bake_ext.py <shell|struct|site> <sky|lamp> [samples] [res scale]
sky  = uniform white dome with bounces (scaled at runtime by the sky colour)
led  = the facade LED strips alone (kept apart so their colour and strength can be set at runtime)
lamp = lit windows, shops, street lamps and pool lights"""
import sys, pickle, time, numpy as np, bpy, json
sys.path.insert(0, __file__.rsplit('/', 1)[0]); from common import *
what, light = sys.argv[1:3]; SPP = int(sys.argv[3]) if len(sys.argv) > 3 else 64; RS = float(sys.argv[4]) if len(sys.argv) > 4 else 1
P = pickle.load(open(ROOT+'/.cache/exterior.pkl', 'rb')); inst = json.load(open(ROOT+'/public/model/scene.json'))['inst']
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'; c = sc.cycles
c.device = 'CPU'; c.samples = SPP; c.use_adaptive_sampling = False; c.max_bounces = 4; c.diffuse_bounces = 3; c.glossy_bounces = 0; c.transparent_max_bounces = 4; c.caustics_reflective = c.caustics_refractive = False; c.sample_clamp_indirect = 6
ALB = dict(white=(.82,.82,.80), wall=(.36,.32,.29), stripe=(.30,.26,.23), dark=(.12,.12,.13), deck=(.6,.58,.55), alu=(.05,.05,.05), glass=(.08,.1,.12), slat=(.16,.11,.09), marble=(.05,.05,.05), lawn=(.13,.24,.06), turf=(.1,.25,.08), court=(.1,.25,.4), terrain=(.13,.17,.08), asphalt=(.09,.09,.1), asphalt2=(.09,.09,.1), pooltile=(.2,.6,.65), water=(.15,.5,.55), wood=(.4,.24,.14), teak=(.4,.22,.12), rooftile=(.4,.34,.31), paver=(.4,.27,.21), mosaic=(.4,.4,.4), stone=(.6,.56,.48), dtile=(.6,.52,.42), path=(.45,.42,.38), kerb=(.5,.5,.48), concrete=(.35,.33,.31), soffit=(.6,.6,.58), granite=(.3,.29,.29), rubber=(.3,.12,.12))
EM = dict(glass=((1,.8,.55),.55), shop=((1,.86,.68),1.3), water=((.35,.95,1),.6)) if light == 'lamp' else dict(led=((1,1,1),26)) if light == 'led' else {}
img = None
def mat(m, tgt):
    k = m+('_t' if tgt else ''); M = bpy.data.materials.get(k)
    if M: return M
    M = bpy.data.materials.new(k); M.use_nodes = True; nt = M.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); d = nt.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (*ALB.get(m, (.4,.4,.4)), 1)
    if m in EM:
        e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*EM[m][0], 1); e.inputs[1].default_value = EM[m][1]; a = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(d.outputs[0], a.inputs[0]); nt.links.new(e.outputs[0], a.inputs[1]); nt.links.new(a.outputs[0], o.inputs[0])
    else: nt.links.new(d.outputs[0], o.inputs[0])
    if tgt: t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; t.select = True; nt.nodes.active = t
    return M
def obj(name, items, tgt):
    """items: list of (material, pos, idx, uv2)"""
    V = []; F = []; U = []; MI = []; ms = []; off = 0
    for m, p, i, uv in items:
        if m not in ms: ms.append(m)
        V.append(np.c_[p[:,0], -p[:,2], p[:,1]]); F.append(i.reshape(-1,3)+off); U.append(uv[i]); MI.append(np.full(len(i)//3, ms.index(m))); off += len(p)
    V, F, U, MI = map(np.concatenate, (V, F, U, MI)); me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(F.size); me.loops.foreach_set('vertex_index', F.astype(np.int32).ravel())
    me.polygons.add(len(F)); me.polygons.foreach_set('loop_start', np.arange(0, F.size, 3, dtype=np.int32)); 
    for m in ms: me.materials.append(mat(m, tgt))
    me.polygons.foreach_set('material_index', MI.astype(np.int32)); l = me.uv_layers.new(name='lm'); l.data.foreach_set('uv', U.astype(np.float32).ravel()); me.update(); me.validate(); o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); return o
size = {'deck': 2048, 'shell': 4096, 'struct': 4096, 'site': 2048}[what]; R = int(size*RS); img = bpy.data.images.new('lm', R, R, float_buffer=True, alpha=True); img.colorspace_settings.name = 'Non-Color'
tgt = []; ctx = []
for f in range(NF):
    v = VARIANT.get(f+FIRST, 'typical'); y = PODIUM+f*FH; cell = np.array([f % 4, f//4])
    for m, a in P[v].items():
        if m == 'glass' and light == 'lamp':       # only some rooms are lit
            pass
        p_, uv_, t_ = a['p']+[0,y,0], (a['uv2']+cell)/4, a['i'].reshape(-1,3); q_ = a['lm'][t_[:,0]] if what == 'shell' else np.zeros(len(t_), bool)
        if q_.any(): tgt.append((m, p_, t_[q_].ravel(), uv_))
        if (~q_).any(): ctx.append((m, p_, t_[~q_].ravel(), uv_))
for n in ('struct', 'site', 'deck'):
    for m, a in P[n].items():
        if m == 'led' and light == 'led': a = {**a, 'p': a['p']+a['n']*.09}      # stand proud of the frame so its face catches the glow
        it = (m, a['p'], a['i'], a['uv2'])
        if n == what and a['lm'].any():
            keep = a['lm'][a['i'].reshape(-1,3)[:,0]]; i = a['i'].reshape(-1,3); tgt.append((m, a['p'], i[keep].ravel(), a['uv2']))
            if (~keep).any(): ctx.append((m, a['p'], i[~keep].ravel(), a['uv2']))
        else: ctx.append(it)
T = obj('target', tgt, True); obj('context', ctx, False)
# foliage as coarse occluders
bpy.data.materials.new('leaf').diffuse_color = (.1,.2,.05,1)
def blob(x, y, z, r):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=r, location=(x, -z, y)); o = bpy.context.object; o.data.materials.append(mat('lawn', False)); o.scale = (1,1,.7)
for k, h, r in (('palm', 5.2, .9), ('column', 3.2, .7), ('street', 5, 1.8), ('small', 2.6, .8), ('shrub', .5, .45)):
    for p in inst[k]: s = p[3]; blob(p[0], p[1]+h*s, p[2], r*s)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; bg = w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[0].default_value = (1,1,1,1); bg.inputs[1].default_value = 1.0 if light == 'sky' else 0.0
if not bg.outputs[0].is_linked: w.node_tree.links.new(bg.outputs[0], (w.node_tree.nodes.get('World Output') or w.node_tree.nodes.new('ShaderNodeOutputWorld')).inputs[0])
if light == 'lamp':
    def pt(x, y, z, e, col=(1,.78,.5), r=.15):
        L = bpy.data.lights.new('p', 'POINT'); L.energy = e; L.color = col; L.shadow_soft_size = r; o = bpy.data.objects.new('p', L); o.location = (x, -z, y); sc.collection.objects.link(o)
    for x, y, z, r in inst['lamp']: pt(x, 8.4, z-1.6, 900)
    for z in range(-33, 40, 12): pt(-21.5, 3.2, z, 120); pt(21.5, 3.2, z, 120)
    for z in range(-28, 24, 10): pt(-11, 3.2, z, 90); pt(11, 3.2, z, 90)
    for x, y, z, r in inst['deckl']: pt(x, y, z, 26, r=.05)
    for x, y, z, e in ((-3.4,3.0,-13.4,60),(-3.4,2.2,-17.6,40),(-15.6,1.6,14.6,34),(-14.1,2.6,3.7,55),(-3.6,3.0,16,60),(-16,2.4,-3.6,45),(-2.4,3,-5,45),(-2.4,3,4,45)): pt(x, PODIUM+y, z, e)
    pt(-5, 9, -49, 700, (.9,.95,1)); pt(14, 9, -49, 700, (.9,.95,1)); [pt(x, 5.0, 40.8, 60) for x in (-21,21)]
b = sc.render.bake; b.use_pass_direct = b.use_pass_indirect = True; b.use_pass_color = False; b.margin = 6; b.use_clear = True; b.target = 'IMAGE_TEXTURES'
bpy.context.view_layer.objects.active = T; [o.select_set(False) for o in bpy.context.selected_objects]; T.select_set(True)
t = time.time(); bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT','INDIRECT'}, margin=6); a = np.empty(R*R*4, np.float32); img.pixels.foreach_get(a); a = a.reshape(R, R, 4)
np.save(f'{ROOT}/.cache/ext_{what}_{light}.npy', a[..., :3].astype(np.float16)); L = a[..., :3].mean(-1)[a[..., 3] > 0]
print('BAKED', what, light, f'{time.time()-t:.0f}s', 'cover %.2f' % (a[...,3] > 0).mean(), 'mean %.3f' % L.mean(), 'p99 %.2f' % np.percentile(L, 99))
