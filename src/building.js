// Assembles the tower: 16 instanced storeys + podium, frames, roof, deck and site.
import * as THREE from 'three';
import { bin, geom, json, tex } from './loader.js';
import * as M from './materials.js';
import { foliage, planters, inst } from './foliage.js';
import { city, isFree, cars, lamps } from './city.js';
export class Building {
  async load(progress = () => {}) {
    const [B, data, grassT] = await Promise.all([bin('model/exterior.bin'), json('model/scene.json'), tex('tex/grass.webp', { srgb: true, repeat: true })]); progress(.45);
    this.data = data; this.group = new THREE.Group(); this.tower = new THREE.Group(); this.group.add(this.tower); const mats = M.build(); this.mats = mats; this.storeys = [];
    mats.st.lawn = M.grass(grassT, 'struct', 0xc4d69a); mats.si.lawn = mats.si.turf = M.grass(grassT, 'site', 0xb6cc8c); mats.si.terrain = M.grass(grassT, 'site', 0x9aa67e, { terrain: true });
    // storeys
    const by = {}; for (let f = data.first; f <= data.last; f++) (by[data.variant[f] || 'typical'] ??= []).push(f); const m4 = new THREE.Matrix4();
    for (const [v, fl] of Object.entries(by)) for (const [k, e] of Object.entries(B.head[v])) {
      const g = geom(B, e), glass = k === 'glass', o = new THREE.InstancedMesh(g, glass ? mats.glass : mats.sh[k], fl.length); fl.forEach((f, i) => o.setMatrixAt(i, m4.makeTranslation(0, this.y(f), 0)));
      g.setAttribute('cell', new THREE.InstancedBufferAttribute(new Float32Array(fl.flatMap(f => [(f - data.first) % 4, (f - data.first) >> 2])), 2)); g.setAttribute('floorId', new THREE.InstancedBufferAttribute(new Float32Array(fl), 1));
      if (!g.attributes.lmuv) g.setAttribute('lmuv', new THREE.BufferAttribute(new Uint8Array(e.n * 2), 2)); o.castShadow = !glass; o.receiveShadow = true; o.computeBoundingSphere(); o.userData = { floors: fl, glass, variant: v }; this.tower.add(o); this.storeys.push(o);
    }
    const above = new Set(['white', 'led', 'slat', 'rooftile', 'wall', 'signglass']);
    for (const set of ['struct', 'site']) for (const [k, e] of Object.entries(B.head[set])) {
      const mat = (set === 'struct' ? mats.st : mats.si)[k]; if (!mat) { console.warn('no material', set, k); continue; } const g = geom(B, e); if (!g.attributes.lmuv) g.setAttribute('lmuv', new THREE.BufferAttribute(new Uint8Array(e.n * 2), 2));
      if (/^(signglass|greensign|signs[01])$/.test(k)) { const u = g.attributes.uv, P = g.attributes.position; for (let i = 0; i + 3 < u.count; i += 4) { let a = 1e9, b = -1e9, c = 1e9, d = -1e9; for (let j = i; j < i + 4; j++) { a = Math.min(a, u.getX(j)); b = Math.max(b, u.getX(j)); c = Math.min(c, u.getY(j)); d = Math.max(d, u.getY(j)); } for (let j = i; j < i + 4; j++) u.setXY(j, (u.getX(j) - a) / (b - a), (u.getY(j) - c) / (d - c)); } }
      const o = new THREE.Mesh(g, mat); o.castShadow = !/^(terrain|asphalt|line|led|water|spill|paver|mosaic|lawn|signs)/.test(k); o.receiveShadow = true; o.name = set + ':' + k; if (set === 'struct' && above.has(k)) { mat.clippingPlanes = [M.clip]; mat.clipShadows = false; } if (k === 'water' || k === 'spill') { o.castShadow = false; o.renderOrder = 2; } (set === 'struct' ? this.tower : this.group).add(o);
    }
    progress(.6); this.group.add(city()); const fo = await foliage(data.inst, data, isFree); this.group.add(fo); this.plants = planters(data, fo.userData.leaf); this.tower.add(this.plants); progress(.75);
    this.group.add(cars(data.inst.car), lamps(data.inst.lamp)); this.props();
    for (const k of Object.keys(M.LM)) for (const l of ['sky', 'lamp']) { const t = await tex(`light/ext_${k}_${l}.webp`, { format: THREE.RedFormat, aniso: 4 }).catch(() => null); if (t) M.LM[k][l].value = t; } progress(1); return this;
  }
  y(f) { return this.data.podium + (f - this.data.first) * this.data.fh; }
  props() { // small deck furniture
    const I = this.data.inst, egg = new THREE.SphereGeometry(.62, 24, 18, 0, 6.2832, 0, 2.5); egg.rotateX(-Math.PI / 2 + .35).scale(1, 1.18, .95).translate(0, .8, 0); const E = I.egg.map(([x, y, z, r]) => [x, y, z, 1, 1, 1, r]);
    this.tower.add(inst(egg, new THREE.MeshStandardMaterial({ color: 0xb58a5c, roughness: .7, side: THREE.DoubleSide }), E), inst(new THREE.SphereGeometry(.45, 16, 10).scale(1, .42, 1).translate(0, .52, .02), new THREE.MeshStandardMaterial({ color: 0xf0e8da, roughness: .9 }), E));
    const lg = new THREE.BoxGeometry(.7, .12, 1.9).translate(0, .32, 0); this.tower.add(inst(lg, new THREE.MeshStandardMaterial({ color: 0xf3efe8, roughness: .8 }), I.lounger.map(([x, y, z, r]) => [x, y, z, 1, 1, 1, r])));
    const pts = [[0, 0], [.42, 0], [.45, .1], [.36, .16], [.4, .3], [.42, .46], [.33, .62], [.2, .7], [.24, .82], [.22, .98], [.12, 1.08], [.1, 1.2], [.03, 1.3], [0, 1.34]].map(p => new THREE.Vector2(...p)); this.tower.add(inst(new THREE.LatheGeometry(new THREE.SplineCurve(pts).getPoints(40), 28), new THREE.MeshStandardMaterial({ color: 0xb98a3e, metalness: .85, roughness: .34 }), I.idol.map(([x, y, z]) => [x, y, z, 1, 1, 1])));
  }
  /** show storeys up to and including f (null = whole tower) */
  cut(f, openGlass = false) {
    const n = L => f == null ? L.length : L.filter(x => x < f || (x === f)).length; for (const o of this.storeys) { const { floors, glass } = o.userData; o.count = glass && openGlass && f != null ? floors.filter(x => x < f).length : n(floors); }
    const P = this.plants.userData.floors; this.plants.count = f == null ? P.length : P.filter(x => x <= f).length; M.clip.constant = f == null ? 1e4 : this.y(f) + this.data.fh - .2;
  }
}
