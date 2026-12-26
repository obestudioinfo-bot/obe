// Two ways to draw a frame. motion(): one light pass, sized to what the device can hold at full speed. refine(): once the
// picture is at rest, a few jittered full-quality frames with ambient occlusion are blended in, then drawing stops.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { N8AOPass } from 'n8ao';
const VS = 'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}', quad = (u, f) => new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: Object.fromEntries(Object.entries(u).map(([k, v]) => [k, { value: v }])), vertexShader: VS, fragmentShader: 'varying vec2 vUv;' + f, depthTest: false, depthWrite: false, toneMapped: false }));
const hf = (o = {}) => new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false, ...o });
export class Post {
  constructor(r, scene, cam) {
    this.r = r; this.scene = scene; this.cam = cam; this.useAO = true; this.max = 16; this.n = 0; this.has = false;
    this.fast = hf({ depthBuffer: true, samples: 4 }); this.full = hf({ depthBuffer: true, samples: 2 }); this.comp = new EffectComposer(r, hf()); this.comp.renderToScreen = false; const ao = this.ao = new N8AOPass(scene, cam, 4, 4); Object.assign(ao.configuration, { aoRadius: 2.2, distanceFalloff: .7, intensity: 2.6, gammaCorrection: false, halfRes: true, transparencyAware: false }); ao.setQualityMode('Low'); this.comp.addPass(ao);
    this.g = [hf(), hf(), hf(), hf()]; this.A = hf(); this.B = hf(); this.M = hf(); this.bloom = { strength: .1 }; this.rays = { k: 0, p: new THREE.Vector2(.5, .5), c: new THREE.Vector3(1, .8, .6) }; this.g.push(hf(), hf());
    this.pick = quad({ t: null, px: new THREE.Vector2() }, 'uniform sampler2D t;uniform vec2 px;vec3 b(vec2 o){vec3 c=min(texture2D(t,vUv+o*px).rgb,vec3(24.));return c*smoothstep(1.,1.6,dot(c,vec3(.2126,.7152,.0722)));}void main(){gl_FragColor=vec4((b(vec2(-1.,-1.))+b(vec2(1.,-1.))+b(vec2(-1.,1.))+b(vec2(1.,1.)))*.25,1.);}');
    this.blur = quad({ t: null, d: new THREE.Vector2() }, 'uniform sampler2D t;uniform vec2 d;void main(){vec3 c=texture2D(t,vUv).rgb*.227;c+=(texture2D(t,vUv+d*1.385).rgb+texture2D(t,vUv-d*1.385).rgb)*.3162;c+=(texture2D(t,vUv+d*3.231).rgb+texture2D(t,vUv-d*3.231).rgb)*.0703;gl_FragColor=vec4(c,1.);}');
    // light shafts: bright sky near the sun is smeared away from it, so buildings and trees cut dark shafts into the haze
    this.shaft = quad({ t: null, p: new THREE.Vector2(), len: .9, first: 1, asp: 1.6 }, `uniform sampler2D t;uniform vec2 p;uniform float len,first,asp;void main(){vec2 d=(p-vUv)*len/${'${N}'}.;vec2 u=vUv;vec3 c=vec3(0.);float w=1.,W=0.;float j=fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584))));u+=d*j*first;for(int i=0;i<${'${N}'};i++){vec3 s=texture2D(t,u).rgb;if(first>.5){float l=dot(s,vec3(.21,.72,.07));vec2 q=(u-p)*vec2(asp,1.);s=min(s,vec3(6.))*smoothstep(.35,1.1,l)*exp(-dot(q,q)*3.2);}c+=s*w;W+=w;w*=.965;u+=d;}gl_FragColor=vec4(c/W,1.);}`.replaceAll('${N}', '20'));
    this.grade = quad({ ray: null, rk: new THREE.Vector3(), lift: new THREE.Vector3(), gain: new THREE.Vector3(1, 1, 1), sat: 1.1, con: 0, t: null, b1: null, b2: null, exposure: 1, bloom: 0, sharp: 0, px: new THREE.Vector2() }, `uniform sampler2D t,b1,b2,ray;uniform float exposure,bloom,sharp,sat,con;uniform vec2 px;uniform vec3 rk,lift,gain;
      vec3 fit(vec3 v){vec3 a=v*(v+.0245786)-.000090537,b=v*(.983729*v+.4329510)+.238081;return a/b;}
      vec3 aces(vec3 c){const mat3 A=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777),B=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602);return clamp(B*fit(A*c),0.,1.);}
      vec3 look(vec3 c){c+=bloom*(texture2D(b1,vUv).rgb*1.5+texture2D(b2,vUv).rgb*2.);if(rk.x+rk.y+rk.z>.001)c+=texture2D(ray,vUv).rgb*rk;c=aces(c*exposure*1.55);float l=dot(c,vec3(.2126,.7152,.0722));c=pow(max(mix(vec3(l),c,sat),0.),vec3(1./2.2));c=mix(c,c*c*(3.-2.*c),con);l=dot(c,vec3(.3,.59,.11));return max(c*mix(vec3(1.),gain,smoothstep(.0,.55,l))+lift*(1.-smoothstep(.0,.6,l)),0.);}
      float h(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}
      void main(){vec3 c=texture2D(t,vUv).rgb;if(sharp>0.){vec3 a=texture2D(t,vUv+vec2(px.x,0.)).rgb,b=texture2D(t,vUv-vec2(px.x,0.)).rgb,d=texture2D(t,vUv+vec2(0.,px.y)).rgb,e=texture2D(t,vUv-vec2(0.,px.y)).rgb,lo=min(c,min(min(a,b),min(d,e))),hi=max(c,max(max(a,b),max(d,e)));c=clamp(c+(c*4.-a-b-d-e)*sharp,lo,hi);}c=look(c);
        vec2 p=vUv-.5;c*=1.-.22*smoothstep(.35,1.05,length(p*vec2(1.,.92))*1.35);gl_FragColor=vec4(c+(h(gl_FragCoord.xy)-.5)/255.,1.);}`);
    this.grade.uniforms = this.grade.material.uniforms; this.mix = quad({ a: null, b: null, k: 1 }, 'uniform sampler2D a,b;uniform float k;void main(){gl_FragColor=mix(texture2D(a,vUv),texture2D(b,vUv),k);}'); this.copy = quad({ a: null }, 'uniform sampler2D a;void main(){gl_FragColor=texture2D(a,vUv);}');
  }
  /** w,h: size at rest in pixels; s: share of it used while moving */
  size(w, h, s = 1) { this.W = w; this.H = h; this.comp.setPixelRatio(1); this.comp.setSize(w, h); this.full.setSize(w, h); this.A.setSize(w, h); this.B.setSize(w, h); this.M.setSize(w, h); this.scale(s); }
  scale(s, samples = this.fast.samples) { this.s = s; if (samples !== this.fast.samples) { this.fast.dispose(); this.fast.samples = samples; } this.fast.setSize(Math.max(2, Math.round(this.W * s)), Math.max(2, Math.round(this.H * s))); const w = Math.max(2, this.W * .25 | 0), h = Math.max(2, this.H * .25 | 0); this.g[0].setSize(w, h); this.g[1].setSize(w, h); this.g[2].setSize(w >> 2 || 1, h >> 2 || 1); this.g[3].setSize(w >> 2 || 1, h >> 2 || 1); this.g[4].setSize(w, h); this.g[5].setSize(w, h); this.n = 0; this.has = false; }
  to(q, rt) { this.r.setRenderTarget(rt); q.render(this.r); }
  finish(tex, w, h, out, sharp) {
    const g = this.g, P = this.pick.material.uniforms, B = this.blur.material.uniforms, G = this.grade.uniforms, st = this.bloom.strength; if (st > .001) { P.t.value = tex; P.px.value.set(1 / w, 1 / h); this.to(this.pick, g[0]); const pass = (a, b) => { B.t.value = a.texture; B.d.value.set(1 / a.width, 0); this.to(this.blur, b); B.t.value = b.texture; B.d.value.set(0, 1 / a.height); this.to(this.blur, a); }; pass(g[0], g[1]); B.t.value = g[0].texture; B.d.value.set(1 / g[2].width * .5, 0); this.to(this.blur, g[2]); pass(g[2], g[3]); }
    const Y = this.rays; if (Y.k > .004) { const V = this.shaft.material.uniforms; V.p.value.copy(Y.p); V.asp.value = w / h; V.t.value = tex; V.len.value = .92; V.first.value = 1; this.to(this.shaft, g[4]); V.t.value = g[4].texture; V.len.value = .14; V.first.value = 0; this.to(this.shaft, g[5]); G.ray.value = g[5].texture; G.rk.value.copy(Y.c).multiplyScalar(Y.k); } else G.rk.value.set(0, 0, 0);
    G.t.value = tex; G.b1.value = g[0].texture; G.b2.value = g[2].texture; G.bloom.value = st; G.sharp.value = sharp; G.px.value.set(1 / w, 1 / h); this.to(this.grade, out);
  }
  motion() { const r = this.r, f = this.fast; this.cam.clearViewOffset(); this.cam.updateMatrixWorld(); r.setRenderTarget(f); r.clear(); r.render(this.scene, this.cam); this.finish(f.texture, f.width, f.height, null, this.s < .97 ? .14 : 0); r.setRenderTarget(null); this.n = 0; this.has = true; }
  /** shows the finished picture again, so moving things can be drawn over it */
  hold() { this.copy.material.uniforms.a.value = this.n < 5 ? this.M.texture : this.A.texture; this.to(this.copy, null); }
  get done() { return this.n >= this.max; }
  halton(i, b) { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; }
  refine() {
    const r = this.r, c = this.cam, W = this.W, H = this.H; if (!this.has) this.motion(); if (!this.n) { const f = this.fast; this.finish(f.texture, f.width, f.height, this.M, this.s < .97 ? .14 : 0); } const n = ++this.n; this.soft?.(n); c.updateMatrixWorld(); c.setViewOffset(W, H, this.halton(n % 20 + 1, 2) - .5, this.halton(n % 20 + 1, 3) - .5, W, H); let t;
    if (this.useAO) { this.comp.render(); t = this.comp.readBuffer.texture; } else { r.setRenderTarget(this.full); r.clear(); r.render(this.scene, c); t = this.full.texture; } c.clearViewOffset(); this.full2 ??= hf(); if (this.full2.width !== W || this.full2.height !== H) this.full2.setSize(W, H); this.finish(t, W, H, this.full2, 0);
    const u = this.mix.material.uniforms, K = this.copy.material.uniforms; if (n === 1) { K.a.value = this.full2.texture; this.to(this.copy, this.A); } else { u.a.value = this.A.texture; u.b.value = this.full2.texture; u.k.value = 1 / n; this.to(this.mix, this.B);[this.A, this.B] = [this.B, this.A]; }
    if (n < 5) { u.a.value = this.M.texture; u.b.value = this.A.texture; u.k.value = n / 5; this.to(this.mix, null); } else { K.a.value = this.A.texture; this.to(this.copy, null); } r.setRenderTarget(null);
  }
}
