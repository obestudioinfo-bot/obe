"""Tiny polygonal mesh kit: planar faces + boxes + strips, each with a lightmap island.
Axes are three.js axes: x right, y up, z towards the road (plan 'down')."""
import numpy as np, json, struct, math
import mapbox_earcut as earcut
from shapely.geometry import Polygon, box as sbox
from shapely.geometry.polygon import orient

class Mesh:
    def __init__(s): s.g = {}; s.isl = []
    def grp(s, m): return s.g.setdefault(m, dict(p=[], n=[], uv=[], isl=[], luv=[], aux=[], i=[], c=0))
    def raw(s, m, P, N, UV, I, luv=None, aux=None):
        """luv: metres in a flat island (or None = no lightmap)"""
        g = s.grp(m); P = np.asarray(P, float); k = len(P)
        g['p'].append(P); g['n'].append(np.broadcast_to(np.asarray(N, float), P.shape).copy()); g['uv'].append(np.asarray(UV, float))
        if luv is None: g['isl'].append(np.full(k, -1)); g['luv'].append(np.zeros((k, 2)))
        else:
            luv = np.asarray(luv, float); lo = luv.min(0); s.isl.append(luv.max(0)-lo); g['isl'].append(np.full(k, len(s.isl)-1)); g['luv'].append(luv-lo)
        g['aux'].append(np.broadcast_to(np.asarray(aux if aux is not None else (0,0,0,0), float), (k, 4)).copy())
        g['i'].append(np.asarray(I, int).reshape(-1)+g['c']); g['c'] += k
    def poly(s, m, O, U, V, poly, lm=True, uvs=1.0, uvo=None, aux=None):
        """planar polygon given in (u,v) about origin O; normal = U x V"""
        if poly.is_empty: return
        for p in getattr(poly, 'geoms', [poly]):
            if p.geom_type != 'Polygon' or p.area < 1e-5: continue
            p = orient(p, 1); R = [np.array(p.exterior.coords)[:-1]]+[np.array(h.coords)[:-1] for h in p.interiors]
            v = np.concatenate(R); e = np.cumsum([len(r) for r in R]).astype(np.uint32)
            t = earcut.triangulate_float64(v, e).reshape(-1, 3).astype(int)
            a, b, c = v[t[:,0]], v[t[:,1]], v[t[:,2]]
            cr = (b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0]); t[cr < 0] = t[cr < 0][:, ::-1]
            U_, V_ = np.asarray(U, float), np.asarray(V, float); P = np.asarray(O, float)+v[:,:1]*U_+v[:,1:]*V_
            s.raw(m, P, np.cross(U_, V_), v*uvs if uvo is None else (v-uvo)*uvs, t, v if lm else None, aux)
    def quad(s, m, O, U, V, w, h, lm=True, uv0=(0,0), aux=None):
        U, V, O = np.asarray(U, float), np.asarray(V, float), np.asarray(O, float); v = np.array([[0,0],[w,0],[w,h],[0,h]], float)
        s.raw(m, O+v[:,:1]*U+v[:,1:]*V, np.cross(U, V), v+np.asarray(uv0), [0,1,2,0,2,3], v if lm else None, aux)
    def box(s, m, a, b, lm=False, skip='', mats=None):
        """axis aligned box; skip faces by 'x-','x+','y-','y+','z-','z+'"""
        x0,y0,z0 = a; x1,y1,z1 = b; w,h,d = x1-x0, y1-y0, z1-z0; sk = skip.split(',')
        F = {'z+': ((x0,y0,z1),(1,0,0),(0,1,0),w,h,(x0,y0)), 'z-': ((x1,y0,z0),(-1,0,0),(0,1,0),w,h,(-x1,y0)),
             'x+': ((x1,y0,z1),(0,0,-1),(0,1,0),d,h,(-z1,y0)), 'x-': ((x0,y0,z0),(0,0,1),(0,1,0),d,h,(z0,y0)),
             'y+': ((x0,y1,z1),(1,0,0),(0,0,-1),w,d,(x0,-z1)), 'y-': ((x0,y0,z0),(1,0,0),(0,0,1),w,d,(x0,z0))}
        for k, (O,U,V,uw,vh,uv) in F.items():
            if k in sk: continue
            s.quad((mats or {}).get(k, m), O, U, V, uw, vh, lm, uv)
    def strip(s, m, A, B, lm=True, flip=False, smooth=True):
        """ruled strip between polylines A and B (same count), normals from geometry"""
        A, B = np.asarray(A, float), np.asarray(B, float); n = len(A); d = np.diff(A, axis=0); L = np.r_[0, np.cumsum(np.linalg.norm(d, axis=1))]
        W = np.linalg.norm(B-A, axis=1); fn = np.cross(d, (B-A)[:-1]); fn /= np.linalg.norm(fn, axis=1)[:,None]+1e-12
        if flip: fn = -fn
        P=[];N=[];UV=[];I=[]
        if smooth:
            vn = np.zeros((n,3)); vn[:-1] += fn; vn[1:] += fn; vn /= np.linalg.norm(vn, axis=1)[:,None]
            P = np.concatenate([A,B]); N = np.concatenate([vn,vn]); UV = np.concatenate([np.c_[L,np.zeros(n)], np.c_[L,W]])
            for i in range(n-1): I += [i,i+1,n+i+1, i,n+i+1,n+i] if not flip else [i,n+i+1,i+1, i,n+i,n+i+1]
        else:
            for i in range(n-1):
                k = len(P); P += [A[i],A[i+1],B[i+1],B[i]]; N += [fn[i]]*4; UV += [(L[i],0),(L[i+1],0),(L[i+1],W[i+1]),(L[i],W[i])]
                I += [k,k+1,k+2,k,k+2,k+3] if not flip else [k,k+2,k+1,k,k+3,k+2]
        s.raw(m, P, N, UV, I, UV if lm else None)
    def prism(s, m, poly, y0, y1, top=None, bot=None, side=True, lm=True):
        """vertical extrusion of a plan polygon (x,z)"""
        from shapely.affinity import scale
        for p in getattr(poly, 'geoms', [poly]):
            if p.geom_type != 'Polygon': continue
            fl = scale(p, 1, -1, origin=(0,0))
            if top is not False: s.poly(top or m, (0,y1,0), (1,0,0), (0,0,-1), fl, lm)
            if bot is not False: s.poly(bot or m, (0,y0,0), (1,0,0), (0,0,1), p, lm)
            if side:
                p = orient(p, 1)
                for r in [p.exterior, *p.interiors]:
                    c = np.array(r.coords)
                    for a, b in zip(c[:-1], c[1:]): s.wall(m, a, b, y0, y1, lm)
    def wall(s, m, a, b, y0, y1, lm=True, aux=None):
        """vertical quad above plan edge a->b, facing the right-hand side of a->b (outside of a ccw ring)"""
        a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b-a)
        if L < 1e-4: return
        u = (a-b)/L; s.quad(m, (b[0],y0,b[1]), (u[0],0,u[1]), (0,1,0), L, y1-y0, lm, (b@u, y0), aux)

    # ---- lightmap packing -------------------------------------------------
    def pack(s, size, dens=None, pad=2):
        S = np.array(s.isl).reshape(-1, 2)
        def attempt(d):
            wh = np.ceil(S*d).astype(int)+1+2*pad; rot = wh[:,1] > wh[:,0]; wh[rot] = wh[rot][:, ::-1]
            if wh.size and wh[:,0].max() > size: return None
            pos = np.zeros_like(wh); x = y = 0; sh = 0
            for i in np.lexsort((-wh[:,0], -wh[:,1])):
                w, h = wh[i]
                if x+w > size: x = 0; y += sh; sh = 0
                if sh == 0: sh = h
                pos[i] = x, y; x += w
                if y+sh > size: return None
            return pos, rot
        lo, hi = .5, 200
        for _ in range(18):
            mid = math.sqrt(lo*hi)
            if attempt(mid): lo = mid
            else: hi = mid
        d = min(lo, dens or 1e9); pos, rot = attempt(d)
        for g in s.g.values():
            isl = np.concatenate(g['isl']); luv = np.concatenate(g['luv']); r = np.where(isl[:,None] >= 0, rot[isl][:,None], False) if len(rot) else np.zeros((len(isl),1), bool)
            q = np.where(r, luv[:, ::-1], luv)*d+pad+.5+(pos[isl] if len(pos) else 0); q[isl < 0] = 0
            g['uv2'] = q/size
        s.density = d; s.size = size; return d
    def final(s):
        out = {}
        for m, g in s.g.items():
            out[m] = dict(p=np.concatenate(g['p']), n=np.concatenate(g['n']), uv=np.concatenate(g['uv']), uv2=g.get('uv2', np.zeros((g['c'],2))), lm=np.concatenate(g['isl']) >= 0, aux=np.concatenate(g['aux']), i=np.concatenate(g['i']))
        return out

