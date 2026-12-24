"""Checks and draws generated flats. usage: plot_flats.py out.png [id ...]  (reads .cache/flats.pkl)"""
import sys, pickle, base64, numpy as np
from common import *; from PIL import Image, ImageDraw
from shapely.geometry import MultiPolygon
from scipy.ndimage import label
BK = pickle.load(open(ROOT+'/.cache/flats.pkl', 'rb')); ids = sys.argv[2:] or list(BK); Z = 62; T = []; COL = dict(bed='#b9c7e0', sofa='#9fc3a1', wardrobe='#c9a97f', tvunit='#8a6f56', coffee='#e0c48f', dining='#d9b36b', wc='#ffffff', basin='#ffffff', fridge='#aaa', shower='#cfe6ee', side='#c99', spot='#6a6', planter='#4a8a3a', bistro='#caa', lounge='#9ab', patio='#dba')
def rect(i): n = np.array(i['n'], float); s = np.array([-n[1], n[0]]); c = np.array(i['c'], float); w, d = i['w']/2, i['d']/2; return Polygon([c+s*w+n*d, c-s*w+n*d, c-s*w-n*d, c+s*w-n*d])
for fid in ids:
    B = BK[fid]; M = B['meta']; b = unary_union([Polygon(r['p']) for r in M['rooms']]).bounds; W, H = int((b[2]-b[0]+.8)*Z), int((b[3]-b[1]+1.1)*Z); im = Image.new('RGB', (W, H), 'white'); d = ImageDraw.Draw(im); f = lambda p: ((p[0]-b[0]+.4)*Z, (p[1]-b[1]+.7)*Z); msg = []
    for r in M['rooms']: d.polygon([f(p) for p in r['p']], fill={'balcony': '#d8ecd0', 'toilet': '#e4eef2', 'kitchen': '#f3e4d2', 'bed': '#ece8f4'}.get(r['t'], '#f6efe2'), outline='#333')
    w = M['walk']; n = w['n']; g = np.unpackbits(np.frombuffer(base64.b64decode(w['b']), np.uint8))[:n[0]*n[1]].reshape(n[1], n[0]); lb, k = label(g)
    for j, i in zip(*np.nonzero(g)): x, y = f((w['o'][0]+i*w['g'], w['o'][1]+j*w['g'])); d.rectangle((x-1, y-1, x+1, y+1), fill=['#2a7', '#d33', '#e80', '#a0f', '#08f', '#f0a'][(lb[j, i]-1) % 6])
    R = []
    for i in M['items']:
        if 'n' in i: q = rect(i); d.polygon([f(p) for p in q.exterior.coords], outline='#222', fill=COL.get(i['k'], '#ddd')); c = np.array(i['c']); a = c-np.array(i['n'])*i['d']/2; d.line([f(c), f(a)], fill='#c00', width=2); d.text((f(c)[0]-14, f(c)[1]-5), i['k'][:6], fill='black'); R.append((i, q))
        else: x, y = f(i['c']); d.ellipse((x-10, y-10, x+10, y+10), fill='#e8b030' if i.get('as_') == 'lamp' else COL.get(i['k'], '#ddd'))
    for c in M['counters']: q = c['b']; d.rectangle((*f(q[:2]), *f(q[2:])), outline='#a50', fill='#d9c7b0')
    for q in M['doors']: h = np.array(q['h']); d.line([f(h), f(h+np.array(q['w'])*q['L'])], fill='#08f', width=2); d.line([f(h), f(h+np.array(q['o'])*q['L'])], fill='#a0522d', width=4)
    for q in M['windows']: d.line([f(q['a']), f(q['b'])], fill='#39c', width=4); 'open' in q and d.line([f(p) for p in q['open']], fill='#f0f', width=6)
    for r in M['rooms']:
        if 'view' in r: v = r['view']; x, y = f(v[:2]); d.line((x, y, x-np.sin(v[2])*30, y-np.cos(v[2])*30), fill='#e00', width=3); d.ellipse((x-4, y-4, x+4, y+4), fill='#e00')
        else: msg.append('no view '+r['t'])
    rooms = [Polygon(r['p']) for r in M['rooms']]
    for x, (i, q) in enumerate(R):
        if i['k'] in ('walltv',): continue
        out = q.difference(rooms[i['r']].buffer(.03)).area
        if out > .02: msg.append(f"{i['k']} through wall {out:.2f}")
        for o, p in R[x+1:]:
            if o['k'] != 'walltv' and {i['k'], o['k']} != {'stove', 'sink'} and q.intersection(p).area > .015: msg.append(f"{i['k']}x{o['k']} {q.intersection(p).area:.2f}")
        for c in M['counters']:
            if i['k'] not in ('stove', 'sink') and q.intersection(box(*c['b'])).area > .02: msg.append(i['k']+'xcounter')
    for i in M['items']:       # loose pieces: lamp beside a sofa and against a wall, plant in a corner
        if i['k'] != 'spot': continue
        c = Point(*i['c']); ex = rooms[i['r']].exterior; x0, z0 = i['c']; near = sum(ex.distance(Point(x0+a, z0+b)) < .16 for a, b in ((.27,0),(-.27,0),(0,.27),(0,-.27)))
        if i['as_'] == 'lamp' and (min(q.distance(c) for o, q in R if o['k'] == 'sofa' and o['r'] == i['r']) > .3 or near < 1): msg.append('lamp misplaced')
        if i['as_'] == 'plant' and near < 2: msg.append('plant not in a corner')
        if any(np.hypot(*(np.array(d_['h'])+np.array(d_['w'])*d_['L']/2-i['c'])) < .6 for d_ in M['doors']): msg.append(i['as_']+' at a door')
    main = [d_ for d_ in M['doors'] if not d_['open']]; L0 = None; J, I = np.nonzero(g); P = np.c_[w['o'][0]+I*w['g'], w['o'][1]+J*w['g']]
    if main and len(P): h = np.array(main[0]['h'])+np.array(main[0]['o'])*main[0]['L']/2+np.array(main[0]['w'])*0; near = np.argsort(np.linalg.norm(P-h, axis=1)); L0 = next((lb[J[i], I[i]] for i in near if (lb == lb[J[i], I[i]]).sum() > 60), None)
    for i, r in enumerate(M['rooms']):
        q = rooms[i]; import shapely; m = shapely.contains_xy(q, P[:,0], P[:,1]); a = ((lb[J, I] == L0) & m).sum()*w['g']**2
        if a < .12 and r.get('ledge'): print('   note', fid, f"balcony {i} is a service ledge outside a kitchen or toilet: the plan draws no door to it")
        elif a < .12: msg.append(f"cannot reach {r['t']} {i}")
    d.text((6, 6), fid+' '+B['v']+'  '+'; '.join(msg), fill='#c00' if msg else '#060'); T.append(im); print(fid, B['v'], 'OK' if not msg else '; '.join(msg))
x = y = h = 0; pos = []; MW = 2000
for im in T:
    if x+im.width > MW: x = 0; y += h; h = 0
    pos.append((x, y)); x += im.width; h = max(h, im.height)
o = Image.new('RGB', (MW, y+h), '#ccc'); [o.paste(a, p) for a, p in zip(T, pos)]; o.save(sys.argv[1])
