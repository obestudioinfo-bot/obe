"""Lays the two chosen floor tiles into repeating sheets with fine joints -> public/tex/in/m_tile_gold.webp, m_tile_cream.webp
usage: floor_tiles.py white_gold.jpg cream.jpg        then add their averages to meta.json (done here)"""
import sys, json, os, numpy as np
from PIL import Image, ImageOps
D = os.path.abspath(__file__+'/../../..')+'/public/tex/in/'; N = 2048
def lay(src, name, w, h, size, joint, seed):      # w, h: tile in metres, size: sheet in metres
    im = Image.open(src).convert('RGB'); im = im.crop((6, 6, im.width-6, im.height-6)); W, H = im.size; r = w/h
    im = ImageOps.fit(im, (round(H*r), H) if W/H > r else (W, round(W/r)), Image.LANCZOS)
    o = Image.new('RGB', (N, N), joint); nx, ny = round(size/w), round(size/h); rng = np.random.default_rng(seed); last = {}
    for j in range(ny):
        for i in range(nx):
            v = next(int(k) for k in rng.permutation(4) if k not in (last.get((i-1, j)), last.get((i, j-1)))); last[i, j] = v
            x0, x1, y0, y1 = [round(q*N) for q in (i/nx, (i+1)/nx, j/ny, (j+1)/ny)]; t = im.resize((x1-x0-2, y1-y0-2), Image.LANCZOS)
            t = ImageOps.mirror(t) if v & 1 else t; t = ImageOps.flip(t) if v & 2 else t; g = 1+rng.normal()*.008
            o.paste(t.point(lambda p: min(255, p*g)), (x0+1, y0+1))
    o.save(D+name+'.webp', quality=92, method=6); a = np.asarray(o.resize((64, 64)), float)/255; l = np.where(a <= .04045, a/12.92, ((a+.055)/1.055)**2.4); m = json.load(open(D+'meta.json')); m[name] = [*[round(float(v), 3) for v in l.mean((0, 1))], 0]; json.dump(m, open(D+'meta.json', 'w'), separators=(',', ':')); print(name, m[name], os.path.getsize(D+name+'.webp')//1024, 'KB')
lay(sys.argv[1], 'm_tile_gold', .8, 1.6, 3.2, (188, 184, 178), 3); lay(sys.argv[2], 'm_tile_cream', .8, 1.2, 2.4, (206, 194, 174), 5)
