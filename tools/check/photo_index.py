"""lists the homes with path-traced pictures -> public/photo/index.json (only standing points whose pictures exist). usage: photo_index.py <folder with *_spots.json>"""
import glob, json, os, sys; import numpy as np; from PIL import Image; R = os.path.abspath(__file__+'/../../..')+'/public/photo/'; O = json.load(open(R+'index.json')) if os.path.exists(R+'index.json') else {}
def mean(p):       # average brightness as the eye takes it in, bright windows capped
    v = np.asarray(Image.open(p).convert('RGB').resize((256, 128)), 'f4')/255; v = v**2.2; x = np.minimum(v/(1.004-v), .3); w = np.sin((np.arange(128)+.5)/128*np.pi)[:, None, None]; return [round(float(q), 3 if q > .1 else 4) for q in (x*w).sum((0, 1))/w.sum()/256]
# bathrooms where the long way faces the door: look at the basin or the window instead
LOOK = {('11B05', 9): 2.85, ('11A03', 5): -1.18, ('11A05', 8): -.72, ('11A07', 11): -.72, ('11B05', 10): 2.65}
for f in glob.glob(sys.argv[1]+'/*_spots.json'):
    n = os.path.basename(f)[:-11]; S = json.load(open(f)); O[n] = [dict(r=s['r'], x=s['x'], z=s['z'], yaw=LOOK.get((n, i), round(s['yaw'], 2)), i=i, m=[*mean(f'{R}{n}_{i}_day.webp'), *mean(f'{R}{n}_{i}_lamp.webp')]) for i, s in enumerate(S) if os.path.exists(f'{R}{n}_{i}_lamp.webp')]
json.dump({k: v for k, v in O.items() if v}, open(R+'index.json', 'w'), separators=(',', ':')); print({k: len(v) for k, v in O.items()})
