"""Lift lobbies, lifts and staircases of the four residential plans -> data/lobby.json. usage: lobby.py plan.pdf"""
import sys, os, json, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); src = open(HERE+'/balcony.py').read().split('def dashes')[0]; exec(compile(src, HERE+'/balcony.py', 'exec'), globals()); out = {}
seg = lambda q: [(((a.x-CX)/K, (a.y-CY)/K), ((b.x-CX)/K, (b.y-CY)/K)) for it in q['items'] if it[0] == 'l' for a, b in [it[1:]]]
for v, i in PAGES.items():
    page = doc[i]; F = Floor(v); W = G(F.d['walls']); g = grey(page); rooms = [(u, G(r['p'])) for u in F.d['units'] for r in u['rooms']]; words = [((w[0]+w[2])/2/K-CX/K, (w[1]+w[3])/2/K-CY/K, w[4]) for w in page.get_text('words')]
    main, stair = [], []
    for q in page.get_drawings():
        if q['type'] != 's': continue
        if q['layer'] == 'DAID-DOOR_MAIN': main += seg(q)
        if q['layer'] == 'DAID-STAIRCASE': stair += seg(q)
    main = [LineString(s) for s in main if np.hypot(s[0][0]-s[1][0], s[0][1]-s[1][1]) > .6]; fr = g.difference(unary_union([W.buffer(.01, join_style=2), F.winp, *[r for _, r in rooms]])).buffer(-.05, join_style=2).buffer(.05, join_style=2); L = {}
    for p in parts(fr):
        if p.area < 60: continue
        wing = 'A' if p.centroid.y > 0 else 'B'; ln = [l for l in main if l.distance(p) < .15]; cut = unary_union([l.buffer(.03, cap_style=3) for l in ln]); D = dict(cells=[], doors=[])
        for c in parts(p.difference(cut).buffer(-.03, join_style=2).buffer(.03, join_style=2)):
            if c.area < 1: continue
            t = [w[2] for w in words if c.contains(Point(w[:2]))]; k = 'stair' if 'UP' in t else 'refuge' if 'REFUGE' in ' '.join(t).upper() else 'firelift' if 'FIRE' in t else 'lift' if 'LIFT' in t else 'refuge' if 'REFUGE' in ' '.join(t).upper() else 'hall'; c = c.simplify(.03); e = dict(t=k, p=[[round(a, 3), round(b, 3)] for a, b in c.exterior.coords[:-1]], a=round(c.area, 1))
            if k == 'stair': s = [q for q in stair if c.buffer(.1).contains(LineString(q)) and abs(q[0][0]-q[1][0]) < .02]; xs = sorted({round(q[0][0], 2) for q in s}); e['x'] = [xs[0], xs[-1]]; e['n'] = len(xs)-1; zs = [q for q in stair if c.buffer(.1).contains(LineString(q)) and abs(q[0][1]-q[1][1]) < .02]; e['z'] = round(float(np.mean([q[0][1] for q in zs if abs(q[0][1]-c.centroid.y) < .5] or [c.centroid.y])), 2)
            D['cells'].append(e)
        for l in ln:
            near = [u for u, r in sorted(((u, r) for u, r in rooms if r.distance(l) < .5), key=lambda q: q[1].distance(Point(l.interpolate(.5, normalized=True))))]; a, b = l.coords[0], l.coords[-1]; D['doors'].append(dict(a=[round(x, 3) for x in a], b=[round(x, 3) for x in b], u=(near[0]['wing']+near[0]['no']) if near else None))
        L[wing] = D
    out[v] = L; [print(v, w, [(c['t'], c['a'], c.get('x'), c.get('n'), c.get('z')) for c in d['cells']], 'doors', [q['u'] for q in d['doors']]) for w, d in L.items()]
json.dump(out, open(HERE+'/../../data/lobby.json', 'w'), separators=(',', ':'))
