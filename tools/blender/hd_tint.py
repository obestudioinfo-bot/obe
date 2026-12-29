"""Colours the light copy of the high-detail furniture, for the parts no picture could see (the back of a cushion while walking past it): every vertex takes the daylight and the lamp colour of the
nearest spot of the same piece that a picture did see. usage: hd_tint.py <home, as for photo.py> <scene.blend> <spots.json> <picture prefix> <proxy prefix, rewritten in place>"""
import bpy, sys, os, json, numpy as np
from mathutils import Vector, kdtree
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
home, blend, spots, pic, prox = sys.argv[1:6]; sys.argv += ['--hd', blend]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import photo; from hd_shape import shape, copy; photo.build(home)
J, B, V, I = copy(prox); n = J['n']
L = connected_components(coo_matrix((np.ones(I.size), (I.ravel(), np.roll(I, 1, 1).ravel())), (n, n)), directed=False)[1]      # pieces: vertices that hang together
T = shape()
best = np.full(n, 1e9); C = np.zeros((n, 6), 'f4')
for i, s in enumerate(json.load(open(spots))):
    if not os.path.exists(f'{pic}_{i}_day.webp'): continue
    p = np.array([s['x'], 1.56, s['z']]); D = V-p; d = np.linalg.norm(D, axis=1); im = np.concatenate([np.asarray(Image.open(f'{pic}_{i}_{k}.webp').convert('RGB').resize((1536, 768), Image.BOX)) for k in ('day', 'lamp')], -1); o = Vector((p[0], -p[2], p[1])); c = 0
    for j in np.nonzero((d < best) & (d < 7))[0]:
        e = D[j]/d[j]; loc = T.ray_cast(o, (e[0], -e[2], e[1]), float(d[j])+.05)[0]
        if loc and (loc-o).length > d[j]-.02: u = (np.arctan2(e[0], -e[2])/6.2831853+.5)*1536; v = np.arccos(np.clip(e[1], -1, 1))/np.pi*768; C[j] = im[min(767, int(v)), int(u) % 1536]; best[j] = d[j]; c += 1
    print(i, c, flush=True)
seen = best < 1e8; print('seen', seen.sum(), 'of', n, 'pieces', len(np.unique(L)))
def tree(ix): t = kdtree.KDTree(len(ix)); [t.insert(V[j], int(j)) for j in ix]; t.balance(); return t
every = tree(np.nonzero(seen)[0]); order = np.argsort(L, kind='stable'); cut = np.nonzero(np.diff(L[order]))[0]+1
for g in np.split(order, cut):
    a, b = g[seen[g]], g[~seen[g]]
    if len(b): t = tree(a) if len(a) > 2 else every
    for j in b: C[j] = np.mean([C[q[1]] for q in t.find_n(V[j], 3)], 0)
O = np.zeros((n, 8), 'u1'); O[:, :3] = C[:, :3]+.5; O[:, 4:7] = C[:, 3:]+.5; open(prox+'.bin', 'wb').write(B+O.tobytes()); print('done')
