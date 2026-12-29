// Homes with path-traced pictures: from a few standing points Blender rendered everything in sight, once with daylight only and once with the lamps only.
// Here those pictures are thrown back onto the rooms from the points they were taken at, so the light is real wherever one looks, and it can still
// change with the time of day. Between the points the nearest four are blended; what a point could not see is left to the others.
import * as THREE from 'three';
import { tex, get } from './loader.js';
import { U } from './materials.js';
const W = matchMedia('(pointer:coarse)').matches ? 2048 : 3072, KEEP = W < 3000 ? 4 : 6; let list = null;
export const photoHomes = async () => list ??= await get('photo/index.json').then(r => r.ok && !/html/.test(r.headers.get('content-type') || '') ? r.json() : {}).catch(() => ({}));
const blank = new THREE.DataTexture(new Uint8Array([128, 124, 118, 255]), 1, 1); blank.needsUpdate = true;
const M0 = [.06, .06, .06, .035, .025, .015], N4 = [0, 1, 2, 3], V3 = THREE.Vector3;
/** d, l: the daylight and the lamp picture of up to four points, z: what each of them saw, p: where it stands, w: its share; own: 1 when standing exactly on the first; amb: soft light for what none of them saw */
export const P = { ...Object.fromEntries(N4.flatMap(i => [['d' + i, { value: blank }], ['l' + i, { value: blank }], ['z' + i, { value: null }], ['p' + i, { value: new V3() }]])), w: { value: new THREE.Vector4(1, 0, 0, 0) }, own: { value: 1 }, amb: { value: new V3(.4, .38, .35) }, day: { value: new V3(1, 1, 1) }, lamp: { value: new V3(1, 1, 1) }, scr: { value: .001 }, top: { value: 3.4 }, pic: { value: 6.2832 / W } };
const P_ = () => P, VS = `varying vec3 vP;varying vec2 vT;uniform mat3 mT;
#ifdef OWN
attribute vec4 cd,cl;varying vec3 vD,vL;
#endif
void main(){vec4 p=vec4(position,1.);
#ifdef OWN
vD=cd.rgb;vL=cl.rgb;
#endif
#ifdef USE_INSTANCING
p=instanceMatrix*p;
#endif
p=modelMatrix*p;vP=p.xyz;
#ifdef MAP
vT=uv;
#endif
gl_Position=projectionMatrix*viewMatrix*p;}`;
const FS = `precision highp float;varying vec3 vP;varying vec2 vT;uniform sampler2D ${N4.map(i => `d${i},l${i}`)},map;uniform samplerCube ${N4.map(i => 'z' + i)};uniform vec3 ${N4.map(i => 'p' + i)},day,lamp,amb,tint;uniform vec4 w;uniform float own,scr,pic,top;
#ifdef OWN
varying vec3 vD,vL;
#endif
vec3 dec(vec3 v){v=pow(v,vec3(2.2));v=v/(1.004-v);return v*min(1.,3.4/max(max(v.r,v.g),max(v.b,.01)));}
vec2 eq(vec3 d){d=normalize(d);return vec2(atan(d.x,-d.z)/6.2831853+.5,acos(clamp(d.y,-1.,1.))/3.14159265);}
vec3 at(sampler2D D,sampler2D L,vec3 d){vec2 u=eq(d);vec3 a=dec(textureLod(D,u,0.).rgb);a*=min(1.,top/max(max(a.r,a.g),max(a.b,.01)));return a*day+dec(textureLod(L,u,0.).rgb)*lamp;}
float see(samplerCube Z,vec3 d){float l=length(d);vec3 n=d/l,a=normalize(abs(n.y)<.9?vec3(n.z,0.,-n.x):vec3(0.,-n.z,n.y)),b=cross(n,a);a*=${W > 3000 ? '.0024' : '.0045'};b*=${W > 3000 ? '.0024' : '.0045'};float z=min(min(textureLod(Z,n+a,0.).r,textureLod(Z,n-a,0.).r),min(textureLod(Z,n+b,0.).r,textureLod(Z,n-b,0.).r));return 1.-smoothstep(.03+.012*l,.08+.026*l,l-z);}
void main(){vec3 c=vec3(0.),d=vP-p0;float t=0.,s=0.,q=0.;
if(own>.999){c=at(d0,l0,d);q=length(d);t=1.;}else{
${N4.map(i => `if(w[${i}]>.002){d=vP-p${i};s=w[${i}]*${i ? '' : 'max(own,'}see(z${i},d)${i ? '' : ')'};if(s>.002){c+=at(d${i},l${i},d)*s;q+=length(d)*s;t+=s;}}`).join('\n')}}
#ifdef MAP
vec3 h=texture2D(map,vT).rgb;
if(t>.002){vec2 e=vec2(textureSize(map,0)),x=dFdx(vT)*e,y=dFdy(vT)*e;float l=.5*log2(max(dot(x,x),dot(y,y))+1e-6),m=l+log2(max(pic*q/t/(scr*length(vP-cameraPosition)),1.));
if(m>max(l,0.)+.05){vec3 o=textureLod(map,vT,m).rgb;c*=clamp((h+.02)/(o+.02),.55,1.7);}}
h*=tint;
#elif defined(OWN)
vec3 h=(dec(vD)*day+dec(vL)*lamp)/amb;
#else
vec3 h=tint;
#endif
if(own<=.999){float f=.03*(1.-smoothstep(.0,.12,t));c=(c+h*amb*f)/max(t+f,1e-4);}
gl_FragColor=vec4(c,1.);}`;
const DV = `varying vec3 vP;void main(){vec4 p=vec4(position,1.);
#ifdef USE_INSTANCING
p=instanceMatrix*p;
#endif
p=modelMatrix*p;vP=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}`;
export class Photo {
  /** F: the furnished flat, name: file prefix, spots: [{ r, x, z }] */
  constructor(F, name, spots, r, hd) { this.hd = hd; this.F = F; this.r = r; this.name = name; this.y = F.y; this.S = spots.map((s, i) => ({ i, ...s, p: new THREE.Vector3(s.x, F.y + 1.56, s.z), used: 0 })); this.tick = 0; this.on = false; this.mats = new Map(); this.busy = 0; this.dist = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: DV, fragmentShader: 'precision highp float;varying vec3 vP;void main(){gl_FragColor=vec4(length(vP-cameraPosition),0.,0.,1.);}' }); }
  /** swaps every surface of the rooms for the picture; balconies, window panes and light halos stay as they are */
  dress() {
    if (this.hd) { this.furnish(); for (const s of this.S) if (s.ready) this.depth(s); }
    this.old = []; const bal = this.F.rooms.filter(q => q.t === 'balcony').map(q => q.g), out = o => { for (let q = o; q && q !== this.F.group; q = q.parent) if (bal.includes(q)) return true; return false; };
    this.F.group.traverse(o => { if (!o.isMesh || o.name === 'hd' || out(o)) return; const m = o.material, s = m.userData.s; if (!s || o.name === 'pane') return; if (/^halo/.test(s.k || '')) { this.old.push([o, m, o.visible]); o.visible = false; return; }
      const map = m.map || null, side = m.side, tint = (m.color || new THREE.Color(1, 1, 1)).clone().multiplyScalar(s.e ? 3 : 1), key = (map ? map.uuid : '') + side + tint.getHexString() + (s.e ? 'e' : ''); let q = this.mats.get(key); if (!q) { q = new THREE.ShaderMaterial({ uniforms: { ...P, map: { value: map }, tint: { value: tint } }, defines: map ? { MAP: 1 } : {}, vertexShader: VS, fragmentShader: FS, side }); q.userData.s = s; this.mats.set(key, q); } this.old.push([o, m, o.visible, o.renderOrder]); o.material = q; o.renderOrder = 0; }); this.on = true;
  }
  /** rooms furnished in full detail in Blender: their own pieces go, and the light copy of the new shapes wears the pictures instead */
  furnish() {
    const { rooms, keep, tone, n, t, lo, hi, block } = this.hd, B = this.hdb, F = this.F, q = new Uint16Array(B, 0, n * 4), P = new Float32Array(n * 3), g = new THREE.BufferGeometry(); for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) P[i * 3 + k] = lo[k] + (hi[k] - lo[k]) * q[i * 4 + k] / 65535;
    g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setIndex(new THREE.BufferAttribute(new Uint32Array(B, n * 8, t * 3), 1)); const c = new THREE.InterleavedBuffer(new Uint8Array(B, n * 8 + t * 12, n * 8), 8); g.setAttribute('cd', new THREE.InterleavedBufferAttribute(c, 4, 0, true)); g.setAttribute('cl', new THREE.InterleavedBufferAttribute(c, 4, 4, true)); this.hdb = null; this.gone_ = [];
    F.group.traverse(o => { if (!o.isMesh) return; let q = o; while (q && !/^room/.test(q.name)) q = q.parent; if (!q || !rooms.includes(+q.name.slice(4)) || keep.includes(o.name) || tone.includes(o.material.userData.s?.c)) return; this.gone_.push([o, o.visible]); o.visible = false; });
    const m = new THREE.ShaderMaterial({ uniforms: { ...P_(), map: { value: null }, tint: { value: new THREE.Color('#b9ab98') } }, defines: { OWN: 1 }, vertexShader: VS, fragmentShader: FS, side: THREE.DoubleSide }); m.userData.s = { k: 'hd' }; this.mats.set('hd', m); const o = this.piece = new THREE.Mesh(g, m); o.name = 'hd'; o.position.y = F.y; F.group.add(o); o.updateMatrixWorld(true);
    F.block?.(block);
  }
  undress() { if (this.piece) { this.piece.removeFromParent(); this.piece.geometry.dispose(); this.piece = null; for (const [o, v] of this.gone_) o.visible = v; } for (const [o, m, v, ro] of this.old || []) { o.material = m; o.visible = v; if (ro != null) o.renderOrder = ro; } this.old = null; this.on = false; }
  /** how far every surface is from a point, so that a picture is only used on what it saw */
  depth(s) {
    if (s.z_) return; const t = new THREE.WebGLCubeRenderTarget(W > 3000 ? 1024 : 512, { type: THREE.HalfFloatType, format: THREE.RedFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false }), c = new THREE.CubeCamera(.04, 60, t), S = new THREE.Scene(), g = this.F.group, home = g.parent, keep = []; S.background = new THREE.Color(60, 60, 60); S.overrideMaterial = this.dist; g.traverse(o => { if (o.isMesh && (o.name === 'pane' || /^halo/.test(o.material.userData.s?.k || ''))) { keep.push([o, o.visible]); o.visible = false; } }); c.position.copy(s.p); S.add(g, c); c.updateMatrixWorld(); const old = this.r.getRenderTarget(); c.update(this.r, S); this.r.setRenderTarget(old); home?.add(g); for (const [o, v] of keep) o.visible = v; s.z_ = t;
  }
  /** the extra sharp pair for the point one stands on; at most two are kept */
  sharpen(s) {
    if (W < 3000 || !s.h || s.H || s.hw) return; s.hw = 1; this.busy++; (async () => { const o = { mip: false, repeat: true, aniso: 1 }, d = await tex(`photo/${this.name}_${s.i}_hday.webp`, o), l = await tex(`photo/${this.name}_${s.i}_hlamp.webp`, o); if (!d || !l || this.gone) { d?.dispose(); l?.dispose(); return; } this.r.initTexture(d); await new Promise(r => setTimeout(r, 30)); this.r.initTexture(l); s.H = [d, l]; this.sharp = (this.sharp || []).filter(q => q !== s); this.sharp.push(s); while (this.sharp.length > 2) this.blunt(this.sharp.shift()); this.fresh = true; })().catch(() => {}).finally(() => { this.busy--; });
  }
  blunt(s) { s.H?.forEach(t => t.dispose()); s.H = null; s.hw = 0; }
  async load(s) {
    if (s.ready || s.wait) return s.wait; this.busy++; s.wait = (async () => { const o = { mip: false, repeat: true, aniso: 1 }, one = async l => { let t = await tex(`photo/${this.name}_${s.i}_${l}.webp`, o); if (!t) throw Error('no picture'); if (t.image.width > W) { const b = await createImageBitmap(t.image, { resizeWidth: W, resizeHeight: W / 2, resizeQuality: 'high' }); t.image.close?.(); t.dispose(); t = new THREE.Texture(b); t.flipY = false; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.wrapS = THREE.RepeatWrapping; t.needsUpdate = true; } return t; }; const [d, l] = await Promise.all([one('day'), one('lamp')]); if (this.gone) { d.dispose(); l.dispose(); return; } this.r.initTexture(d); this.r.initTexture(l); s.d = d; s.l = l; if (this.on || !this.hd) this.depth(s); /* else dress() does it, once the new pieces stand in the room */ s.ready = true; s.used = ++this.tick; const L = this.S.filter(q => q.ready).sort((a, b) => a.used - b.used); while (L.length > KEEP) this.free(L.shift()); this.fresh = true; })().finally(() => { s.wait = null; this.busy--; }); return s.wait;
  }
  free(s) { this.blunt(s); s.d?.dispose(); s.l?.dispose(); s.d = s.l = null; s.ready = false; }
  /** fetches what the high-detail room needs before it is shown */
  async ready() { if (this.hd) try { this.hdb = await (await get(`photo/${this.name}_hd.bin`)).arrayBuffer(); } catch { this.hd = null; } }
  near(x, z) { return this.S.map(s => [Math.hypot(s.x - x, s.z - z), s]).sort((a, b) => a[0] - b[0]); }
  /** where one stands on arriving in a room */
  home(r) { return this.S.find(s => s.r === r && s.yaw != null && !s.bad); }
  /** the standing point that belongs to a place on the floor: the nearest one of that room, or the place itself on a balcony */
  stand(c, from) { const r = this.F.roomAt(...c); if (this.F.meta.rooms[r]?.t === 'balcony') return c; const L = this.near(...c).filter(q => !q[1].bad), k = L.find(q => q[1].r === r) || L[0], far = Math.hypot(from[0] - k[1].x, from[1] - k[1].z); if (far < .3 && Math.hypot(c[0] - from[0], c[1] - from[1]) > 1.2) { const o = L.find(q => q !== k && q[0] < 2.2); if (o) return [o[1].x, o[1].z]; } return [k[1].x, k[1].z]; }
  /** chooses the two pictures for where the visitor stands; true when something changed */
  update(cam, h) {
    P.scr.value = 2 * Math.tan(cam.fov * .00872665) / h; const N = this.near(cam.position.x, cam.position.z); if (this.busy < 2) { const w = N.slice(0, KEEP - 1).find(q => !q[1].ready && !q[1].wait); if (w) this.load(w[1]).catch(() => { w[1].bad = 1; w[1].wait = Promise.resolve(); }); }
    const L = N.filter(q => q[1].ready); if (!L.length) return false; const f = d => (d * d + .01) ** -1.5, end = L[4] ? f(L[4][0]) : 0, w = N4.map(i => L[i] ? Math.max(0, f(L[i][0]) - end) : 0), all = w.reduce((a, v) => a + v, 0); this.m = [0, 0, 0, 0, 0, 0];
    for (const i of N4) { const s = (L[i] || L[0])[1], k = w[i] / all; if (L[i]) s.used = ++this.tick; P['d' + i].value = s.H?.[0] || s.d; P['l' + i].value = s.H?.[1] || s.l; P['z' + i].value = s.z_.texture; P['p' + i].value.copy(s.p); P.w.value.setComponent(i, k); (s.m || M0).forEach((v, j) => { this.m[j] += v * k; }); }
    { const s = L[0][1]; P.pic.value = 6.2832 / (s.H ? s.H[0].image.width : W); if (L[0][0] < .02) this.sharpen(s); }
    P.own.value = L[0][0] < .02 ? 1 : Math.min(.99, Math.exp(-((L[0][0] / .12) ** 2))); if (!this.m0) { this.m0 = 1; this.e = 0; } const n = this.expose() || this.fresh; this.fresh = false; return n;
  }
  /** daylight follows the sky and all but goes out at night (top: so do the bright sky behind a curtain and its reflections, which would linger longest); the lamps follow the evening */
  light(s) { const v = U.sky.value, l = (v.x + v.y + v.z) / 3, t = Math.min(1.1, Math.max(.0025, l * l * 2.05)); P.top.value = .35 + 3.05 * Math.min(1, t * t * 1.6); this.K = [new THREE.Vector3(v.x, v.y, v.z).multiplyScalar(1 / Math.max(l, 1e-4)).lerp(new THREE.Vector3(1, 1, 1), .6).multiplyScalar(t * 5.8), new THREE.Vector3(.86, 1, 1.26).lerp(new THREE.Vector3(.92, 1, 1.12), s.lamp * .7).multiplyScalar(3.8 + .2 * s.lamp)]; this.aim = .37 - .16 * s.lamp; this.e = 0; this.expose(); }
  /** like the eye: dim rooms open up a little, bright ones settle. m: how bright the pictures around the visitor are; true while it is still adapting */
  expose() { if (!this.K) return false; const [d, l] = this.K, m = this.m || M0, x = Math.min(1.9, Math.max(.9, Math.sqrt(this.aim / (m[1] * d.y + m[4] * l.y + .01)))), o = this.e || x; this.e = Math.abs(x - o) < .004 ? x : o + (x - o) * .09; P.day.value.copy(d).multiplyScalar(this.e); P.lamp.value.copy(l).multiplyScalar(this.e); P.amb.value.set(m[0] * d.x + m[3] * l.x, m[1] * d.y + m[4] * l.y, m[2] * d.z + m[5] * l.z).multiplyScalar(1.6 * this.e); return this.e !== x; }
  dispose() { this.gone = true; for (const s of this.S) { this.free(s); s.z_?.dispose(); s.z_ = null; } for (const m of this.mats.values()) m.dispose(); this.dist.dispose(); }
}
