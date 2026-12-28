"""lists the homes with path-traced pictures -> public/photo/index.json (only standing points whose pictures exist). usage: photo_index.py <folder with *_spots.json>"""
import glob, json, os, sys; import numpy as np; from PIL import Image; R = os.path.abspath(__file__+'/../../..')+'/public/photo/'; O = json.load(open(R+'index.json')) if os.path.exists(R+'index.json') else {}
def mean(p):       # average brightness as the eye takes it in, bright windows capped
    v = np.asarray(Image.open(p).convert('RGB').resize((256, 128)), 'f4')/255; v = v**2.2; x = np.minimum(v/(1.004-v), .3); w = np.sin((np.arange(128)+.5)/128*np.pi)[:, None, None]; return [round(float(q), 3 if q > .1 else 4) for q in (x*w).sum((0, 1))/w.sum()/256]
# bathrooms where the long way faces the door: look at the basin or the window instead
LOOK = {('11B05', 9): 2.85, ('11A03', 5): -1.18, ('11A05', 8): -.72, ('11A07', 11): -.72, ('11B05', 10): 2.65}
# rooms furnished by tools/blender/hd.py: file prefix (a new one whenever the pictures change, so that no browser mixes old and new), which pieces of the old room stay, floor taken by the new furniture
HD = {'11A07': dict(name='11A07h', room=0, keep=['trim', '0:caulk', '0:wall', '0:feat', '0:floor', '0:ceil', '0:tray', 'cove', '0:rev', 'frame', '0:jamb', 'door'], tone=['#f3f1ec', '#ffe2ba'], block=[[-8.55, 31.35, -6.5, 33.35], [-9, 32, -6.15, 32.72], [-7.1, 34.72, -6.05, 35.76], [-7.96, 34.48, -7.02, 36.76], [-7.1, 35.84, -6.14, 36.76]])}
for f in glob.glob(sys.argv[1]+'/*_spots.json'):
    n = os.path.basename(f)[:-11]; q = HD.get(n, {}).get('name', n); S = json.load(open(f)); O[n] = [dict(r=s['r'], x=s['x'], z=s['z'], yaw=LOOK.get((n, i), round(s['yaw'], 2)), i=i, **(dict(h=1) if os.path.exists(f'{R}{q}_{i}_hday.webp') else {}), m=[*mean(f'{R}{q}_{i}_day.webp'), *mean(f'{R}{q}_{i}_lamp.webp')]) for i, s in enumerate(S) if os.path.exists(f'{R}{q}_{i}_lamp.webp')]
O['hd'] = {k: {**v, **json.load(open(f"{R}{v['name']}_hd.json"))} for k, v in HD.items() if os.path.exists(f"{R}{v['name']}_hd.json")}
json.dump({k: v for k, v in O.items() if v}, open(R+'index.json', 'w'), separators=(',', ':')); print({k: len(v) for k, v in O.items()})
# rooms furnished by hd.py: hd/<home>.json beside the spots carries the size of the light copy

