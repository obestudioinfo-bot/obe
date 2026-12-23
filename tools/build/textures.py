"""Procedural PBR library for the interiors -> public/tex/in/<name>.webp (albedo) + <name>_n.webp (normal xy + roughness in blue)
All tiles are seamless. Colourable materials are stored near white and tinted at runtime."""
import sys, os, zlib, numpy as np, colorsys; from scipy.ndimage import gaussian_filter, map_coordinates; from PIL import Image, ImageDraw, ImageFilter; from concurrent.futures import ProcessPoolExecutor
OUT = os.path.join(os.path.dirname(__file__), '../../public/tex/in'); os.makedirs(OUT, exist_ok=True); N = 1024
def rng(s): return np.random.default_rng(zlib.crc32(s.encode()))
def noise(r, sx, sy=None, n=N, m=None): a = gaussian_filter(r.standard_normal((m or n, n)), (sy or sx, sx), mode='wrap'); a -= a.min(); return a/a.max()
def fbm(r, s, o=5, n=N): a = sum(noise(r, s/2**i, n=n)*.5**i for i in range(o)); a -= a.min(); return a/a.max()
def hexc(h): return np.array([int(h[i:i+2], 16)/255 for i in (1, 3, 5)])
def ramp(t, cols): c = np.array([hexc(h) for h in cols]); x = np.clip(t, 0, 1)*(len(c)-1); i = np.minimum(x.astype(int), len(c)-2); f = (x-i)[..., None]; return c[i]*(1-f)+c[i+1]*f
def warp(a, dx, dy): h, w = a.shape[:2]; y, x = np.mgrid[:h, :w].astype(float); C = [y+dy, x+dx]; return map_coordinates(a, C, order=1, mode='grid-wrap') if a.ndim == 2 else np.stack([map_coordinates(a[..., i], C, order=1, mode='grid-wrap') for i in range(3)], -1)
def nrm(h, k): dx = (np.roll(h, -1, 1)-np.roll(h, 1, 1))*k; dy = (np.roll(h, -1, 0)-np.roll(h, 1, 0))*k; l = np.sqrt(dx*dx+dy*dy+1); return -dx/l, dy/l
def save(name, rgb, h=None, k=4, rough=.6, q=82, size=N):
    im = Image.fromarray((np.clip(rgb, 0, 1)*255).astype(np.uint8)); im = im.resize((size, size), Image.LANCZOS) if im.width != size else im; im.save(f'{OUT}/{name}.webp', quality=q, method=5)
    if h is not None:
        x, y = nrm(h, k); r = np.broadcast_to(rough, h.shape); a = np.stack([x*.5+.5, y*.5+.5, r], -1); im = Image.fromarray((np.clip(a, 0, 1)*255).astype(np.uint8)); im.resize((min(size, 1024),)*2, Image.LANCZOS).save(f'{OUT}/{name}_n.webp', quality=84, method=5)
def grainwood(r, cols, w=N, h=N, sc=1.0, knots=0):
    y, x = np.mgrid[:h, :w].astype(float); u = gaussian_filter(r.standard_normal((h, w)), (6*sc, 160), mode='wrap'); u /= abs(u).max(); lo = gaussian_filter(r.standard_normal((h, w)), (60*sc, 380), mode='wrap'); lo /= abs(lo).max()
    t = y/h*r.uniform(3, 6)+lo*1.5+u*.18; ring = .5+.5*np.sin(t*6.283*2.2); fine = gaussian_filter(r.standard_normal((h, w)), (.7, 26), mode='wrap'); fine /= abs(fine).max(); pore = np.clip(gaussian_filter(r.standard_normal((h, w)), (.6, 9), mode='wrap')*6-1.0, 0, 1)
    v = np.clip(.5+.26*(ring-.5)+.55*fine+.35*u, 0, 1); return ramp(v, cols)*(1-.35*pore[..., None]), v-.6*pore
