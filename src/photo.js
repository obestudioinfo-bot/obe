// Homes with path-traced pictures: from a few standing points Blender rendered everything in sight, once with daylight only and once with the lamps only.
// Here those pictures are thrown back onto the rooms from the points they were taken at, so the light is real wherever one looks, and it can still
// change with the time of day. Between the points the nearest two are blended; what a point could not see is left to the other one.
import * as THREE from 'three';
import { tex, get } from './loader.js';
import { U } from './materials.js';
const W = matchMedia('(pointer:coarse)').matches ? 2048 : 3072, KEEP = W < 3000 ? 4 : 6; let list = null;
export const photoHomes = async () => list ??= await get('photo/index.json').then(r => r.ok && !/html/.test(r.headers.get('content-type') || '') ? r.json() : {}).catch(() => ({}));
const blank = new THREE.DataTexture(new Uint8Array([128, 124, 118, 255]), 1, 1); blank.needsUpdate = true;
/** pixel sizes of the picture and of the screen, for bringing back the fine grain of materials */
export const P = { dA: { value: blank }, lA: { value: blank }, dB: { value: blank }, lB: { value: blank }, zA: { value: null }, zB: { value: null }, pA: { value: new THREE.Vector3() }, pB: { value: new THREE.Vector3() }, k: { value: 0 }, day: { value: new THREE.Vector3(1, 1, 1) }, lamp: { value: new THREE.Vector3(1, 1, 1) }, scr: { value: .001 }, pic: { value: 6.2832 / W } };
const VS = `varying vec3 vP;varying vec2 vT;uniform mat3 mT;void main(){vec4 p=vec4(position,1.);
#ifdef USE_INSTANCING
p=instanceMatrix*p;
#endif
p=modelMatrix*p;vP=p.xyz;
#ifdef MAP
vT=uv;
#endif
gl_Position=projectionMatrix*viewMatrix*p;}`;
const FS = `precision highp float;varying vec3 vP;varying vec2 vT;uniform sampler2D dA,lA,dB,lB,map;uniform samplerCube zA,zB;uniform vec3 pA,pB,day,lamp;uniform float k,scr,pic;
vec3 dec(vec3 v){v=pow(v,vec3(2.2));v=v/(1.004-v);return v*min(1.,3.4/max(max(v.r,v.g),max(v.b,.01)));}
vec2 eq(vec3 d){d=normalize(d);return vec2(atan(d.x,-d.z)/6.2831853+.5,acos(clamp(d.y,-1.,1.))/3.14159265);}
vec3 at(sampler2D D,sampler2D L,vec3 d){vec2 u=eq(d);return dec(textureLod(D,u,0.).rgb)*day+dec(textureLod(L,u,0.).rgb)*lamp;}
float see(samplerCube Z,vec3 d){float l=length(d),z=textureLod(Z,vec3(d.x,d.y,d.z),0.).r;return 1.-smoothstep(.03+.012*l,.09+.03*l,l-z);}
void main(){vec3 a=vP-pA,b=vP-pB;float va=1.,vb=0.;if(k>.0005){va=max(see(zA,a),.004)*(1.-k);vb=max(see(zB,b),.004)*k;}else if(k<-.5){va=1.;}
float w=vb/(va+vb);vec3 c=w<.999?at(dA,lA,a):vec3(0.);if(w>.001)c=mix(c,at(dB,lB,b),w);
#ifdef MAP
{vec2 s=vec2(textureSize(map,0)),x=dFdx(vT)*s,y=dFdy(vT)*s;float l=.5*log2(max(dot(x,x),dot(y,y))+1e-6),q=l+log2(max(pic*length(w<.5?a:b)/(scr*length(vP-cameraPosition)),1.));
if(q>max(l,0.)+.05){vec3 h=texture2D(map,vT).rgb,o=textureLod(map,vT,q).rgb;c*=clamp((h+.02)/(o+.02),.55,1.7);}}
#endif
gl_FragColor=vec4(c,1.);}`;
const DV = `varying vec3 vP;void main(){vec4 p=vec4(position,1.);
#ifdef USE_INSTANCING
p=instanceMatrix*p;
#endif
p=modelMatrix*p;vP=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}`;
export class Photo {
  /** F: the furnished flat, name: file prefix, spots: [{ r, x, z }] */
  constructor(F, name, spots, r) { this.F = F; this.r = r; this.name = name; this.y = F.y; this.S = spots.map((s, i) => ({ i, ...s, p: new THREE.Vector3(s.x, F.y + 1.56, s.z), used: 0 })); this.tick = 0; this.on = false; this.mats = new Map(); this.busy = 0; this.dist = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: DV, fragmentShader: 'precision highp float;varying vec3 vP;void main(){gl_FragColor=vec4(length(vP-cameraPosition),0.,0.,1.);}' }); }
  /** swaps every surface of the rooms for the picture; balconies, window panes and light halos stay as they are */
  dress() {
    this.old = []; const bal = this.F.rooms.filter(q => q.t === 'balcony').map(q => q.g), out = o => { for (let q = o; q && q !== this.F.group; q = q.parent) if (bal.includes(q)) return true; return false; };
    this.F.group.traverse(o => { if (!o.isMesh || out(o)) return; const m = o.material, s = m.userData.s; if (!s || o.name === 'pane') return; if (/^halo/.test(s.k || '')) { this.old.push([o, m, o.visible]); o.visible = false; return; }
      const map = m.map || null, side = m.side, key = (map ? map.uuid : '') + side; let q = this.mats.get(key); if (!q) { q = new THREE.ShaderMaterial({ uniforms: { ...P, map: { value: map } }, defines: map ? { MAP: 1 } : {}, vertexShader: VS, fragmentShader: FS, side }); q.userData.s = s; this.mats.set(key, q); } this.old.push([o, m, o.visible, o.renderOrder]); o.material = q; o.renderOrder = 0; }); this.on = true;
  }
  undress() { for (const [o, m, v, ro] of this.old || []) { o.material = m; o.visible = v; if (ro != null) o.renderOrder = ro; } this.old = null; this.on = false; }
  /** how far every surface is from a point, so that a picture is only used on what it saw */
  depth(s) {
    if (s.z_) return; const t = new THREE.WebGLCubeRenderTarget(512, { type: THREE.HalfFloatType, format: THREE.RedFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false }), c = new THREE.CubeCamera(.04, 60, t), S = new THREE.Scene(), g = this.F.group, home = g.parent, keep = []; S.background = new THREE.Color(60, 60, 60); S.overrideMaterial = this.dist; g.traverse(o => { if (o.isMesh && (o.name === 'pane' || /^halo/.test(o.material.userData.s?.k || ''))) { keep.push([o, o.visible]); o.visible = false; } }); c.position.copy(s.p); S.add(g, c); c.updateMatrixWorld(); const old = this.r.getRenderTarget(); c.update(this.r, S); this.r.setRenderTarget(old); home?.add(g); for (const [o, v] of keep) o.visible = v; s.z_ = t;
  }
  async load(s) {
    if (s.ready || s.wait) return s.wait; this.busy++; s.wait = (async () => { const o = { mip: false, repeat: true, aniso: 1 }, one = async l => { let t = await tex(`photo/${this.name}_${s.i}_${l}.webp`, o); if (!t) throw Error('no picture'); if (t.image.width > W) { const b = await createImageBitmap(t.image, { resizeWidth: W, resizeHeight: W / 2, resizeQuality: 'high' }); t.image.close?.(); t.dispose(); t = new THREE.Texture(b); t.flipY = false; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.wrapS = THREE.RepeatWrapping; t.needsUpdate = true; } return t; }; const [d, l] = await Promise.all([one('day'), one('lamp')]); if (this.gone) { d.dispose(); l.dispose(); return; } this.r.initTexture(d); this.r.initTexture(l); s.d = d; s.l = l; this.depth(s); s.ready = true; s.used = ++this.tick; const L = this.S.filter(q => q.ready).sort((a, b) => a.used - b.used); while (L.length > KEEP) this.free(L.shift()); this.fresh = true; })().finally(() => { s.wait = null; this.busy--; }); return s.wait;
  }
  free(s) { s.d?.dispose(); s.l?.dispose(); s.d = s.l = null; s.ready = false; }
  near(x, z) { return this.S.map(s => [Math.hypot(s.x - x, s.z - z), s]).sort((a, b) => a[0] - b[0]); }
  /** the standing point that belongs to a place on the floor: the nearest one of that room, or the place itself on a balcony */
  stand(c, from) { const r = this.F.roomAt(...c); if (this.F.meta.rooms[r]?.t === 'balcony') return c; const L = this.near(...c).filter(q => !q[1].bad), k = L.find(q => q[1].r === r) || L[0], far = Math.hypot(from[0] - k[1].x, from[1] - k[1].z); if (far < .3 && Math.hypot(c[0] - from[0], c[1] - from[1]) > 1.2) { const o = L.find(q => q !== k && q[0] < 2.2); if (o) return [o[1].x, o[1].z]; } return [k[1].x, k[1].z]; }
  /** chooses the two pictures for where the visitor stands; true when something changed */
  update(cam, h) {
    P.scr.value = 2 * Math.tan(cam.fov * .00872665) / h; const N = this.near(cam.position.x, cam.position.z); if (this.busy < 2) { const w = N.slice(0, KEEP - 1).find(q => !q[1].ready && !q[1].wait); if (w) this.load(w[1]).catch(() => { w[1].bad = 1; w[1].wait = Promise.resolve(); }); }
    const L = N.filter(q => q[1].ready), [a, b, c] = L; if (!a) return false; a[1].used = ++this.tick; if (b) b[1].used = this.tick; const f = d => 1 / (d * d + .004), wa = f(a[0]), wb = b ? Math.max(0, f(b[0]) - (c ? f(c[0]) : 0) * .9) : 0, k = a[0] < .04 ? 0 : wb / (wa + wb);
    P.dA.value = a[1].d; P.lA.value = a[1].l; P.zA.value = a[1].z_.texture; P.pA.value.copy(a[1].p); const q = b ? b[1] : a[1]; P.dB.value = q.d; P.lB.value = q.l; P.zB.value = q.z_.texture; P.pB.value.copy(q.p); P.k.value = b ? Math.max(k, a[0] < .04 ? 0 : .0006) : 0; const n = this.fresh; this.fresh = false; return n;
  }
  /** daylight follows the sky, the lamps the evening */
  light(s) { const v = U.sky.value, l = (v.x + v.y + v.z) / 3, t = Math.min(1.25, Math.max(.012, l * 1.15)); P.day.value.set(v.x, v.y, v.z).multiplyScalar(1 / Math.max(l, 1e-4)).lerp(new THREE.Vector3(1, 1, 1), .55).multiplyScalar(t * 5.8); P.lamp.value.set(.86, 1, 1.26).lerp(new THREE.Vector3(.92, 1, 1.12), s.lamp * .7).multiplyScalar(3.8 + .2 * s.lamp); }
  dispose() { this.gone = true; for (const s of this.S) { this.free(s); s.z_?.dispose(); s.z_ = null; } for (const m of this.mats.values()) m.dispose(); this.dist.dispose(); }
}
