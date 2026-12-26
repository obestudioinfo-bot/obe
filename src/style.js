// Interior design system. Every room of every flat gets its own scheme: a colour world plus seeded picks of
// finishes, furniture forms, fabrics, art and lighting. `design()` is deterministic, so a flat always looks the same.
export const TEXSCALE = { oak: 1.5, walnut: 1.5, teak: 1.5, herr_teak: 1.05, ash: 1.5, smoked: 1.5, cherry: 1.5, herr_oak: 1.05, herr_walnut: 1.05, herr_grey: 1.05, herr_ash: 1.05, v_: 1.6, f_: 1.0, m_: 2.2, m_tile_gold: 3.2, m_tile_cream: 2.4, t_: 1.3, g_large: 1.8, g_slate: 1.3, g_subway: .62, g_zellige: .82, g_kit: .8, g_mosaic: .7, h_: .95, e_: .82, linen: .34, tweed: .3, boucle: .42, velvet: .9, leather: .42, cane: .34, paint: 1.3, limewash: 2.2, concrete: 2.6, grass: 1.2, b_: 1.0, p_: 1.5, art: 1 };
export const scaleOf = t => TEXSCALE[t] ?? TEXSCALE[t.slice(0, 2)] ?? 1;
// Six looks in one family: warm neutrals, walnut or oak slats, pale stone, hidden light strips. `alt` steps through them, every room varies within its look.
//  wall tints, slat wood, furniture wood, stone panels, lacquer fronts, floors, upholstery, accents (cushions, throws), metal, curtains, rugs
const LOOKS = [
  { name: 'Walnut and sand', wall: ['#e9dfcf', '#e4d8c6', '#ece3d5'], slat: 'walnut', wood: 'walnut', stone: ['m_beige', 'm_statuario'], lac: '#e6ddcf', floor: ['m_beige', 'm_traver', 'm_beige'], up: ['#cdb99c', '#c6b196', '#d3c2a8'], ac: [['#4a4f2d', '#9a5a2a', '#d8c6a8'], ['#565a36', '#b07a42', '#e3d5bd'], ['#7a4a28', '#4a4f2d', '#d8c6a8']], metal: 'black', curtain: ['#a98f6f', '#b59c7c'], rug: ['r_sand', 'r_stone'] },
  { name: 'Light oak', wall: ['#f1ede5', '#eee8dd', '#f3efe8'], slat: 'oak', wood: 'oak', stone: ['m_statuario', 'm_calacatta'], lac: '#f1ede6', floor: ['oak', 'herr_oak', 'm_beige'], up: ['#d9d0c1', '#cfc6b8', '#ddd5c6'], ac: [['#8c8371', '#c9b79c', '#efe8da'], ['#6d7458', '#cbb795', '#efe8da'], ['#9b8a74', '#58564c', '#e9dfce']], metal: 'black', curtain: ['#d8cebd', '#cfc4b2'], rug: ['r_cream', 'r_berber'] },
  { name: 'Smoked taupe', wall: ['#cbbfae', '#c3b6a5', '#d1c6b6'], slat: 'smoked', wood: 'walnut', stone: ['m_traver', 'm_grey'], lac: '#a99c8b', floor: ['smoked', 'm_traver', 'herr_grey'], up: ['#a79a89', '#b0a290', '#9b8e7e'], ac: [['#3f352b', '#8a6a48', '#cfc0aa'], ['#4b3a2c', '#b48c5e', '#d9ccb8'], ['#2f2c28', '#7a5a3c', '#c8b9a2']], metal: 'black', curtain: ['#7d6d5b', '#8a7964'], rug: ['r_stone', 'r_sand'] },
  { name: 'Travertine and bronze', wall: ['#e6d9c5', '#e0d2bd', '#e9decd'], slat: 'walnut', wood: 'walnut', stone: ['m_traver', 'm_beige'], lac: '#d8c9b3', floor: ['m_traver', 'm_beige', 'herr_oak'], up: ['#bda88b', '#cbb89c', '#b39e82'], ac: [['#8a5a34', '#5a4632', '#e0cfb4'], ['#a5683a', '#6b6a4a', '#e6d7bf'], ['#6b4a30', '#c0915c', '#e0cfb4']], metal: 'brass', curtain: ['#9c8263', '#b39a7a'], rug: ['r_sand', 'r_cream'] },
  { name: 'Olive and greige', wall: ['#ddd6c8', '#d6cfbf', '#e2dbce'], slat: 'oak', wood: 'oak', stone: ['m_beige', 'm_statuario'], lac: '#c9c2b1', floor: ['herr_oak', 'm_beige', 'oak'], up: ['#b9b09c', '#c3baa6', '#8d8c70'], ac: [['#4d5434', '#a7a07c', '#e2d8c2'], ['#5b6140', '#a8733f', '#ddd2ba'], ['#3f4630', '#8f8a66', '#e6dcc7']], metal: 'black', curtain: ['#a69a80', '#b7ab93'], rug: ['r_sage', 'r_stone'] },
  { name: 'Charcoal and walnut', wall: ['#d9cfc0', '#d2c7b7', '#ded5c7'], slat: 'walnut', wood: 'walnut', stone: ['m_grey', 'm_nero'], lac: '#5b544b', floor: ['herr_teak', 'm_beige', 'teak'], up: ['#c2b49f', '#8f8475', '#cabda9'], ac: [['#2e2b28', '#a9824f', '#d8cab3'], ['#3a332c', '#8c5a34', '#e0d3bd'], ['#4a4f3a', '#2e2b28', '#cfc0a8']], metal: 'black', curtain: ['#8c7a63', '#75654f'], rug: ['r_stone', 'r_cream'] },
];
//  per look: base cabinet, wall cabinet, worktop, splashback [tex, tint], floor, metal
const KIT = [
  [['paint:#ddd2c2', 'paint:#ddd2c2', 'm_statuario', ['m_statuario'], 'm_beige', 'black'], ['v_teak', 'paint:#e6ddcf', 'm_beige', ['m_beige'], 'm_traver', 'black'], ['paint:#cbbda8', 'v_teak', 'm_statuario', ['m_beige'], 'm_beige', 'black']],
  [['paint:#efeae1', 'v_oak', 'm_statuario', ['m_statuario'], 'oak', 'black'], ['v_oak', 'paint:#f1ede6', 'm_calacatta', ['m_calacatta'], 'm_beige', 'brass'], ['paint:#e2dbcd', 'paint:#efeae1', 'm_beige', ['g_zellige', '#f0eadf'], 'herr_oak', 'black']],
  [['paint:#8f8374', 'v_smoked', 'm_traver', ['m_traver'], 'm_traver', 'black'], ['v_smoked', 'paint:#b3a797', 'm_statuario', ['m_statuario'], 'smoked', 'black'], ['paint:#6e6458', 'paint:#a99c8b', 'm_beige', ['m_traver'], 'g_large', 'black']],
  [['paint:#cbb99e', 'v_teak', 'm_traver', ['m_traver'], 'm_traver', 'brass'], ['v_teak', 'paint:#dccdb6', 'm_beige', ['m_beige'], 'm_beige', 'brass'], ['paint:#b9a588', 'paint:#e0d3be', 'm_statuario', ['m_statuario'], 'herr_oak', 'brass']],
  [['paint:#8d8c74', 'v_oak', 'm_beige', ['m_beige'], 'herr_oak', 'black'], ['paint:#c9c2b1', 'paint:#c9c2b1', 'm_statuario', ['m_statuario'], 'm_beige', 'black'], ['v_oak', 'paint:#7c7d62', 'm_traver', ['g_zellige', '#e8e2d2'], 'oak', 'brass']],
  [['paint:#4d4740', 'v_teak', 'm_statuario', ['m_statuario'], 'm_beige', 'black'], ['v_teak', 'paint:#5b544b', 'm_grey', ['m_grey'], 'herr_teak', 'black'], ['paint:#3a3631', 'paint:#cabda9', 'm_beige', ['m_beige'], 'g_large', 'black']],
];
//  per look: wall [tex, tint], shower wall, floor, vanity, basin colour, metal
const BTH = [
  [[['m_beige'], ['m_traver'], 'm_beige', 'v_teak', '#f3ede2', 'black'], [['g_large', '#efe4d2'], ['f_teak'], 'm_traver', 'v_teak', '#f5f0e6', 'brass'], [['m_traver'], ['m_beige'], 'g_large', 'paint:#d8c9b3', '#f3ede2', 'black']],
  [[['m_statuario'], ['g_kit', '#ece4d6'], 'm_beige', 'v_oak', '#fbf9f5', 'black'], [['g_large', '#f3eee4'], ['f_oak'], 'g_large', 'v_oak', '#fbf9f5', 'black'], [['g_zellige', '#f0eadf'], ['m_statuario'], 'm_statuario', 'v_oak', '#fbf9f5', 'brass']],
  [[['m_traver', '#d9cdbd'], ['m_grey'], 'g_slate', 'v_smoked', '#4a4640', 'brass'], [['concrete', '#cfc4b6'], ['f_teak'], 'g_large', 'v_teak', '#e6ddd0', 'black'], [['g_large', '#b9ad9d'], ['g_slate'], 'g_slate', 'v_smoked', '#3d3a36', 'brass']],
  [[['m_traver'], ['m_traver'], 'm_traver', 'v_teak', '#efe6d6', 'brass'], [['m_beige'], ['g_kit', '#cdb48f'], 'm_beige', 'v_teak', '#f6f0e4', 'brass'], [['g_large', '#e6d6bd'], ['f_teak'], 'm_traver', 'paint:#c0ab8c', '#f6f0e4', 'brass']],
  [[['g_large', '#e9e2d2'], ['g_zellige', '#9a9c7e'], 'm_beige', 'v_oak', '#f8f5ee', 'black'], [['m_beige'], ['f_oak'], 'g_large', 'v_oak', '#f8f5ee', 'brass'], [['g_kit', '#e6e0d0'], ['m_beige'], 'm_traver', 'paint:#8d8c74', '#f8f5ee', 'black']],
  [[['m_grey'], ['m_nero'], 'g_slate', 'v_teak', '#2f2d2b', 'brass'], [['g_large', '#d6cbbb'], ['g_slate'], 'g_large', 'v_teak', '#efe8dc', 'black'], [['m_beige'], ['m_grey'], 'm_grey', 'v_teak', '#35322f', 'brass']],
];
const FORMS = { sofa: 2, bed: 3, bedwall: 4, side: 3, lamp: 4, coffee: 3, tv: 3, table: 3, chair: 2, pendant: 4, wardrobe: 4, curtain: 1, plant: 3, floorlamp: 3, artset: 4, vanity: 4, mirror: 4, cab: 3, hood: 2, tap: 2, cushion: 4, door: 3 };
const FABRIC = ['linen', 'boucle', 'linen', 'tweed'];
export function rng(...k) { let h = 2166136261; for (const c of k.join('|')) h = Math.imul(h ^ c.charCodeAt(0), 16777619); let a = h >>> 0; return () => { a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const UNITS = ['A01', 'A02', 'A03', 'A04', 'A05', 'A06', 'A07', 'A08', 'A09', 'B01', 'B02', 'B03', 'B04', 'B05', 'B06', 'B07', 'B08', 'B09'];
/** schemes for all rooms of flat `unit` on `floor`; no two rooms of a flat share a colour world */
export const lookName = (floor, unit, alt = 0) => LOOKS[lookOf(floor, unit, alt)].name;
const lookOf = (floor, unit, alt) => ((floor * 2 + Math.max(0, UNITS.indexOf(unit)) * 5 + (unit[0] === 'B' ? 1 : 0)) + alt) % LOOKS.length;
/** floor tiles of the homes: one through living and kitchen so there is no joint between them, the other and the same in turn in bedrooms, baths against their bedrooms */
const TILE = ['m_tile_gold', 'm_tile_cream']; const WALL = { m_beige: 'm_tile_cream', m_statuario: 'm_tile_gold', m_calacatta: 'm_tile_gold' }, onWall = ([t, c]) => WALL[t] ? [WALL[t], '#d6d2cb'] : c ? [t, c] : [t]; const tiled = (D, li, floor) => { const a = (li + floor) % 2; let b = 0, t = 0; for (const d of D) { if (d.t === 'toilet') { d.tile = onWall(d.tile); d.feat = onWall(d.feat); } if (d.t !== 'balcony') d.floor = TILE[(a + (d.t === 'bed' ? 1 + b++ : d.t === 'toilet' ? t++ : 0)) % 2]; } return D; };
export const design = (floor, unit, rooms, alt = 0) => tiled(scheme(floor, unit, rooms, alt), lookOf(floor, unit, alt), floor);
export function scheme(floor, unit, rooms, alt = 0) {
  const s = (floor - 3) * 18 + Math.max(0, UNITS.indexOf(unit)) + alt * 331, li = lookOf(floor, unit, alt), L = LOOKS[li], flat = rng('flat', s), door = 1 + Math.floor(flat() * 2), leaf = { walnut: 'v_teak', oak: 'v_oak', smoked: 'v_smoked' }[L.slat]; let bi = 0, ti = 0;
  const o0 = Math.floor(flat() * 12), cyc = (a, k) => a[(o0 + k) % a.length];
  return rooms.map((r, i) => {
    const R = rng(s, i, r.t), F = {}; for (const k in FORMS) F[k] = Math.floor(R() * FORMS[k]); const base = { t: r.t, look: li, slat: L.slat, stone: cyc(L.stone, i), lac: L.lac, F, door, leaf, seed: R() };
    if (r.t === 'kitchen') { const k = cyc(KIT[li], floor); F.cab = [0, 2, 2][F.cab]; return { ...base, name: 'Kitchen', base: k[0], upper: k[1], top: k[2], splash: k[3], floor: k[4], metal: k[5], wall: cyc(L.wall, i), wood: L.wood }; }
    if (r.t === 'toilet') { const k = cyc(BTH[li], ti++); return { ...base, name: 'Bath', tile: k[0], feat: k[1], floor: k[2], vanity: k[3], basin: k[4], metal: k[5], wood: L.wood }; }
    if (r.t === 'balcony') return { ...base, name: 'Balcony', floor: L.slat === 'oak' ? 'v_oak' : 'v_teak', up: L.up[0], ac: L.ac[0], wood: L.wood, metal: 'black', fab: 'linen' };
    const n = r.t === 'living' ? 0 : ++bi, wall = cyc(L.wall, n), ac = cyc(L.ac, n); if (n) { F.bed = (o0 + n) % 3; F.bedwall = (o0 + n * 3) % 4; F.wardrobe = (o0 + n) % 4; F.lamp = (o0 + n) % 4; }
    return { ...base, name: L.name, wall, feat: r.t === 'bed' ? [['limewash', hex(L.wall[0], L.lac, .5)], ['paint', hex(wall, L.curtain[0], .3)], ['grass', hex(L.wall[2], '#ffffff', .12)]][n % 3] : [['limewash', hex(L.wall[1], '#ffffff', .1)], ['paint', wall]][o0 % 2], floor: L.floor[(o0 + (n ? 1 + n % 2 : 0)) % 3], up: cyc(L.up, n), ac, wood: L.wood, metal: L.metal, curtain: cyc(L.curtain, n), rug: cyc(L.rug, n), art: [0, 1, 2].map(k => 'b' + (o0 + n * 3 + k) % 10), fab: FABRIC[(o0 + n) % FABRIC.length] };
  });
}
const hex = (a, b, k) => '#' + [1, 3, 5].map(i => Math.round(parseInt(a.slice(i, i + 2), 16) * (1 - k) + parseInt(b.slice(i, i + 2), 16) * k).toString(16).padStart(2, '0')).join('');
export const signature = d => JSON.stringify({ ...d, seed: 0, door: 0, leaf: 0, hue: 0 });
