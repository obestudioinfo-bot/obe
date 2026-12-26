"""The whole building as a Blender scene: PBR materials with procedural noise, displaced ground, instanced woodland (geometry nodes), water, sky, haze, particles, bloom and colour grading.
usage: scene.py out.blend            builds and saves the scene
       scene.py render out.blend cam hour_name out.png [width] [samples]      cam: hero street pool roof   hour: morning dusk night"""
import bpy, sys, os, json, struct, math, random, numpy as np
from mathutils import Vector, Matrix
ROOT = os.path.abspath(__file__+'/../../..'); C = lambda h: tuple(((int(h[i:i+2], 16)/255)/12.92 if int(h[i:i+2], 16) < 11 else ((int(h[i:i+2], 16)/255+.055)/1.055)**2.4) for i in (1, 3, 5))+(1,)
SUN = {'morning': (9, -62, 1.0), 'dusk': (1.2, 118, .5), 'night': (-9, 125, 0)}
CAMS = {'hero': ((-84, -128, 30), (0, -6, 27), 31), 'street': ((-37, -75.5, 2.1), (-4, -26, 17), 24), 'pool': ((-16, 20, 11.6), (-14, 8, 9.6), 24), 'roof': ((-64, -70, 92), (0, 0, 34), 34)}
def binfile(p):
    b = open(ROOT+'/public/model/'+p, 'rb').read(); n = struct.unpack('<I', b[:4])[0]; return json.loads(b[4:4+n]), b, 4+n
def part(b, at, e):
    n = e['n']; q = np.frombuffer(b, '<u2', n*4, at+e['p']).reshape(-1, 4)[:, :3]*(e['ext']/65535)+np.array(e['lo']); u = np.frombuffer(b, '<f4' if e.get('uvf') else '<f2', n*2, at+e['uv']).reshape(-1, 2).astype('f4'); I = np.frombuffer(b, '<u4' if e['i32'] else '<u2', e['k'], at+e['i']).reshape(-1, 3); return np.c_[q[:, 0], -q[:, 2], q[:, 1]], u, I
def mesh(name, P, U, I, mat, smooth=False):
    a, b, c = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]; I = I[np.linalg.norm(np.cross(b-a, c-a), axis=1) > 1e-9]; me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], I.tolist()); uv = me.uv_layers.new(name='UVMap'); idx = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', idx); uv.data.foreach_set('uv', U[idx].astype('f4').ravel()); me.materials.append(mat); me.update(); return me
def obj(me, coll, loc=(0, 0, 0)): o = bpy.data.objects.new(me.name, me); o.location = loc; coll.objects.link(o); return o
def coll(n, parent=None): c = bpy.data.collections.new(n); (parent or bpy.context.scene.collection).children.link(c); return c
class Mat:
    """small helper to wire node materials"""
    def __init__(s, name):
        s.m = bpy.data.materials.new(name); s.m.use_nodes = True; s.t = s.m.node_tree; s.b = s.t.nodes['Principled BSDF']; s.out = s.t.nodes['Material Output']; s.pos = s.n('ShaderNodeNewGeometry').outputs['Position']
    def n(s, k, **kw): x = s.t.nodes.new(k); [setattr(x, a, v) for a, v in kw.items()]; return x
    def l(s, a, b): s.t.links.new(a, b)
    def set(s, **kw):
        for k, v in kw.items(): s.b.inputs[k.replace('_', ' ')].default_value = v
        return s
    def noise(s, scale, detail=5, rough=.55, vec=None, squash=None):
        x = s.n('ShaderNodeTexNoise'); x.inputs['Scale'].default_value = scale; x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; v = vec or s.pos
        if squash: q = s.n('ShaderNodeMapping'); q.inputs['Scale'].default_value = squash; s.l(v, q.inputs['Vector']); v = q.outputs[0]
        s.l(v, x.inputs['Vector']); return x.outputs[0]
    def ramp(s, f, stops):
        x = s.n('ShaderNodeValToRGB'); e = x.color_ramp.elements
        while len(e) < len(stops): e.new(.5)
        for q, (p, c) in zip(e, stops): q.position = p; q.color = c if len(c) == 4 else (*c, 1)
        s.l(f, x.inputs[0]); return x.outputs[0]
    def mul(s, a, b, k=1.): x = s.n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); x.inputs[0].default_value = k; s.l(a, x.inputs[6]); s.l(b, x.inputs[7]); return x.outputs[2]
    def bump(s, h, k, d=.02): x = s.n('ShaderNodeBump'); x.inputs['Strength'].default_value = k; x.inputs['Distance'].default_value = d; s.l(h, x.inputs['Height']); s.l(x.outputs[0], s.b.inputs['Normal']); return s
