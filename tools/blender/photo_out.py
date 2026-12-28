"""Cleans the grain out of the pictures of photo.py and stores them for the tour. usage: photo_out.py <in.exr> <out prefix> [--look out.png]  -> prefix_day.webp, prefix_lamp.webp"""
import sys, os; sys.path[:0] = [os.path.abspath(__file__+'/..'), os.path.abspath(__file__+'/../../build')]
import numpy as np, ctypes as C, oidn, OpenEXR
from PIL import Image
def read(f):
    c = {k: np.asarray(v.pixels, np.float32) for k, v in [q for p in OpenEXR.File(f).parts for q in p.channels.items()]}
    def get(n):
        k = [k for k in c if n.lower() in k.lower()]
        if any(c[q].ndim == 3 for q in k): return next(c[q] for q in k if c[q].ndim == 3)[..., :3].copy()
        k.sort(key=lambda q: 'RGBXYZ'.index(q[-1]) if q[-1] in 'RGBXYZ' else 9); return np.stack([c[q] for q in k[:3]], -1)
    return get('Combined_day'), get('Combined_lamp'), get('Denoising Albedo'), get('Denoising Normal')
def clean(a, alb, nrm):
    l = oidn._lib(); bufs = {b'color': a, b'albedo': np.clip(alb, 0, 1), b'normal': np.clip(nrm, -1, 1)}; o = np.zeros_like(a); h, w = a.shape[:2]; f = C.c_void_p(l.oidnNewFilter(l.dev, b'RT')); l.oidnSetFilterBool(f, b'hdr', C.c_bool(True)); keep = []
    for n, b in (*bufs.items(), (b'output', o)): b = np.ascontiguousarray(b, np.float32) if n != b'output' else b; keep.append(b); l.oidnSetSharedFilterImage(f, n, b.ctypes.data_as(C.c_void_p), 3, C.c_size_t(w), C.c_size_t(h), C.c_size_t(0), C.c_size_t(0), C.c_size_t(0))
    l.oidnCommitFilter(f); l.oidnExecuteFilter(f); l.oidnReleaseFilter(f); return np.maximum(o, 0)
def aces(x): return np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14), 0, 1)
def look(day, lamp, kd=1., kl=1., ex=1.): return (aces((day*kd+lamp*kl)*ex*.8)**(1/2.2)*255).astype('u1')
if __name__ == '__main__':
    A = sys.argv[1:]; d, l, a, n = read(A[0]) if A[0].endswith('.exr') else (*[v.astype('f4') for v in (lambda z: (z['d'], z['l']))(np.load(A[0]))], None, None); print('mean day', d.mean((0, 1)).round(3), 'lamp', l.mean((0, 1)).round(3)); 
    if '--patch' in A:      # a repaired part, rendered with photo.py --border
        for f in A[A.index('--patch')+1].split(','):
            q = read(f); y, x = np.nonzero(np.abs(q[3]).sum(-1) > 0); s_ = np.s_[y.min()+2:y.max()-1, x.min()+2:x.max()-1]; print('patched', y.min(), y.max(), x.min(), x.max())
            for w, v in zip((d, l, a, n), q): w[s_] = v[s_]
    d, l = (clean(d, a, n), clean(l, a, n)) if a is not None else (d, l)
    if '--keep' in A: np.savez(A[A.index('--keep')+1], d=d.astype('f2'), l=l.astype('f2'))
    if '--look' in A: Image.fromarray(look(d, l, ex=float(A[A.index('--ex')+1]) if '--ex' in A else 1.)).save(A[A.index('--look')+1])
    else:
        for k, x in (('day', d), ('lamp', l)): im = Image.fromarray(((x/(x+1))**(1/2.2)*255+.5).astype('u1')); big = im.width > 3072; big and im.save(f'{A[1]}_h{k}.webp', quality=92, method=5); (im.resize((3072, 1536), Image.LANCZOS) if big else im).save(f'{A[1]}_{k}.webp', quality=95, method=5)
