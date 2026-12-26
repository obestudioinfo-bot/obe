"""Trees for the site, modelled in Blender: a leaf twig is built and rendered to a texture with alpha, trunks and crowns are grown procedurally.
usage: trees.py leaf | trees.py grow      -> public/tex/twig_a.webp, twig_b.webp, public/model/trees.bin"""
import bpy, sys, os, math, json, struct, numpy as np
from mathutils import Vector, Matrix
from PIL import Image
from scipy.ndimage import distance_transform_edt
ROOT = os.path.abspath(__file__+'/../../..')
def twig(name, seed, n, L, W, cols, droop):
    """a leafy twig filling a unit square, rendered straight on"""
    bpy.ops.wm.read_factory_settings(use_empty=True); r = np.random.default_rng(seed); s = bpy.context.scene
    def leaf(p, d, up, l, w, c):
        d = d.normalized(); sx = d.cross(up).normalized(); nz = sx.cross(d); V, F = [], []; m = 7
        for i in range(m+1):
            t = i/m; b = w*math.sin(math.pi*t**.75)**.9*(1-.12*t); o = p+d*l*t-nz*droop*l*t*t
            for k in (-1, 0, 1): V.append(o+sx*b*k*.5+nz*(abs(k)*b*.16))
        for i in range(m):
            for k in (0, 1): a = i*3+k; F.append((a, a+1, a+4, a+3))
        me = bpy.data.meshes.new('l'); me.from_pydata([tuple(v) for v in V], [], F); me.polygons.foreach_set('use_smooth', [True]*len(F)); o = bpy.data.objects.new('l', me); bpy.context.collection.objects.link(o); k = int(r.integers(len(cols))); me.materials.append(M[k])
    M = []
    for c in cols:
        m = bpy.data.materials.new('m'); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .55; b.inputs['Transmission Weight'].default_value = 0; M.append(m)
    wd = bpy.data.materials.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (.09, .065, .04, 1)
    for b in range(9):       # side shoots
        a = (b-4)*.31+r.normal()*.08; q = Vector(((b-4)*.02, .06*(b % 3), -.44)); d = Vector((math.sin(a), 0, math.cos(a))); ln = .88-.055*abs(b-4)-.12*(b % 2); pts = [q+d*ln*t+Vector((.05*math.sin(t*4+b), 0, -.03*t*t*abs(b-4))) for t in np.linspace(0, 1, 9)]
        cu = bpy.data.curves.new('c', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .0045; sp = cu.splines.new('POLY'); sp.points.add(8); [setattr(sp.points[i], 'co', (*p, 1)) for i, p in enumerate(pts)]; o = bpy.data.objects.new('c', cu); cu.materials.append(wd); bpy.context.collection.objects.link(o)
        for i in range(n):
            t = .22+.78*(i+.5)/n; k = min(7, int(t*8)); p = pts[k].lerp(pts[k+1], t*8-k); side = 1 if i % 2 else -1; an = a+side*(.95-.5*t)+r.normal()*.18; leaf(p+Vector((0, r.normal()*.04, 0)), Vector((math.sin(an), r.normal()*.35, math.cos(an))), Vector((r.normal()*.35, -1, r.normal()*.3)), L*(.75+.5*r.random()), W*(.8+.4*r.random()), None)
    c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = 1.12; co = bpy.data.objects.new('c', c); co.location = (0, -4, 0); co.rotation_euler = (math.pi/2, 0, 0); bpy.context.collection.objects.link(co); s.camera = co
    w = bpy.data.worlds.new('w'); s.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .9; l = bpy.data.lights.new('s', 'SUN'); l.energy = 1.1; l.angle = .4; lo = bpy.data.objects.new('s', l); lo.rotation_euler = (.75, .25, 0); bpy.context.collection.objects.link(lo)
    s.render.engine = 'CYCLES'; s.cycles.samples = 48; s.render.film_transparent = True; s.render.resolution_x = s.render.resolution_y = 768; s.view_settings.view_transform = 'Standard'; s.render.image_settings.color_mode = 'RGBA'; f = f'/tmp/{name}.png'; s.render.filepath = f; bpy.ops.render.render(write_still=True)
    im = np.asarray(Image.open(f).convert('RGBA')).astype(float); a = im[..., 3]; ix = distance_transform_edt(a < 200, return_distances=False, return_indices=True); rgb = im[..., :3][tuple(ix)]; out = np.dstack([rgb, a]).astype('u1'); Image.fromarray(out).resize((512, 512), 3).save(f'{ROOT}/public/tex/{name}.webp', quality=88, method=6); print(name, 'cover', round((a > 110).mean(), 2))
# ------------------------------------------------------------------ growth
def grow(seed, H, trunk, spread, levels, kids, card, ncards, lean=.12, crown=.35):
    r = np.random.default_rng(seed); V, N, T, F = [], [], [], []; tips = []
    def limb(p, d, L, R, lv):
        k = 6 if lv == 0 else 4 if lv == 1 else 3; seg = 7 if lv == 0 else 5 if lv == 1 else 3; P = [p]; D = [d]
        for i in range(seg): d = (d+Vector(r.normal(size=3))*lean*(1+.5*lv)+Vector((0, 0, .10 if lv else .05))).normalized(); p = p+d*L/seg; P.append(p); D.append(d)
        b = len(V); n = [9, 6, 4, 3][min(lv, 3)]
        for i, (q, e) in enumerate(zip(P, D)):
            a = e.orthogonal().normalized(); c = e.cross(a); rr = R*(1-.62*i/seg)*(1.35 if lv == 0 and i == 0 else 1)
            for j in range(n+1): t = 2*math.pi*j/n; w = a*math.cos(t)+c*math.sin(t); V.append(q+w*rr); N.append(w); T.append((j/n*max(1, round(R*16)), i/seg*L*.5))
        for i in range(seg):
            for j in range(n): x = b+i*(n+1)+j; F.append((x, x+1, x+n+2)); F.append((x, x+n+2, x+n+1))
        if lv >= levels: tips.extend(P[1:]); return
        for i in range(kids[lv]):
            t = crown+(1-crown)*(i+.6*r.random())/kids[lv] if lv == 0 else .3+.7*(i+r.random())/kids[lv]; j = min(seg-1, int(t*seg)); q = P[j].lerp(P[j+1], t*seg-j); az = i*2.4+r.random()*.7; e = D[j]; a = e.orthogonal().normalized(); c = e.cross(a); w = (a*math.cos(az)+c*math.sin(az)); tilt = spread[lv]*(1.1-.45*t if lv == 0 else 1); limb(q, (e*math.cos(tilt)+w*math.sin(tilt)).normalized(), L*(.62-.22*t if lv == 0 else .55)*(.85+.3*r.random()), R*(.5 if lv == 0 else .55)*(1-.35*t), lv+1)
        tips.append(P[-1])
    limb(Vector((0, 0, 0)), Vector((0, 0, 1)), H*trunk, H*.021, 0)
    P = np.array([t[:] for t in tips]); c = P.mean(0); c[2] = P[:, 2].min()*.55+P[:, 2].max()*.45-(np.ptp(P[:, 2])*.2); ix = r.choice(len(P), ncards, replace=len(P) < ncards); LV, LN, LT, LF = [], [], [], []
    for q in P[ix]:
        q = q+r.normal(size=3)*card*.22; o = q-c; o /= np.linalg.norm(o)+1e-6; s = card*(.75+.5*r.random()); u = np.array([*(r.normal(size=2)*.8+o[:2]*.9), .55+.5*r.random()]); u /= np.linalg.norm(u); f = np.cross(u, r.normal(size=3)); f /= np.linalg.norm(f); b = len(LV)
        for x, y in ((-1, 0), (1, 0), (1, 1), (-1, 1)): v = q+f*x*s*.5+u*(y-.3)*s; LV.append(v); m = (v-c); m /= np.linalg.norm(m)+1e-6; m = m*.8+np.array([0, 0, .35]); LN.append(m/np.linalg.norm(m)); LT.append((x*.5+.5, 1-y))
        LF += [(b, b+1, b+2), (b, b+2, b+3)]
    return (np.array([v[:] for v in V]), np.array([n[:] for n in N]), np.array(T), np.array(F)), (np.array(LV), np.array(LN), np.array(LT), np.array(LF))
if __name__ == '__main__':
    if sys.argv[1] == 'leaf':
        twig('twig_a', 3, 25, .125, .062, [(.055, .115, .022), (.075, .145, .03), (.045, .09, .02), (.10, .165, .035), (.13, .17, .045)], .25)
        twig('twig_b', 8, 32, .13, .036, [(.06, .105, .03), (.085, .135, .035), (.05, .085, .025), (.12, .16, .05)], .35)
    else:
        defs = {'oak': grow(11, 10, .72, (1.0, .8), 2, (13, 6), 1.6, 560, .10, .26), 'ash': grow(5, 10, .8, (.78, .7), 2, (14, 5), 1.5, 520, .08, .3), 'small': grow(9, 5, .66, (.85, .8), 2, (8, 4), 1.05, 230, .13, .3), 'far': grow(21, 8, .7, (.95,), 1, (9,), 3.3, 32, .1, .28), 'far2': grow(33, 9, .78, (.7,), 1, (9,), 3.1, 31, .1, .3)}
        head, B, off = {}, [], 0
        def put(a):
            global off
            b = a.tobytes(); b += b'\0'*(-len(b) % 4); B.append(b); o = off; off += len(b); return o
        for k, parts in defs.items():
            H = max(parts[0][0][:, 2].max(), parts[1][0][:, 2].max()); head[k] = {}
            for n, (P, N, T, F) in zip(('bark', 'leaf'), parts):
                um = max(1, float(np.abs(T).max())); q = np.c_[P[:, [0, 2]], -P[:, 1]]/H*16000; m = np.c_[N[:, [0, 2]], -N[:, 1]]; I = F.ravel(); big = len(P) > 65535; head[k][n] = dict(n=len(P), k=len(I), p=put(np.c_[q, np.zeros(len(q))].round().clip(-32767, 32767).astype('<i2')), nr=put((np.c_[m, np.zeros(len(m))]*127).round().clip(-127, 127).astype('i1')), uv=put((np.abs(T)/um*65535).round().astype('<u2')), um=um, i=put(I.astype('<u4' if big else '<u2')), i32=int(big)); print(k, n, 'tris', len(F))
        h = json.dumps(head).encode(); h += b' '*(-len(h) % 4); open(ROOT+'/public/model/trees.bin', 'wb').write(struct.pack('<I', len(h))+h+b''.join(B)); print('KB', off//1024)
