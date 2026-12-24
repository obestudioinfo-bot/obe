"""Reports tower geometry standing inside a home, balcony or lobby of the four shown floors."""
import pickle, shapely, collections; from common import *
E = pickle.load(open(ROOT+'/.cache/exterior.pkl', 'rb')); FL = {3: 'podium', 11: 'typical', 13: 'refuge', 18: 'top'}; tot = 0
LB = pickle.load(open(ROOT+'/.cache/lobby.pkl', 'rb')) if os.path.exists(ROOT+'/.cache/lobby.pkl') else {}
def pts(a, n=5):
    t = a['p'][a['i'].reshape(-1, 3)]; o = []
    e = np.linalg.norm(t[:,1]-t[:,0], axis=1)+np.linalg.norm(t[:,2]-t[:,0], axis=1); k = np.clip((e/.25).astype(int), 2, 40)
    for q in np.unique(k):
        T = t[k == q]; u, v = np.meshgrid((np.arange(q)+.5)/q, (np.arange(q)+.5)/q); m = u+v < 1; u, v = u[m], v[m]; o.append((T[:,None,0]+u[None,:,None]*(T[:,1]-T[:,0])[:,None]+v[None,:,None]*(T[:,2]-T[:,0])[:,None]).reshape(-1, 3))
    return np.concatenate(o)
C = {(s, m): pts(a) for s in ('struct', 'site', 'deck') for m, a in E[s].items()}
for f, v in FL.items():
    y = PODIUM+(f-FIRST)*FH; zones = [(u['wing']+u['no']+' '+r['t'], G(r['p']).buffer(-.12, join_style=2)) for u in PLAN[v]['units'] for r in u['rooms']]+[(b['u']+' balcony', Polygon(b['p']).buffer(-.12, join_style=2)) for b in BAL[v]]+[(k+' lobby', unary_union(r['polys']).buffer(-.12, join_style=2)) for k, r in LB.items() if r['v'] == v]
    S = {**C, **{('shell', m): pts(a)+[0, y, 0] for m, a in E[v].items() if m not in ('glass', 'alu')}}
    for (s, m), P in S.items():
        Q = P[(P[:,1] > y+.12) & (P[:,1] < y+2.55)]
        if not len(Q): continue
        for n, g in zones:
            k = shapely.contains_xy(g, Q[:,0], Q[:,2])
            if k.sum() > 1: q = Q[k]; tot += 1; print(f, n, s+':'+m, int(k.sum()), 'x', q[:,0].min().round(2), q[:,0].max().round(2), 'y', (q[:,1].min()-y).round(2), (q[:,1].max()-y).round(2), 'z', q[:,2].min().round(2), q[:,2].max().round(2))
print('clashes:', tot)
