"""lists the homes with path-traced pictures -> public/photo/index.json (only standing points whose pictures exist). usage: photo_index.py <folder with *_spots.json>"""
import glob, json, os, sys; import numpy as np; from PIL import Image; R = os.path.abspath(__file__+'/../../..')+'/public/photo/'; O = json.load(open(R+'index.json')) if os.path.exists(R+'index.json') else {}
def mean(p):       # average brightness as the eye takes it in, bright windows capped
    v = np.asarray(Image.open(p).convert('RGB').resize((256, 128)), 'f4')/255; v = v**2.2; x = np.minimum(v/(1.004-v), .3); w = np.sin((np.arange(128)+.5)/128*np.pi)[:, None, None]; return [round(float(q), 3 if q > .1 else 4) for q in (x*w).sum((0, 1))/w.sum()/256]
# bathrooms where the long way faces the door: look at the basin or the window instead
LOOK = {('11B05', 9): 2.85, ('11A03', 5): -1.18, ('11A05', 8): -.72, ('11A07', 11): -.72, ('11B05', 10): 2.65}
# rooms furnished by tools/blender/hd.py: file prefix (a new one whenever the pictures change, so that no browser mixes old and new), which pieces of the old room stay, floor taken by the new furniture
PART = ('caulk', 'wall', 'feat', 'floor', 'ceil', 'tray', 'rev', 'jamb', 'sill')
KEEP = lambda R: ['trim', 'cove', 'frame', 'door', *(f'{r}:{p}' for r in R for p in PART)]; TONE = ['#f3f1ec', '#ffe2ba']
HD = {'11A07': dict(name='11A07i', rooms=[0, 2, 3, 4], keep=KEEP((0, 2, 3, 4)), tone=TONE, block=[[-8.55, 31.35, -6.5, 33.35], [-9, 32, -6.15, 32.72], [-7.1, 34.72, -6.05, 35.76], [-7.96, 34.48, -7.02, 36.76], [-7.1, 35.84, -6.14, 36.76],
    [-17.1, 34.84, -15.5, 36.9], [-18.2, 34.8, -17.84, 36.6], [-14.72, 30, -12.74, 32.07], [-12.56, 30, -11.9, 30.82], [-15.05, 32.75, -14.7, 32.95], [-13.2, 35.28, -11.53, 37.3], [-10.86, 35.3, -10.5, 37]])}
for f in glob.glob(R+'*_hd.json'):       # homes of hd_home.py: hd_pack.py has put their rooms and closed floor beside the size of the light copy
    q = json.load(open(f))
    if 'home' in q: [LOOK.pop(k) for k in [*LOOK] if k[0] == q['home']]; HD[q['home']] = dict(name=os.path.basename(f)[:-8], keep=KEEP(q['rooms']), tone=TONE)
for f in glob.glob(sys.argv[1]+'/*_spots.json'):
    n = os.path.basename(f)[:-11]; q = HD.get(n, {}).get('name', n); S = json.load(open(f)); O[n] = [dict(r=s['r'], x=s['x'], z=s['z'], yaw=LOOK.get((n, i), round(s['yaw'], 2)), i=i, **(dict(h=1) if os.path.exists(f'{R}{q}_{i}_hday.webp') else {}), m=[*mean(f'{R}{q}_{i}_day.webp'), *mean(f'{R}{q}_{i}_lamp.webp')]) for i, s in enumerate(S) if os.path.exists(f'{R}{q}_{i}_lamp.webp')]
O['hd'] = {k: {**v, **json.load(open(f"{R}{v['name']}_hd.json"))} for k, v in HD.items() if os.path.exists(f"{R}{v['name']}_hd.json")}
json.dump({k: v for k, v in O.items() if v}, open(R+'index.json', 'w'), separators=(',', ':')); print({k: len(v) for k, v in O.items()})
# rooms furnished by hd.py: hd/<home>.json beside the spots carries the size of the light copy

