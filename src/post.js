// HDR pipeline: MSAA beauty + N8AO -> bloom -> grade -> still-camera accumulation (offline-like AA)
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { N8AOPass } from 'n8ao';
const VS = 'varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}';
const Grade = { uniforms: { tDiffuse: { value: null }, exposure: { value: 1 }, vig: { value: .22 }, time: { value: 0 }, blur: { value: 0 } }, vertexShader: VS.replace('vec4(position.xy,0.,1.)', 'projectionMatrix*modelViewMatrix*vec4(position,1.)'),
  fragmentShader: `uniform sampler2D tDiffuse;uniform float exposure,vig,time,blur;varying vec2 vUv;
  vec3 fit(vec3 v){vec3 a=v*(v+.0245786)-.000090537,b=v*(.983729*v+.4329510)+.238081;return a/b;}
  vec3 aces(vec3 c){const mat3 A=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777),B=mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602);return clamp(B*fit(A*c),0.,1.);}
  void main(){vec2 p=vUv-.5;vec3 c=texture2D(tDiffuse,vUv).rgb;if(blur>.001){c=vec3(0.);for(int i=0;i<10;i++)c+=texture2D(tDiffuse,.5+p*(1.-blur*float(i)/9.)).rgb;c*=.1;}
    c*=exposure*1.55;c=aces(c);float l=dot(c,vec3(.2126,.7152,.0722));c=mix(vec3(l),c,1.10);c=pow(max(c,0.),vec3(1./2.2));c*=1.-vig*smoothstep(.35,1.05,length(p*vec2(1.,.92))*1.35);gl_FragColor=vec4(c,1.);}` };
export class Post {
  constructor(r, scene, cam) {
    this.r = r; this.cam = cam; const rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }); this.comp = new EffectComposer(r, rt); this.comp.renderToScreen = false;
    const ao = this.ao = new N8AOPass(scene, cam, 4, 4); Object.assign(ao.configuration, { aoRadius: 2.2, distanceFalloff: .7, intensity: 2.6, gammaCorrection: false, halfRes: false, transparencyAware: false }); ao.setQualityMode('Medium'); try { ao.beautyRenderTarget.samples = 4; } catch { }
    this.bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), .16, .55, 1.0); this.grade = new ShaderPass(Grade); this.comp.addPass(ao); this.comp.addPass(this.bloom); this.comp.addPass(this.grade);
    const mk = () => new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false }); this.A = mk(); this.B = mk(); this.n = 0; this.prev = new THREE.Matrix4();
    this.mix = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: { a: { value: null }, b: { value: null }, k: { value: 1 } }, vertexShader: VS, fragmentShader: 'uniform sampler2D a,b;uniform float k;varying vec2 vUv;void main(){gl_FragColor=mix(texture2D(a,vUv),texture2D(b,vUv),k);}', depthTest: false, depthWrite: false }));
    this.out = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: { a: { value: null } }, vertexShader: VS, fragmentShader: 'uniform sampler2D a;varying vec2 vUv;float h(vec2 p){return fract(52.9829189*fract(dot(p,vec2(.06711056,.00583715))));}void main(){vec3 c=texture2D(a,vUv).rgb;gl_FragColor=vec4(c+(h(gl_FragCoord.xy)-.5)/255.,1.);}', depthTest: false, depthWrite: false }));
  }
  size(w, h, pr) { this.comp.setPixelRatio(pr); this.comp.setSize(w, h); const W = Math.floor(w * pr), H = Math.floor(h * pr); this.A.setSize(W, H); this.B.setSize(W, H); this.W = W; this.H = H; this.n = -1; }
  halton(i, b) { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; }
  render(still = true) {
    const c = this.cam, r = this.r; c.updateMatrixWorld(); const moved = !still || !this.prev.equals(c.matrixWorld) || this.fov !== c.fov; this.prev.copy(c.matrixWorld); this.fov = c.fov; this.n = moved ? 0 : this.n + 1;
    if (this.n) c.setViewOffset(this.W, this.H, this.halton(this.n % 16 + 1, 2) - .5, this.halton(this.n % 16 + 1, 3) - .5, this.W, this.H); else c.clearViewOffset();
    this.comp.render(); c.clearViewOffset(); const src = this.comp.readBuffer.texture; let show = src;
    if (this.n) { const u = this.mix.material.uniforms; u.a.value = this.A.texture; u.b.value = src; u.k.value = Math.max(1 / (this.n + 1), .07); r.setRenderTarget(this.B); this.mix.render(r);[this.A, this.B] = [this.B, this.A]; show = this.A.texture; }
    else { const u = this.mix.material.uniforms; u.a.value = src; u.b.value = src; u.k.value = 1; r.setRenderTarget(this.A); this.mix.render(r); }
    r.setRenderTarget(null); this.out.material.uniforms.a.value = show; this.out.render(r);
  }
}
