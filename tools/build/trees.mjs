// Bakes a few ez-tree (MIT, github.com/dgreenheck/ez-tree) trees to a compact binary. usage: node trees.mjs ez-tree.es.js out.bin
import { writeFileSync } from 'fs'; import { pathToFileURL } from 'url';
const el = () => new Proxy(function () {}, { get: (t, k) => k === 'style' ? {} : k === Symbol.toPrimitive ? () => 0 : el(), set: () => true, apply: () => el() });
globalThis.document = { createElementNS: () => ({ addEventListener() {}, removeEventListener() {}, set src(v) {} }), createElement: () => ({ addEventListener() {}, getContext: () => el() }) };
const { Tree } = await import(pathToFileURL(process.argv[2]).href);
const defs = {
  oak: ['Oak Medium', t => { t.options.seed = 4821; t.options.leaves.count = 13; t.options.leaves.size = 3.6; }],
  ash: ['Ash Medium', t => { t.options.seed = 912; t.options.leaves.count = 15; t.options.leaves.size = 3.1; }],
  small: ['Ash Small', t => { t.options.seed = 77; t.options.leaves.count = 16; t.options.leaves.size = 2.6; }],
  far: ['Oak Medium', t => { t.options.seed = 31; t.options.branch.levels = 2; t.options.branch.sections = { 0: 4, 1: 3, 2: 2, 3: 2 }; t.options.branch.segments = { 0: 4, 1: 3, 2: 3, 3: 3 }; t.options.leaves.count = 7; t.options.leaves.size = 9; t.options.leaves.billboard = 'single'; }],
};
const head = {}, blobs = []; let off = 0; const put = a => { const b = Buffer.from(a.buffer, a.byteOffset, a.byteLength), p = Buffer.alloc((4 - b.length % 4) % 4), o = off; blobs.push(b, p); off += b.length + p.length; return o; };
for (const [k, [preset, fn]] of Object.entries(defs)) {
  const t = new Tree(); t.loadPreset(preset); fn(t); t.generate(); head[k] = {};
  let H = 0; for (const m of [t.branchesMesh, t.leavesMesh]) { m.geometry.computeBoundingBox(); H = Math.max(H, m.geometry.boundingBox.max.y); }
  for (const [n, m] of [['bark', t.branchesMesh], ['leaf', t.leavesMesh]]) {
    const g = m.geometry, p = g.attributes.position, N = p.count, P = new Int16Array(N * 4), Nr = new Int8Array(N * 4), U = new Uint16Array(N * 2), c = [0, 0, 0];
    if (n === 'leaf') { g.boundingBox.getCenter({ set(x, y, z) { c[0] = x; c[1] = y; c[2] = z; return this; }, addVectors(a, b) { c[0] = (a.x + b.x); c[1] = a.y + b.y; c[2] = a.z + b.z; return this; }, multiplyScalar(s) { c[0] *= s; c[1] *= s; c[2] *= s; return this; } }); c[1] = c[1] * .55; }
    let um = 1; for (let i = 0; i < N; i++) um = Math.max(um, Math.abs(g.attributes.uv.getX(i)), Math.abs(g.attributes.uv.getY(i)));
    for (let i = 0; i < N; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i); P.set([x / H * 16000, y / H * 16000, z / H * 16000], i * 4);
      let a = g.attributes.normal.getX(i), b = g.attributes.normal.getY(i), d = g.attributes.normal.getZ(i);
      if (n === 'leaf') { a = x - c[0]; b = y - c[1]; d = z - c[2]; }   // rounded canopy shading
      const l = Math.hypot(a, b, d) || 1; Nr.set([a / l * 127, b / l * 127, d / l * 127], i * 4);
      U[i * 2] = Math.max(0, g.attributes.uv.getX(i)) / um * 65535; U[i * 2 + 1] = Math.max(0, g.attributes.uv.getY(i)) / um * 65535;
    }
    const ix = g.index.array, I = N > 65535 ? new Uint32Array(ix) : new Uint16Array(ix);
    head[k][n] = { n: N, k: I.length, p: put(P), nr: put(Nr), uv: put(U), um, i: put(I), i32: N > 65535 ? 1 : 0 };
    console.log(k, n, 'verts', N, 'tris', I.length / 3, 'uvmax', um.toFixed(1));
  }
}
let h = Buffer.from(JSON.stringify(head)); h = Buffer.concat([h, Buffer.alloc((4 - h.length % 4) % 4, 32)]); const l = Buffer.alloc(4); l.writeUInt32LE(h.length);
writeFileSync(process.argv[3], Buffer.concat([l, h, ...blobs]));
