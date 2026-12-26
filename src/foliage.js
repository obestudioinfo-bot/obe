// Trees, palms, hedges and balcony planting. All instanced.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { treeGeom, bin, tex } from './loader.js';
import { frond } from './tex.js';
import { U, AMB } from './materials.js';
let sd = 9; const R = () => (sd = (sd * 16807) % 2147483647) / 2147483647, rr = (a, b) => a + (b - a) * R();
export function leafMaterial(map, color, { sway = .02, glow = .5, night = .11, scaleY = 1 } = {}) {
  const m = new THREE.MeshLambertMaterial({ map, color, alphaTest: .42, side: THREE.DoubleSide });
  m.onBeforeCompile = s => { Object.assign(s.uniforms, { uTime: U.time, uSunC: U.sunCol, uSunD: U.sunDir, uLamp: U.lamp, uSky: U.sky, uBounce: U.bounce });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nuniform float uTime;varying float vH;varying float vR;').replace('#include <begin_vertex>', `#include <begin_vertex>\nvH=position.y;vR=0.;\n#ifdef USE_INSTANCING\nvec3 ip=instanceMatrix[3].xyz;vR=fract(sin(dot(ip.xz,vec2(12.98,78.2)))*4375.5);transformed.xz+=${sway.toFixed(3)}*max(position.y,.0)*vec2(sin(uTime*1.1+ip.x+position.y*3.+position.x*5.),cos(uTime*.9+ip.z+position.z*5.));\n#endif`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec3 uSunC,uSunD,uSky,uBounce;uniform float uLamp;varying float vH;varying float vR;')
      .replace('#include <color_fragment>', `#include <color_fragment>\n{vec2 tx=vMapUv*512.;float lod=max(0.,.5*log2(max(dot(dFdx(tx),dFdx(tx)),dot(dFdy(tx),dFdy(tx)))));diffuseColor.a*=1.+lod*.3;}diffuseColor.rgb*=mix(vec3(.72,.86,.74),vec3(1.22,1.10,.86),vR);float cao=mix(.38,1.,smoothstep(0.,.85,vH*${scaleY.toFixed(3)}));`)
      .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nnormal=normalize(vNormal);nonPerturbedNormal=normal;')
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>\n${AMB}reflectedLight.indirectDiffuse*=cao;reflectedLight.directDiffuse*=mix(.7,1.,cao);reflectedLight.directDiffuse+=reflectedLight.directDiffuse*${glow.toFixed(2)}*vec3(1.,1.,.42);reflectedLight.indirectDiffuse+=diffuseColor.rgb*uLamp*vec3(1.,.80,.30)*${night.toFixed(3)};`); };
  m.customProgramCacheKey = () => 'leaf' + sway + glow + night + scaleY; return m;
}
/** cloud of leaf cards filling a rounded box */
export function leafBox(w, h, d, n, s, { drape = 0, dome = false } = {}) {
  const P = [], N = [], T = [], I = [], v = new THREE.Vector3(), q = new THREE.Quaternion(), e = new THREE.Euler();
  for (let i = 0; i < n; i++) {
    let x = rr(-1, 1), y = rr(0, 1), z = rr(-1, 1); if (dome) { const a = R() * 6.283, b = Math.acos(rr(-.25, 1)), r = Math.cbrt(rr(.35, 1)); x = r * Math.sin(b) * Math.cos(a); z = r * Math.sin(b) * Math.sin(a); y = r * Math.cos(b) * .5 + .5; } else { const k = R(); if (k < .45) y = rr(.75, 1); else if (k < .7) z = rr(.7, 1); else if (k < .85) z = -rr(.7, 1); }
    const nx = dome ? x : x * .25, ny = dome ? (y - .35) * 1.6 : y * .9 + .1, nz = dome ? z : z * .8, l = Math.hypot(nx, ny, nz) || 1; let px = x * w / 2, py = y * h, pz = z * d / 2; if (drape && R() < .35) { pz = d / 2 + rr(-.05, .08); py = -R() * drape; }
    e.set(rr(-.9, .9), R() * 6.283, rr(-.9, .9)); q.setFromEuler(e); const k = s * rr(.7, 1.25), b = P.length / 3; for (const [a, c] of [[-1, 0], [1, 0], [1, 2], [-1, 2]]) { v.set(a * k * .5, (c - 1) * k * .5, 0).applyQuaternion(q); P.push(px + v.x, py + v.y, pz + v.z); N.push(nx / l, ny / l, nz / l); } T.push(0, 1, 1, 1, 1, 0, 0, 0); I.push(b, b + 1, b + 2, b, b + 2, b + 3); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(T, 2)); g.setIndex(I); return g;
}
function palm() { // unit: metres, 6.6 m tall
  const H = 5.2, tr = new THREE.CylinderGeometry(.13, .22, H, 9, 14); tr.translate(0, H / 2, 0); const p = tr.attributes.position; for (let i = 0; i < p.count; i++) { const y = p.getY(i), k = 1 + .09 * Math.sin(y * 24); p.setX(i, p.getX(i) * k + .25 * Math.sin(y * .32)); p.setZ(i, p.getZ(i) * k); } tr.computeVertexNormals();
  const P = [], N = [], T = [], I = [], cx = .25 * Math.sin(H * .32), n = 26;
  for (let f = 0; f < n; f++) { const a = f * 2.39996 + rr(-.2, .2), up = 1.15 - f / n * 1.55, L = rr(2.3, 2.9), W = .62; let x = 0, y = 0, an = up; const S = 8, rows = []; for (let k = 0; k <= S; k++) { rows.push([x, y, an]); x += Math.cos(an) * L / S; y += Math.sin(an) * L / S; an -= (.13 + .02 * k) * 1.05; }
    for (const s of [-1, 1]) { const b = P.length / 3; rows.forEach(([r, h, t], k) => { const w = W * (k ? 1 : .3), dy = -.42 * w; for (const e of [0, 1]) { const px = r * Math.cos(a) - s * e * w * Math.sin(a), pz = r * Math.sin(a) + s * e * w * Math.cos(a); P.push(cx + px, H + h + e * dy, pz); const nx = -Math.sin(t) * Math.cos(a) * .6 + Math.cos(a) * .25, nz = -Math.sin(t) * Math.sin(a) * .6 + Math.sin(a) * .25; N.push(nx, .8, nz); T.push(.5 + s * e * .5, 1 - k / S); } }); for (let k = 0; k < S; k++) { const q = b + k * 2; I.push(q, q + 1, q + 3, q, q + 3, q + 2); } } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(T, 2)); g.setIndex(I); return [tr, g];
}
const M4 = new THREE.Matrix4(), Q = new THREE.Quaternion(), Y = new THREE.Vector3(0, 1, 0);
export function inst(g, m, list, shadow = true) { const o = new THREE.InstancedMesh(g, m, list.length); list.forEach(([x, y, z, sx, sy, sz, r = 0], i) => { Q.setFromAxisAngle(Y, r); o.setMatrixAt(i, M4.compose(new THREE.Vector3(x, y, z), Q, new THREE.Vector3(sx, sy ?? sx, sz ?? sx))); }); o.castShadow = shadow; o.receiveShadow = true; o.computeBoundingSphere(); return o; }
export async function foliage(I, data, isFree) {
  const [T, ash, oak, bark] = await Promise.all([bin('model/trees.bin'), tex('tex/twig_b.webp', { srgb: true }), tex('tex/twig_a.webp', { srgb: true }), tex('tex/bark.webp', { srgb: true, repeat: true })]);
  const G = new THREE.Group(), barkM = new THREE.MeshStandardMaterial({ map: bark, roughness: .95, color: 0xb5a593 }), leafA = leafMaterial(ash, 0xf0f2dc, { glow: .32 }), leafO = leafMaterial(oak, 0xe6ead2, { glow: .32 }), H = T.head;
  const add = (k, lm, L, sh) => { for (const [n, m] of [['bark', barkM], ['leaf', lm]]) { const o = inst(treeGeom(T, H[k][n]), m, L, sh); o.name = 'neartree'; G.add(o); } };
  add('ash', leafA, I.street.map(([x, y, z]) => { const h = rr(8, 11); return [x, y, z, h, h, h, R() * 6.28]; })); add('small', leafA, I.small.map(([x, y, z, s]) => { const h = 3.7 * s; return [x, y, z, h, h, h, R() * 6]; }));
  const [tr, fr] = palm(), fm = leafMaterial(frond(), 0xd6e39a, { sway: .012, glow: .35, scaleY: .19, night: .5 }), pl = I.palm.map(([x, y, z, s]) => [x, y, z, s, s * rr(.9, 1.12), s, R() * 6.28]); G.add(inst(tr, new THREE.MeshStandardMaterial({ map: bark, color: 0xcdb48c, roughness: .9 }), pl), inst(fr, fm, pl));
  const hm = leafMaterial(oak, 0xd9e2b8, { sway: .01, scaleY: 1.6, glow: .3 }), hg = leafBox(1, 1, 1, 56, .42); const cells = []; for (const [x, y, z, w, l, h] of I.hedge) { const nx = Math.max(1, Math.round(w)), nz = Math.max(1, Math.round(l)); for (let i = 0; i < nx; i++) for (let j = 0; j < nz; j++) cells.push([x - w / 2 + (i + .5) * w / nx, y - .1, z - l / 2 + (j + .5) * l / nz, w / nx * 1.12, h * rr(.9, 1.15), l / nz * 1.12, R() < .5 ? 0 : Math.PI]); } G.add(inst(hg, hm, cells));
  const sg = leafBox(1.5, 1.1, 1.5, 76, .54, { dome: true }); G.add(inst(sg, hm, I.shrub.map(([x, y, z, s]) => [x, y - .08, z, s, s * rr(.8, 1.1), s, R() * 6])));
  const cone = leafBox(1.1, 3.6, 1.1, 110, .54, { dome: true }); { const p = cone.attributes.position; for (let i = 0; i < p.count; i++) { const k = 1.15 - .28 * p.getY(i); p.setX(i, p.getX(i) * k); p.setZ(i, p.getZ(i) * k); } } G.add(inst(cone, leafMaterial(ash, 0xc3d3a4, { sway: .006, scaleY: .3, glow: .25 }), I.column.map(([x, y, z]) => [x, y + .15, z, 1, rr(.9, 1.12), 1, R() * 6])));
  const fl = leafBox(1, .5, 1, 120, .3, { drape: .3 }); for (const [x, y, z, w, l] of I.vine) { const o = inst(fl, leafMaterial(ash, 0xe0e6bd, { sway: .01, scaleY: 2 }), [[x, y - .1, z, w, 1, l]]); G.add(o); }
  // distant woodland: light card trees
  const FL = []; let guard = 0;
  while (FL.length < (matchMedia('(pointer:coarse)').matches ? 1700 : 3200) && guard++ < 40000) { const a = R() * 6.283, r = 27 + 337 * Math.pow(R(), .78), x = Math.cos(a) * r, z = Math.sin(a) * r; if (!isFree(x, z, 3.5)) continue; const h = rr(5.5, 10.5); FL.push([x, -.4, z, h * rr(.9, 1.2), h, h * rr(.9, 1.2), R() * 6.28]); }
  const near = FL.filter(p => Math.hypot(p[0], p[2]) < 62).slice(0, 18), rest = FL.filter(p => !near.includes(p)); add('oak', leafO, near.map(p => [p[0], p[1] + .3, p[2], p[4], p[4], p[4], p[6]]), true);
  const fm2 = [leafMaterial(oak, 0xd2dcb6, { sway: .008, night: .12, glow: .3 }), leafMaterial(ash, 0xdde2c0, { sway: .008, night: .12, glow: .3 })], fg = [treeGeom(T, H.far.leaf), treeGeom(T, H.far2.leaf)]; for (let s = 0; s < 14; s++) { const L = rest.filter(p => ((Math.atan2(p[2], p[0]) / 6.28319 + 1) * 14 | 0) % 14 === s); for (const v of [0, 1]) { const Lv = L.filter((p, i) => i % 2 === v); if (!Lv.length) continue; const F = inst(fg[v], fm2[v], Lv, false); F.receiveShadow = false; F.name = 'fartree'; F.renderOrder = 2; G.add(F); } }
  G.userData = { leaf: oak, fern: hm }; return G;
}
/** planters on the chajjas: deterministic pattern, instanced per window bay and storey */
export function planters(data, leaf) {
  const L = [], g = leafBox(1, .66, .72, 62, .4, { drape: .36 }), floors = []; for (let f = data.first; f <= data.last; f++) { const v = data.variant[f] || 'typical'; data.windows[v].forEach((w, i) => { if (w.k > 1 || w.L < 1.3 || w.d < .55 || [3, 4, 11, 12, 13, 14, 18].includes(f)) return; const h = Math.abs(Math.sin(f * 12.9898 + i * 78.233) * 43758.5453) % 1; if (!(f === data.first && w.n[1] > .5) && h > .2) return; const o = w.d - .22, r = Math.atan2(w.n[0], w.n[1]); L.push([w.c[0] + w.n[0] * o, data.podium + (f - data.first) * data.fh + .04, w.c[1] + w.n[1] * o, w.L * 1.02, rr(.8, 1.15), .85, r]); floors.push(f); }); }
  const m = inst(g, leafMaterial(leaf, 0xe2e9c0, { sway: .008, scaleY: 2, glow: .4, night: .3 }), L); m.userData.floors = floors; return m;
}
