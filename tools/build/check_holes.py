"""Looks around from every walkable spot of every home and reports where one would see into a wall or out past the building shell (surfaces are drawn on one side only).
usage: check_holes.py [id ...] [--step .32] [--rays 1600]      needs bpy (for its ray caster); works on public/model/flats"""
import sys, json, struct, base64, os, numpy as np
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.abspath(__file__+'/../../..'); arg = lambda n, d: float(sys.argv[sys.argv.index(n)+1]) if n in sys.argv else d
STEP, RAYS = arg('--step', .32), int(arg('--rays', 1600))
def load(f, sec='flat'):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[:4])[0]; H = json.loads(b[4:4+n])[sec]; at = 4+n; V, T, K, c = [], [], [], 0
    for k, e in H.items():
        p = np.frombuffer(b, '<u2', e['n']*4, at+e['p']).reshape(-1, 4)[:, :3]*(e['ext']/65535)+e['lo']; i = np.frombuffer(b, '<u4' if e['i32'] else '<u2', e['k'], at+e['i']).reshape(-1, 3); V.append(p); T.append(i+c); K += [k]*len(i); c += len(p)
    return np.concatenate(V), np.concatenate(T), K
def inside(p, x, z):
    r = False
    for (ax, az), (bx, bz) in zip(p, p[1:]+p[:1]):
        if (az > z) != (bz > z) and x < (bx-ax)*(z-az)/(bz-az)+ax: r = not r
    return r
def cross(o, d, a, b):      # distance along the ray in plan to segment a-b
    e = b-a; k = d[0]*e[1]-d[1]*e[0]
    if abs(k) < 1e-9: return None
    q = a-o; t = (q[0]*e[1]-q[1]*e[0])/k; s = (q[0]*d[1]-q[1]*d[0])/k; return t if t > 0 and -.02 < s < 1.02 else None
def one(a):
    import bpy; from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    fid, m, vn = a; V, T, K = load(f'{ROOT}/public/model/flats/{fid}.bin'); W, U, L = load(ROOT+'/public/model/exterior.bin', vn); W = W.copy(); T = np.concatenate([T, U+len(V)]); V = np.concatenate([V, W]); K = K+['glass' if k in ('glass', 'bglass') else 'ext '+k for k in L]
    tree = BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True); fn = np.cross(V[T[:,1]]-V[T[:,0]], V[T[:,2]]-V[T[:,0]]); fn /= np.linalg.norm(fn, axis=1)[:,None]+1e-12
    w = m['walk']; bits = np.unpackbits(np.frombuffer(base64.b64decode(w['b']), 'u1'))[:w['n'][0]*w['n'][1]].reshape(w['n'][1], w['n'][0]); st = max(1, round(STEP/w['g'])); wins = [(np.array(q['a']), np.array(q['b'])) for q in m['windows']]+[(np.array(q['h']), np.array(q['h'])+np.array(q['w'])*q['L']) for q in m['doors'] if q.get('terrace')]+[(np.array(q['h']), np.array(q['h'])+np.array(q['o'])*q['L']) for q in m['doors'] if not q['open']]
    i = np.arange(RAYS)+.5; y = 1-2*i/RAYS; ph = i*2.399963; D0 = np.c_[np.cos(ph)*np.sqrt(1-y*y), y*.95, np.sin(ph)*np.sqrt(1-y*y)]; D0 /= np.linalg.norm(D0, axis=1)[:,None]; bad = defaultdict(lambda: [0, 0, None]); rng = np.random.default_rng(1); tot = 0
    for j in range(0, w['n'][1], st):
        for i_ in range(0, w['n'][0], st):
            if not bits[j, i_]: continue
            x, z = w['o'][0]+i_*w['g'], w['o'][1]+j*w['g']; r = next((k for k, q in enumerate(m['rooms']) if inside(q['p'], x, z)), None)
            if r is None or m['rooms'][r]['t'] == 'balcony': continue
            o = Vector((x, 1.5, z)); c, s = np.cos(t := rng.random()*6.283), np.sin(t); D = np.c_[D0[:,0]*c-D0[:,2]*s, D0[:,1], D0[:,0]*s+D0[:,2]*c]
            for d in D:
                h = tree.ray_cast(o, Vector(d)); tot += 1
                if h[0] is None:
                    if any(cross(np.array([x, z]), d[[0, 2]], *q) is not None for q in wins): continue
                    k = ('open', round(x, 1), round(z, 1)); p = (x, 1.5, z)
                else:
                    dr = [cross(np.array([x, z]), d[[0, 2]], np.array(q['h']), np.array(q['h'])+np.array(q['o'])*q['L']) for q in m['doors'] if not q['open']]
                    if any(t_ is not None and t_ < np.hypot(h[0][0]-x, h[0][2]-z)/np.hypot(d[0], d[2]) for t_ in dr): continue      # the closed entrance door is in the way
                    if K[h[2]] == 'glass' or fn[h[2]]@d < 0: continue
                    p = tuple(h[0]); k = (K[h[2]], *(round(v*2)/2 for v in (p[0], p[2])))
                # where the line of sight leaves the last room it was in
                P = np.array([x, z]); u = d[[0, 2]]; far = np.hypot(p[0]-x, p[2]-z)/max(np.hypot(*u), 1e-6) if h[0] is not None else 9; cr = []
                for ri, q in enumerate(m['rooms']):
                    q_ = np.array(q['p'])
                    for a_, b_ in zip(q_, np.roll(q_, -1, 0)):
                        t_ = cross(P, u, a_, b_)
                        if t_ is not None and t_ < far-1e-3: cr.append((float(t_), ri))
                e_ = max(cr) if cr else (0., -1); g_ = P+u*e_[0]; k = (K[h[2]] if h[0] is not None else 'open', e_[1], *(float(round(v*5)/5) for v in g_)); p = (float(g_[0]), float(g_[1]), float(1.5+d[1]*e_[0]), *(p if h[0] is not None else ()))
                b = bad[k]; b[0] += 1; b[2] = b[2] or ([round(v, 2) for v in p], [round(x, 2), round(z, 2)])
    return fid, tot, dict(bad)
if __name__ == '__main__':
    F = json.load(open(ROOT+'/public/model/flats.json'))['flats']; V_ = {i: v for v, d in json.load(open(ROOT+'/public/model/flats.json'))['index'].items() for i in d.values()}; only = [a for a in sys.argv[1:] if a in F] or list(F); n = 0
    with ProcessPoolExecutor(4) as ex:
        for fid, tot, b in ex.map(one, [(k, F[k], V_[k]) for k in only]):
            q = sum(v[0] for v in b.values()); n += q; print(f'{fid:5s} rays {tot//1000}k through {q}', '' if '-q' in sys.argv else ''.join(f'\n   {v[0]:4d} {k}  gap {v[2][0][:3]} sees {v[2][0][3:]} from {v[2][1]}' for k, v in sorted(b.items(), key=lambda x: -x[1][0])[:int(arg("--top", 7))]))
    print('homes', len(only), 'looks through', n)
