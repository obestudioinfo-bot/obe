"""Builds all exterior geometry -> public/model/exterior.bin + scene.json, and a pickle for the light bake."""
import sys, json, pickle
from concurrent.futures import ProcessPoolExecutor
from common import *; from mesh import write_bin, Mesh; import shell, structure, garden
CACHE = ROOT+'/.cache'; os.makedirs(CACHE, exist_ok=True); CELL = 1024
def js(v): return [round(float(x), 3) for x in v]
LOB = json.load(open(ROOT+'/data/lobby.json'))
def sh(n):
    M, w = shell.shell(n); d = M.pack(CELL); f = M.final()
    # parapets of the first model that now stand in the middle of a terrace, an extended balcony or a lobby; dropped after packing so the light atlas stays valid
    Z = unary_union([Polygon(b['p']).buffer(.1) for b in BAL[n] if b['src'] == 'dash' or b['area'] > 7]+[Polygon(c['p']).buffer(.06) for L in LOB[n].values() for c in L['cells'] if c['t'] in ('hall', 'stair')]); a = f['white']; t = a['i'].reshape(-1, 3); q = a['p'][t]; c = q.mean(1)
    k = (q[:,:,1].max(1) > .1) & (q[:,:,1].max(1) < 1.07) & (q[:,:,1].min(1) > -.02) & np.array([Z.contains(Point(x, z)) for x, _, z in c]); a['i'] = t[~k].ravel(); print(n, 'old parapet triangles dropped', int(k.sum())); return n, f, w, d
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: S = {n: (f, w) for n, f, w, d in ex.map(sh, ('typical', 'podium', 'refuge', 'top'))}
    # everything indoors on the 3rd floor (homes, walls, balconies, terraces, lobbies, lifts) and the slab drawn with the storey: the garden paving stops there
    F3 = Floor('podium'); d_ = S['podium'][0]['deck']; t_ = d_['p'][d_['i'].reshape(-1, 3)]; IN = unary_union([F3.walls, F3.winp, F3.units]+[Polygon(q).buffer(.004) for q in t_[:,:,[0,2]][np.ptp(t_[:,:,1], axis=1) < 1e-3]]+[Polygon(b['p']).buffer(.05, join_style=2) for b in BAL['podium']]+[Polygon(c['p']).buffer(.05, join_style=2) for L in LOB['podium'].values() for c in L['cells']]).buffer(.12, join_style=2).buffer(-.12, join_style=2)
    M, T, inst, ports = structure.build(); K = Mesh(); nav = garden.garden(K, inst, M.P, IN); print('deck', K.pack(2048), 'struct', M.pack(4096), 'site', T.pack(2048))
    parts = {n: S[n][0] for n in S}; parts['struct'] = M.final(); parts['site'] = T.final(); parts['deck'] = K.final()
    # facade frames are 1.25 m deep; where one would stand in a balcony its inner edge is pulled back to the facade (positions only, the light atlas is unchanged)
    BU = unary_union([Polygon(b['p']) for v in BAL for b in BAL[v]]+[G(r['p']) for v in PLAN for u in PLAN[v]['units'] for r in u['rooms']]).buffer(.4, join_style=2); moved = 0
    for m in ('white',):
        P_ = parts['struct'][m]['p']
        for q in ports:
            k, l = (2, 0) if q['ax'] == 'x' else (0, 2); inner = q['face']-q['n']*1.25; lo, hi = sorted((q['s0'], q['s1'])); on = np.nonzero((np.abs(P_[:,k]-inner) < .02) & (P_[:,l] > lo-.05) & (P_[:,l] < hi+.05) & (P_[:,1] > PODIUM-.1))[0]
            if any(LineString([(P_[i][0], P_[i][2]), ((q['face'], P_[i][2]) if k == 0 else (P_[i][0], q['face']))]).intersection(BU).length > .3 for i in on): P_[on, k] = q['face']-q['n']*.1; moved += len(on)      # the whole frame, so its back stays flat
    PR = unary_union([G(r['p']) for u in PLAN['podium']['units'] for r in u['rooms']]).buffer(.02)      # the podium's wavy band where it would run through a 3rd floor room
    from carve import carve; BX = PR.buffer(.12, join_style=2)
    for m, e in parts['struct'].items():       # long pieces reaching into a 3rd floor room: flat ones are clipped at the wall, upright ones that cross a room go
        for up in (1, -1): carve(e, BX, PODIUM+.04, PODIUM+2.6, up)
        t = e['i'].reshape(-1, 3); q = e['p'][t]; ok = (q[:,:,1].min(1) < PODIUM+2.5) & (q[:,:,1].max(1) > PODIUM+.05); gone = np.zeros(len(t), bool); IN_ = PR.buffer(-.12)
        for j in np.nonzero(ok)[0]:
            c = q[j][:, [0, 2]]; d = max(((c[a]-c[b])@(c[a]-c[b]), a, b) for a, b in ((0,1),(1,2),(0,2))); L_ = LineString([c[d[1]], c[d[2]]])
            if L_.intersects(IN_) and L_.intersection(IN_).length > .05: gone[j] = True
        e['i'] = t[~gone].ravel(); moved += int(gone.sum()); 0 and print(m, gone.sum())
    for m, e in parts['struct'].items():
        t = e['i'].reshape(-1, 3); q = e['p'][t]; c = q.mean(1); near = (q[:,:,1].max(1) < PODIUM+1.2) & (q[:,:,1].max(1) > PODIUM+.05); hit = np.array([n and PR.contains(Point(x, z)) for n, (x, _, z) in zip(near, c)], bool); e['i'] = t[~hit].ravel(); moved += int(hit.sum())
    e = parts['struct']['dark']['p']; e[(np.abs(e[:,1]-10.4) < .02) & (e[:,2] > 36.9) & (e[:,2] < 38.4), 1] = PODIUM-.03      # roof of the shopfront, level with the 3rd floor balconies
    print('frame vertices pulled out of rooms and balconies', moved)
    for m, (a, b) in M.drop.items(): e = parts['struct'][m]; e['i'] = np.delete(e['i'], slice(a, b)); 0
    for m in [m for m, e in parts['struct'].items() if not len(e['i'])]: del parts['struct'][m]
    json.dump(dict(garden=nav, courts=garden.courts()), open(ROOT+'/public/model/walk.json', 'w'), separators=(',', ':'), default=float)
    write_bin(ROOT+'/public/model/exterior.bin', parts); pickle.dump(parts, open(CACHE+'/exterior.pkl', 'wb'))
    units = {n: [dict(id=u['wing']+u['no'], wing=u['wing'], area=u['area'], bhk=u['bhk'], c=u['c'], poly=[p['o'] for p in u['poly']]) for u in PLAN[n]['units']] for n in PLAN}
    json.dump(dict(podium=PODIUM, fh=FH, first=FIRST, last=LAST, roof=ROOF, variant=VARIANT, windows={n: S[n][1] for n in S}, inst=inst, units=units), open(ROOT+'/public/model/scene.json', 'w'), separators=(',', ':'), default=float)
