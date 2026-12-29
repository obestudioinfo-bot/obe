# Shreeji Greens: website and 3D tour

Real-time WebGL experience: orbit the tower, pick a floor (the storeys above lift away), pick a flat, walk inside and out onto the balcony. The garden, car parks, shops, courts and lift lobbies can be walked too, by clicking the ground or as a guided tour. Built from the architect's sale plan, so every flat, wall, door and window is in its drawn position.

```bash
npm install
npm run dev
```

`npm run build` writes a static site to `dist/`. `VITE_PACK=1 npx vite build && python tools/pack.py` makes the same site with its assets bundled into about 100 files.

## The website and the 3D tour

`index.html`, `src/site.js` and `src/site.css` are the website. The 3D tour (`src/main.js`, styled by `src/ui.css`) opens full screen over it, is prepared after the page has loaded, and draws only while it is open. Any link can open it:

```html
<a href="#tour" data-3d="tower">3D tour</a>          <!-- also floor:11, flat:11:A05, lobby:11:A, level:G, spot:pool -->
```

Contact details go in the `C` object in `src/site.js`; the site-visit form handler at the end of that file still has to be connected to a CRM or email service.

Furniture is built in a worker (`src/fitout.worker.js`), and picture quality adapts to the device (`ladder()` in `src/main.js`).

Full interiors exist for one floor per plan in the sale drawings: 3 (garden floor), 11 (typical), 13 (refuge) and 18 (top). Any other floor opens the one with the same plan (`FL` and `rep()` in `src/main.js`).

`src/walk.js` finds the way on foot on a walkable grid made with each model; `tools/build/plot_flats.py out.png` draws every flat with that grid and reports furniture that overlaps, sticks into a wall or blocks a room.

## How it is made

| Step | Command | Output |
| --- | --- | --- |
| Read the plan PDF | `python tools/plan/extract.py plan.pdf data/plan.json` | walls, rooms, doors, windows, furniture |
| Balconies | `python tools/plan/balcony.py plan.pdf` | `data/balcony.json`: chajjas extended to the dashed parapet lines, terraces |
| Lift lobbies | `python tools/plan/lobby.py plan.pdf`, `python tools/build/lobby.py`, `PKL=lobby bake_flats.py` | `data/lobby.json`, `public/model/lobby.json` |
| Exterior and garden deck | `python tools/build/export.py`, `node tools/build/trees.mjs` | `public/model` |
| Flats | `python tools/build/flats.py` | `public/model/flats` |
| Parking and shops | `python tools/plan/podium.py plan.pdf`, `python tools/build/podium.py`, `bake_podium.py` | `public/model/podium` |
| Finishes | `python tools/build/textures.py`, then `texmeta.py` | `public/tex/in` |
| Light (Cycles) | `bake_ext.py`, `encode_ext.py`, `bake_flats.py` | `public/light` |

Python needs `bpy`, `shapely`, `scipy`, `pillow`, `mapbox_earcut`, `pymupdf`.

