"""lists the homes with path-traced pictures -> public/photo/index.json (only standing points whose pictures exist). usage: photo_index.py <folder with *_spots.json>"""
import glob, json, os, sys; R = os.path.abspath(__file__+'/../../..')+'/public/photo/'; O = json.load(open(R+'index.json')) if os.path.exists(R+'index.json') else {}
for f in glob.glob(sys.argv[1]+'/*_spots.json'):
    n = os.path.basename(f)[:-11]; S = json.load(open(f)); O[n] = [dict(r=s['r'], x=s['x'], z=s['z'], i=i) for i, s in enumerate(S) if os.path.exists(f'{R}{n}_{i}_lamp.webp')]
json.dump({k: v for k, v in O.items() if v}, open(R+'index.json', 'w'), separators=(',', ':')); print({k: len(v) for k, v in O.items()})
