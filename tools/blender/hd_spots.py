"""Standing points and closed floor for a home of hd_home.py, from what its new furniture leaves free. Points are chosen one after the other: each is the place that sees best what the others see badly.
usage: hd_spots.py <home, as for photo.py> <scene.blend> <proxy prefix>  -> adds spots and block to <scene.blend>.json"""
import bpy, sys, os, json, math, base64, numpy as np
from mathutils import Vector
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt as edt, label
from shapely.geometry import Polygon
import shapely
home, blend, prox = sys.argv[1:4]; sys.argv += ['--hd', blend]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import photo; from hd_shape import shape, copy
H = photo.build(home); T = shape(); J, B, V, I = copy(prox); cfg = json.load(open(blend+'.json')); rnd = np.random.default_rng(1); EYE = 1.56; w = H['meta']['walk']; bits = np.unpackbits(np.frombuffer(base64.b64decode(w['b']), 'u1'))[:w['n'][0]*w['n'][1]].reshape(w['n'][1], w['n'][0]).astype(bool)
t = V[I]; A = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)/2
def sample(per, cap): k = np.clip(np.ceil(A*per), 1, cap).astype(int); r = np.repeat(np.arange(len(t)), k); u = rnd.random((len(r), 2)); u = np.where(u.sum(1, keepdims=True) > 1, 1-u, u); return t[r, 0]+(t[r, 1]-t[r, 0])*u[:, :1]+(t[r, 2]-t[r, 0])*u[:, 1:]
Q = sample(900, 600); low = Q[(Q[:, 1] > .06) & (Q[:, 1] < 1.3)]; eye = Q[(Q[:, 1] > 1.2) & (Q[:, 1] < 1.95)]; j, i = np.nonzero(bits); X = np.c_[w['o'][0]+i*w['g'], w['o'][1]+j*w['g']]; near = cKDTree(low[:, [0, 2]]).query(X)[0]; shut = near < .13; g = bits.copy(); g[j[shut], i[shut]] = False
# leftovers cut off from the entrance are closed too
en = H['meta']['entry']; L, n = label(g, np.ones((3, 3))); k = np.argmin(np.hypot(*(X[~shut]-en).T)); main_ = L[j[~shut][k], i[~shut][k]]; L0 = label(bits, np.ones((3, 3)))[0]; cut = g & (L != main_) & (L0 == L0[j[~shut][k], i[~shut][k]]); lost = {}      # a balcony that never had a walkable way in stays as it is
for a, r in enumerate(H['meta']['rooms']):
    m = shapely.contains_xy(Polygon(r['p']), X[:, 0], X[:, 1]); lost[a] = (int(m.sum()), int((m & g[j, i] & ~cut[j, i]).sum()))
print('floor cells before/after', {f"{a}{H['meta']['rooms'][a]['t'][:3]}": v for a, v in lost.items()}, flush=True); g &= ~cut; gone = bits & ~g; block = []
for y in range(g.shape[0]):
    e = np.flatnonzero(np.diff(np.r_[0, gone[y], 0]))
    for a, b in zip(e[::2], e[1::2]): x0, x1, z = w['o'][0]+(a-.3)*w['g'], w['o'][0]+(b-.7)*w['g'], w['o'][1]+y*w['g']; block.append([round(float(v), 2) for v in (x0, z-.03, x1, z+.03)])
d = edt(np.pad(g, 1))[1:-1, 1:-1]*w['g']; j, i = np.nonzero(g); X = np.c_[w['o'][0]+i*w['g'], w['o'][1]+j*w['g']]; free = np.minimum(d[j, i]+.13, cKDTree(np.c_[eye[:, 0], (eye[:, 1]-EYE)*.6, eye[:, 2]]).query(np.c_[X[:, 0], np.zeros(len(X)), X[:, 1]])[0]); S = photo.spots(H, open(home+'.bin', 'rb').read()); out = [s for s in S if s['r'] not in cfg['rooms'] and not s.get('mid')]
P = sample(260, 40); shell = []
def sees(c, q):      # how well: near things count more, up to a limit
    o = Vector((c[0], -c[1], EYE)); r = np.zeros(len(q))
    for k, p in enumerate(q):
        e = Vector((p[0], -p[2], p[1]))-o; l = e.length
        if l < .3 or l > 9: continue
        h = T.ray_cast(o, e/l, l+.05)[0]
        if h and (h-o).length > l-.03: r[k] = min(1, 1.9/l)**1.3
    return r
