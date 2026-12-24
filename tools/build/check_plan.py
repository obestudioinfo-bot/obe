"""Compares every room of every home with the architect's plan: room outline, each piece of furniture (size, place) and the free walking width between pieces. usage: check_plan.py [-v]"""
import json, sys, os, numpy as np
from shapely.geometry import Polygon, box, Point
R = os.path.abspath(__file__+'/../../..'); P = json.load(open(R+'/data/plan.json')); D = json.load(open(R+'/public/model/flats.json')); V = '-v' in sys.argv
def rect(c, n, w, d): h = (w/2, d/2) if abs((n or [0, 1])[1]) > .5 else (d/2, w/2); return box(c[0]-h[0], c[1]-h[1], c[0]+h[0], c[1]+h[1])
KIND = ('bed', 'wardrobe', 'sofa', 'coffee', 'tvunit', 'dining', 'fridge', 'wc', 'basin', 'walltv'); bad = []; stats = {k: [0, 0, 0., 0.] for k in KIND}; tight = []; done = set(); area = []
for v, U in D['index'].items():
    for u, fid in U.items():
        if (v, fid) in done: continue
        done.add((v, fid)); M = D['flats'][fid]; pu = next(x for x in P[v]['units'] if x['wing']+x['no'] == u); RP = [Polygon(q['o'], q['h']) for r in pu['rooms'] for q in r['p']]
        LK = Polygon(M['rooms'][0]['p']).union(Polygon(M['rooms'][1]['p'])) if len(M['rooms']) > 1 and M['rooms'][1]['t'] == 'kitchen' else None      # the plan draws living and kitchen as one open space
        for i, r in enumerate(M['rooms']):
            if r['t'] == 'balcony': continue
            q = Polygon(r['p']); Q = LK if LK is not None and i < 2 else q; a = max((Q.intersection(x).area/Q.union(x).area for x in RP), default=0); area.append(a)
            if a < .93: bad.append(f'{u} {v} {r["t"]} {i}: outline matches the plan only {a:.0%}')
            F = [f for f in P[v]['furn'] if f['k'] in KIND and q.buffer(.05).contains(Point(f['x'], f['y']))]; I = [x for x in M['items'] if x['r'] == i and x['k'] in KIND]; left = list(I)
            for f in F:
                fb = box(f['x']-f['w']/2, f['y']-f['h']/2, f['x']+f['w']/2, f['y']+f['h']/2); s = stats[f['k']]; s[0] += 1; c = [x for x in left if x['k'] == f['k']]
                if not c: bad.append(f'{u} {v} {r["t"]} {i}: {f["k"]} of the plan is missing'); s[1] += 1; continue
                x = min(c, key=lambda x: np.hypot(x['c'][0]-f['x'], x['c'][1]-f['y'])); left.remove(x); b = rect(x['c'], x.get('n'), x['w'], x['d']); mv = np.hypot(x['c'][0]-f['x'], x['c'][1]-f['y']); gr = max(b.bounds[2]-b.bounds[0]-f['w'], b.bounds[3]-b.bounds[1]-f['h']); s[2] = max(s[2], mv); s[3] = max(s[3], gr)
                if mv > .12 or gr > .12: bad.append(f'{u} {v} {r["t"]} {i}: {f["k"]} moved {mv*100:.0f} cm, {gr*100:+.0f} cm larger')
            for x in I:
                if x['k'] in ('wc', 'basin', 'bed', 'wardrobe', 'sofa', 'tvunit', 'fridge'):
                    e_ = np.array(x['c'])+np.array(x['n'])*x['d']/2; g_ = q.exterior.distance(Point(*e_))
                    if g_ > .1 and x['k'] in ('wc', 'basin', 'bed', 'wardrobe'): bad.append(f'{u} {v} {r["t"]} {i}: {x["k"]} has its back {g_*100:.0f} cm from any wall')
            for x in left: bad.append(f'{u} {v} {r["t"]} {i}: {x["k"]} is not on the plan')
            big = ('bed', 'wardrobe', 'sofa', 'tvunit', 'fridge'); A = [box(f['x']-f['w']/2, f['y']-f['h']/2, f['x']+f['w']/2, f['y']+f['h']/2) for f in F if f['k'] == 'bed']; B = [box(f['x']-f['w']/2, f['y']-f['h']/2, f['x']+f['w']/2, f['y']+f['h']/2) for f in F if f['k'] == 'wardrobe']; C = [rect(x['c'], x['n'], x['w'], x['d']) for x in I if x['k'] == 'bed']; E = [rect(x['c'], x['n'], x['w'], x['d']) for x in I if x['k'] == 'wardrobe']
            if A and B and C and E: g, h = min(a.distance(b) for a in A for b in B), min(a.distance(b) for a in C for b in E); tight.append((h-g, h, g, f'{u} {v} {i}'))
