"""denoise + encode exterior bakes -> public/light/ext_*.webp"""
import sys, os, numpy as np; from common import *; from oidn import *
os.makedirs(ROOT+'/public/light', exist_ok=True)
for a in sys.argv[1:]:
    w, l = a.split(':'); d = np.load(f'{ROOT}/.cache/ext_{w}_{l}.npy').astype(np.float32); m = d.sum(-1) > 1e-5
    if l != 'sky':      # unlit is not the same as empty: the daylight bake says which texels belong to a surface
        k = np.load(f'{ROOT}/.cache/ext_{w}_sky.npy').sum(-1) > 1e-5; f = d.shape[0]/k.shape[0]; i = np.minimum((np.arange(d.shape[0])+.5)/f, k.shape[0]-1).astype(int); m |= k[np.ix_(i, i)]
    lum = d.mean(-1, keepdims=True)
    o = denoise(np.repeat(fill(np.nan_to_num(lum), m), 3, -1))[..., 0]; n = f'{ROOT}/public/light/ext_{w}_{l}.webp'; save(n, o, 1.5 if l == 'sky' else 4, 84); print(a, o.shape, round(float(o.mean()), 3), os.path.getsize(n)//1024, 'KB')
