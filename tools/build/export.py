"""Builds all exterior geometry -> public/model/exterior.bin + scene.json, and a pickle for the light bake."""
import sys, json, pickle
from concurrent.futures import ProcessPoolExecutor
from common import *; from mesh import write_bin; import shell, structure
CACHE = ROOT+'/.cache'; os.makedirs(CACHE, exist_ok=True); CELL = 1024
def js(v): return [round(float(x), 3) for x in v]
def sh(n): M, w = shell.shell(n); d = M.pack(CELL); return n, M.final(), w, d
if __name__ == '__main__':
    with ProcessPoolExecutor(4) as ex: S = {n: (f, w) for n, f, w, d in ex.map(sh, ('typical', 'podium', 'refuge', 'top'))}
    M, T, inst, ports = structure.build(); print('struct', M.pack(4096), 'site', T.pack(2048))
    parts = {n: S[n][0] for n in S}; parts['struct'] = M.final(); parts['site'] = T.final()
    write_bin(ROOT+'/public/model/exterior.bin', parts); pickle.dump(parts, open(CACHE+'/exterior.pkl', 'wb'))
    units = {n: [dict(id=u['wing']+u['no'], wing=u['wing'], area=u['area'], bhk=u['bhk'], c=u['c'], poly=[p['o'] for p in u['poly']]) for u in PLAN[n]['units']] for n in PLAN}
    json.dump(dict(podium=PODIUM, fh=FH, first=FIRST, last=LAST, roof=ROOF, variant=VARIANT, windows={n: S[n][1] for n in S}, inst=inst, units=units), open(ROOT+'/public/model/scene.json', 'w'), separators=(',', ':'), default=float)
