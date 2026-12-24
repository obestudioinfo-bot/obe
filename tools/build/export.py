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
    for m, (a, b) in M.drop.items(): e = parts['struct'][m]; e['i'] = np.delete(e['i'], slice(a, b)); 0
    for m in [m for m, e in parts['struct'].items() if not len(e['i'])]: del parts['struct'][m]
    json.dump(dict(garden=nav, courts=garden.courts()), open(ROOT+'/public/model/walk.json', 'w'), separators=(',', ':'), default=float)
    write_bin(ROOT+'/public/model/exterior.bin', parts); pickle.dump(parts, open(CACHE+'/exterior.pkl', 'wb'))
    units = {n: [dict(id=u['wing']+u['no'], wing=u['wing'], area=u['area'], bhk=u['bhk'], c=u['c'], poly=[p['o'] for p in u['poly']]) for u in PLAN[n]['units']] for n in PLAN}
    json.dump(dict(podium=PODIUM, fh=FH, first=FIRST, last=LAST, roof=ROOF, variant=VARIANT, windows={n: S[n][1] for n in S}, inst=inst, units=units), open(ROOT+'/public/model/scene.json', 'w'), separators=(',', ':'), default=float)
