"""Takes grain and hairlines out of the baked light on lowered ceilings (they have no sharp shadows of their own). Runs in place on public/light/flats. usage: smooth_ceilings.py [id ...]"""
import sys, os, pickle, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import median_filter, gaussian_filter, distance_transform_edt
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.abspath(__file__+'/../../..'); L = ROOT+'/public/light/flats/'
def walls(R, p, boxes, nm):
    """wall light: fills the black print that the simple stand-in of a basin or a screen leaves on the wall behind it, and takes the grain out above door height"""
    H, W = R.shape; hit = np.zeros((H, W), bool); m = hit.copy(); top = hit.copy()
    for t in p['i'].reshape(-1, 3):
        if not p['lm'][t].all(): continue
        u = p['uv2'][t]*[W, H]; q = p['p'][t]; x0, y0 = np.floor(u.min(0)).astype(int); x1, y1 = np.ceil(u.max(0)).astype(int); X, Y = np.meshgrid(np.arange(max(x0, 0), min(x1+1, W)), np.arange(max(y0, 0), min(y1+1, H))); e1, e2 = u[1]-u[0], u[2]-u[0]; D = e1[0]*e2[1]-e1[1]*e2[0]
        if abs(D) < 1e-6: continue
        dx, dy = X+.5-u[0,0], Y+.5-u[0,1]; b = (dx*e2[1]-dy*e2[0])/D; c = (dy*e1[0]-dx*e1[1])/D; ok = (b > -.02) & (c > -.02) & (b+c < 1.02); P = q[0]+b[...,None]*(q[1]-q[0])+c[...,None]*(q[2]-q[0]); m[Y[ok], X[ok]] = True; v = ok & (P[...,1] > 2.12); top[Y[v], X[v]] = True
        for c_, n_, w, d, lo, hi in boxes:
            s = np.array([-n_[1], n_[0]]); r = P[..., [0, 2]]-c_; v = ok & (np.abs(r@s) < w/2+.07) & (np.abs(r@n_) < d/2+.09) & (P[...,1] > lo) & (P[...,1] < hi); hit[Y[v], X[v]] = True
    if not m.any(): return 0
    y, x = np.nonzero(m); s = np.s_[max(0, y.min()-6):y.max()+7, max(0, x.min()-6):x.max()+7]; q = R[s]; M, B, T = m[s], hit[s], top[s]; ok = M & ~B
    if not ok.any(): return 0
    F = q[tuple(distance_transform_edt(~ok, return_distances=False, return_indices=True))]
    if B.any():      # soft fill from the lit wall around, a little darker towards the middle
        w = ok.astype(float); L = gaussian_filter(F*w, 7)/np.maximum(gaussian_filter(w, 7), 1e-3); L = np.where(gaussian_filter(w, 7) > .02, L, F); dp = distance_transform_edt(B); q[B] = (L*(1-.16*np.minimum(dp/6, 1)))[B]; F = np.where(B, q, F)
    g = gaussian_filter(median_filter(F, 5), .9); q[T & M] = g[T & M]; R[s] = q; return int(B.sum())
def one(a):
    fid, f, M_ = a; out = []; boxes = [(np.array(i['c'][:2]), np.array(i['n']), i['w'], i['d'], *((.42, .92) if i['k'] == 'basin' else (.92, 1.78))) for i in M_['items'] if i['k'] in ('basin', 'walltv')]
    for nm in ('sky', 'lamp'):
        fn = f'{L}{fid}_{nm}.webp'; I = np.asarray(Image.open(fn).convert('RGB')).astype(float); g = I.mean(2); H, W = g.shape; R = g.copy(); n = 0
        for k, p in f['parts'].items():
            if k.split(':')[-1] in ('wall', 'feat', 'splash'): n += walls(R, p, boxes, nm)
        g = R.copy()
        for k, p in f['parts'].items():
            if not k.endswith(':ceil'): continue
            im = Image.new('L', (W, H)); d = ImageDraw.Draw(im)
            for t in p['i'].reshape(-1, 3):
                if p['lm'][t].all(): d.polygon([tuple(x) for x in p['uv2'][t]*[W, H]], fill=1)
            m = np.asarray(im).astype(bool)
            if m.sum() < 60: continue
            y, x = np.nonzero(m); s = np.s_[max(0, y.min()-12):y.max()+13, max(0, x.min()-12):x.max()+13]; M = m[s]; G = g[s]; ix = distance_transform_edt(~M, return_distances=False, return_indices=True); F = G[tuple(ix)]; med = median_filter(F, 9 if nm == 'sky' else 7)
            new = gaussian_filter(med, 2.0 if nm == 'sky' else 1.3)
            q = R[s]; near = distance_transform_edt(~M) < 2.5; free = near & (M | (G < 1)); n += int((np.abs(new-G)[M] > 2).sum()); q[free] = new[free]; R[s] = q
        Image.fromarray(np.clip(R, 0, 255).round().astype(np.uint8)).convert('RGB').save(fn, quality=92, method=6); out.append(n)
    return fid, out
if __name__ == '__main__':
    B = pickle.load(open(ROOT+'/.cache/flats.pkl', 'rb')); ids = sys.argv[1:] or list(B)
    with ProcessPoolExecutor(3) as ex: [print(*r) for r in ex.map(one, [(i, B[i], B[i]['meta']) for i in ids])]
