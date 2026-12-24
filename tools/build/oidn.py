"""Open Image Denoise (the copy that ships with bpy) through ctypes, plus lightmap dilation and encoding."""
import ctypes as C, glob, os, numpy as np
from scipy.ndimage import distance_transform_edt
from PIL import Image
_l = None
def _lib():
    global _l
    if _l is None:
        import importlib.util; d = os.path.dirname(importlib.util.find_spec('bpy').origin)+'/lib/'
        for n in ('libtbb.so.12', 'libOpenImageDenoise_core.so.2.5.0'):
            for p in glob.glob(d+n): C.CDLL(p, C.RTLD_GLOBAL)
        _l = C.CDLL(d+'libOpenImageDenoise.so.2'); _l.oidnNewDevice.restype = C.c_void_p; _l.oidnNewFilter.restype = C.c_void_p; _l.oidnGetDeviceError.restype = C.c_int
        _l.dev = C.c_void_p(_l.oidnNewDevice(1)); _l.oidnCommitDevice(_l.dev)
    return _l
def denoise(a):
    l = _lib(); a = np.ascontiguousarray(a, np.float32); o = np.zeros_like(a); h, w = a.shape[:2]; f = C.c_void_p(l.oidnNewFilter(l.dev, b'RT')); l.oidnSetFilterBool(f, b'hdr', C.c_bool(True))
    for n, b in ((b'color', a), (b'output', o)): l.oidnSetSharedFilterImage(f, n, b.ctypes.data_as(C.c_void_p), 3, C.c_size_t(w), C.c_size_t(h), C.c_size_t(0), C.c_size_t(0), C.c_size_t(0))
    l.oidnCommitFilter(f); l.oidnExecuteFilter(f); m = C.c_char_p(); e = l.oidnGetDeviceError(l.dev, C.byref(m)); l.oidnReleaseFilter(f)
    if e: raise RuntimeError(m.value)
    return o
def denoise_charts(lum, mask, pad=28, soft=0):
    """Denoise every lightmap chart on its own with mirrored borders, so thin strips get context and neighbours never bleed in."""
    from scipy.ndimage import label, find_objects, gaussian_filter as G
    lab, n = label(mask, np.ones((3, 3))); out = np.zeros_like(lum)
    for k, sl in enumerate(find_objects(lab), 1):
        m = lab[sl] == k; a = np.where(m, lum[sl], 0)
        if not m.all():
            w = m.astype(np.float32); b = np.zeros_like(a); done = np.zeros_like(m)
            for sg in (3, 9, 30, 90):
                d = G(w, sg); q = ~done & (d > .02); b[q] = (G(a, sg)[q]/d[q]); done |= q
            a = np.where(m, a, np.where(done, b, a[m].mean()))
        h, w_ = a.shape; ph, pw = (max(pad, (72-v)//2+1) for v in (h, w_)); q = np.pad(a, ((ph, ph), (pw, pw)), 'symmetric').astype(np.float32)
        if min(h, w_) < 12: q = G(q, (4 if h > w_ else .7, 4 if w_ >= h else .7))
        d = denoise(np.repeat(q[..., None], 3, -1))[ph:ph+h, pw:pw+w_, 0]
        if soft: s_ = soft*(1.8 if m.mean() < .45 else 1); w = m.astype(np.float32); d = np.where(m, G(np.where(m, d, 0), s_)/np.maximum(G(w, s_), 1e-4), d)      # long corridors stay grainy after denoising
        out[sl][m] = d[m]
    return fill(out[..., None], mask)[..., 0]
def fill(a, mask):
    i = distance_transform_edt(~mask, return_distances=False, return_indices=True); return a[i[0], i[1]]
def save(path, v, top, q=88):
    g = np.sqrt(np.clip(v, 0, top)/top)*255; Image.fromarray(np.round(g).astype(np.uint8)).convert('L').save(path, 'WEBP', quality=q, method=5)