# the sizes printed on the plan (as listed on the website) against the clear size of the modelled rooms
import re
js = open(R+'/src/site.js').read(); feet = lambda t: [(int(a)+int(b)/12)*.3048 for a, b in re.findall(r"(\d+)'(\d+)", t)]; off = []
def clear(q, w, h):      # largest share of a w x h rectangle that fits, either way round
    best = 9
    for W, H in ((w, h), (h, w)):
        x0, y0, x1, y1 = q.bounds
        for x in np.arange(x0, x1-.3, .05):
            for y in np.arange(y0, y1-.3, .05):
                if q.buffer(.01).contains(box(x+.02, y+.02, x+W-.12, y+H-.12)): return 0.
    for W, H in ((w, h), (h, w)): best = min(best, max(abs(x1-x0-W), abs(y1-y0-H)))
    return best
import subprocess
src = js[js.index("const L='Living'"):js.index("let floor=12")]; SZ = json.loads(subprocess.run(['node', '-e', src+";console.log(JSON.stringify(Object.fromEntries(Object.entries(F).map(([k,f])=>[k,f.r]))))"], capture_output=True, text=True).stdout)
for u, rr in SZ.items():
    M = D['flats'][D['index']['typical'][u]]; beds = [Polygon(r['p']) for r in M['rooms'] if r['t'] == 'bed']; L = [feet(t) for k, t in rr if k == 'Bedroom']; K_ = [feet(t) for k, t in rr if k == 'Kitchen']; kit = [Polygon(r['p']) for r in M['rooms'] if r['t'] == 'kitchen']
    if K_ and kit: off.append((round(clear(kit[0], *K_[0]), 2), u, 'kitchen', K_[0]))
    from itertools import permutations
    if L and len(L) == len(beds): o = min(permutations(range(len(L))), key=lambda p_: sum(clear(beds[j], *L[k]) for j, k in enumerate(p_))); off += [(round(clear(beds[j], *L[k]), 2), u, 'bedroom', L[k]) for j, k in enumerate(o)]
    elif L: off.append((9, u, 'number of bedrooms', len(L), len(beds)))
off.sort(key=lambda x: -x[0]); print('bedroom and kitchen sizes printed on the plan:', len(off), 'checked, not fitting:', [x for x in off if x[0] > .1])
print(len(done), 'layouts,', len(area), 'rooms; outlines match the plan at least', f'{min(area):.1%}')
for k, s in stats.items(): print(f'  {k:9} on plan {s[0]:4}  missing {s[1]:3}  furthest from plan {s[2]*100:5.1f} cm  largest oversize {s[3]*100:5.1f} cm')
tight.sort(); print('bed to wardrobe: plan', f'{min(t[2] for t in tight):.2f}-{max(t[2] for t in tight):.2f} m, model {min(t[1] for t in tight):.2f}-{max(t[1] for t in tight):.2f} m; biggest loss', f'{-tight[0][0]*100:.0f} cm in', tight[0][3]); print(len(bad), 'differences'); [print('  ', b) for b in (bad if V else bad[:25])]
