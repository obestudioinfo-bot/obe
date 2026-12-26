"""Furniture modelled in Blender for the 3D tour: sofas, beds, chairs, plants and small decoration.
Upholstery is inflated and bedding is draped with Blender's cloth solver, frames are bevelled, everything is written to public/model/props.bin.
usage: python tools/blender/props.py [name ...]      (needs the `bpy` package; each piece is cached in .cache/props)
Blender: x along the wall, -y into the room, z up. In the tour: x, +z into the room, y up; origin on the floor in the middle of the footprint."""
import bpy, bmesh, sys, os, math, json, pickle, numpy as np
from mathutils import Vector, Matrix, noise
ROOT = os.path.abspath(__file__+'/../../..'); CACHE = ROOT+'/.cache/props'; os.makedirs(CACHE, exist_ok=True); pi = math.pi
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.frame_end = 80
def new(name, verts, faces, mat, smooth=True):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces]); me.update(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o['m'] = mat
    if smooth: me.polygons.foreach_set('use_smooth', [True]*len(me.polygons))
    return o
def box(mat, w, d, h, x=0, y=0, z=0, r=.01, seg=2, rot=(0,0,0)):
    """bevelled box, z = underside"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.scale(bm, vec=(w, d, h), verts=bm.verts); r = min(r, w/2.05, d/2.05, h/2.05)
    if r > 0: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=r, segments=seg, profile=.5, affect='EDGES')
    me = bpy.data.meshes.new('b'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('b', me); bpy.context.collection.objects.link(o); o['m'] = mat; o.matrix_world = Matrix.Translation((x, y, z+h/2)) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X'); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); return o
def cyl(mat, r0, r1, h, x=0, y=0, z=0, n=14, tilt=(0,0)):
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=n, radius1=r0, radius2=r1, depth=h); me = bpy.data.meshes.new('c'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('c', me); bpy.context.collection.objects.link(o); o['m'] = mat; o.matrix_world = Matrix.Translation((x, y, z+h/2)) @ Matrix.Rotation(tilt[0], 4, 'X') @ Matrix.Rotation(tilt[1], 4, 'Y'); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); return o
def lathe(mat, prof, n=28, x=0, y=0, z=0):
    v = [(r*math.cos(2*pi*i/n)+x, r*math.sin(2*pi*i/n)+y, h+z) for r, h in prof for i in range(n)]; f = [(j*n+i, j*n+(i+1)%n, (j+1)*n+(i+1)%n, (j+1)*n+i) for j in range(len(prof)-1) for i in range(n)]; return new('l', v, f, mat)
def tube(mat, pts, r, n=6):
    P = [Vector(p) for p in pts]; v, f = [], []
    for i, p in enumerate(P):
        t = (P[min(i+1, len(P)-1)]-P[max(i-1, 0)]).normalized(); a = t.orthogonal().normalized(); b = t.cross(a); rr = r[i] if isinstance(r, (list, tuple)) else r
        v += [p+(a*math.cos(2*pi*k/n)+b*math.sin(2*pi*k/n))*rr for k in range(n)]
    for i in range(len(P)-1): f += [(i*n+k, i*n+(k+1)%n, (i+1)*n+(k+1)%n, (i+1)*n+k) for k in range(n)]
    return new('t', v, f, mat)
def rbox_mesh(w, d, h, r, cuts):
    """closed rounded box with an even grid, ready to be inflated"""
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True); half = Vector((w/2, d/2, h/2)); r = min(r, w/2, d/2, h/2)
    for v in bm.verts:
        p = Vector((v.co.x*w, v.co.y*d, v.co.z*h)); q = Vector([max(-half[i]+r, min(half[i]-r, p[i])) for i in range(3)]); e = p-q; v.co = q+(e.normalized()*r if e.length > 1e-6 else e)
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=.0008); me = bpy.data.meshes.new('q'); bm.to_mesh(me); bm.free(); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); return me
def collide(o, thick=.004): bpy.context.view_layer.objects.active = o; m = o.modifiers.new('col', 'COLLISION'); o.collision.thickness_outer = thick; o.collision.cloth_friction = 12; return o
def settle(o, frames, **kw):
    m = o.modifiers.new('cloth', 'CLOTH'); s = m.settings; c = m.collision_settings; s.quality = kw.get('q', 7); s.mass = kw.get('mass', .25); s.tension_stiffness = s.compression_stiffness = kw.get('stiff', 14); s.shear_stiffness = kw.get('shear', 5); s.bending_stiffness = kw.get('bend', .4); s.air_damping = kw.get('air', 2); c.distance_min = kw.get('dist', .006); c.collision_quality = 3; c.use_self_collision = kw.get('selfc', False); c.self_distance_min = .006
    if 'pressure' in kw: s.use_pressure = True; s.uniform_pressure_force = kw['pressure']; s.effector_weights.gravity = kw.get('grav', 0)
    if 'shrink' in kw: s.shrink_min = kw['shrink']
    if 'pin' in kw: g = o.vertex_groups.new(name='pin'); [g.add([i], 1, 'REPLACE') for i, v in enumerate(o.data.vertices) if kw['pin'](v.co)]; s.vertex_group_mass = 'pin'; s.pin_stiffness = 1
    m.point_cache.frame_start = 1; m.point_cache.frame_end = frames; sc = bpy.context.scene
    for f in range(1, frames+1): sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); mat = o['m']; mw = o.matrix_world.copy(); bpy.data.objects.remove(o); o = bpy.data.objects.new('s', me); bpy.context.collection.objects.link(o); o['m'] = mat; o.matrix_world = mw; me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); sc.frame_set(1); return o
def cushion(mat, w, h, t, M, p=2.2, cuts=15, seed=0, pinch=1):
    """scatter cushion: two flat faces sewn at the rim, inflated until the fabric creases"""
    bm = bmesh.new(); n = cuts+2; V = {}
    for s in (1, -1):
        for i in range(n):
            for j in range(n):
                rim = i in (0, n-1) or j in (0, n-1); k = (i, j) if rim else (i, j, s)
                if k not in V: a, b = i/(n-1)*2-1, j/(n-1)*2-1; V[k] = bm.verts.new((a*w/2, b*h/2, 0 if rim else s*.012*(1-a**4)*(1-b**4)))
        for i in range(n-1):
            for j in range(n-1):
                q = [V[(a, b)] if (a, b) in V else V[(a, b, s)] for a, b in ((i, j), (i+1, j), (i+1, j+1), (i, j+1))]
                try: bm.faces.new(q if s > 0 else q[::-1])
                except ValueError: pass
    bm.normal_update(); me = bpy.data.meshes.new('cu'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('cu', me); bpy.context.collection.objects.link(o); o['m'] = mat; o.location.z = 60; o = settle(o, 26, pressure=p, stiff=18, shear=8, bend=.25, q=8, mass=.2); z = np.array([v.co.z for v in o.data.vertices]); k = t/max(1e-3, np.ptp(z)); o.data.transform(Matrix.Diagonal((1, 1, k, 1))); o.matrix_world = M; return o
def pad(mat, w, d, h, M, r=.05, cuts=11, p=1.2, fr=16):
    """seat or back cushion: a boxed block, inflated a little so the faces bulge and the seams stay"""
    o = bpy.data.objects.new('p', rbox_mesh(w, d, h, r, cuts)); bpy.context.collection.objects.link(o); o['m'] = mat; o.location.z = 60; o = settle(o, fr, pressure=p, stiff=30, shear=14, bend=1.5, q=8); c = np.array([v.co[:] for v in o.data.vertices]); s = [min(1.03, a/max(1e-3, b)) for a, b in zip((w, d, h*1.12), np.ptp(c, axis=0))]; o.data.transform(Matrix.Diagonal((*s, 1))); o.matrix_world = M; return o
T = lambda x, y, z, rx=0, ry=0, rz=0: Matrix.Translation((x, y, z)) @ Matrix.Rotation(rz, 4, 'Z') @ Matrix.Rotation(ry, 4, 'Y') @ Matrix.Rotation(rx, 4, 'X')
def sheet(mat, w, d, x, y, z, nx, ny, amp=.004, seed=0):
    v = [((i/nx-.5)*w+x, (j/ny-.5)*d+y, z+amp*noise.noise(Vector((i*.35+seed, j*.35, seed)))) for j in range(ny+1) for i in range(nx+1)]; return new('sh', v, [(j*(nx+1)+i, j*(nx+1)+i+1, (j+1)*(nx+1)+i+1, (j+1)*(nx+1)+i) for j in range(ny) for i in range(nx)], mat)
def snug(o, w, d, e=0):
    """bedding stays within the bed's size on the plan"""
    a, b = w/2-.045, d/2-.05
    for v in o.data.vertices:
        x = abs(v.co.x)
        if x > a: v.co.x = math.copysign(a+(.045+e)*math.tanh((x-a)/.07), v.co.x)
        if -v.co.y > b: v.co.y = -(b+(.05+e)*math.tanh((-v.co.y-b)/.07))
        v.co.z = max(v.co.z, .05)
def solid(o, t): m = o.modifiers.new('so', 'SOLIDIFY'); m.thickness = t; m.offset = 0; return o
# ---------------------------------------------------------------- pieces
def sofa(w, form):
    d = .66; n = 1 if w < 1.3 else 2
    if form == 'a':       # straight track arms, loose cushions, short wooden legs
        a = .12; iw = (w-2*a)/n; [box('wood', .035, .035, .09, sx*(w/2-.06), sy*(d/2-.06), 0, .006) for sx in (-1, 1) for sy in (-1, 1)]; box('up', w-.01, d-.01, .17, 0, 0, .085, .025, 3); box('up', w-2*a+.02, .13, .5, 0, d/2-.065, .2, .035, 3)
        for s in (-1, 1): box('up', a, d, .47, s*(w/2-a/2), 0, .09, .03, 3)
        for i in range(n):
            x = -w/2+a+iw*(i+.5); pad('up', iw-.006, d-.15, .16, T(x, -.07, .335), .045, 11, 1.6); pad('up', iw-.012, .15, .42, T(x, d/2-.2, .6, -.16), .06, 10, 2.4)
    else:                 # deep rounded shell with one bench seat
        a = .16; box('dark', w-.12, d-.12, .05, 0, 0, 0, .01); box('up', w, d, .24, 0, 0, .045, .11, 5); box('up', w, .2, .5, 0, d/2-.1, .2, .095, 5)
        for s in (-1, 1): box('up', a, d-.04, .37, s*(w/2-a/2), .02, .2, .078, 5)
        pad('up', w-2*a-.004, d-.2, .17, T(0, -.09, .35), .07, 13, 1.4)
        for i in range(n): iw = (w-2*a)/n; pad('up', iw-.02, .15, .36, T(-w/2+a+iw*(i+.5), d/2-.24, .58, -.2), .07, 10, 2.8)
    y = d/2-.33; cushion('cush0', .42, .42, .15, T(-w/2+a+.2, y, .63, 1.25, 0, .22), seed=1); cushion('cush1', .4, .4, .14, T(w/2-a-.19, y, .62, 1.22, 0, -.24), seed=2)
    if n > 1: cushion('cush2', .46, .3, .13, T(w/2-a-.44, y-.07, .55, 1.15, 0, -.08), seed=3); cushion('cush1', .36, .36, .12, T(-w/2+a+.44, y-.06, .59, 1.18, 0, .06), seed=4)
def bed(w, form):
    d = 1.9; one = w < 1.2; hb = d/2; B = []
    if form == 'a':       # upholstered: padded channels, plinth
        n = 3 if one else 5; hw = w+.0; cw = hw/n; B.append(box('up', w-.05, d-.15, .25, 0, .02, .06, .025, 3)); box('dark', w-.16, d-.2, .06, 0, 0, 0, .004)
        for i in range(n): pad('up', cw-.004, .09, 1.02, T(-hw/2+cw*(i+.5), hb-.05, .57), .035, 9, 1.4)
    elif form == 'b':     # low wooden platform, panel headboard with two leaning pads
        B.append(box('wood', w-.04, d-.1, .07, 0, .04, .15, .008)); box('dark', w-.3, d-.4, .15, 0, 0, 0, .004); box('wood', w, .04, .92, 0, hb-.02, .0, .008); n = 1 if one else 2
        for i in range(n): pad('up', w/n-.05, .09, .46, T(-w/2+w/n*(i+.5), hb-.1, .72, -.07), .04, 10, 1.6)
    else:                 # winged headboard, soft rounded frame
        B.append(box('up', w-.05, d-.15, .28, 0, .02, .05, .05, 4)); box('dark', w-.16, d-.2, .05, 0, 0, 0, .004); box('up', w, .11, 1.08, 0, hb-.055, .03, .05, 4)
        for i in range(2 if one else 4): pad('up', w/(2 if one else 4)-.02, .06, .5, T(-w/2+w/(2 if one else 4)*(i+.5), hb-.13, .78), .028, 9, 1.8)
    mh = .24 if form == 'b' else .31; mt = box('lin', w-.13, d-.2, .23, 0, -.03, mh, .07, 5); top = mh+.23; collide(mt); [collide(b) for b in B]; ground = box('_', 6, 6, .02, 0, 0, -.021, 0); collide(ground)
    # duvet: a heavy sheet let fall over the mattress
    dw = w+.3; dl = 1.4; q = sheet('duvet', dw, dl, 0, -d/2+dl/2-.17, top+.05, 54 if not one else 40, 54, .02, 3); q = settle(q, 52, mass=.3, stiff=45, shear=18, bend=1.0, air=1.5, dist=.012, q=8); snug(q, w, d); solid(q, .018); collide(q, .012)
    fold = sheet('lin', w+.28, .34, 0, d/2-.66, top+.07, 54, 12, .006, 6); fold = settle(fold, 44, mass=.3, stiff=45, shear=18, bend=.8, dist=.012, q=8); snug(fold, w, d, .006); solid(fold, .02); collide(fold, .01)
    th = sheet('throw', w+.36, .5, 0, -d/2+.42, top+.1, 60, 18, .008, 9); th = settle(th, 46, mass=.25, stiff=35, shear=12, bend=.35, dist=.014, q=8); snug(th, w, d, .012); solid(th, .008)
    py = d/2-.33; xs = [0] if one else [-w/4+.01, w/4-.01]
    for i, x in enumerate(xs):
        cushion('lin', .62 if not one else .64, .42, .19, T(x, py-.02, top+.1, .55, 0, 0), 2.6, seed=i); cushion('up' if form != 'b' else 'lin', .56, .4, .17, T(x*1.02, py-.15, top+.19, .92, 0, .03*(1-2*i)), 2.6, seed=i+4)
    cushion('cush0', .42, .42, .15, T(-.0 if one else -.2, py-.3, top+.2, 1.0, 0, .08), seed=11)
    if not one: cushion('cush1', .4, .4, .14, T(.22, py-.31, top+.19, 1.0, 0, -.1), seed=12)
    cushion('cush2', .46, .26, .12, T(.02, py-.43, top+.13, .95, 0, 0), seed=13); bpy.data.objects.remove(ground)
def chair(form):
    if form == 'a':       # upholstered shell on black tapered legs
        nu, nv = 12, 13; v = []
        for j in range(nv):
            t = j/(nv-1)
            for i in range(nu):
                s = i/(nu-1)*2-1
                if t < .5: k = t/.5; y = -.23+.42*k; z = .455-.02*math.sin(pi*k)+.055*abs(s)**2.6*k; x = s*(.235-.02*(1-k)**3)
                else: k = (t-.5)/.5; y = .19+.09*math.sin(k*1.4)-.10*abs(s)**2.2*(1-.35*k); z = .47+.42*k**.92-.05*abs(s)**3*k; x = s*(.235-.035*k**2)
                v.append((x, y, z))
        o = new('sh', v, [(j*nu+i, j*nu+i+1, (j+1)*nu+i+1, (j+1)*nu+i) for j in range(nv-1) for i in range(nu-1)], 'up'); m = o.modifiers.new('s', 'SOLIDIFY'); m.thickness = .045; m.offset = -1; b = o.modifiers.new('b', 'BEVEL'); b.width = .014; b.segments = 2; b.limit_method = 'ANGLE'; u = o.modifiers.new('u', 'SUBSURF'); u.levels = 1
        for sx in (-1, 1):
            for sy, t in ((-1, .13), (1, -.2)): cyl('metal', .008, .013, .45, sx*.19, sy*.17-t*.05, 0, 10, (t*.9, sx*.13))
        box('metal', .28, .26, .012, 0, 0, .398, .004)
    else:                 # wooden frame, woven back, padded seat
        for sx in (-1, 1): cyl('wood', .012, .017, .45, sx*.19, -.19, 0, 12, (.06, sx*.05)); tube('wood', [(sx*.2, .2, 0), (sx*.195, .19, .42), (sx*.19, .22, .68), (sx*.18, .25, .84)], [.012, .017, .016, .013], 10)
        box('wood', .42, .4, .03, 0, 0, .425, .01); pad('up', .43, .41, .065, T(0, -.005, .488), .03, 9, 1.0); box('wood', .38, .022, .07, 0, .245, .79, .01, 3, (-.12, 0, 0)); box('wood', .37, .02, .035, 0, .212, .58, .008, 2, (-.12, 0, 0)); box('cane', .35, .008, .2, 0, .23, .61, 0, 1, (-.14, 0, 0))
def frond(O, az, L, lift, droop, n, wl, rng, mat='leaf'):
    P = []
    for i in range(12): t = i/11; r = L*t*math.cos(lift*(1-t*.55)); z = L*(math.sin(lift)*t-droop*t*t); P.append(Vector(O)+Vector((math.cos(az)*r, math.sin(az)*r, z)))
    tube('stem', P, [.005*(1-.7*i/11) for i in range(12)], 4); V, F = [], []; side = Vector((-math.sin(az), math.cos(az), 0))
    for i in range(n):
        t = .22+.78*i/(n-1); k = min(10, int(t*11)); f = t*11-k; p = P[k].lerp(P[k+1], f); d = (P[k+1]-P[k]).normalized(); l = wl*math.sin(pi*min(1, .18+t*.82))**.7
        for s in (-1, 1):
            a = side*s*.8+d*.62+Vector((0, 0, .12-.35*rng.random())); a.normalize(); w = d.cross(a).cross(a).normalized()*wl*.075; q = p+a*l*.5+Vector((0, 0, .006)); e = p+a*l+Vector((0, 0, -l*.2)); b = len(V); V += [p, q+w, q-w, e]; F += [(b, b+1, b+3), (b, b+3, b+2)]
    new('lf', V, F, mat)
def pot(kind='round', r=.17, h=.3):
    if kind == 'round': lathe('pot', [(0, 0), (r*.72, 0), (r*.93, h*.2), (r, h*.55), (r*.96, h*.92), (r*.93, h), (r*.86, h), (r*.86, h*.86)], 28)
    else: lathe('pot', [(0, 0), (r*.7, 0), (r*.74, h*.03), (r, h), (r*.93, h), (r*.9, h*.86)], 28)
    lathe('soil', [(0, h*.88), (r*.9, h*.87)], 18)
def palm(h, seed):
    rng = np.random.default_rng(seed); pot('round', .16, .28); n = 13
    for i in range(n): a = i*2.4+rng.random()*.4; k = i/n; frond((.02*math.cos(a), .02*math.sin(a), .25), a, h*(.6+.35*rng.random())*(1-.3*k), 1.5-.4*k-.08*rng.random(), .1+.26*k, 24, .2, rng)
def olive(h, seed):
    rng = np.random.default_rng(seed); pot('cone', .17, .3); tube('stem', [(0, 0, .25), (.015, .01, h*.35), (-.01, .02, h*.55)], [.014, .011, .009], 8); V, F = [], []
    for i in range(15):
        a = i*2.4; z0 = h*(.4+.16*rng.random()); L = h*(.2+.24*rng.random()); up = .45+.8*rng.random(); P = [Vector((-.005+math.cos(a)*L*t*math.cos(up), .015+math.sin(a)*L*t*math.cos(up), z0+L*1.35*math.sin(up)*t+.02*math.sin(t*3))) for t in np.linspace(0, 1, 6)]; tube('stem', P, [.005, .004, .003, .0025, .002, .001], 4)
        for k in range(22): t = .25+.75*rng.random(); j = min(4, int(t*5)); p = P[j].lerp(P[j+1], t*5-j); d = Vector(rng.normal(size=3)*[1, 1, .7]+[0, 0, .3]).normalized(); w = d.orthogonal().normalized()*.0085; l = .045+.03*rng.random(); b = len(V); V += [p, p+d*l*.5+w, p+d*l*.5-w, p+d*l]; F += [(b, b+1, b+3), (b, b+3, b+2)]
    new('lf', V, F, 'leaf')
def fern(seed):
    rng = np.random.default_rng(seed); lathe('pot', [(0, 0), (.05, 0), (.066, .02), (.07, .075), (.064, .09), (.056, .09), (.056, .08)], 22); lathe('soil', [(0, .08), (.058, .079)], 12)
    for i in range(12): frond((0, 0, .075), i*2.4+rng.random(), .15+.06*rng.random(), 1.25-.75*rng.random(), .45, 9, .042, rng)
def pampas(seed):
    rng = np.random.default_rng(seed); lathe('pot', [(0, 0), (.055, 0), (.095, .05), (.1, .1), (.075, .17), (.032, .215), (.028, .25), (.036, .262), (.03, .262), (.022, .24)], 26); 
    for i in range(8):
        a = i*2.4; L = .42+.2*rng.random(); s = .13+.13*rng.random(); P = [Vector((math.cos(a)*s*t**1.6, math.sin(a)*s*t**1.6, .23+L*t)) for t in np.linspace(0, 1, 7)]; tube('dry', P, .0016, 4); V, F = [], []
        for k in range(70): t = .45+.55*rng.random(); j = min(5, int(t*6)); p = P[j].lerp(P[j+1], t*6-j); d = Vector((rng.normal()*.45+math.cos(a)*.3, rng.normal()*.45+math.sin(a)*.3, .9)).normalized(); w = d.orthogonal().normalized()*.0035; l = .05*math.sin(pi*min(.95, (t-.45)/.55*.8+.18))+.012; b = len(V); V += [p-w, p+w, p+d*l]; F += [(b, b+1, b+2)]
        new('lf', V, F, 'dry')
def deco():       # tray with a candle and two books: coffee tables
    lathe('dark', [(0, 0), (.13, 0), (.135, .006), (.135, .018), (.128, .018), (.126, .008), (0, .008)], 32); lathe('wax', [(0, .008), (.03, .008), (.03, .075), (0, .073)], 18, .05, .02); lathe('glow', [(0, .092), (.004, .08), (0, .074)], 8, .05, .02); fern_ = None
    box('paper', .2, .14, .02, -.24, .02, 0, .002, 1, (0, 0, .2)); box('cush1', .18, .13, .018, -.24, .02, .021, .002, 1, (0, 0, .05))
def towels():
    for i in range(3): pad('towel', .26, .17, .055, T(0, 0, .03+i*.05), .025, 8, 2.0, 12)
def wc():         # wall-hung bowl with a soft-close lid
    n = 36; R = lambda t: Vector((.18*math.cos(t), -.02-.27*math.sin(t) if math.sin(t) > 0 else -.02-.2*max(-1, math.sin(t)*1.0), 0))
    def ring(k, z, dy=0): return [(R(2*pi*i/n).x*k, R(2*pi*i/n).y*k+dy, z) for i in range(n)]
    L = [ring(.45, .14, .1), ring(.62, .16, .07), ring(.82, .22, .03), ring(.95, .3), ring(1, .37), ring(1, .4), ring(.97, .405)]; v = [p for r in L for p in r]; new('w', v, [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(len(L)-1) for i in range(n)]+[tuple(range(n))[::-1]], 'cer')
    L = [ring(1.01, .407), ring(1.02, .412), ring(1.02, .432), ring(.99, .44), ring(.5, .443)]; v = [p for r in L for p in r]; new('w', v, [(j*n+i, j*n+(i+1) % n, (j+1)*n+(i+1) % n, (j+1)*n+i) for j in range(len(L)-1) for i in range(n)]+[tuple(range((len(L)-1)*n, len(L)*n))], 'cer'); box('cer', .3, .1, .26, 0, .24, .15, .03, 3)
def solar():      # one tilted panel on its frame
    M_ = T(0, 0, .42, -.28); [setattr(box('panel', 1.0, 1.7, .035, 0, 0, 0, .004), 'matrix_world', M_)]; [setattr(box('metal', 1.03, .03, .045, 0, 0, 0, .003), 'matrix_world', M_ @ Matrix.Translation((0, s*.85, 0))) for s in (-1, 1)]; [setattr(box('metal', .03, 1.72, .045, 0, 0, 0, .003), 'matrix_world', M_ @ Matrix.Translation((s*.5, 0, 0))) for s in (-1, 1)]
    for x in (-.4, .4): box('metal', .04, .04, .2, x, -.72, 0, 0); box('metal', .04, .04, .66, x, .7, 0, 0); box('metal', .04, 1.6, .04, x, 0, 0, 0)
def tank():       # roof water tank with ribs and lid
    lathe('white', [(0, 0), (.9, 0), (.92, .05)]+[(.92+.025*(i % 2), .1+i*.12) for i in range(12)]+[(.88, 1.55), (.5, 1.72), (.26, 1.74), (.26, 1.82), (0, 1.83)], 28); lathe('metal', [(.05, 0), (.05, .02)], 6)
PIECES = {'sofa_a_2': (lambda: sofa(1.59, 'a'), .5), 'sofa_a_1': (lambda: sofa(1.12, 'a'), .5), 'sofa_b_2': (lambda: sofa(1.59, 'b'), .5), 'sofa_b_1': (lambda: sofa(1.12, 'b'), .5), 'bed_a_2': (lambda: bed(1.66, 'a'), .55), 'bed_b_2': (lambda: bed(1.66, 'b'), .55), 'bed_c_2': (lambda: bed(1.66, 'c'), .55), 'bed_a_1': (lambda: bed(.92, 'a'), .55), 'bed_b_1': (lambda: bed(.92, 'b'), .55), 'chair_a': (lambda: chair('a'), .8), 'chair_b': (lambda: chair('b'), .8), 'palm_l': (lambda: palm(1.35, 1), 1), 'palm_s': (lambda: palm(.95, 5), 1), 'olive': (lambda: olive(1.6, 2), 1), 'fern': (lambda: fern(3), 1), 'pampas': (lambda: pampas(4), 1), 'deco': (deco, 1), 'towels': (towels, .6), 'wc': (wc, 1), 'solar': (solar, 1), 'tank': (tank, 1)}
def harvest(ratio):
    """all objects -> per material: positions, normals, metric box uv (one island per direction), triangles; plus a light version for far views"""
    out = {}
    for lod, k in (('hi', ratio), ('lo', ratio*.09)):
        G = {}
        for o in [o for o in bpy.context.scene.objects if o.type == 'MESH' and o['m'] != '_']:
            [o.modifiers.remove(m) for m in list(o.modifiers) if m.type == 'COLLISION' or m.name == 'dec']; thin = o['m'] in ('leaf', 'dry', 'stem'); r = 1 if thin and lod == 'hi' else (.35 if thin else k)
            if r < 1 and len(o.data.polygons) > (60 if lod == 'hi' else 12) and not (thin and lod == 'lo'): m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = r if len(o.data.polygons) > 500 or lod == 'lo' else max(r, .75)
            dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.transform(o.matrix_world); me.calc_loop_triangles(); nt = len(me.loop_triangles)
            if not nt: continue
            V = np.empty(len(me.vertices)*3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); L = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', L); N = np.array([c.vector[:] for c in me.corner_normals]); t = np.empty(nt*3, int); me.loop_triangles.foreach_get('loops', t); t = t.reshape(-1, 3); pn = np.array([q.normal[:] for q in me.loop_triangles])
            if thin and lod == 'lo': keep = np.arange(nt) % 3 == 0; t, pn = t[keep], pn[keep]; nt = len(t)
            P = V[L[t]].reshape(-1, 3); NN = N[t].reshape(-1, 3); ax = np.repeat(np.abs(pn).argmax(1), 3); uv = np.where((ax == 2)[:, None], P[:, [0, 1]], np.where((ax == 0)[:, None], P[:, [1, 2]], P[:, [0, 2]]))
            if o['m'] in ('duvet', 'throw', 'lin') or o['m'].startswith('cush'): uv = uv+.13*len(G)
            G.setdefault(o['m'], []).append((P[:, [0, 2, 1]]*[1, 1, -1], NN[:, [0, 2, 1]]*[1, 1, -1], uv)); bpy.data.meshes.remove(me)
        R = {}
        for m, l in G.items():
            p, n, u = (np.concatenate([q[i] for q in l]) for i in range(3)); key = np.c_[np.round(p, 4), np.round(n, 1), np.round(u, 3)]; _, ix, inv = np.unique(key, axis=0, return_index=True, return_inverse=True); R[m] = (p[ix].astype('f4'), n[ix].astype('f4'), u[ix].astype('f4'), inv.ravel().astype('u4'))
        out[lod] = R
    return out
def pack():
    """all cached pieces -> props.bin (int16 positions, int8 normals, int16 uv, uint16 triangles) + props.json"""
    J, B, off = {}, [], 0
    def put(a):
        nonlocal off
        b = a.tobytes(); b += b'\0'*(-len(b) % 4); B.append(b); o = off; off += len(b); return o
    for n in PIECES:
        J[n] = {}
        for lod, G in pickle.load(open(f'{CACHE}/{n}.pkl', 'rb')).items():
            J[n][lod] = []
            for m, (p, q, u, i) in G.items():
                assert len(p) < 65536; J[n][lod].append([m, len(p), len(i), put(np.round(p*10000).astype('<i2')), put(np.c_[np.round(np.clip(q, -1, 1)*127), np.zeros(len(q))].astype('i1')), put(np.round(u*5000).clip(-32767, 32767).astype('<i2')), put(i.astype('<u2'))])
    open(ROOT+'/public/model/props.bin', 'wb').write(b''.join(B)); json.dump(J, open(ROOT+'/public/model/props.json', 'w'), separators=(',', ':')); print('props', len(J), 'pieces', off//1024, 'KB')
if __name__ == '__main__':
    if sys.argv[1:] == ['pack']: pack(); sys.exit()
    for n in sys.argv[1:] or PIECES: reset(); PIECES[n][0](); r = harvest(PIECES[n][1]); pickle.dump(r, open(f'{CACHE}/{n}.pkl', 'wb')); print(n, 'tris', sum(len(q[3])//3 for q in r['hi'].values()), 'far', sum(len(q[3])//3 for q in r['lo'].values()), 'size', np.round(np.ptp(np.concatenate([q[0] for q in r['hi'].values()]), axis=0), 2), flush=True)
