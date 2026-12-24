import * as THREE from 'three';
const base = import.meta.env.BASE_URL;
export const url = p => base + p;
// Optional bundles (tools/pack.py): several small assets per request
const packs = import.meta.env.VITE_PACK ? fetch(url('packs.json')).then(r => r.json()) : null, open = new Map();
export async function get(p) {
  const e = packs && (await packs)[p]; if (!e || e.length > 3) return fetch(url(p)); const [f, o, n] = e;
  if (!open.has(f)) open.set(f, fetch(url(f)).then(r => { if (!r.ok) throw Error(f + ' ' + r.status); return r.arrayBuffer(); }));
  return new Response((await open.get(f)).slice(o, o + n), { headers: { 'content-type': 'application/octet-stream' } });
}
export const json = p => get(p).then(r => r.json());
export async function bin(p) {
  const b = await (await get(p)).arrayBuffer(), l = new DataView(b).getUint32(0, true);
  return { head: JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, l))), buf: b, at: 4 + l };
}
/** Quantised part -> BufferGeometry (positions are decoded once, so transforms stay simple) */
export function geom({ buf, at }, e) {
  const g = new THREE.BufferGeometry(), q = new Uint16Array(buf, at + e.p, e.n * 4), P = new Float32Array(e.n * 3), s = e.ext / 65535;
  for (let i = 0; i < e.n; i++) for (let k = 0; k < 3; k++) P[i * 3 + k] = q[i * 4 + k] * s + e.lo[k];
  g.setAttribute('position', new THREE.BufferAttribute(P, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(buf, at + e.nr, e.n * 4), 4, true));
  g.setAttribute('uv', e.uvf ? new THREE.BufferAttribute(new Float32Array(buf, at + e.uv, e.n * 2), 2) : new THREE.BufferAttribute(Float32Array.from(new Uint16Array(buf, at + e.uv, e.n * 2), THREE.DataUtils.fromHalfFloat), 2));
  if (e.uv2 !== undefined) g.setAttribute('lmuv', new THREE.BufferAttribute(new Uint16Array(buf, at + e.uv2, e.n * 2), 2, true));
  if (e.aux !== undefined) g.setAttribute('aux', new THREE.BufferAttribute(new Float32Array(buf, at + e.aux, e.n * 4), 4));
  g.setIndex(new THREE.BufferAttribute(e.i32 ? new Uint32Array(buf, at + e.i, e.k) : new Uint16Array(buf, at + e.i, e.k), 1));
  return g;
}
export function treeGeom({ buf, at }, e, flat = false) {
  const g = new THREE.BufferGeometry(), q = new Int16Array(buf, at + e.p, e.n * 4), P = new Float32Array(e.n * 3);
  for (let i = 0; i < e.n; i++) for (let k = 0; k < 3; k++) P[i * 3 + k] = q[i * 4 + k] / 16000;
  g.setAttribute('position', new THREE.BufferAttribute(P, 3));
  g.setAttribute('normal', new THREE.BufferAttribute(new Int8Array(buf, at + e.nr, e.n * 4), 4, true));
  g.setAttribute('uv', new THREE.BufferAttribute(new Uint16Array(buf, at + e.uv, e.n * 2), 2, true));
  g.setIndex(new THREE.BufferAttribute(e.i32 ? new Uint32Array(buf, at + e.i, e.k) : new Uint16Array(buf, at + e.i, e.k), 1));
  return g;
}
export async function tex(p, { srgb = false, repeat = false, mip = true, format, aniso = 8, flip = false } = {}) {
  const e = packs && (await packs)[p], o = { colorSpaceConversion: 'none', premultiplyAlpha: 'none', ...(flip && { imageOrientation: 'flipY' }) }; let im;
  if (e) { const [f, x, y, w, h] = e; if (!open.has(f)) { open.set(f, fetch(url(f)).then(r => r.blob())); if (/light-/.test(f)) setTimeout(() => open.delete(f), 60000); } im = await createImageBitmap(await open.get(f), x, y, w, h, o); }
  else { const r = await fetch(url(p)); if (!r.ok || !(r.headers.get('content-type') || 'image').startsWith('image')) return null; im = await createImageBitmap(await r.blob(), o); }
  const t = new THREE.Texture(im); t.flipY = false; if (srgb) t.colorSpace = THREE.SRGBColorSpace; if (repeat) t.wrapS = t.wrapT = THREE.RepeatWrapping;
  if (format) t.format = format; t.generateMipmaps = mip; if (!mip) t.minFilter = THREE.LinearFilter; t.anisotropy = aniso; t.needsUpdate = true; return t;
}
