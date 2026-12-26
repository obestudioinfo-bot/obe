"""Bundles the small files of dist/: textures into WebP sheets, geometry into data packs. usage: VITE_PACK=1 npx vite build && python tools/pack.py"""
import json, os, re, glob, shutil
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
D = 'dist/'; I = {}; os.makedirs(D+'packs'); jobs = []; G = {}
def sheet(name, files, cols, q):
    im = [Image.open(D+f) for f in files]; W = max(i.width for i in im); H = max(i.height for i in im); o = Image.new('RGB', (W*min(cols, len(im)), H*-(-len(im)//cols)))
    for k, (f, i) in enumerate(zip(files, im)): x, y = k % cols*W, k//cols*H; o.paste(i.convert('RGB'), (x, y)); I[f] = [f'packs/{name}.webp', x, y, i.width, i.height]
    o.save(f'{D}packs/{name}.webp', quality=q, method=4)
for d in ('flats', 'podium'):
    for f in sorted(glob.glob(f'{D}light/{d}/*_sky.webp')): n = os.path.basename(f)[:-9]; jobs.append((f'light-{n}', [f'light/{d}/{n}_sky.webp', f'light/{d}/{n}_lamp.webp'], 2, 95))
ext = sorted(glob.glob(D+'tex/ext/*.webp')); small = [f[len(D):] for f in ext if Image.open(f).width <= 512]
for i in range(0, len(small), 8): jobs.append((f'ext-{i//8}', small[i:i+8], 4, 92))
names = sorted({re.sub(r'(_n)?\.webp$', '', os.path.basename(f)) for f in glob.glob(D+'tex/in/*.webp')})
def kind(n): return 'floor' if n[:7] == 'm_tile_' else 'art' if re.match(r'a\d', n) else 'rug' if n[:2] == 'r_' else 'paper' if n[:2] == 'p_' else 'stone' if n[:2] in ('m_', 't_') else 'tile' if n[:2] in ('g_', 'h_', 'e_', 'b_') or n in ('concrete', 'limewash', 'paint') else 'wood' if re.match(r'(oak|walnut|ash|smoked|cherry|herr|v_|f_)', n) else 'cloth'
for n in names: G.setdefault(kind(n), []).append(n)
for k, L in G.items():
    step = 1 if k == 'floor' else 99 if k == 'art' else 2 if k == 'rug' else 4
    for i in range(0, len(L), step):
        fs = [f'tex/in/{n}{s}.webp' for n in L[i:i+step] for s in ('', '_n') if os.path.exists(f'{D}tex/in/{n}{s}.webp')]; jobs.append((f'{k}-{i//step}', fs, 6 if k == 'art' else 4, 92))
with ThreadPoolExecutor(4) as ex: list(ex.map(lambda j: sheet(*j), jobs))
bins = sorted(glob.glob(D+'model/flats/*.bin')+glob.glob(D+'light/flats/*.bin')); lev = sorted(glob.glob(D+'model/podium/*.bin')+glob.glob(D+'light/podium/*.bin'))
for n, L in (('flats', bins), ('levels', lev)):
    o = 0
    with open(f'{D}packs/{n}.bin', 'wb') as w:
        for f in L: b = open(f, 'rb').read(); b += b'\0'*(-len(b) % 4); w.write(b); I[f[len(D):]] = [f'packs/{n}.bin', o, os.path.getsize(f)]; o += len(b)
for f in I: os.remove(D+f)
json.dump(I, open(D+'packs.json', 'w'), separators=(',', ':'))