OAK = ['#8a6844', '#a98458', '#c3a074', '#d2b388']; WAL = ['#3a2418', '#553625', '#6f4a33', '#8a6145']; ASH = ['#b9a68a', '#cdbca2', '#dccfb9', '#e7ddcb']; SMK = ['#4d4136', '#66574a', '#7c6b5b', '#93826f']; CHE = ['#5a2a1a', '#7a3d26', '#945036', '#ad6a49']; EBO = ['#17120f', '#241d19', '#332a24', '#423730']
def planks(name, cols, rows=6, bev=2.5):
    r = rng(name); A = np.zeros((N, N, 3)); H = np.zeros((N, N)); R = np.zeros((N, N)); ph = N//rows
    for j in range(rows):
        off = int(r.integers(N)); cuts = [0, int(N*r.uniform(.42, .58)), N]
        for a, b in zip(cuts[:-1], cuts[1:]):
            c, h = grainwood(r, cols, N, ph, .5); w = b-a; o = int(r.integers(0, N-w+1)); c, h = c[:, o:o+w], h[:, o:o+w]; t = 1+r.uniform(-.14, .12); yy, xx = np.mgrid[:ph, :w]; e = np.minimum(np.minimum(xx, w-1-xx), np.minimum(yy, ph-1-yy)); g = np.clip(e/bev, 0, 1); ix = (np.arange(a, b)+off) % N; s = np.s_[j*ph:(j+1)*ph]
            A[s, ix] = np.moveaxis(c*t*(.35+.65*g)[..., None], 0, 0) if False else c*t*(.35+.65*g)[..., None]; H[s, ix] = h*.12+g; R[s, ix] = .42+.16*(1-h)
    if rows*ph < N: A[rows*ph:] = A[:N-rows*ph]; H[rows*ph:] = H[:N-rows*ph]
    save(name, A, H, 1.6, np.clip(R, .3, .8))
def herring(name, cols, n=8):
    r = rng(name); u = N//n; A = np.zeros((N, N, 3)); H = np.zeros((N, N)); L = 4; T = [grainwood(r, cols, u*L, u, .5) for _ in range(18)]
    yy, xx = np.mgrid[:u, :u*L]; g = np.clip(np.minimum(np.minimum(xx, u*L-1-xx), np.minimum(yy, u-1-yy))/2.2, 0, 1)
    for i in range(n):
        c, h = T[int(r.integers(18))]; t = r.uniform(.84, 1.12); ix = np.ix_((np.arange(u)+i*u) % N, (np.arange(u*L)+i*u) % N); A[ix] = c*t*(.35+.65*g)[..., None]; H[ix] = h*.12+g
        c, h = T[int(r.integers(18))]; t = r.uniform(.84, 1.12); ix = np.ix_((np.arange(u*L)+(i-2*L+1)*u) % N, (np.arange(u)+i*u) % N); A[ix] = (c*t*(.35+.65*g)[..., None]).transpose(1, 0, 2); H[ix] = (h*.12+g).T
    save(name, A, H, 1.6, .5)
def veneer(name, cols): r = rng(name); c, h = grainwood(r, cols, N, N, 1.4); save(name, c, h, .5, .48, q=80)
def marble(name, base, veins, dens=1.0, sharp=26, cloud=.5):
    r = rng(name); f = fbm(r, 120, 5); A = ramp(f*cloud+.5*(1-cloud), base); H = np.zeros((N, N))
    for i, (col, k, s) in enumerate(veins):
        n = fbm(r, 150/s, 6)-.5; m = fbm(r, 200, 3); w = np.clip(1-abs(n)*sharp*dens*(1+i*.8), 0, 1)**1.6*np.clip(m*2.4-.7, 0, 1)*k; A = A*(1-w[..., None])+hexc(col)*w[..., None]
    save(name, A, None, q=84)
def grid(name, nx, ny, cols, gap=3, grout='#b8b2a8', jit=.05, brick=0, rough=.25, bump=1.6, wob=0, tint=None, gloss_var=0):
    r = rng(name); w, h = N//nx, N//ny; A = np.ones((N, N, 3))*hexc(grout); H = np.zeros((N, N)); R = np.full((N, N), .85); yy, xx = np.mgrid[:h, :w]; e = np.minimum(np.minimum(xx, w-1-xx), np.minimum(yy, h-1-yy)); g = np.clip((e-gap/2)/2.5, 0, 1); f = fbm(r, 40, 4)
    for j in range(ny):
        for i in range(nx):
            c = hexc(cols[int(r.integers(len(cols)))])*(1+r.uniform(-jit, jit)); o = int(brick*w*(j % 2)); ys = np.arange(h)+j*h; xs = (np.arange(w)+i*w+o) % N; ix = np.ix_(ys, xs); cc = c*(.93+.14*f[ix])[..., None]; A[ix] = A[ix]*(1-g[..., None])+cc*g[..., None]; tx, ty = r.uniform(-wob, wob, 2); H[ix] = g*(1+wob*2*f[ix])+tx*xx/w*3+ty*yy/h*3; R[ix] = R[ix]*(1-g)+(rough+gloss_var*r.uniform())*g
    save(name, A, H, bump, R)