def materials():
    M = {}
    def plaster(name, c, rough=.7, stain=.35):      # fine grain, soft patches and rain streaks
        m = Mat(name); a = m.ramp(m.noise(.35, 6), [(.3, [v*.86 for v in c[:3]]), (.7, c[:3])]); st = m.ramp(m.noise(1.6, 4, squash=(1, 1, .09)), [(.45, (1, 1, 1)), (.95, (1-stain, 1-stain*1.05, 1-stain*1.15))]); m.l(m.mul(a, st), m.b.inputs['Base Color']); m.set(Roughness=rough).bump(m.noise(26, 8, .65), .22, .012); M[name] = m.m
    def plain(name, c, rough=.5, metal=0, bump=None): m = Mat(name).set(Base_Color=c, Roughness=rough, Metallic=metal); bump and m.bump(m.noise(bump, 6), .25, .01); M[name] = m.m
    def tiles(name, cols, size, rough=.5, off=.5, w=2):
        m = Mat(name); b = m.n('ShaderNodeTexBrick'); b.offset = off; b.inputs['Scale'].default_value = 1; b.inputs['Brick Width'].default_value = size*w; b.inputs['Row Height'].default_value = size; b.inputs['Mortar Size'].default_value = .008; b.inputs['Color1'].default_value = cols[0]; b.inputs['Color2'].default_value = cols[1]; b.inputs['Mortar'].default_value = [v*.35 for v in cols[0][:3]]+[1]; m.l(m.pos, b.inputs['Vector']); g = m.ramp(m.noise(3, 6), [(.25, (.72, .72, .72)), (.75, (1, 1, 1))]); m.l(m.mul(b.outputs['Color'], g), m.b.inputs['Base Color']); r = m.ramp(m.noise(.8, 4), [(.3, (rough*.7,)*3), (.7, (rough*1.15,)*3)]); m.l(r, m.b.inputs['Roughness']); m.bump(b.outputs['Fac'], -.35, .01); M[name] = m.m
    def wood(name, a, b, rough=.45):
        m = Mat(name); w = m.n('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 7; w.inputs['Distortion'].default_value = 3.5; w.inputs['Detail'].default_value = 4; m.l(m.pos, w.inputs['Vector']); g = m.ramp(m.noise(2.2, 8, .6, squash=(1, 1, 6)), [(.3, a[:3]), (.7, b[:3])]); m.l(m.mul(g, m.ramp(w.outputs[0], [(0, (.72, .72, .72)), (1, (1, 1, 1))])), m.b.inputs['Base Color']); m.set(Roughness=rough).bump(w.outputs[0], .12, .004); M[name] = m.m
    plaster('white', C('#d9d6cf'), .6, .30); plaster('wall', C('#8a6a4c'), .8, .25); plaster('dark', C('#2a2624'), .7, .12); plaster('concrete', C('#8c867c'), .75, .35); plaster('bslab', C('#cfccc5'), .65, .3); plaster('deck', C('#b9b2a6'), .7, .2); plaster('soffit', C('#c9c6c0'), .8, .1); wood('stripe', C('#4b2f21'), C('#6b452f'), .5); wood('slat', C('#35221a'), C('#533626'), .5); wood('wood', C('#5b3a26'), C('#8a5b3b'), .42); wood('teak', C('#6b4529'), C('#99683f'), .45)
    plain('alu', C('#1a1c1f'), .38, .8); plain('brail', C('#2a2c2f'), .35, .85); plain('marble', C('#141416'), .1, 0); plain('granite', C('#55514c'), .28, 0, 60); plain('bollard', C('#4a4540'), .4, .6); plain('playpost', C('#d8bd86'), .45); plain('playgreen', C('#2f8d70'), .35); plain('playroof', C('#8a5aa8'), .4); plain('court', C('#1d6f7a'), .7, 0, 30); plain('line', C('#e8e8e4'), .6); plain('panel', C('#0a1830'), .12, .4); plain('metal', C('#9aa0a6'), .4, .9)
    tiles('rooftile', (C('#8b6a55'), C('#9c7d67')), .6, .75, w=1); tiles('plinth', (C('#a39e95'), C('#b3aea4')), .6); tiles('dtile', (C('#c5b193'), C('#cdbb9f')), .6, .5, 0, 1); tiles('path', (C('#8d8475'), C('#a09684')), .4, .6, .4, 3); tiles('stone', (C('#8f887b'), C('#a69e90')), .3, .7, .4, 4); tiles('pooltile', (C('#2f7f8c'), C('#3f95a0')), .1, .2, 0, 1); tiles('paver', (C('#8a5f4a'), C('#9d7058')), .2, .7); tiles('mosaic', (C('#cfcac2'), C('#4a4743')), .5, .45, 0, 1); tiles('kerb', (C('#98928a'), C('#a8a29a')), .8, .8)
    M['rubber'] = Mat('rubber').set(Base_Color=C('#a8443c'), Roughness=.9).m
    m = Mat('asphalt'); m.l(m.ramp(m.noise(.25, 7, .6), [(.3, (.022, .022, .024)), (.75, (.055, .054, .053))]), m.b.inputs['Base Color']); m.l(m.ramp(m.noise(.18, 5), [(.35, (.42,)*3), (.65, (.85,)*3)]), m.b.inputs['Roughness']); m.bump(m.noise(160, 3), .5, .006); M['asphalt'] = M['asphalt2'] = m.m
    def grass(name, a, b): m = Mat(name); m.l(m.ramp(m.noise(.12, 9, .7), [(.3, a), (.7, b)]), m.b.inputs['Base Color']); m.set(Roughness=.95).bump(m.noise(60, 5), .9, .03); M[name] = m.m
    grass('lawn', (.03, .07, .012), (.075, .13, .025)); grass('turf', (.03, .085, .02), (.05, .12, .03)); grass('terrain', (.04, .06, .015), (.11, .10, .05))
    # windows: glass that mirrors the sky by day; behind it lit rooms after dark, a different brightness for every pane
    m = Mat('glass'); m.set(Base_Color=(.012, .016, .02, 1), Roughness=.04); g = m.n('ShaderNodeNewGeometry'); isl = g.outputs['Random Per Island']; ob = m.n('ShaderNodeObjectInfo'); ad = m.n('ShaderNodeMath', operation='MULTIPLY_ADD'); m.l(ob.outputs['Random'], ad.inputs[0]); ad.inputs[1].default_value = 17.3; m.l(isl, ad.inputs[2]); fr = m.n('ShaderNodeMath', operation='FRACT'); m.l(ad.outputs[0], fr.inputs[0]); r = fr.outputs[0]; on = m.n('ShaderNodeMath', operation='GREATER_THAN'); m.l(r, on.inputs[0]); on.inputs[1].default_value = .42; c = m.ramp(r, [(0, (1, .36, .09)), (.7, (1, .46, .16)), (1, (1, .62, .30))]); cw = m.n('ShaderNodeTexWave'); cw.bands_direction = 'DIAGONAL'; cw.inputs['Scale'].default_value = 2.6; cw.inputs['Distortion'].default_value = 1.5; mp = m.n('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, .02); m.l(m.pos, mp.inputs[0]); m.l(mp.outputs[0], cw.inputs['Vector']); c = m.mul(m.mul(c, m.ramp(cw.outputs[0], [(0, (.45, .42, .40)), (1, (1, 1, 1))])), m.ramp(m.noise(.9, 3), [(.35, (.35, .32, .30)), (.62, (1.25, 1.2, 1.1))])); k = m.n('ShaderNodeMath', operation='MULTIPLY'); m.l(on.outputs[0], k.inputs[0]); v = m.n('ShaderNodeValue'); v.name = v.label = 'NIGHT'; v.outputs[0].default_value = 0; m.l(v.outputs[0], k.inputs[1]); m.l(c, m.b.inputs['Emission Color']); m.l(k.outputs[0], m.b.inputs['Emission Strength']); M['glass'] = m.m
    m = Mat('shop'); m.set(Base_Color=(.012, .014, .018, 1), Roughness=.05); m.l(m.ramp(m.noise(1.1, 2, squash=(1.2, 1, .7)), [(.30, (.20, .09, .04)), (.52, (.75, .40, .17)), (.68, (1, .72, .42))]), m.b.inputs['Emission Color']); v = m.n('ShaderNodeValue'); v.name = 'NIGHT'; v.outputs[0].default_value = .1; m.l(v.outputs[0], m.b.inputs['Emission Strength']); M['shop'] = m.m
    M['bglass'] = Mat('bglass').set(Base_Color=(.80, .90, .88, 1), Roughness=.03, Transmission_Weight=.95, IOR=1.2, Alpha=.45).m
    for n, col, d in (('led', (1, .50, .17, 1), .0), ('glow', (1, .72, .42, 1), .0), ('lamp', (1, .80, .55, 1), .0)): m = Mat(n); m.set(Base_Color=(.8, .78, .74, 1)); m.b.inputs['Emission Color'].default_value = col; v = m.n('ShaderNodeValue'); v.name = 'NIGHT'; v.outputs[0].default_value = 0; m.l(v.outputs[0], m.b.inputs['Emission Strength']); M[n] = m.m
    # water: rippled surface over a tinted volume
    m = Mat('water'); m.set(Base_Color=(.72, .95, .98, 1), Roughness=.02, Transmission_Weight=1.0, IOR=1.333); m.bump(m.noise(2.6, 4, .5), .22, .05); ab = m.n('ShaderNodeVolumeAbsorption'); ab.inputs['Color'].default_value = (.25, .78, .86, 1); ab.inputs['Density'].default_value = .42; m.l(ab.outputs[0], m.out.inputs['Volume']); M['water'] = m.m
    for i in 'ab':
        m = Mat('leaf_'+i); im = bpy.data.images.load(f'{ROOT}/public/tex/twig_{i}.webp'); im.pack(); t = m.n('ShaderNodeTexImage', image=im); h = m.n('ShaderNodeHueSaturation'); oi = m.n('ShaderNodeObjectInfo'); mr = m.n('ShaderNodeMapRange'); mr.inputs[3].default_value = .47; mr.inputs[4].default_value = .525; m.l(oi.outputs['Random'], mr.inputs[0]); m.l(mr.outputs[0], h.inputs['Hue']); h.inputs['Value'].default_value = 1.15; m.l(t.outputs['Color'], h.inputs['Color']); m.l(h.outputs[0], m.b.inputs['Base Color']); m.l(t.outputs['Alpha'], m.b.inputs['Alpha']); m.set(Roughness=.55); tr = m.n('ShaderNodeBsdfTranslucent'); m.l(h.outputs[0], tr.inputs['Color']); mx = m.n('ShaderNodeMixShader'); mx.inputs[0].default_value = .28; al = m.n('ShaderNodeMixShader'); tp = m.n('ShaderNodeBsdfTransparent'); m.l(t.outputs['Alpha'], al.inputs[0]); m.l(tp.outputs[0], al.inputs[1]); m.l(tr.outputs[0], al.inputs[2]); m.l(m.b.outputs[0], mx.inputs[1]); m.l(al.outputs[0], mx.inputs[2]); m.l(mx.outputs[0], m.out.inputs['Surface']); M['leaf_'+i] = m.m
    m = Mat('bark'); m.l(m.ramp(m.noise(9, 8, .7, squash=(1, 1, .15)), [(.3, (.05, .035, .022)), (.7, (.15, .115, .08))]), m.b.inputs['Base Color']); m.set(Roughness=.9).bump(m.noise(14, 6, squash=(1, 1, .2)), .8, .04); M['bark'] = m.m
    m = Mat('city'); b = m.n('ShaderNodeTexBrick'); b.offset = 0; b.inputs['Scale'].default_value = 1; b.inputs['Brick Width'].default_value = 3.4; b.inputs['Row Height'].default_value = 3.1; b.inputs['Mortar Size'].default_value = .75; b.inputs['Color1'].default_value = (.02, .03, .04, 1); b.inputs['Color2'].default_value = (.05, .06, .07, 1); oi = m.n('ShaderNodeObjectInfo'); m.l(m.ramp(oi.outputs['Random'], [(0, (.42, .36, .29)), (.5, (.38, .37, .36)), (1, (.5, .42, .32))]), b.inputs['Mortar']); uv = m.n('ShaderNodeUVMap'); m.l(uv.outputs[0], b.inputs['Vector']); m.l(b.outputs['Color'], m.b.inputs['Base Color']); m.set(Roughness=.6); wn = m.n('ShaderNodeTexWhiteNoise', noise_dimensions='2D'); sn = m.n('ShaderNodeVectorMath', operation='SNAP'); sn.inputs[1].default_value = (3.4, 3.1, 1); m.l(uv.outputs[0], sn.inputs[0]); m.l(sn.outputs[0], wn.inputs[0]); gt = m.n('ShaderNodeMath', operation='GREATER_THAN'); m.l(wn.outputs[0], gt.inputs[0]); gt.inputs[1].default_value = .62; inv = m.n('ShaderNodeMath', operation='SUBTRACT'); inv.inputs[0].default_value = 1; m.l(b.outputs['Fac'], inv.inputs[1]); k = m.n('ShaderNodeMath', operation='MULTIPLY'); m.l(gt.outputs[0], k.inputs[0]); m.l(inv.outputs[0], k.inputs[1]); v = m.n('ShaderNodeValue'); v.name = 'NIGHT'; v.outputs[0].default_value = 0; k2 = m.n('ShaderNodeMath', operation='MULTIPLY'); m.l(k.outputs[0], k2.inputs[0]); m.l(v.outputs[0], k2.inputs[1]); m.b.inputs['Emission Color'].default_value = (1, .74, .42, 1); m.l(k2.outputs[0], m.b.inputs['Emission Strength']); M['city'] = m.m
    def label(n, txt, bg, fg, em): m = Mat(n).set(Base_Color=bg, Roughness=.2); v = m.n('ShaderNodeValue'); v.name = 'NIGHT'; v.outputs[0].default_value = 0; m.b.inputs['Emission Color'].default_value = em; m.l(v.outputs[0], m.b.inputs['Emission Strength']); M[n] = m.m
    label('signglass', '', C('#3c6d9c'), None, (.25, .4, .6, 1)); label('greensign', '', C('#1d3f14'), None, (.05, .30, .04, 1)); gs = Mat.__new__(Mat); gs.m = M['greensign']; gs.t = gs.m.node_tree; gs.b = gs.t.nodes['Principled BSDF']; gs.pos = gs.n('ShaderNodeNewGeometry').outputs['Position']; hd = gs.ramp(gs.noise(16, 6, .7), [(.35, (.006, .018, .004)), (.7, (.06, .17, .03))]); gs.l(hd, gs.b.inputs['Base Color']); gs.l(hd, gs.b.inputs['Emission Color']); gs.bump(gs.noise(18, 5), 1., .05); label('text', '', (.9, .9, .9, 1), None, (1, 1, 1, 1)); label('textg', '', (.05, .55, .08, 1), None, (.1, 1, .15, 1)); return M
def scatter(name, plane, col, density, smin, smax, seed):
    """geometry nodes: random points on a face, a random tree from the collection on each"""
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N = g.nodes.new; i, o = N('NodeGroupInput'), N('NodeGroupOutput'); d = N('GeometryNodeDistributePointsOnFaces'); d.distribute_method = 'POISSON'; d.inputs['Distance Min'].default_value = 3.4; d.inputs['Density Max'].default_value = density; d.inputs['Seed'].default_value = seed; ci = N('GeometryNodeCollectionInfo'); ci.inputs['Collection'].default_value = col; ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True; ip = N('GeometryNodeInstanceOnPoints'); ip.inputs['Pick Instance'].default_value = True; rs = N('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'; sk = lambda q, n: next(x for x in q if x.name == n and x.enabled); sk(rs.inputs, 'Min').default_value = smin; sk(rs.inputs, 'Max').default_value = smax; rr = N('FunctionNodeRandomValue'); rr.data_type = 'FLOAT_VECTOR'; sk(rr.inputs, 'Min').default_value = (0, 0, 0); sk(rr.inputs, 'Max').default_value = (.05, .05, 6.28); L = g.links.new; L(i.outputs[0], d.inputs['Mesh']); L(d.outputs['Points'], ip.inputs['Points']); L(ci.outputs[0], ip.inputs['Instance']); L(sk(rs.outputs, 'Value'), ip.inputs['Scale']); L(sk(rr.outputs, 'Value'), ip.inputs['Rotation']); L(ip.outputs[0], o.inputs[0]); m = plane.modifiers.new(name, 'NODES'); m.node_group = g
def grid(name, x0, x1, y0, y1, st, mat, col, z=0, hole=None):
    X, Y = np.meshgrid(np.arange(x0, x1+1e-6, st), np.arange(y0, y1+1e-6, st)); nx = X.shape[1]; P = np.c_[X.ravel(), Y.ravel(), np.full(X.size, z)]; F = [(j*nx+i, j*nx+i+1, (j+1)*nx+i+1, (j+1)*nx+i) for j in range(X.shape[0]-1) for i in range(nx-1) if not (hole and hole(X[j, i]+st/2, Y[j, i]+st/2))]; me = bpy.data.meshes.new(name); me.from_pydata(P.tolist(), [], F); me.materials.append(mat); me.update(); return obj(me, col)
def build(out):
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; M = materials(); D = json.load(open(ROOT+'/public/model/scene.json')); H, b, at = binfile('exterior.bin'); by = {}
    for v in ('typical', 'podium', 'refuge', 'top'): by[v] = {k: mesh(f'{v}_{k}', *part(b, at, e), M[k]) for k, e in H[v].items()}
    tower = coll('Tower storeys'); empty = bpy.data.objects.new
    for f in range(D['first'], D['last']+1):
        c = coll(f'Floor {f:02d}', tower)
        for k, me in by[D['variant'].get(str(f), 'typical')].items(): obj(me, c, (0, 0, D['podium']+(f-D['first'])*D['fh']))
    for s, n in (('struct', 'Podium, frames and roof'), ('site', 'Site'), ('deck', 'Podium garden')):
        c = coll(n)
        for k, e in H[s].items():
            if k in ('signs0', 'signs1', 'terrain'): continue
            P, U, I = part(b, at, e)
            if k == 'water':       # give the pool a body, so light is absorbed with depth
                me = mesh('water', P, U, I, M['water']); o = obj(me, c); m = o.modifiers.new('depth', 'SOLIDIFY'); m.thickness = 1.15; m.offset = -1; continue
            obj(mesh(f'{s}_{k}', P, U, I, M[k]), c)
    # names on the front
    c = coll('Signs'); names = [['CAFÉ', 'ORGANIC', 'BAKERY', 'PHARMA+', 'OPTICS', 'SUPERMART', 'FLORIST', 'BOOKS', 'FASHION', 'SALON'], ['STUDIO', 'FITNESS', 'DENTAL', 'TUTORS', 'TRAVEL', 'HOME DÉCOR', 'JEWELS', 'KIDS', 'ELECTRONICS', 'SPA']]; SX = [0, 43, 90, 137, 180, 222, 292, 335, 377, 447, 490]
    def text(t, loc, size, mat, rot=(math.pi/2, 0, 0)): cu = bpy.data.curves.new(t, 'FONT'); cu.body = t; cu.size = size; cu.align_x = cu.align_y = 'CENTER'; cu.extrude = .02; cu.materials.append(M[mat]); o = bpy.data.objects.new(t, cu); o.location = loc; o.rotation_euler = rot; c.objects.link(o); return o
    for l in (0, 1):
        P, U, I = part(b, at, H['struct'][f'signs{l}']); x0, x1 = P[:, 0].min(), P[:, 0].max()
        for i, n in enumerate(names[l]): text(n, (x0+(SX[i]+SX[i+1])/980*(x1-x0), P[:, 1].min()-.03, P[:, 2].mean()), .46, 'text')
    P, U, I = part(b, at, H['struct']['signglass']); mid = (P.min(0)+P.max(0))/2; w = np.ptp(P[:, 0]); text('SHREEJI', (mid[0]-w*.2, P[:, 1].min()-.04, mid[2]), w*.125, 'text'); text('GREENS', (mid[0]+w*.24, P[:, 1].min()-.04, mid[2]), w*.125, 'textg')
    P, U, I = part(b, at, H['site']['greensign']); f = [P[t].mean(0) for t in I if abs(np.cross(P[t[1]]-P[t[0]], P[t[2]]-P[t[0]])[1]) > 1e-4]; f = np.array(f); fr = f[f[:, 1] < np.median(f[:, 1])+.2]
    for lo_, hi_ in ((-99, 0), (0, 99)):       # name on each entrance sign
        q = P[(P[:, 0] > lo_) & (P[:, 0] < hi_)]
        if len(q): x_, z_, y_ = (q[:, 0].min()+q[:, 0].max())/2, (q[:, 2].min()+q[:, 2].max())/2, q[:, 1].min()-.05; w_ = np.ptp(q[:, 0]); text('SHREEJI', (x_, y_, z_+w_*.11), w_*.17, 'text'); text('GREENS', (x_, y_, z_-w_*.11), w_*.17, 'text')
    # trees grown for the tour, scattered by geometry nodes
    TH, tb, ta = binfile('trees.bin'); hid = bpy.data.collections.new('Tree library'); trees = {}
    for k, lf in (('oak', 'a'), ('ash', 'b'), ('small', 'b')):
        J = []
        for n in ('bark', 'leaf'):
            e = TH[k][n]; q = np.frombuffer(tb, '<i2', e['n']*4, ta+e['p']).reshape(-1, 4)[:, :3]/16000; u = np.frombuffer(tb, '<u2', e['n']*2, ta+e['uv']).reshape(-1, 2)/65535*e['um']; I = np.frombuffer(tb, '<u4' if e['i32'] else '<u2', e['k'], ta+e['i']).reshape(-1, 3); u = np.c_[u[:, 0], 1-u[:, 1]] if n == 'leaf' else u; J.append((np.c_[q[:, 0], -q[:, 2], q[:, 1]], u, I))
        P = np.r_[J[0][0], J[1][0]]; U = np.r_[J[0][1], J[1][1]]; I = np.r_[J[0][2], J[1][2]+len(J[0][0])]; me = mesh('tree_'+k, P, U, I, M['bark']); me.materials.append(M['leaf_'+lf]); mi = np.array([1 if p.vertices[0] >= len(J[0][0]) else 0 for p in me.polygons]); me.polygons.foreach_set('material_index', mi); me.polygons.foreach_set('use_smooth', mi == 0); trees[k] = bpy.data.objects.new('tree_'+k, me); hid.objects.link(trees[k])
    lib = bpy.data.collections.new('Woodland trees'); [lib.objects.link(trees[k]) for k in ('oak', 'ash')]
    keep = lambda x, y: (-26 < x < 26 and -46 < y < 57) or (-73 < y < -41) or (-90 < x < 40 and -112 < y < -41) or (-91 < x < -77 and -46 < y < 173)
    L = coll('Landscape'); g = grid('Ground', -440, 440, -440, 440, 8, M['terrain'], L, -.45, lambda x, y: (-24 < x < 24 and -44 < y < 54) or (-73 < y < -41)); tx = bpy.data.textures.new('ground noise', 'CLOUDS'); tx.noise_scale = 34; tx.noise_depth = 5; d = g.modifiers.new('noise displacement', 'DISPLACE'); d.texture = tx; d.strength = 1.6; d.mid_level = .72; d.texture_coords = 'GLOBAL'
    w = grid('Woodland', -300, 300, -300, 300, 10, M['terrain'], L, -.6, keep); scatter('Scatter trees', w, lib, .021, 7.5, 13, 3)
    I_ = D['inst']; q3 = lambda p: (p[0], -p[2], p[1])
    for k, key, s in (('ash', 'street', 9.5), ('small', 'small', 3.7)):
        for i, p in enumerate(I_[key]): o = bpy.data.objects.new(key, trees[k].data); o.location = q3(p); sc_ = s*(p[3] if key == 'small' and len(p) > 3 else 1); o.scale = (sc_,)*3; o.rotation_euler[2] = i*2.4; L.objects.link(o)
    for key, s in (('shrub', 1.5), ('column', 2.6)):
        for i, p in enumerate(I_[key]): o = bpy.data.objects.new(key, trees['small'].data); o.location = Vector(q3(p))-Vector((0, 0, .45*s)); o.scale = (s*(.8 if key == 'column' else 1.1), s*(.8 if key == 'column' else 1.1), s*1.15); o.rotation_euler[2] = i*1.7; L.objects.link(o)
    r = np.random.default_rng(4)
    for x, y, z, wd, l, h in I_['hedge']:
        for i in range(int(wd*l*5)): o = bpy.data.objects.new('hedge', trees['small'].data); o.location = (x+(r.random()-.5)*wd, -(z+(r.random()-.5)*l), y-.4); k = .85+.35*r.random(); o.scale = (k, k, k); o.rotation_euler[2] = r.random()*6; L.objects.link(o)
    # palms: arching fronds with single leaflets
    V, F, m0 = [], [], []
    def quad(a, b_, c_, d_): i = len(V); V.extend((a, b_, c_, d_)); F.append((i, i+1, i+2, i+3))
    for k in range(20):
        a = k*2.4; up = 1.15-k*.07; L_ = 2.5; p = Vector((0, 0, 5.2)); an = up; pts = [p]
        for s in range(12): p = p+Vector((math.cos(a)*math.cos(an), math.sin(a)*math.cos(an), math.sin(an)))*L_/12; an -= .13; pts.append(p)
        sd = Vector((-math.sin(a), math.cos(a), 0))
        for j in range(46):
            t = .12+.86*j/45; q = min(11, int(t*12)); o = pts[q].lerp(pts[q+1], t*12-q); d_ = (pts[q+1]-pts[q]).normalized(); l = .62*math.sin(math.pi*min(1, .2+t*.78))**.7
            for sg in (-1, 1): e = o+(sd*sg*.85+d_*.55+Vector((0, 0, -.25))).normalized()*l; wv = d_*.022; quad(o-wv, o+wv, e+wv*.2, e-wv*.2)
    lm = Mat('palm leaf').set(Base_Color=(.05, .11, .02, 1), Roughness=.45); fr = bpy.data.meshes.new('palm fronds'); fr.from_pydata([tuple(v) for v in V], [], F); fr.materials.append(lm.m); bpy.ops.mesh.primitive_cylinder_add(vertices=14, radius=.16, depth=5.3, location=(0, 0, 2.6)); tk = bpy.context.object; tk.data.materials.append(M['bark']); tm = tk.data; bpy.data.objects.remove(tk)
    for i, p in enumerate(I_['palm']):
        for me, dz in ((fr, 0), (tm, 2.6)): o = bpy.data.objects.new('palm', me); s = p[3]; o.location = Vector(q3(p))+Vector((0, 0, dz*s)); o.scale = (s, s, s); o.rotation_euler[2] = i*1.3; L.objects.link(o)
    # neighbours and hills
    n = coll('City'); r = random.Random(5); done = [(262, -16, 24, 34, 46), (236, 128, 26, 22, 34), (-268, -20, 24, 34, 40), (-250, 120, 24, 28, 54), (-98, 262, 28, 20, 44), (52, 268, 22, 24, 38), (150, 240, 30, 20, 58)]
    while len(done) < 90: a, q = r.random()*6.283, 285+420*r.random(); done.append((math.cos(a)*q, math.sin(a)*q, r.uniform(16, 34), r.uniform(16, 30), r.uniform(14, 85)))
    for x, y, wx, wy, h in done:
        if -78 < y < -38: continue
        for sx, sy, hh in ((.8, 1, h), (1, .62, h-2)): 
            a, b_ = wx*sx/2, wy*sy/2; P = [(-a, -b_, 0), (a, -b_, 0), (a, b_, 0), (-a, b_, 0), (-a, -b_, hh), (a, -b_, hh), (a, b_, hh), (-a, b_, hh)]; me = bpy.data.meshes.new('block'); me.from_pydata(P, [], [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]); uv = me.uv_layers.new(name='UVMap'); k = 0
            for f in me.polygons:
                for li in f.loop_indices: v = Vector(P[me.loops[li].vertex_index]); uv.data[li].uv = (.1, .1) if f.index == 4 else ((v.x if f.index in (0, 2) else v.y)+40, v.z)
            me.materials.append(M['city']); obj(me, n, (x, y, -.5))
    hl = Mat('hills'); hl.l(hl.ramp(hl.noise(.03, 8, .7), [(.3, (.03, .05, .02)), (.7, (.10, .11, .05))]), hl.b.inputs['Base Color']); hl.set(Roughness=1); A, Rn = 720, 40; P = [(math.cos(i/A*2*math.pi)*(720+j*16), math.sin(i/A*2*math.pi)*(720+j*16), -6) for j in range(Rn+1) for i in range(A)]; me = bpy.data.meshes.new('Hills'); me.from_pydata(P, [], [(j*A+i, j*A+(i+1) % A, (j+1)*A+(i+1) % A, (j+1)*A+i) for j in range(Rn) for i in range(A)]); me.materials.append(hl.m); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); o = obj(me, n); tx = bpy.data.textures.new('ridge noise', 'MUSGRAVE'); tx.musgrave_type = 'RIDGED_MULTIFRACTAL'; tx.noise_scale = 330; tx.octaves = 4; d = o.modifiers.new('noise displacement', 'DISPLACE'); d.texture = tx; d.strength = 46; d.mid_level = .3; d.texture_coords = 'GLOBAL'; d.direction = 'Z'
    # street lamps with real light, cars from the plan positions
    s = coll('Street'); road = coll('Cars')
    for x, y, z, rt in I_['lamp']:
        for dd, ln, z0 in ((.09, 8.6, 4.3),): bpy.ops.mesh.primitive_cylinder_add(vertices=10, radius=dd, depth=ln, location=(x, -z, z0)); o = bpy.context.object; o.data.materials.append(M['alu']); [c_.objects.unlink(o) for c_ in o.users_collection]; s.objects.link(o)
        dx, dy = math.sin(rt)*1.9, -math.cos(rt)*1.9; ld = bpy.data.lights.new('street lamp', 'SPOT'); ld.energy = 0; ld['night'] = 2600; ld.color = (1, .72, .42); ld.spot_size = 2.1; ld.spot_blend = .7; ld.shadow_soft_size = .18; o = bpy.data.objects.new('street lamp', ld); o.location = (x+dx, -z+dy, 8.5); s.objects.link(o)
    def car(col, loc, rot):
        bm = [((0, 0, .62), (4.25, 1.75, .62), .16), ((.15, 0, 1.13), (2.3, 1.5, .55), .22)]
        e = bpy.data.objects.new('car', None); e.location = loc; e.rotation_euler[2] = rot; road.objects.link(e)
        for i, (p, sz, bv) in enumerate(bm):
            bpy.ops.mesh.primitive_cube_add(size=1); o = bpy.context.object; o.scale = sz; bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.location = p; o.parent = e; m = o.modifiers.new('b', 'BEVEL'); m.width = bv; m.segments = 4; o.data.materials.append(col if i == 0 else M['marble']); [c_.objects.unlink(o) for c_ in o.users_collection]; road.objects.link(o)
        for sx in (-1.35, 1.35):
            for sy in (-.8, .8): bpy.ops.mesh.primitive_cylinder_add(vertices=18, radius=.33, depth=.22, rotation=(math.pi/2, 0, 0)); o = bpy.context.object; o.location = (sx, sy, .33); o.parent = e; o.data.materials.append(M['dark']); [c_.objects.unlink(o) for c_ in o.users_collection]; road.objects.link(o)
    pc = [Mat(f'car paint {i}').set(Base_Color=C(h), Roughness=.25, Metallic=.3, Coat_Weight=1).m for i, h in enumerate(('#f1f1ee', '#b9bdc1', '#2c2f33', '#8f1d1f', '#1f3d63'))]
    for i, p in enumerate(I_['car']): car(pc[i % 5], q3(p), p[3])
    # lamps in the pool walls
    lo, hi = np.array(H['deck']['water']['lo']), None; P, U, I = part(b, at, H['deck']['water']); lo, hi = P.min(0), P.max(0)
    for i in range(6):
        for sx in (0, 1): ld = bpy.data.lights.new('pool lamp', 'POINT'); ld.energy = 0; ld['night'] = 26; ld.color = (.55, .92, 1); ld.shadow_soft_size = .1; o = bpy.data.objects.new('pool lamp', ld); o.location = (lo[0]+.35+sx*(hi[0]-lo[0]-.7), lo[1]+(i+.5)/6*(hi[1]-lo[1]), hi[2]-.5); s.objects.link(o)
    # drifting dust and fireflies: a particle system over the garden
    pt = coll('Particles'); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=.018, location=(0, 0, -40)); sp = bpy.context.object; sp.name = 'firefly'; sp.data.materials.append(M['glow']); [c_.objects.unlink(sp) for c_ in sp.users_collection]; pt.objects.link(sp); em = grid('Dust emitter', -17, 9, -26, 28, 13, M['deck'], pt, 9.8); em.show_instancer_for_render = False; ps = em.modifiers.new('dust', 'PARTICLE_SYSTEM').particle_system.settings; ps.count = 260; ps.frame_start = -200; ps.frame_end = 0; ps.lifetime = 400; ps.physics_type = 'NEWTON'; ps.effector_weights.gravity = 0; ps.normal_factor = .012; ps.brownian_factor = .35; ps.render_type = 'OBJECT'; ps.instance_object = sp; ps.particle_size = 1; ps.size_random = .7
    # sky, haze, sun
    W = bpy.data.worlds.new('Sky'); sc.world = W; W.use_nodes = True; t = W.node_tree; sk = t.nodes.new('ShaderNodeTexSky'); sk.name = 'SKY'; t.links.new(sk.outputs[0], t.nodes['Background'].inputs[0]); hz = Mat('haze'); hz.t.nodes.remove(hz.b); v = hz.n('ShaderNodeVolumePrincipled'); v.name = 'HAZE'; v.inputs['Density'].default_value = .0009; v.inputs['Anisotropy'].default_value = .55; hz.l(v.outputs[0], hz.out.inputs['Volume']); bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 60)); o = bpy.context.object; o.name = 'Haze'; o.scale = (1500, 1500, 130); o.data.materials.append(hz.m); o.display_type = 'WIRE'
    sl = bpy.data.lights.new('Sun', 'SUN'); so = bpy.data.objects.new('Sun', sl); sc.collection.objects.link(so)
    for n_, (loc, tg, lens) in CAMS.items(): n_ = 'Camera '+n_; cd = bpy.data.cameras.new(n_); cd.lens = lens; cd.clip_end = 4000; cd.clip_start = .05; co = bpy.data.objects.new(n_, cd); co.location = loc; co.rotation_euler = (Vector(tg)-Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(co)
    sc.camera = bpy.data.objects['Camera hero']; sc.render.engine = 'CYCLES'; sc.cycles.samples = 256; sc.cycles.use_denoising = True; sc.cycles.volume_step_rate = 4; sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 24; sc.cycles.caustics_refractive = False; sc.cycles.sample_clamp_indirect = 6; sc.render.resolution_x = 1920; sc.render.resolution_y = 1080; sc.view_settings.view_transform = 'AgX'; hour('dusk'); post(sc)
    for w_ in bpy.data.screens: pass
    bpy.ops.wm.save_as_mainfile(filepath=out, compress=True); print('saved', out, os.path.getsize(out)//1024, 'KB', len(bpy.data.objects), 'objects')
def hour(h):
    sc = bpy.context.scene; el, az, st = SUN[h]; night = {'morning': 0, 'dusk': .75, 'night': 1}[h]; sk = sc.world.node_tree.nodes['SKY']; types = [i.identifier for i in sk.bl_rna.properties['sky_type'].enum_items]; sk.sky_type = next(x for x in ('MULTIPLE_SCATTERING', 'NISHITA', 'SINGLE_SCATTERING') if x in types); sk.sun_disc = False; sk.sun_elevation = math.radians(max(el, -1.5)); sk.sun_rotation = math.radians(90-az) % (2*math.pi); bg = sc.world.node_tree.nodes['Background']; bg.inputs[1].default_value = {'morning': .34, 'dusk': .26, 'night': .05}[h]
    s = bpy.data.objects['Sun']; d = Vector((math.cos(math.radians(az))*math.cos(math.radians(el)), math.sin(math.radians(az))*math.cos(math.radians(el)), math.sin(math.radians(max(el, 1))))); s.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); s.data.energy = {'morning': 6.5, 'dusk': 1.6, 'night': .08}[h]; s.data.color = {'morning': (1, .80, .58), 'dusk': (1, .48, .22), 'night': (.55, .68, 1)}[h]; s.data.angle = math.radians(.8)
    k = {'glass': (.0, .85, 1.1), 'shop': (.03, 1.1, 1.4), 'led': (0, 5, 6), 'glow': (0, 9, 16), 'lamp': (0, 20, 30), 'city': (0, .35, .45), 'signglass': (0, .25, .3), 'greensign': (0, .9, 1.0), 'text': (.1, 2.4, 2.6), 'textg': (.1, 2.2, 2.4)}; i = ('morning', 'dusk', 'night').index(h)
    for n, v in k.items():
        if n in bpy.data.materials: bpy.data.materials[n].node_tree.nodes['NIGHT'].outputs[0].default_value = v[i]
    for l in bpy.data.lights:
        if 'night' in l: l.energy = l['night']*night
    bpy.data.materials['haze'].node_tree.nodes['HAZE'].inputs['Density'].default_value = {'morning': .0011, 'dusk': .0010, 'night': .0008}[h]; sc.view_settings.exposure = {'morning': .35, 'dusk': .7, 'night': 1.35}[h]; sc.view_settings.look = 'AgX - Medium High Contrast' if 'AgX - Medium High Contrast' in [l.identifier for l in sc.view_settings.bl_rna.properties['look'].enum_items] else sc.view_settings.look
def post(sc):
    """bloom and colour grading in the compositor"""
    try:
        if hasattr(sc, 'compositing_node_group'): t = bpy.data.node_groups.new('Bloom and grade', 'CompositorNodeTree'); sc.compositing_node_group = t; t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor'); out = t.nodes.new('NodeGroupOutput')
        else: sc.use_nodes = True; t = sc.node_tree; t.nodes.clear(); out = t.nodes.new('CompositorNodeComposite')
        r = t.nodes.new('CompositorNodeRLayers'); g = t.nodes.new('CompositorNodeGlare'); t.links.new(r.outputs['Image'], g.inputs['Image'])
        if 'Type' in g.inputs: g.inputs['Type'].default_value = 'Bloom'; g.inputs['Threshold'].default_value = 1.1; g.inputs['Strength'].default_value = .35; g.inputs['Size'].default_value = .5
        else: g.glare_type = 'BLOOM'
        c = t.nodes.new('CompositorNodeColorBalance'); im = 'Image' if 'Image' in c.inputs else 1; t.links.new(g.outputs['Image'], c.inputs[im])
        for n, v in (('Gamma', (1.0, 1.0, 1.02, 1)), ('Gain', (1.05, 1.0, .95, 1))):
            for q in c.inputs:
                if q.name == n and q.type == 'RGBA': q.default_value = v
        t.links.new(c.outputs['Image'], out.inputs[0])
    except Exception as e: print('compositor:', e)
if __name__ == '__main__':
    if sys.argv[1] == 'render':
        _, _, f, cam, h, png, *r = sys.argv; bpy.ops.wm.open_mainfile(filepath=f); sc = bpy.context.scene; sc.camera = bpy.data.objects['Camera '+cam]; sc.render.compositor_device = 'CPU'; hour(h); w = int(r[0]) if r else 1920; sc.render.resolution_x = w; sc.render.resolution_y = w*9//16; sc.cycles.samples = int(r[1]) if len(r) > 1 else 128; sc.render.filepath = png; sc.frame_set(1); bpy.ops.render.render(write_still=True)
    else: build(sys.argv[1])
