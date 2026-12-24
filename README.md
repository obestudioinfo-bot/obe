# Shreeji Greens: website and 3D tour

Real-time WebGL experience: orbit the tower, pick a floor (the storeys above lift away), pick a flat, walk inside. Built from the architect's sale plan, so every flat, wall, door and window is in its drawn position.

```bash
npm install
npm run dev
```

`npm run build` writes a static site to `dist/`. `VITE_PACK=1 npx vite build && python tools/pack.py` makes the same site with its assets bundled into about 100 files.

## The website and the 3D tour

`index.html`, `src/site.js` and `src/site.css` are the website. The 3D tour (`src/main.js`, styled by `src/ui.css`) opens full screen over it, is prepared after the page has loaded, and draws only while it is open. Any link can open it:

```html
<a href="#tour" data-3d="tower">3D tour</a>          <!-- also floor:12, flat:12:A05, level:G, spot:pool -->
```

Contact details go in the `C` object in `src/site.js`; the site-visit form handler at the end of that file still has to be connected to a CRM or email service.

Furniture is built in a worker (`src/fitout.worker.js`), and picture quality adapts to the device (`tier()` in `src/main.js`).

## How it is made

| Step | Command | Output |
| --- | --- | --- |
| Read the plan PDF | `python tools/plan/extract.py plan.pdf data/plan.json` | walls, rooms, doors, windows, furniture |
| Exterior | `python tools/build/export.py`, `node tools/build/trees.mjs` | `public/model` |
| Flats | `python tools/build/flats.py` | `public/model/flats` |
| Parking and shops | `python tools/plan/podium.py plan.pdf`, `python tools/build/podium.py`, `bake_podium.py` | `public/model/podium` |
| Finishes | `python tools/build/textures.py`, then `texmeta.py` | `public/tex/in` |
| Light (Cycles) | `bake_ext.py`, `encode_ext.py`, `bake_flats.py` | `public/light` |

Python needs `bpy`, `shapely`, `scipy`, `pillow`, `mapbox_earcut`, `pymupdf`.

Interiors are design proposals: `src/style.js` gives each room its own colour world, finishes and furniture. Shop names and trades, and column positions in the car parks, are placeholders. Trees come from [ez-tree](https://github.com/dgreenheck/ez-tree) (MIT); ambient occlusion from [n8ao](https://github.com/N8python/n8ao).