def terrazzo(name, base, chips):
    r = rng(name); im = Image.new('RGB', (N, N), tuple(int(v*255) for v in hexc(base))); d = ImageDraw.Draw(im)
    for _ in range(3400):
        x, y = r.uniform(0, N, 2); s = r.gamma(2.2, 3.2)+1.5; k = int(r.integers(4, 7)); a = np.sort(r.uniform(0, 6.283, k)); c = hexc(chips[int(r.integers(len(chips)))])*r.uniform(.85, 1.1); p = [(x+np.cos(t)*s*r.uniform(.6, 1), y+np.sin(t)*s*r.uniform(.6, 1)) for t in a]
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                if -40 < x+ox < N+40 and -40 < y+oy < N+40: d.polygon([(u+ox, v+oy) for u, v in p], fill=tuple(int(np.clip(v, 0, 1)*255) for v in c))
    save(name, np.asarray(im)/255.*(.96+.06*fbm(r, 60)[..., None]), None)
def hexa(name, cols, n=6, grout='#8d8a84'):
    r = rng(name); s = N/n; h_ = s*np.sqrt(3)/2; m = round(N/h_/2)*2; h_ = N/m; y, x = np.mgrid[:N, :N]; best = np.full((N, N), 9e9); sec = best.copy(); idx = np.zeros((N, N), int); k = 0; C = []
    for j in range(-1, m+1):
        for i in range(-1, n+1):
            cx, cy = (i+.5*(j % 2))*s, j*h_; d = (x-cx)**2+(y-cy)**2; b = d < best; sec = np.where(b, best, np.minimum(sec, d)); best = np.where(b, d, best); idx = np.where(b, (j % m)*n+(i % n), idx)
    pal = np.array([hexc(cols[int(r.integers(len(cols)))])*r.uniform(.94, 1.06) for _ in range(m*n)]); e = np.sqrt(sec)-np.sqrt(best); g = np.clip((e-4)/4, 0, 1); save(name, pal[idx]*(.94+.12*fbm(r, 40)[..., None])*g[..., None]+hexc(grout)*(1-g[..., None]), g, 2, .35+.4*(1-g))
def encaustic(name, bg, cols, kind):
    y, x = np.mgrid[:N, :N]; T = N//4; u, v = (x % T)/T-.5, (y % T)/T-.5; r_ = np.hypot(u, v); a = np.arctan2(v, u); A = np.ones((N, N, 3))*hexc(bg); aa = lambda s, w=.006: np.clip(s/w+.5, 0, 1)[..., None]
    c1, c2, c3 = map(hexc, cols)
    if kind == 0: 
        for rr, c in ((.47, c1), (.40, hexc(bg)), (.30+.07*np.cos(8*a), c2), (.16+.05*np.cos(4*a), c3), (.05, hexc(bg))): m = aa(rr-r_); A = A*(1-m)+c*m
        rc = np.hypot(abs(u)-.5, abs(v)-.5); m = aa(.2-rc); A = A*(1-m)+c3*m; m = aa(.11-rc); A = A*(1-m)+c1*m
    elif kind == 1:
        d = abs(u)+abs(v); m = aa(.5-d); A = A*(1-m)+c1*m; m = aa(.34-d); A = A*(1-m)+hexc(bg)*m; m = aa(.2-np.maximum(abs(u), abs(v))*(1+.25*np.cos(4*a))); A = A*(1-m)+c2*m; m = aa(.07-r_); A = A*(1-m)+c3*m
    r = rng(name); e = np.minimum(np.minimum(x % T, T-1-x % T), np.minimum(y % T, T-1-y % T)); g = np.clip(e/2.5, 0, 1); save(name, A*(.86+.2*fbm(r, 30)[..., None])*(.6+.4*g[..., None]), g, 1.2, .55)
def weave(name, p=8, k=1.4, var=.1, irregular=1.0):
    r = rng(name); y, x = np.mgrid[:N, :N].astype(float); j = gaussian_filter(r.standard_normal((N, N)), (1, 40), mode='wrap'); j /= abs(j).max(); i = gaussian_filter(r.standard_normal((N, N)), (40, 1), mode='wrap'); i /= abs(i).max(); a = np.sin(x*np.pi*2/p+i*irregular); b = np.sin(y*np.pi*2/p+j*irregular); ck = np.sign(np.sin(x*np.pi/p)*np.sin(y*np.pi/p)); h = np.where(ck > 0, abs(np.sin(x*np.pi/p)), abs(np.sin(y*np.pi/p))); s = 1-var+var*(h*.8+(i+j)*.9); save(name, np.repeat(np.clip(s*.92, 0, 1)[..., None], 3, -1), h+.3*(i+j), k, .92, size=512)
def boucle(name):
    r = rng(name); n = noise(r, 5)*.6+noise(r, 2.4)*.5; h = np.clip((n-.35)*1.6, 0, 1); y, x = np.mgrid[:N, :N]; h = warp(h, 7*np.sin(noise(r, 9)*20), 7*np.cos(noise(r, 9)*20)); save(name, np.repeat((.74+.24*h)[..., None], 3, -1), h, 4.5, .97, size=512)