for a in cfg['rooms']:
    r = H['meta']['rooms'][a]; pg = Polygon(r['p']); m = shapely.contains_xy(pg.buffer(-.05), X[:, 0], X[:, 1]); q = P[shapely.contains_xy(pg.buffer(.05), P[:, 0], P[:, 2])]; q = q[rnd.permutation(len(q))[:900]]; c, f = X[m], free[m]; ok = f > (.33 if (f > .33).sum() > 6 else np.quantile(f, .7)); c, f = c[ok], f[ok]; pk = rnd.permutation(len(c)); c, f = c[pk], f[pk]
    if len(c) > 60:      # evenly spread candidates
        K = [0]
        while len(K) < 60: K.append(int(np.argmax(np.min(np.linalg.norm(c[:, None]-c[K][None], axis=2), axis=1))))
        c, f = c[K], f[K]
    G = np.array([sees(p, q) for p in c]); n = (3 if r['t'] == 'living' else 2); have = np.zeros(len(q)); it = [v for v in H['meta']['items'] if v['r'] == a and v['k'] in (('sofa', 'coffee', 'dining', 'tvunit') if r['t'] == 'living' else ('bed', 'bed', 'wardrobe'))]; tg = np.mean([v['c'] for v in it], 0); mine = []
    for z in range(n):
        gain = np.maximum(G, have).sum(1)-have.sum()+len(q)*.05*np.minimum(f, .6)
        if mine: gain[np.min(np.linalg.norm(c[:, None]-np.array(mine)[None], axis=2), axis=1) < 1.0] = -1
        b = int(np.argmax(gain))
        if gain[b] <= 0: break
        have = np.maximum(have, G[b]); mine.append(c[b])
    # arrive where the room shows best, facing it
    def view(p):
        best = (-1, 0); e = np.c_[q[:, 0]-p[0], q[:, 2]-p[1]]; an = np.arctan2(-e[:, 0], -e[:, 1]); s = sees(p, q)*np.minimum(1, np.linalg.norm(e, axis=1)/1.6)
        for y in np.arange(-math.pi, math.pi, .1): u = np.abs((an-y+math.pi) % (2*math.pi)-math.pi); best = max(best, (float((s*np.clip(1.25-u/.75, 0, 1)).sum()), float(y)))
        return best
    W = sorted(((view(p), p) for p in mine), key=lambda v: -v[0][0]); out += [dict(r=a, x=round(float(p[0]), 3), z=round(float(p[1]), 3), yaw=round(v[1], 2), hd=1) for v, p in W]; print('room', a, r['t'], [(round(float(p[0]), 2), round(float(p[1]), 2)) for _, p in W], 'seen well', round(float((have > .35).mean()), 2), flush=True)
from shapely.geometry import Point
walk = [a for a, r in enumerate(H['meta']['rooms']) if r['t'] not in ('balcony', 'toilet')]
for _ in range(2):       # on the way between rooms
    dd = np.min(np.linalg.norm(X[:, None]-np.array([[s['x'], s['z']] for s in out])[None], axis=2), axis=1); ro = np.full(len(X), -1); [ro.__setitem__(shapely.contains_xy(Polygon(H['meta']['rooms'][a]['p']), X[:, 0], X[:, 1]), a) for a in walk]; v = np.where((ro >= 0) & (free > .28), dd+np.minimum(free, .6), -1); k = int(np.argmax(v))
    if dd[k] < 1.25: break
    out.append(dict(r=int(ro[k]), x=round(float(X[k, 0]), 3), z=round(float(X[k, 1]), 3), yaw=0, mid=1))
out.sort(key=lambda s: (s['r'], s.get('mid', 0))); cfg['spots'] = out; cfg['block'] = block; json.dump(cfg, open(blend+'.json', 'w')); print('spots', [(s['r'], s['x'], s['z'], s['yaw'], 'HM'[s.get('mid', 0)] if s.get('hd') or s.get('mid') else '') for s in out], 'blocks', len(block))
