"""Cuts plan areas out of finished horizontal faces. Works on packed meshes and carries uv and lightmap coordinates over, so nothing has to be baked again."""
import numpy as np, shapely, mapbox_earcut as earcut
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient
x2 = lambda a, b: a[...,0]*b[...,1]-a[...,1]*b[...,0]
def carve(a, area, y0, y1, up=None):
    """a: part from Mesh.final(); area: shapely polygon in (x, z); only faces lying flat between y0 and y1 are cut (up: +1 facing up, -1 down, None both)"""
    t = a['i'].reshape(-1, 3); P = a['p'][t]; ny = a['n'][t][:,:,1].mean(1); flat = (np.ptp(P[:,:,1], axis=1) < 1e-3) & (P[:,0,1] > y0) & (P[:,0,1] < y1) & (np.abs(ny) > .9) & ((ny*up > 0) if up else True)
    k = np.nonzero(flat)[0]; tri = shapely.polygons(P[k][:,:,[0,2]]); shapely.prepare(area); hit = shapely.intersects(tri, area) & (shapely.area(shapely.intersection(tri, area)) > 1e-5); k, tri = k[hit], tri[hit]
    if not len(k): return 0.
    keep = np.ones(len(t), bool); keep[k] = False; new = {c: [] for c in ('p', 'n', 'uv', 'uv2', 'lm', 'aux')}; idx = []; base = len(a['p']); cut = 0.
    for i, g in zip(k, tri):
        r = g.difference(area); cut += g.area-r.area; A, B, C = P[i][:,[0,2]]; m = np.linalg.inv(np.c_[B-A, C-A]); s = np.sign(x2(B-A, C-A))
        for q in getattr(r, 'geoms', [r]):
            if q.geom_type != 'Polygon' or q.area < 1e-5: continue
            q = orient(q, 1); R = [np.array(q.exterior.coords)[:-1]]+[np.array(h.coords)[:-1] for h in q.interiors]; v = np.concatenate(R); T = earcut.triangulate_float64(v, np.cumsum([len(x) for x in R]).astype(np.uint32)).reshape(-1, 3).astype(int); w = (v-A)@m.T; W = np.c_[1-w.sum(1), w]
            c = x2(v[T[:,1]]-v[T[:,0]], v[T[:,2]]-v[T[:,0]]); T[np.sign(c) != s] = T[np.sign(c) != s][:, ::-1]
            for f in ('p', 'n', 'uv', 'uv2', 'aux'): new[f].append(W@a[f][t[i]])
            new['lm'].append(np.full(len(v), a['lm'][t[i][0]])); idx.append(T.ravel()+base); base += len(v)
    a['i'] = np.concatenate([t[keep].ravel(), *idx]) if idx else t[keep].ravel()
    if idx: a.update({f: np.concatenate([a[f], *new[f]]) for f in new})
    return cut
