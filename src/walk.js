// Finding a way on foot: path search on the walkable grid of a home, a parking or shop level, or the garden.
const cl = (v, a, b) => Math.min(b, Math.max(a, v));
export class Nav {
  constructor(walk, grid) {
    this.o = walk.o; this.g = walk.g; [this.w, this.h] = walk.n; const n = this.w * this.h;
    if (!grid) { const s = atob(walk.b); grid = new Uint8Array(n); for (let i = 0; i < n; i++) grid[i] = s.charCodeAt(i >> 3) >> (7 - (i & 7)) & 1; } this.a = grid;
  }
  /** distance to the nearest obstacle in cells (up to 5) and connected areas, worked out on first use */
  prep() {
    if (this.d) return; const { w, h, a } = this, n = w * h, d = this.d = new Uint8Array(n), c = this.c = new Int32Array(n); let q = []; for (let i = 0; i < n; i++) d[i] = a[i] ? 5 : 0;
    for (let k = 1; k < 5; k++) for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const i = y * w + x; if (d[i] !== 5) continue; if (!x || !y || x === w - 1 || y === h - 1 || d[i - 1] === k - 1 || d[i + 1] === k - 1 || d[i - w] === k - 1 || d[i + w] === k - 1) d[i] = k; }
    let id = 0; for (let s = 0; s < n; s++) if (a[s] && !c[s]) { c[s] = ++id; q = [s]; while (q.length) { const i = q.pop(), x = i % w; for (const j of [x ? i - 1 : -1, x < w - 1 ? i + 1 : -1, i - w, i + w]) if (j >= 0 && j < n && a[j] && !c[j]) { c[j] = id; q.push(j); } } }
  }
  cell(x, z) { const i = Math.round((x - this.o[0]) / this.g), j = Math.round((z - this.o[1]) / this.g); return i < 0 || j < 0 || i >= this.w || j >= this.h ? -1 : j * this.w + i; }
  at(i) { return [this.o[0] + i % this.w * this.g, this.o[1] + (i / this.w | 0) * this.g]; }
  ok(x, z) { const i = this.cell(x, z); return i >= 0 && this.a[i]; }
  /** nearest standing place within R metres; `from` keeps it in the part of the floor one can walk to */
  near(x, z, R = 1, from = null) {
    this.prep(); const i0 = Math.round((x - this.o[0]) / this.g), j0 = Math.round((z - this.o[1]) / this.g), r = Math.ceil(R / this.g), part = from ? this.c[this.near(...from, 1.5)] : 0; let best = -1, bd = 1e9;
    for (let j = Math.max(0, j0 - r); j <= Math.min(this.h - 1, j0 + r); j++) for (let i = Math.max(0, i0 - r); i <= Math.min(this.w - 1, i0 + r); i++) { const k = j * this.w + i; if (!this.a[k] || part && this.c[k] !== part) continue; const e = (i - i0) ** 2 + (j - j0) ** 2 + (this.d[k] < 2 ? .8 : 0); if (e < bd) { bd = e; best = k; } } return best;
  }
  clear(p, q, m = 1) { const L = Math.hypot(q[0] - p[0], q[1] - p[1]), n = Math.ceil(L / this.g * 2); for (let i = 0; i <= n; i++) { const k = this.cell(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n); if (k < 0 || this.d[k] < m) return false; } return true; }
  /** smooth walking line from a to b ([x, z]), or null when there is no way */
  path(a, b) {
    this.prep(); const s = this.near(...a, 1.5), t = this.near(...b, 1, a); if (s < 0 || t < 0 || this.c[s] !== this.c[t]) return null;
    const { w, h, d } = this, n = w * h, G = new Float32Array(n).fill(1e9), from = new Int32Array(n).fill(-1), H = [], tx = t % w, ty = t / w | 0, est = i => { const x = Math.abs(i % w - tx), y = Math.abs((i / w | 0) - ty); return Math.max(x, y) + .414 * Math.min(x, y); };
    const push = (f, i) => { let k = H.length; H.push([f, i]); while (k) { const p = k - 1 >> 1; if (H[p][0] <= H[k][0]) break; [H[p], H[k]] = [H[k], H[p]]; k = p; } }, pop = () => { const o = H[0], e = H.pop(); if (H.length) { H[0] = e; let k = 0; for (; ;) { let c = 2 * k + 1; if (c >= H.length) break; if (c + 1 < H.length && H[c + 1][0] < H[c][0]) c++; if (H[k][0] <= H[c][0]) break; [H[c], H[k]] = [H[k], H[c]]; k = c; } } return o[1]; };
    G[s] = 0; push(est(s), s); const done = new Uint8Array(n); while (H.length) { const i = pop(); if (done[i]) continue; done[i] = 1; if (i === t) break; const x = i % w, y = i / w | 0; for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) { if (!dx && !dy) continue; const u = x + dx, v = y + dy; if (u < 0 || v < 0 || u >= w || v >= h) continue; const j = v * w + u; if (!d[j] || done[j] || dx && dy && (!d[y * w + u] || !d[v * w + x])) continue; const c = G[i] + (dx && dy ? 1.414 : 1) * (1 + (5 - d[j]) * .45); if (c < G[j]) { G[j] = c; from[j] = i; push(c + est(j), j); } } }
    if (from[t] < 0 && s !== t) return null; const P = []; for (let i = t; i >= 0; i = from[i]) P.push(this.at(i)); P.reverse(); P[0] = [a[0], a[1]]; if (this.ok(...b)) P[P.length - 1] = [b[0], b[1]];
    const S = [P[0]]; for (let i = 0; i < P.length - 1;) { let j = P.length - 1; while (j > i + 1 && !this.clear(P[i], P[j], 2)) j = j - i > 24 ? i + (j - i >> 1) : j - 1; S.push(P[j]); i = j; }
    let R = [S[0]]; for (let i = 1; i < S.length; i++) { const L = Math.hypot(S[i][0] - S[i - 1][0], S[i][1] - S[i - 1][1]), k = Math.max(1, Math.round(L / .1)); for (let q = 1; q <= k; q++) R.push([S[i - 1][0] + (S[i][0] - S[i - 1][0]) * q / k, S[i - 1][1] + (S[i][1] - S[i - 1][1]) * q / k]); }
    for (let it = 0; it < 40; it++) R = R.map((p, i) => { if (!i || i === R.length - 1) return p; const q = [(R[i - 1][0] + 2 * p[0] + R[i + 1][0]) / 4, (R[i - 1][1] + 2 * p[1] + R[i + 1][1]) / 4]; return this.ok(...q) ? q : p; });
    R.len = 0; for (let i = 1; i < R.length; i++) R.len += Math.hypot(R[i][0] - R[i - 1][0], R[i][1] - R[i - 1][1]); return R;
  }
}
const inside = (p, x, z) => { let c = false; for (let i = 0, j = p.length - 1; i < p.length; j = i++) if (p[i][1] > z !== p[j][1] > z && x < (p[j][0] - p[i][0]) * (z - p[i][1]) / (p[j][1] - p[i][1]) + p[i][0]) c = !c; return c; };
/** an outdoor place one can walk through: the podium garden or the courts */
export class Outdoor {
  constructor(d) { this.meta = { rooms: d.rooms, walk: d.walk }; this.y = d.y; this.out = true; this.nav = new Nav(d.walk); }
  roomAt(x, z) { return this.meta.rooms.findIndex(r => inside(r.p, x, z)); }
  collide(a, b) { const N = this.nav; if (N.ok(b.x, b.z)) return; if (N.ok(b.x, a.z)) b.z = a.z; else if (N.ok(a.x, b.z)) b.x = a.x; else { b.x = a.x; b.z = a.z; } }
}
/** can the eye travel along the floor from a to b? returns the last open point */
export function reach(place, a, b) {
  const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.ceil(L / .07), N = place.nav, g = N.g, ok = (x, z) => place.roomAt(x, z) >= 0 || N.ok(x, z) || N.ok(x + g * 1.7, z) || N.ok(x - g * 1.7, z) || N.ok(x, z + g * 1.7) || N.ok(x, z - g * 1.7); if (place.out) return b; let e = a;
  for (let i = 1; i <= n; i++) { const p = [a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n]; if (!ok(...p)) return e; e = p; } return b;
}
/** the direction with the longest open view from a point, as a camera yaw */
export function openYaw(place, x, z) { const d = [], n = 32; for (let i = 0; i < n; i++) { const a = i / n * Math.PI * 2, e = reach(place, [x, z], [x - Math.sin(a) * 9, z - Math.cos(a) * 9]); d.push(Math.hypot(e[0] - x, e[1] - z)); } let b = 0, s = -1; for (let i = 0; i < n; i++) { let q = 0; for (let k = -4; k <= 4; k++) q += Math.min(7, d[(i + k + n) % n]) * (1 - Math.abs(k) * .14); if (q > s) { s = q; b = i; } } return b / n * Math.PI * 2; }
