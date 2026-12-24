"""Takes grain and hairlines out of the baked light on lowered ceilings (they have no sharp shadows of their own). Runs in place on public/light/flats. usage: smooth_ceilings.py [id ...]"""
import sys, os, pickle, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import median_filter, gaussian_filter, distance_transform_edt
from concurrent.futures import ProcessPoolExecutor
ROOT = os.path.abspath(__file__+'/../../..'); L = ROOT+'/public/light/flats/'
def one(a):
    fid, f = a; out = []
    for nm in ('sky', 'lamp'):
        fn = f'{L}{fid}_{nm}.webp'; I = np.asarray(Image.open(fn).convert('RGB')).astype(float); g = I.mean(2); H, W = g.shape; R = g.copy(); n = 0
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
    with ProcessPoolExecutor(3) as ex: [print(*r) for r in ex.map(one, [(i, B[i]) for i in ids])]