def write_bin(path, parts):
    """parts: {name: {material: arrays}} -> one binary: u32 json length, json, aligned buffers"""
    head = {}; blobs = []; off = 0
    def put(a):
        nonlocal off
        b = a.tobytes(); b += b'\0'*(-len(b) % 4); blobs.append(b); o = off; off += len(b); return o
    for pn, mats in parts.items():
        head[pn] = {}
        for m, a in mats.items():
            n = len(a['p']); e = dict(n=n, k=len(a['i'])); lo = a['p'].min(0); ext = float(max((a['p'].max(0)-lo).max(), 1e-3))
            e['lo'] = [round(float(v), 5) for v in lo]; e['ext'] = ext
            q = np.zeros((n, 4), np.uint16); q[:, :3] = np.round((a['p']-lo)/ext*65535); e['p'] = put(q)
            nn = np.zeros((n, 4), np.int8); nn[:, :3] = np.round(a['n']*127); e['nr'] = put(nn)
            e['uv'] = put(a['uv'].astype(np.float32 if np.abs(a['uv']).max() > 60 else np.float16)); e['uvf'] = int(np.abs(a['uv']).max() > 60)
            if a['lm'].any(): e['uv2'] = put(np.round(np.clip(a['uv2'], 0, 1)*65535).astype(np.uint16))
            if np.abs(a['aux']).max() > 0: e['aux'] = put(a['aux'].astype(np.float32))
            e['i32'] = int(n > 65535); e['i'] = put(a['i'].astype(np.uint32 if n > 65535 else np.uint16)); head[pn][m] = e
    h = json.dumps(head, separators=(',', ':')).encode(); h += b' '*(-len(h) % 4)
    with open(path, 'wb') as f: f.write(struct.pack('<I', len(h))+h+b''.join(blobs))
