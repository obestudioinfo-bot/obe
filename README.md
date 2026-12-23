# Shreeji Greens: 3D tower

Real-time WebGL experience: orbit the tower, pick a floor (the storeys above lift away), pick a flat, walk inside. Built from the architect's sale plan, so every flat, wall, door and window is in its drawn position.

```bash
npm install
npm run dev
```

`npm run build` writes a static site to `dist/`. `VITE_PACK=1 npx vite build && python tools/pack.py` makes the same site with its assets bundled into about 100 files.

## Using it from the website UI

`window.tower` drives everything, so the overlay in `src/main.js` can be swapped for the final design:

```js
tower.showTower(); tower.showFloor(12); tower.showFloor('G');   // 'B', 'G', 1, 2 = parking and shops tower.openFlat(12, 'A05'); tower.goToRoom(2);
tower.setTime(18.5);            // 24 h clock
tower.floors();                 // [{ floor, flats: [{ id, number, bhk, area }] }]
tower.on('flat', d => {});      // ready, tower, floor, floorReady, flat, inside, hoverFloor, hoverFlat, time
```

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
