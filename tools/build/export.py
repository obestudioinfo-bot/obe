"""Builds all exterior geometry -> public/model/exterior.bin + scene.json, and a pickle for the light bake."""
import sys, json, pickle
from concurrent.futures import ProcessPoolExecutor
from common import *; from mesh import write_bin, Mesh; import shell, structure, garden
CACHE = ROOT+'/.cache'; os.makedirs(CACHE, exist_ok=True); CELL = 1024
def js(v): return [round(float(x), 3) for x in v]
def sh(n): M, w = shell.shell(n); d = M.pack(CELL); return n, M.final(), w, d
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: S = {n: (f, w) for n, f, w, d in ex.map(sh, ('typical', 'podium', 'refuge', 'top'))}
    M, T, inst, ports = structure.build(); K = Mesh(); nav = garden.garden(K, inst, M.P); print('deck', K.pack(2048), 'struct', M.pack(4096), 'site', T.pack(2048))
    parts = {n: S[n][0] for n in S}; parts['struct'] = M.final(); parts['site'] = T.final(); parts['deck'] = K.final()
    # facade frames are 1.25 m deep; where one would stand in a balcony its inner edge is pulled back to the facade (positions only, the light atlas is unchanged)
    BU = unary_union([Polygon(b['p']) for v in BAL for b in BAL[v]]).buffer(.4, join_style=2); moved = 0
    for m in ('white',):
        P_ = parts['struct'][m]['p']
        for q in ports:
            k, l = (2, 0) if q['ax'] == 'x' else (0, 2); inner = q['face']-q['n']*1.25; lo, hi = sorted((q['s0'], q['s1'])); on = np.nonzero((np.abs(P_[:,k]-inner) < .02) & (P_[:,l] > lo-.05) & (P_[:,l] < hi+.05) & (P_[:,1] > PODIUM+.5))[0]
            for i in on:
                e = P_[i].copy(); e[k] = q['face']; seg = LineString([(P_[i][0], P_[i][2]), (e[0], e[2])])
                if seg.intersection(BU).length > .3: P_[i][k] = q['face']-q['n']*.1; moved += 1
    print('frame vertices pulled out of balconies', moved)
    for m, (a, b) in M.drop.items(): e = parts['struct'][m]; e['i'] = np.delete(e['i'], slice(a, b)); 0
    for m in [m for m, e in parts['struct'].items() if not len(e['i'])]: del parts['struct'][m]
    json.dump(dict(garden=nav, courts=garden.courts()), open(ROOT+'/public/model/walk.json', 'w'), separators=(',', ':'), default=float)
    write_bin(ROOT+'/public/model/exterior.bin', parts); pickle.dump(parts, open(CACHE+'/exterior.pkl', 'wb'))
    units = {n: [dict(id=u['wing']+u['no'], wing=u['wing'], area=u['area'], bhk=u['bhk'], c=u['c'], poly=[p['o'] for p in u['poly']]) for u in PLAN[n]['units']] for n in PLAN}
    json.dump(dict(podium=PODIUM, fh=FH, first=FIRST, last=LAST, roof=ROOF, variant=VARIANT, windows={n: S[n][1] for n in S}, inst=inst, units=units), open(ROOT+'/public/model/scene.json', 'w'), separators=(',', ':'), default=float)