def velvet(name): r = rng(name); n = fbm(r, 70, 4); f = noise(r, .8); save(name, np.repeat((.78+.2*n+.06*f)[..., None], 3, -1), f, .5, .8, size=512)
def leather(name):
    r = rng(name); n = 700; P = r.uniform(0, 512, (n, 2)); from scipy.spatial import cKDTree; t = cKDTree(P, boxsize=512); y, x = np.mgrid[:512, :512]; d, _ = t.query(np.c_[y.ravel(), x.ravel()], 2); e = (d[:, 1]-d[:, 0]).reshape(512, 512); h = np.clip(e/5, 0, 1); f = fbm(r, 40, 4, 512); save(name, np.repeat(((.78+.18*f)*(.82+.18*h))[..., None], 3, -1), h, 1.5, .45+.12*f, size=512)
def fluted(name, cols, n=16):
    r = rng(name); c, h = grainwood(r, cols, N, N, .6); c = c.transpose(1, 0, 2); y, x = np.mgrid[:N, :N]; p = N/n; f = (x % p)/p; pr = np.where(f < .86, np.sqrt(np.clip(1-((f-.43)/.43)**2, 0, 1)), 0); t = np.repeat(r.uniform(.9, 1.1, n), N//n)[None, :, None]; save(name, c*t*(.12+.88*np.clip(pr*1.5, 0, 1))[..., None], pr*14, .8, .5)
def plaster(name, s=26, amp=.012, k=.5): r = rng(name); f = fbm(r, s, 5); g = noise(r, 1.4); save(name, np.repeat((.95-amp+amp*2*(f-.5)+.0*g)[..., None], 3, -1), f*3+g*.35, k, .88, size=512)
def limewash(name): r = rng(name); f = fbm(r, 90, 6); g = noise(r, 40, 6)*.4+noise(r, 6, 40)*.4; save(name, np.repeat((.74+.22*f+.08*(g-.4))[..., None], 3, -1), f+g, .8, .93)
def concrete(name): r = rng(name); f = fbm(r, 120, 7); A = np.repeat((.42+.26*f)[..., None], 3, -1)*np.array([1, .985, .96]); p = np.clip(noise(r, 2)*9-7.4, 0, 1); save(name, A*(1-.4*p[..., None]), f-p, 1.4, .7)
def bricks(name, cols, grout): grid(name, 4, 12, cols, gap=9, grout=grout, jit=.16, brick=.5, rough=.88, bump=3.2, wob=.12)
def paper(name, bg, draw): 
    S = 2; im = Image.new('RGB', (N*S, N*S), bg); d = ImageDraw.Draw(im); 
    def wrap(fn): 
        for ox in (-N*S, 0, N*S):
            for oy in (-N*S, 0, N*S): fn(d, ox, oy)
    draw(rng(name), wrap, N*S); im = im.resize((N, N), Image.LANCZOS); r = rng(name+'g'); save(name, np.asarray(im)/255.*(.96+.05*noise(r, 1.2)[..., None]), None, q=84)
def leafs(cols, n=70, size=(170, 300), pal=0):
    def dr(r, wrap, W):
        for i in range(n):
            x, y = r.uniform(0, W, 2); a0 = r.uniform(0, 6.283); L = r.uniform(*size)*2; c = cols[int(r.integers(len(cols)))]; dk = tuple(int(v*200) for v in hexc(c)); b = r.uniform(-.5, .5); k = int(r.integers(7, 12)) if pal else 1; wd = r.uniform(.16, .26)
            def one(d, ox, oy):
                t = np.linspace(0, 1, 26); ax = x+ox+np.cumsum(np.cos(a0+b*t))*L/26; ay = y+oy+np.cumsum(np.sin(a0+b*t))*L/26; an = a0+b*t
                if ax.max() < -400 or ax.min() > W+400 or ay.max() < -400 or ay.min() > W+400: return
                if pal:
                    for q in range(3, 26, 2):
                        for s in (-1, 1): l = L*.36*np.sin(np.pi*(q/26)**.8)+12; aa = an[q]+s*(1.0-.5*q/26); ex, ey = ax[q]+np.cos(aa)*l, ay[q]+np.sin(aa)*l; mx, my = ax[q]+np.cos(aa)*l*.45, ay[q]+np.sin(aa)*l*.45; nx, ny = -np.sin(aa)*l*.09, np.cos(aa)*l*.09; d.polygon([(ax[q], ay[q]), (mx+nx, my+ny), (ex, ey), (mx-nx, my-ny)], fill=c)
                else:
                    w = L*wd*np.sin(np.pi*t**.8); d.polygon(list(zip(ax-np.sin(an)*w, ay+np.cos(an)*w))+list(zip((ax+np.sin(an)*w)[::-1], (ay-np.cos(an)*w)[::-1])), fill=c)
                    for q in range(4, 22, 3):
                        for s in (-1, 1): aa = an[q]+s*.8; d.line([(ax[q], ay[q]), (ax[q]+np.cos(aa)*w[q]*1.05, ay[q]+np.sin(aa)*w[q]*1.05)], fill=dk, width=3)
                d.line(list(zip(ax, ay)), fill=dk, width=5)
            wrap(one)
    return dr
def geo(cols, kind):
    def dr(r, wrap, W):
        n = 8; s = W/n
        def one(d, ox, oy):
            if ox or oy: return
            for i in range(n+1):
                for j in range(-1, n*2+1):
                    x, y = i*s+(j % 2)*s/2, j*s/2
                    if kind == 0:      # fans
                        for q, c in ((1, cols[0]), (.8, cols[1]), (.6, cols[0]), (.4, cols[1]), (.2, cols[0])): R = s/2*q; d.pieslice([x-R, y-R+s/2, x+R, y+R+s/2], 180, 360, fill=c)
                    elif kind == 1: d.line([(x-s/2, y), (x, y-s/2), (x+s/2, y), (x, y+s/2), (x-s/2, y)], fill=cols[0], width=7); d.line([(x-s/4, y), (x, y-s/4), (x+s/4, y), (x, y+s/4), (x-s/4, y)], fill=cols[1], width=5)
                    elif kind == 2:    # tumbling blocks
                        h = s/2; k = s/4; d.polygon([(x, y), (x+h, y+k), (x, y+2*k), (x-h, y+k)], fill=cols[0]); d.polygon([(x-h, y+k), (x, y+2*k), (x, y+2*k+k*1.0), (x-h, y+2*k)], fill=cols[1]); d.polygon([(x+h, y+k), (x, y+2*k), (x, y+3*k), (x+h, y+2*k)], fill=cols[2])
            if kind == 3:
                m = 32
                for i in range(m): d.rectangle([i*W/m, 0, (i+.5)*W/m, W], fill=cols[i % 2]); d.line([(i*W/m, 0), (i*W/m, W)], fill=cols[2], width=4)
        wrap(one)
    return dr
def grasscloth(name): r = rng(name); a = gaussian_filter(r.standard_normal((N, N)), (.8, 60), mode='wrap'); a /= abs(a).max(); b = gaussian_filter(r.standard_normal((N, N)), (120, .9), mode='wrap'); b /= abs(b).max(); save(name, np.repeat((.8+.22*a+.06*b)[..., None], 3, -1), a+b*.3, 2, .95)
def cane(name):
    S = 1024; im = Image.new('RGB', (S, S), '#5a4028'); d = ImageDraw.Draw(im); c = '#d8b884'; k = '#b8935c'; p = 64
    for i in range(0, S, p):
        for o in (-7, 7): d.line([(i+32+o, 0), (i+32+o, S)], fill=c, width=8); d.line([(0, i+32+o), (S, i+32+o)], fill=k, width=8)
    for i in range(-S, 2*S, p): d.line([(i, 0), (i+S, S)], fill='#cba872', width=7); d.line([(i, S), (i+S, 0)], fill='#c29c66', width=7)
    a = np.asarray(im)/255.; save(name, a, a.mean(-1), 3, .6, size=512)
def rug(name, cols, kind):
    r = rng(name); W, H = 1024, 1024; S = 1; im = Image.new('RGB', (W, H), cols[0]); d = ImageDraw.Draw(im)
    if kind == 'persian':
        for i, (m, c) in enumerate(((0, 1), (26, 2), (38, 0), (120, 1), (134, 3), (146, 2))): d.rectangle([m, m, W-m, H-m], fill=cols[c % len(cols)])
        for t in range(8, 121, 1):
            pass
        for i in range(0, W, 68):
            for (x, y) in ((i+34, 80), (i+34, H-80), (80, i+34), (W-80, i+34)): d.ellipse([x-22, y-22, x+22, y+22], fill=cols[3]); d.ellipse([x-12, y-12, x+12, y+12], fill=cols[1]); d.ellipse([x-4, y-4, x+4, y+4], fill=cols[2])
        for i in range(700):
            x, y = r.uniform(160, W/2, 1)[0], r.uniform(160, H/2, 1)[0]; s = r.uniform(4, 13); c = cols[int(r.integers(1, len(cols)))]
            for X in (x, W-x):
                for Y in (y, H-y): d.polygon([(X, Y-s), (X+s*.6, Y), (X, Y+s), (X-s*.6, Y)], fill=c)
        for q, c in ((330, 1), (300, 3), (270, 0), (210, 2), (150, 1), (90, 3), (40, 0)): pts = [(W/2+np.cos(t)*q*(.78+.14*np.cos(8*t)), H/2+np.sin(t)*q*(.95+.12*np.cos(8*t))) for t in np.linspace(0, 6.283, 160)]; d.polygon(pts, fill=cols[c % len(cols)])
    elif kind == 'abstract':
        for i in range(11): c = cols[1+i % (len(cols)-1)]; x, y = r.uniform(0, W, 2); R = r.uniform(120, 360); t = np.linspace(0, 6.283, 80); f = 1+.3*np.sin(2*t+r.uniform(0, 6))+.15*np.sin(3*t+r.uniform(0, 6)); d.polygon(list(zip(x+np.cos(t)*R*f, y+np.sin(t)*R*f*.8)), fill=c)
        for i in range(5): t = np.linspace(0, 1, 60); a = r.uniform(0, W, 4); d.line(list(zip(W*t, a[0]+(a[1]-a[0])*t+90*np.sin(t*6+a[2]))), fill=cols[-1], width=7)
    elif kind == 'berber':
        for i in range(-10, 20):
            for s in (-1, 1): pts = [(x, i*128+s*(64-abs((x % 256)-128))) for x in range(0, W+1, 16)]; d.line(pts, fill=cols[1], width=9)
    elif kind == 'stripe':
        y = 0
        while y < H: h = int(r.uniform(14, 90)); d.rectangle([0, y, W, y+h], fill=cols[int(r.integers(len(cols)))]); y += h
    elif kind == 'border': d.rectangle([54, 54, W-54, H-54], outline=cols[1], width=16); d.rectangle([92, 92, W-92, H-92], outline=cols[1], width=4)
    elif kind == 'round':
        for i, R in enumerate(range(720, 0, -72)): d.ellipse([W/2-R, H/2-R, W/2+R, H/2+R], fill=cols[i % len(cols)])
    a = np.asarray(im)/255.; j = r.standard_normal((H, W)); a = warp(a, gaussian_filter(j, 2)*14, gaussian_filter(j.T, 2)*14); t = noise(r, 1.1); f = fbm(r, 60, 3); a = a*(.66+.34*t+.16*(f-.5))[..., None]*1.1; save(name, a, t, 2.6, .96, q=80)
def art(name, k):
    r = rng(name); W = 768; pal = [['#efe6d8', '#c96f4a', '#22384d', '#d9a85c', '#8fa89b'], ['#f3efe8', '#1d1d1f', '#b8976a', '#7d8a8c', '#d8cfc0'], ['#e8ddcc', '#5b6b4a', '#a9b18f', '#c98f5f', '#2f3a2c'], ['#f1e4df', '#d58c84', '#7a3b46', '#e8bfa8', '#39262c'], ['#dfe7ea', '#2f5d7c', '#8db3c4', '#f0c987', '#17303f'], ['#f4eadb', '#e2a13b', '#c4472b', '#295c57', '#1c2b33']][k % 6]; m = k//6 % 4
    im = Image.new('RGB', (W, W), pal[0]); d = ImageDraw.Draw(im)
    if m == 0:
        for i in range(6): x, y = r.uniform(.15, .85, 2)*W; R = r.uniform(80, 230); t = np.linspace(0, 6.283, 90); f = 1+.28*np.sin(2*t+r.uniform(0, 6))+.12*np.sin(3*t+r.uniform(0, 6)); d.polygon(list(zip(x+np.cos(t)*R*f, y+np.sin(t)*R*f)), fill=pal[1+i % 4])
        for i in range(3): t = np.linspace(0, 1, 70); a = r.uniform(0, 1, 4)*W; d.line(list(zip(a[0]+(a[1]-a[0])*t+60*np.sin(5*t), a[2]+(a[3]-a[2])*t+70*np.cos(4*t))), fill=pal[4], width=5)
    elif m == 1:
        R = r.uniform(.12, .2)*W; cx = r.uniform(.3, .7)*W; d.ellipse([cx-R, W*.3-R, cx+R, W*.3+R], fill=pal[1])
        for i in range(5): x = np.linspace(0, W, 80); y = W*(.42+.12*i)+W*.07*np.sin(x/W*r.uniform(3, 8)+r.uniform(0, 6))+W*.04*np.sin(x/W*13+r.uniform(0, 6)); d.polygon([*zip(x, y), (W, W), (0, W)], fill=pal[1+(i+1) % 4])
    elif m == 2:
        n = 5; s = W/n
        for i in range(n):
            for j in range(n): c, e = r.choice(5, 2, replace=False); d.rectangle([i*s, j*s, i*s+s, j*s+s], fill=pal[c]); q = int(r.integers(4)); X, Y = i*s-(s if q in (1, 2) else 0), j*s-(s if q in (2, 3) else 0); d.pieslice([X, Y, X+2*s, Y+2*s], q*90 if 0 else [180, 270, 0, 90][q], [270, 360, 90, 180][q], fill=pal[e])
    else:
        for i in range(260): x, y = r.normal(.5, .2, 2)*W; l = r.uniform(30, 150); a = r.normal(.8, .5); c = pal[1+int(r.integers(4))]; d.line([(x, y), (x+np.cos(a)*l, y+np.sin(a)*l)], fill=c, width=int(r.uniform(4, 26)))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1)))/255.; f = noise(r, 1.2, n=W); g = fbm(r, 60, 4, W); save(name, a*(.86+.12*f+.12*g)[..., None], None, size=512, q=80)
