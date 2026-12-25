"""Botanical prints (b0 to b9, square) and plain woven rugs for the interiors -> public/tex/in"""
import numpy as np, math, os
from PIL import Image, ImageDraw, ImageFilter
D = os.path.abspath(__file__+'/../../..')+'/public/tex/in/'; S = 1024
INK = [('#ece4d6', '#2b2a26', '#8a7a62'), ('#e6dccb', '#3e4329', '#a5784a'), ('#d9ccb8', '#46382b', '#7c6a4f'), ('#efe9de', '#5c4a36', '#b59a72'), ('#e2d6c2', '#2f3326', '#94835f')]
def leaf(d, x, y, a, l, w, c):
    t = np.linspace(0, 1, 24); r = w*np.sin(np.pi*t**.8); X, Y = t*l, r; p = [(X, Y), (X[::-1], -Y[::-1])]; q = np.c_[np.r_[p[0][0], p[1][0]], np.r_[p[0][1], p[1][1]]]; m = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]]); d.polygon([tuple(v) for v in q@m.T+[x, y]], fill=c)
def stem(d, P, w, c): d.line([tuple(p) for p in P], fill=c, width=w, joint='curve')
for k in range(10):
    r = np.random.default_rng(50+k); bg, a, b = INK[k % 5]; im = Image.new('RGB', (S, S), bg); d = ImageDraw.Draw(im); f = k // 2
    if k % 2: d.ellipse([S*.3, S*.16, S*.78, S*.64], fill=Image.blend(Image.new('RGB', (1, 1), bg), Image.new('RGB', (1, 1), b), .45).getpixel((0, 0)))
    if f in (0, 3):      # three large leaves
        for i, (x, an, l) in enumerate([(.5, -1.57, .5), (.5, -2.35, .4), (.5, -.8, .42)]): stem(d, [(S*.5, S*.9), (S*.5, S*(.62-.03*i))], 7, a); leaf(d, S*x, S*(.62-.03*i), an+r.normal()*.08, S*l, S*.12, a if i != 1 else b)
    elif f in (1, 4):    # a branch with many leaves
        P = [(S*(.42+.16*t+.05*math.sin(t*4)), S*(.92-.78*t)) for t in np.linspace(0, 1, 30)]; stem(d, P, 6, a)
        for i in range(4, 29, 2): s = 1 if i % 4 else -1; leaf(d, *P[i], -1.57+s*(.95+.2*r.random()), S*(.2-.004*i), S*.045, a if r.random() > .25 else b)
    else:                # arcs and a leaf
        for i, w in enumerate((.36, .27, .18)): d.pieslice([S*(.5-w), S*(.74-w), S*(.5+w), S*(.74+w)], 180, 360, fill=[b, bg, a][i])
        leaf(d, S*.5, S*.56, -1.3, S*.36, S*.08, a)
    n = np.asarray(im, float)+r.normal(0, 3.2, (S, S, 1))+np.asarray(Image.fromarray((r.random((64, 64))*255).astype('u1')).resize((S, S), 3), float)[..., None]*.03-4; Image.fromarray(n.clip(0, 255).astype('u1')).resize((512, 512), 3).save(D+f'b{k}.webp', quality=88)
def n01(r, s): return np.asarray(Image.fromarray((r.random((s, s))*255).astype('u1')).resize((S, S), 3), float)/255-.5
for i, (n, c) in enumerate({'r_sand': (178, 160, 134), 'r_stone': (150, 140, 126), 'r_cream': (214, 203, 184)}.items()):
    r = np.random.default_rng(i); y, x = np.mgrid[0:S, 0:S]; h = .5*np.sin(x*2*np.pi/8+2*n01(r, 90))*np.sin(y*2*np.pi/6)+r.normal(0, .35, (S, S)); m = n01(r, 9)*.16+n01(r, 34)*.14+n01(r, 130)*.12; a = np.array(c)*(1+m+.07*h)[..., None]
    e = np.minimum(np.minimum(x, S-1-x), np.minimum(y, S-1-y)); a *= np.where((e > 26) & (e < 34), .82, 1)[..., None]; Image.fromarray(a.clip(0, 255).astype('u1')).resize((768, 768), 3).save(D+n+'.webp', quality=86)
