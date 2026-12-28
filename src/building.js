// Assembles the tower: 16 instanced storeys + podium, frames, roof, deck and site.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { bin, geom, json, tex } from './loader.js';
import * as M from './materials.js'; import * as TX from './tex.js';
import { foliage, planters, inst, meadow } from './foliage.js';
import { city, isFree, cars, lamps } from './city.js'; import { prop } from './props.js';
export class Building {
  async load(progress = () => {}) {
    const [B, data, grassT] = await Promise.all([bin('model/exterior.bin'), json('model/scene.json'), tex('tex/grass.webp', { srgb: true, repeat: true })]); progress(.45);
    this.data = data; this.group = new THREE.Group(); this.tower = new THREE.Group(); this.tower.renderOrder = -2; this.group.add(this.tower); const mats = M.build(); this.mats = mats; await TX.ready(); this.storeys = [];
    mats.st.lawn = M.grass(grassT, 'struct', 0xc4d69a); mats.dk = {}; for (const k in mats.st) mats.dk[k] = k === 'lawn' ? M.grass(grassT, 'deck', 0xc4d69a) : mats.st[k]?.userData.make?.('deck') || mats.st[k]; mats.si.lawn = mats.si.turf = M.grass(grassT, 'site', 0xb6cc8c); mats.si.terrain = M.grass(grassT, 'site', 0x9aa67e, { terrain: true });
    // storeys
    const by = {}; for (let f = data.first; f <= data.last; f++) (by[data.variant[f] || 'typical'] ??= []).push(f); const m4 = new THREE.Matrix4();
    for (const [v, fl] of Object.entries(by)) for (const [k, e] of Object.entries(B.head[v])) {
      const g = geom(B, e), glass = k === 'glass', clear = k === 'bglass', o = new THREE.InstancedMesh(g, glass ? mats.glass : mats.sh[k], fl.length); fl.forEach((f, i) => o.setMatrixAt(i, m4.makeTranslation(0, this.y(f), 0)));
      if (glass) { const a = g.attributes.aux, L = data.windows[v]; if (a.count === L.length * 4) L.forEach((w, i) => { w.id = Math.round(a.getZ(i * 4)); }); } // the number each pane carries, so that a home can hide its own
      g.setAttribute('cell', new THREE.InstancedBufferAttribute(new Float32Array(fl.flatMap(f => [(f - data.first) % 4, (f - data.first) >> 2])), 2)); g.setAttribute('floorId', new THREE.InstancedBufferAttribute(new Float32Array(fl), 1));
      if (!g.attributes.lmuv) g.setAttribute('lmuv', new THREE.BufferAttribute(new Uint8Array(e.n * 2), 2)); o.castShadow = !glass && !clear; if (clear) o.renderOrder = 4; o.receiveShadow = true; o.computeBoundingSphere(); o.userData = { floors: fl, glass, variant: v }; this.tower.add(o); this.storeys.push(o);
    }
    const above = new Set(['white', 'led', 'slat', 'rooftile', 'wall', 'signglass']);
    for (const set of ['struct', 'site', 'deck']) for (const [k, e] of Object.entries(B.head[set])) {
      const mat = { struct: mats.st, site: mats.si, deck: mats.dk }[set][k]; if (!mat) { console.warn('no material', set, k); continue; } const g = geom(B, e); if (!g.attributes.lmuv) g.setAttribute('lmuv', new THREE.BufferAttribute(new Uint8Array(e.n * 2), 2));
      if (/^(signglass|greensign|signs[01])$/.test(k)) { const u = g.attributes.uv, P = g.attributes.position; for (let i = 0; i + 3 < u.count; i += 4) { let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (let j = i; j < i + 4; j++) { a = Math.min(a, u.getX(j)); b = Math.max(b, u.getX(j)); c = Math.min(c, u.getY(j)); d = Math.max(d, u.getY(j)); } for (let j = i; j < i + 4; j++) u.setXY(j, (u.getX(j) - a) / (b - a), (u.getY(j) - c) / (d - c)); } }
      const o = new THREE.Mesh(g, mat); o.castShadow = !/^(terrain|asphalt|line|led|water|spill|dtile|path|rubber|bglass|paver|mosaic|lawn|signs)/.test(k); o.receiveShadow = true; o.name = set + ':' + k; if (set === 'struct' && above.has(k)) { mat.clippingPlanes = [M.clip]; mat.clipShadows = false; } if (k === 'bglass') o.renderOrder = 4; if (k === 'water' || k === 'spill') { o.castShadow = false; o.renderOrder = 2; } (set === 'site' ? this.group : this.tower).add(o);
    }
    progress(.6); this.group.add(city()); const fo = await foliage(data.inst, data, isFree); this.group.add(fo); this.plants = planters(data, fo.userData.leaf); this.tower.add(this.plants); progress(.75);
    this.group.add(cars(data.inst.car), lamps(data.inst.lamp)); this.props(); this.details(); this.split(); { const c = matchMedia('(pointer:coarse)').matches, G = this.tower.children.filter(o => o.name === 'deck:lawn'); this.blades = G.map(o => meadow(o.geometry, c ? 7000 : 20000)); this.blades.forEach(o => this.group.add(o)); }
    for (const k of Object.keys(M.LM)) for (const l of ['sky', 'lamp', 'led']) { const t = await tex(`light/ext_${k}_${l}.webp`, { format: THREE.RedFormat, aniso: 4 }).catch(() => null); if (t) M.LM[k][l].value = t; } progress(1); return this;
  }
  /** everything standing on or under the podium moves to `tower`, so a parking or shop level can be shown on its own */
  split() {
    const under = (x, y, z) => y > 5 || (Math.abs(x) < 18.7 && z > -38.6 && z < 41.2 && y > -1 && !(z > 41)), m = new THREE.Matrix4(), c = new THREE.Color(), L = []; this.group.traverse(o => { let p = o; while (p && p !== this.tower) p = p.parent; if (p !== this.tower && o.isMesh) L.push(o); });
    for (const o of L) {
      if (o.isInstancedMesh) { const a = [], b = []; for (let i = 0; i < o.count; i++) { o.getMatrixAt(i, m); const e = m.elements; (under(e[12], e[13], e[14]) ? b : a).push(i); } if (!b.length || o.count > 900) continue; if (!a.length) { this.tower.add(o); continue; } const q = new THREE.InstancedMesh(o.geometry, o.material, b.length); b.forEach((i, k) => { o.getMatrixAt(i, m); q.setMatrixAt(k, m); if (o.instanceColor) { o.getColorAt(i, c); q.setColorAt(k, c); } }); a.forEach((i, k) => { o.getMatrixAt(i, m); o.setMatrixAt(k, m); if (o.instanceColor) { o.getColorAt(i, c); o.setColorAt(k, c); } }); o.count = a.length; q.castShadow = o.castShadow; q.receiveShadow = o.receiveShadow; q.name = o.name; q.customDepthMaterial = o.customDepthMaterial; q.computeBoundingSphere(); this.tower.add(q); }
      else if (/^site:(wall|dark|soffit|concrete|alu|marble)$/.test(o.name)) { const g = o.geometry, P = g.attributes.position, I = g.index.array, a = [], b = []; for (let i = 0; i < I.length; i += 3) { let x = 0, y = 0, z = 0; for (let k = 0; k < 3; k++) { x += P.getX(I[i + k]) / 3; y += P.getY(I[i + k]) / 3; z += P.getZ(I[i + k]) / 3; } (Math.abs(x) < 18.9 && z > -38.8 && z < 38.8 ? b : a).push(I[i], I[i + 1], I[i + 2]); } if (!b.length) continue; const h = g.clone(); h.setIndex(b); g.setIndex(a); const q = new THREE.Mesh(h, o.material); q.castShadow = o.castShadow; q.receiveShadow = true; this.tower.add(q); }
    }
  }
  y(f) { return this.data.podium + (f - this.data.first) * this.data.fh; }
  props() { // small deck furniture
    const I = this.data.inst, bx = (w, h, d, x, y, z, r = 0) => new THREE.BoxGeometry(w, h, d).rotateX(r).translate(x, y, z), E = I.egg.map(([x, y, z, r]) => [x, y, z, 1, 1, 1, r]), seat = [], rope = [];
    /* zula: timber swing seat on ropes */ for (let i = 0; i < 6; i++) seat.push(bx(.78, .035, .075, 0, .2, -.22 + i * .088)); for (let i = 0; i < 4; i++) seat.push(bx(.78, .075, .025, 0, .32 + i * .1, -.27 - i * .018, -.18)); for (const s of [-1, 1]) { seat.push(bx(.05, .05, .56, s * .37, .165, 0), bx(.04, .44, .04, s * .37, .4, -.28, -.18), bx(.045, .04, .5, s * .39, .46, -.03)); for (const z of [-.26, .24]) rope.push(bx(.014, 1.95, .014, s * .385, 1.15, z * .55, -Math.sign(z) * .06)); }
    this.tower.add(inst(mergeGeometries(seat), new THREE.MeshStandardMaterial({ color: 0x9a6b42, roughness: .7 }), E), inst(mergeGeometries(rope), new THREE.MeshStandardMaterial({ color: 0xd9ccb4, roughness: .9 }), E), inst(new THREE.BoxGeometry(.7, .07, .48).translate(0, .255, 0), new THREE.MeshStandardMaterial({ color: 0xe9e0cf, roughness: .95 }), E));
    const lg = new THREE.BoxGeometry(.7, .12, 1.9).translate(0, .32, 0); this.tower.add(inst(lg, new THREE.MeshStandardMaterial({ color: 0xf3efe8, roughness: .8 }), I.lounger.map(([x, y, z, r]) => [x, y, z, 1, 1, 1, r])));
    const pts = [[0, 0], [.42, 0], [.45, .1], [.36, .16], [.4, .3], [.42, .46], [.33, .62], [.2, .7], [.24, .82], [.22, .98], [.12, 1.08], [.1, 1.2], [.03, 1.3], [0, 1.34]].map(p => new THREE.Vector2(...p)); this.tower.add(inst(new THREE.LatheGeometry(new THREE.SplineCurve(pts).getPoints(40), 28), new THREE.MeshStandardMaterial({ color: 0xb98a3e, metalness: .85, roughness: .34 }), I.idol.map(([x, y, z]) => [x, y, z, 1, 1, 1])));
  }
  /** Blender pieces on the outside: potted trees on some balconies, solar panels and water tanks on the roof */
  details() {
    const D = this.data, h = (a, b) => { const v = Math.sin(a * 91.7 + b * 47.3) * 43758.5453; return v - Math.floor(v); }, std = (c, r, m = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m }), mats = { pot: new THREE.MeshLambertMaterial({ color: 0xb9ab95 }), soil: new THREE.MeshLambertMaterial({ color: 0x2b2019 }), stem: new THREE.MeshLambertMaterial({ color: 0x5b4c34 }), leaf: new THREE.MeshLambertMaterial({ color: 0x4d6a35, side: THREE.DoubleSide }), panel: std(0x0b1a33, .12, .3), metal: std(0x9aa0a6, .45, .7), white: new THREE.MeshLambertMaterial({ color: 0xcfcdc8 }) };
    for (const [n, k] of [['olive', 0], ['palm_s', 1]]) { const L = [], fl = []; for (let f = D.first; f <= D.last; f++) (D.windows[D.variant[f] || 'typical'] || []).forEach((w, i) => { if (w.k > 1 || w.L < 1.6 || w.d < .75) return; const q = h(f * 3 + k, i); if (q > .10) return; const o = w.d - .36, s = (h(i, f) < .5 ? -1 : 1) * (w.L / 2 - .32); L.push([w.c[0] + w.n[0] * o - w.n[1] * s, this.y(f) + .03, w.c[1] + w.n[1] * o + w.n[0] * s, k ? .62 : .8, k ? .95 : .85, k ? .62 : .8, q * 60]); fl.push(f); }); if (!L.length) continue; for (const [m, g] of prop(n, 'lo')) { const o = inst(g, mats[m] || mats.leaf, L, false); o.userData.floors = fl; (this.pots ??= []).push(o); this.tower.add(o); } }
    const R = this.group.children.length && [...this.tower.children].find(o => o.name === 'struct:rooftile'); if (!R) return; const p = R.geometry.attributes.position, I = R.geometry.index.array, top = [], v = [0, 1, 2].map(() => new THREE.Vector3()); let Y = -1e9; for (let i = 0; i < p.count; i++) Y = Math.max(Y, p.getY(i)); const T = []; for (let i = 0; i < I.length; i += 3) { v.forEach((q, k) => q.fromBufferAttribute(p, I[i + k])); if (Math.abs(v[0].y - v[1].y) + Math.abs(v[0].y - v[2].y) < .01 && v[0].y > D.roof - 6) T.push(v.map(q => [q.x, q.y, q.z])); }
    const at = (x, z) => { for (const [a, b, c] of T) { const d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2]); if (Math.abs(d) < 1e-6) continue; const u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d, w = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d; if (u >= 0 && w >= 0 && u + w <= 1) return a[1]; } return null; }, P = [], W = []; for (let z = -36; z < 38; z += 2.3) for (let x = -17; x < 17; x += 1.12) { const c = [[-.8, -1.2], [.8, -1.2], [-.8, 1.2], [.8, 1.2]].map(([a, b]) => at(x + a, z + b)); if (c.some(q => q == null || Math.abs(q - c[0]) > .02)) continue; (Math.floor((z + 36) / 2.3) % 9 === 8 && Math.round((x + 17) / 1.12) % 3 === 0 ? W : P).push([x, c[0], z, 1, 1, 1, 0]); }
    this.roofkit = [P.length, W.length]; for (const [n, L] of [['solar', P.filter((q, i) => i % 13 < 9)], ['tank', W]]) if (L.length) for (const [m, g] of prop(n, 'hi')) { const o = inst(g, mats[m] || mats.metal, L); (this.onRoof ??= []).push(o); this.tower.add(o); }
  }
  /** show storeys up to and including f (null = whole tower) */
  cut(f, openGlass = false) {
    const n = L => f == null ? L.length : L.filter(x => x < f || (x === f)).length; for (const o of this.storeys) { const { floors, glass } = o.userData; o.count = glass && openGlass && f != null ? floors.filter(x => x < f).length : n(floors); }
    for (const o of this.onRoof || []) o.visible = f == null; /* lifts away with the roof */
    for (const o of this.pots || []) { const F = o.userData.floors; o.count = f == null ? F.length : F.filter(x => x <= f).length; } const P = this.plants.userData.floors; this.plants.count = f == null ? P.length : P.filter(x => x <= f).length; M.clip.constant = f == null ? 1e4 : this.y(f) + this.data.fh - .2;
  }
}