JOBS = [(planks, 'oak', OAK), (planks, 'walnut', WAL), (planks, 'ash', ASH), (planks, 'smoked', SMK), (planks, 'cherry', CHE), (herring, 'herr_oak', OAK), (herring, 'herr_walnut', WAL), (herring, 'herr_grey', SMK), (herring, 'herr_ash', ASH),
 (veneer, 'v_oak', OAK), (veneer, 'v_walnut', WAL), (veneer, 'v_ash', ASH), (veneer, 'v_ebony', EBO), (veneer, 'v_cherry', CHE), (veneer, 'v_smoked', SMK), (fluted, 'f_oak', OAK), (fluted, 'f_walnut', WAL), (fluted, 'f_ebony', EBO), (fluted, 'f_ash', ASH),
 (marble, 'm_statuario', ['#e4e3e0', '#f4f3f1', '#fafaf9'], [('#8d9096', .75, 1), ('#b9a27a', .4, 1.6), ('#a5a8ad', .35, 2.6)]), (marble, 'm_beige', ['#d8c6aa', '#e4d6bf', '#efe5d3'], [('#b08d62', .55, 1), ('#f8f1e4', .6, 1.8)]), (marble, 'm_nero', ['#0e0e10', '#17171a', '#222226'], [('#e8e2d8', .85, 1), ('#b98d4e', .6, 1.7)]), (marble, 'm_verde', ['#10291f', '#1b4231', '#2b5a44'], [('#dfeadf', .6, 1), ('#6fa58a', .6, 2)]), (marble, 'm_rosa', ['#d9aea2', '#e6c3b8', '#f1d8cf'], [('#a35f56', .6, 1), ('#fff4ee', .6, 2)]), (marble, 'm_grey', ['#6f7276', '#86898d', '#9c9fa2'], [('#e6e7e8', .75, 1), ('#4a4d52', .5, 2)]), (marble, 'm_calacatta', ['#ece7df', '#f6f2ec', '#fbf9f5'], [('#b8863f', .75, .9), ('#8a8177', .5, 1.5)]), (marble, 'm_blue', ['#24384f', '#35506c', '#4e6d89'], [('#e9e2d2', .75, 1), ('#c79a55', .5, 1.8)]), (marble, 'm_traver', ['#c7b193', '#d6c4a9', '#e3d5be'], [('#a98f6b', .5, 2.4), ('#efe6d6', .5, 3)]),
 (terrazzo, 't_white', '#e9e5dd', ['#c98f6b', '#5f6b66', '#a8a29a', '#3b3a3a', '#d8b98a']), (terrazzo, 't_dark', '#34373a', ['#d9d4c8', '#a7795a', '#6f7a80', '#c9b38c']), (terrazzo, 't_pink', '#e7cfc4', ['#b5604d', '#f5efe7', '#6d5a55', '#d9a27f']), (terrazzo, 't_green', '#cfd8c9', ['#4f6b55', '#f2efe6', '#b58a5b', '#8ba08c']),
 (grid, 'g_large', 2, 2, ['#cfcac2'], 3, '#a39d94'), (grid, 'g_slate', 2, 4, ['#3e4346', '#474c4f', '#383d40'], 4, '#2b2e30'), (grid, 'g_subway', 4, 8, ['#f4f3ef'], 5, '#bdb8ae', .02, .5, .14, 1.6, .05), (grid, 'g_zellige', 8, 8, ['#f0f0ee', '#e2e2e0', '#fafaf8', '#d6d6d4'], 4, '#cfcac0', .07, 0, .1, 1.6, .3), (grid, 'g_kit', 12, 4, ['#f3f2ee', '#e9e8e4'], 4, '#c9c4ba', .04, 0, .15, 1.6, .12), (grid, 'g_mosaic', 32, 32, ['#f0efec', '#d5d4d1', '#bdbcb9', '#fbfaf8'], 3, '#a9a49b', .08, 0, .2, 1.4, .1),
 (hexa, 'h_white', ['#efede8', '#e6e3dd']), (hexa, 'h_mix', ['#e8e4dc', '#30373b', '#8c9a94', '#c9a98a']), (hexa, 'h_black', ['#26292b', '#2e3234'], 8, '#6e6a64'), (encaustic, 'e_blue', '#eee7d9', ['#27496d', '#6f96b0', '#c98a4b'], 0), (encaustic, 'e_ochre', '#efe6d4', ['#33403f', '#c98b3c', '#8f3f2c'], 1), (encaustic, 'e_mono', '#ecebe7', ['#2b2c2e', '#8a8c8d', '#2b2c2e'], 0), (encaustic, 'e_green', '#eee9dc', ['#3d5f4c', '#a9b99a', '#c0714b'], 1),
 (weave, 'linen', 8), (weave, 'tweed', 12, 1.8, .28, 2.4), (boucle, 'boucle'), (velvet, 'velvet'), (leather, 'leather'), (cane, 'cane'), (plaster, 'paint'), (limewash, 'limewash'), (concrete, 'concrete'), (grasscloth, 'grass'), (bricks, 'b_red', ['#9a4f38', '#a85c42', '#8a4431', '#b56c50'], '#b5a999'), (bricks, 'b_white', ['#eceae5', '#e2dfd8', '#f3f1ec'], '#d6d1c8'),
 (paper, 'p_palm', '#e9ede2', leafs(['#5f8262', '#7e9f7a', '#3f6349', '#a5bd99'], 40, (150, 260), 1)), (paper, 'p_leaf', '#24332f', leafs(['#3f5c4d', '#58776a', '#7f9a83', '#b98a56'], 70)), (paper, 'p_blush', '#f3e2da', leafs(['#d9a597', '#c07f73', '#e9c6b8', '#9aa88f'], 60, (100, 200))), (paper, 'p_navy', '#1d2c44', leafs(['#c7a25a', '#e0c48a', '#385279', '#4d6d96'], 52, (90, 190), 1)), (paper, 'p_ochre', '#f1e6cc', leafs(['#cf9a3f', '#e0b86a', '#8c8f56', '#b5652f'], 64, (80, 170))),
 (paper, 'p_fan', '#12423f', geo(['#12423f', '#c9a45c'], 0)), (paper, 'p_diamond', '#e8e3da', geo(['#b9a98f', '#d5cab7'], 1)), (paper, 'p_block', '#cfc8bd', geo(['#e6e1d8', '#b7aea0', '#93897b'], 2)), (paper, 'p_stripe', '#f2ede3', geo(['#dfe3dc', '#c9d3cb', '#b79c6b'], 3)), (paper, 'p_fan2', '#f3dcd1', geo(['#f3dcd1', '#c77f6b'], 0)), (paper, 'p_bluedia', '#dbe5ea', geo(['#5f87a1', '#9dbac9'], 1)),
 (rug, 'r_red', ['#7c2a24', '#1e2c44', '#d9c39a', '#b0603f'], 'persian'), (rug, 'r_blue', ['#2d4a68', '#c9b58d', '#8a3a30', '#e8dfca'], 'persian'), (rug, 'r_sage', ['#b9bfa8', '#6f7f68', '#e9e2d0', '#a5785a'], 'persian'), (rug, 'r_abs1', ['#e9e1d3', '#c9b79a', '#a98262', '#6f7f7a', '#2f3436'], 'abstract'), (rug, 'r_abs2', ['#dfe4e6', '#8fa9b5', '#3f6276', '#d9a566', '#1f2f3a'], 'abstract'), (rug, 'r_abs3', ['#ead9cf', '#cf9484', '#8f4c48', '#e8c39f', '#3a2a2a'], 'abstract'), (rug, 'r_berber', ['#ece5d8', '#3a3531'], 'berber'), (rug, 'r_dark', ['#34373b', '#8f887c'], 'berber'), (rug, 'r_stripe', ['#d9cbb0', '#b1553a', '#2f4a4b', '#e6b86a', '#7f8f7a'], 'stripe'), (rug, 'r_border', ['#cfc6b8', '#5b4a3c'], 'border'), (rug, 'r_green', ['#4d6552', '#d9cfae'], 'border'), (rug, 'r_circ', ['#d6b48e', '#efe6d6', '#8a9a8c', '#efe6d6'], 'round')]+[(art, f'a{i}', i) for i in range(24)]
def go(i): j = JOBS[i]; j[0](*j[1:]); return j[1]
if __name__ == '__main__':
    import multiprocessing as mp; o = sys.argv[1:]; J = [i for i in range(len(JOBS)) if JOBS[i][1] in o or not o and not os.path.exists(f'{OUT}/{JOBS[i][1]}.webp')]
    with mp.get_context('fork').Pool(4) as P: print(len(P.map(go, J, 1)), 'textures')