Interiors are design proposals: `src/style.js` gives each room its own colour world, finishes and furniture. Shop names and trades, and column positions in the car parks, are placeholders. Trees come from [ez-tree](https://github.com/dgreenheck/ez-tree) (MIT); ambient occlusion from [n8ao](https://github.com/N8python/n8ao).

## Checks

Run these after changing furniture, walls or quality settings (the first two need `python tools/build/flats.py` first):

- `python tools/build/check_plan.py`: every room and piece of furniture against `data/plan.json` (outline, size, place, walking gap). Furniture sizes come from the plan, see `REAL` in `flats.py`.
- `node tools/check/fit.mjs [3:A07 ...] [--styles 6]`: nothing passes through walls, floors, ceilings, doors or other pieces.
- `python tools/build/plot_flats.py out.png`: walking routes; `python tools/build/check_clash.py`: facade parts inside rooms and balconies.
- `node tools/check/coplanar.cjs http://localhost:5199/ [place ...]`: visible surfaces closer than 5 mm (dev server and Playwright needed).
- `node tools/check/pace.mjs`: how the picture-quality steps (`src/pace.js`) behave on simulated devices.

After moving furniture run `bake_flats.py 26 <ids>` and then `smooth_ceilings.py <ids>`, because contact shadows are part of the baked light.

## Interior looks and Blender furniture

`src/style.js` holds six looks of one family (walnut and sand, light oak, smoked taupe, travertine, olive, charcoal). Sofas, beds, chairs, plants and small decoration are modelled in Blender: `python tools/blender/props.py [name ...]` (needs `bpy`), then `python tools/blender/props.py pack` writes `public/model/props.bin`. `tools/blender/preview.py out.png name ...` renders a contact sheet, `tools/blender/art.py` makes the prints and rugs.

## Photo homes (real Blender light in the live tour)
One show home of each type on the 11th floor (A03 1 BHK, A05 2 BHK, B05 3 BHK small, A07 3 BHK large) uses 360 degree pictures path-traced in Blender, thrown back onto the rooms from the points they were taken at. Every picture has a daylight and a lamp layer, so the time of day still works. The other homes, and "Try a different interior", use the live materials.
1. `node tools/check/dump.cjs 11:A07` writes the furnished meshes the tour shows (needs the dev server).
2. `python tools/blender/photo.py <dump> <out> --w 3072 --spp 16` renders every standing point (about 3 minutes each on 4 cores).
3. `python tools/blender/photo_out.py <x.exr> public/photo/<home>_<i>` removes the grain and stores `_day.webp` and `_lamp.webp`.
4. `python tools/check/photo_index.py <out>` lists them in `public/photo/index.json`. `src/photo.js` does the rest.

**High-detail rooms** (A07: living and dining, three bedrooms) are furnished in Blender instead: `tools/blender/hd.py out.blend <proxy> <dump>` models them (bedrooms in `hd_bed.py`), `photo.py --hd out.blend --w 6144` renders them, `hd_tint.py` colours the light copy (`<prefix>_hd.bin`) that the tour uses as furniture, and `HD` in `tools/check/photo_index.py` says which rooms it replaces and which floor it covers. Use a new file prefix whenever the pictures change. The other homes of the 11th floor come from `tools/blender/hd_home.py <home> <blend> <proxy>`, which furnishes any plan from `model/flats.json` in that home's own scheme (`LIV`, `BED`); `hd_spots.py` picks the standing points and closes the floor under new furniture, `hd_tint.py` and `hd_pack.py` finish it for the tour.

If a home's plan, furniture or finishes change, its pictures must be rendered again; until then delete its entry from the index and it falls back to the live look.

## Exterior look

- `tools/blender/trees.py leaf|grow` renders the leaf twigs and grows the trees (`public/tex/twig_*.webp`, `public/model/trees.bin`).
- `tools/blender/scene.py out.blend` builds the whole building as a Blender scene (saved in `blender/shreeji-greens.blend`); `scene.py render out.blend hero|street|pool|roof morning|dusk|night picture.png [width] [samples]` renders it.
- `src/post.js` light shafts, bloom and grading; `GRADE` in `src/main.js` holds the colours by height of the sun; `src/life.js` dust, fireflies and birds; `waterMaterial()` and `grain` in `src/materials.js`; `meadow()` in `src/foliage.js` grass blades; hills and lamp beams in `src/city.js`; roof kit and balcony pots in `Building.details()`.

Floor tiles: `tools/build/floor_tiles.py white_gold.jpg cream.jpg` lays the two chosen tiles into `m_tile_gold` and `m_tile_cream`; `TILE` in `src/style.js` says which room gets which.

After changing walls, doors or windows run `python tools/build/check_holes.py -q --step 1.1 --rays 500` (needs bpy): it looks around from every walkable spot of every home and counts lines of sight that slip through a wall end, a frame or a joint. A few dozen grazing hits are normal, hundreds mean a hole.
