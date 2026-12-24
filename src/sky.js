// Time of day: sun path for Navi Mumbai, sky colours, clouds, image based light.
import * as THREE from 'three'; import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
const V = (...a) => new THREE.Vector3(...a), C = h => { const c = new THREE.Color(h); return V(c.r, c.g, c.b); };
// plan north points to the upper left of the sheet
const EAST = V(1, 0, -1).normalize(), SOUTH = V(1, 0, 1).normalize(), UP = V(0, 1, 0);
export function sunDir(h, out = V()) { const a = (h - 12.35) / 12 * Math.PI, lat = 19 * Math.PI / 180, dec = -10 * Math.PI / 180;
  const up = Math.sin(lat) * Math.sin(dec) + Math.cos(lat) * Math.cos(dec) * Math.cos(a), e = -Math.cos(dec) * Math.sin(a), s = Math.sin(lat) * Math.cos(dec) * Math.cos(a) - Math.cos(lat) * Math.sin(dec);
  return out.set(0, 0, 0).addScaledVector(EAST, e).addScaledVector(SOUTH, s).addScaledVector(UP, up).normalize(); }
//      elev  zenith        horizon(sun)   horizon(away) sky*  sunColour  sun*  cloud lit   cloud dark  lamp  exposure
const K = [
  [-14, C('#0a1430'), C('#1b2a4a'), C('#13203f'), .62, C('#8fa8ff'), .0, C('#26324f'), C('#0e162a'), 1, 1.75],
  [-6, C('#23397a'), C('#ff8f4d'), C('#56527c'), .62, C('#ff8a52'), .0, C('#e08a6a'), C('#33365e'), 1, 1.5],
  [-1, C('#2450a0'), C('#ff9c58'), C('#7d7fa8'), .5, C('#ff8a48'), .5, C('#ff9f76'), C('#4a4f77'), .85, 1.15],
  [5, C('#2f6cc0'), C('#ffc583'), C('#a9b4cf'), .8, C('#ffb070'), 4.6, C('#ffd9ae'), C('#7d86a5'), .3, 1.05],
  [16, C('#2f7bd4'), C('#d5e6f2'), C('#b9d3ea'), 1.0, C('#ffdfb8'), 8.2, C('#fffaf0'), C('#a3b4ca'), 0, .76],
  [45, C('#2672d2'), C('#cfe5f5'), C('#c0dcf2'), 1.1, C('#fff1dc'), 9.6, C('#ffffff'), C('#aebfd3'), 0, .6],
];
const NOISE = `float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<6;i++){s+=a*vn(p);p=mat2(1.6,1.2,-1.2,1.6)*p+7.3;a*=.5;}return s;}`;
export class Sky {
  constructor(renderer, scene) {
    this.r = renderer; this.scene = scene; const u = this.u = { zen: { value: V() }, hs: { value: V() }, ha: { value: V() }, sun: { value: V() }, sc: { value: V() }, cl: { value: V() }, cd: { value: V() }, ground: { value: V() }, night: { value: 0 }, disc: { value: 1 }, env: { value: 0 }, tSky: { value: null } };
    this.mat = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: true, fog: false, uniforms: u,
      vertexShader: `varying vec3 d;varying vec2 uv0;void main(){d=position;uv0=uv;\n#ifdef BAKE\ngl_Position=vec4(position.xy,0.,1.);return;\n#endif\nvec4 p=projectionMatrix*mat4(mat3(modelViewMatrix))*vec4(position,1.);gl_Position=p.xyww;gl_Position.z=p.w*.999999;}`,
      fragmentShader: `varying vec3 d;varying vec2 uv0;uniform sampler2D tSky;uniform vec3 zen,hs,ha,sun,sc,cl,cd,ground;uniform float night,disc,env;${NOISE}
      vec4 paint(vec3 v){float K=0.;float y=max(v.y,0.);vec2 sh=normalize(sun.xz+1e-4);float az=dot(normalize(v.xz+1e-5),sh)*.5+.5;
        float mu=max(dot(v,sun),0.);vec3 hor=mix(ha,hs,smoothstep(.25,1.,az));
        vec3 c=mix(hor,zen,1.-pow(1.-min(y*1.12,1.),3.2));c=mix(c,hor*1.06,exp(-y*9.)*.55);
        c+=sc*(pow(mu,6.)*.10+pow(mu,60.)*.22);
        if(v.y>0.){vec2 p=v.xz/(v.y+.16);float n=fbm(p*1.15+vec2(3.1,.7)),m=fbm(p*2.6-4.);float k=smoothstep(.46,.78,n*.72+m*.34);
          float thick=smoothstep(.5,.95,n*.72+m*.34);float n2=fbm((p-sh*.10)*1.15+vec2(3.1,.7));float lit=clamp((n-n2)*3.2+.62,0.,1.);
          vec3 cc=mix(cd,cl,lit)*mix(1.,.86,thick)+sc*pow(mu,10.)*.25;cc=mix(cc,hor,exp(-y*6.)*.7);c=mix(c,cc,k*.82*smoothstep(0.,.09,v.y));K=k;}return vec4(c,K);}
      vec3 horizon(vec3 v){return mix(ha,hs,smoothstep(.25,1.,dot(normalize(v.xz+1e-5),normalize(sun.xz+1e-4))*.5+.5));}
      #ifdef BAKE
      void main(){float a=(uv0.x-.5)*6.2831853,y=uv0.y*uv0.y,q=sqrt(max(1.-y*y,0.));gl_FragColor=paint(vec3(cos(a)*q,y,sin(a)*q));}
      #else
      void main(){vec3 v=normalize(d),hor=horizon(v);vec4 q0=textureLod(tSky,vec2(atan(v.z,v.x)/6.2831853+.5,sqrt(clamp(v.y,.000004,1.))),0.);vec3 c=q0.rgb;float k=q0.a;
        if(v.y>0.&&night>.01){vec2 sp=v.xz/(v.y+.35)*150.;float st=step(.9965,h21(floor(sp)))*smoothstep(.42,.0,length(fract(sp)-.5));c+=st*night*(1.-k)*1.1*smoothstep(.05,.4,v.y);}
        {vec3 m=normalize(vec3(.874,.148,-.4625));float q=dot(v,m);float e=acos(clamp(q,-1.,1.))*57.3;c+=vec3(.55,.68,1.)*night*(exp(-e*.42)*.10+exp(-e*1.5)*.16);if(e<1.35&&env<.5){vec3 a=normalize(cross(m,vec3(0.,1.,0.))),b=cross(a,m);vec2 s=vec2(dot(v,a),dot(v,b))*42.;float mar=fbm(s*2.1+4.),z=sqrt(max(1.-dot(s,s)*.98,0.));c=mix(c,vec3(1.,.97,.9)*(1.15-.75*smoothstep(.42,.68,mar))*(.55+.45*z)*.62,night*smoothstep(1.35,1.25,e));}}
        c+=sc*disc*smoothstep(.99985,.99996,dot(v,sun))*18.;
        c=mix(c,mix(ground,hor*.5,exp(-max(-v.y,0.)*12.)*(1.-env)),smoothstep(0.,-.02,v.y));gl_FragColor=vec4(c,1.);}
      #endif` });
    this.dome = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), this.mat); this.dome.frustumCulled = false; this.dome.renderOrder = 9; this.rtS = new THREE.WebGLRenderTarget(2048, 640, { type: THREE.HalfFloatType, depthBuffer: false, wrapS: THREE.RepeatWrapping }); this.bk = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: u, defines: { BAKE: 1 }, vertexShader: this.mat.vertexShader, fragmentShader: this.mat.fragmentShader, depthTest: false, depthWrite: false })); u.tSky.value = this.rtS.texture; scene.add(this.dome);
    this.es = new THREE.Scene(); this.es.add(new THREE.Mesh(this.dome.geometry, this.mat)); this.pm = new THREE.PMREMGenerator(renderer);
    this.sun = new THREE.DirectionalLight(0xffffff, 3); const s = this.sun.shadow; s.mapSize.set(4096, 4096); s.autoUpdate = false; s.bias = -.0002; s.normalBias = .05; this.sun.castShadow = true; scene.add(this.sun, this.sun.target);
    scene.fog = new THREE.FogExp2(0xffffff, .0012); this.frame(V(0, 26, 0), 66, 160);
    this.s = { dir: V(), sky: V(), sun: V(), lamp: 0, bounce: V(), exposure: 1, elev: 0 };
  }
  frame(c, r, far) { const k = this.sun.shadow.camera; this.focus = { c, r, far }; k.left = k.bottom = -r; k.right = k.top = r; k.near = 1; k.far = far * 2; k.updateProjectionMatrix(); this.place(); }
  place(full = true) { if (!this.s) return; const { c, far } = this.focus, d = this.s.dir.y > .02 ? this.s.dir : V(this.s.dir.x, .02, this.s.dir.z).normalize(); this.sun.position.copy(c).addScaledVector(d, far); this.sun.target.position.copy(c); this.sun.target.updateMatrixWorld(); if (full) this.sun.shadow.needsUpdate = true; }
  set(h, full = true) {
    const s = this.s, u = this.u; sunDir(h, s.dir); const e = s.elev = Math.asin(s.dir.y) * 57.2958; let i = 0; while (i < K.length - 2 && e > K[i + 1][0]) i++;
    const a = K[i], b = K[i + 1], t = THREE.MathUtils.smoothstep(e, a[0], b[0]), L = j => typeof a[j] === 'number' ? a[j] + (b[j] - a[j]) * t : a[j].clone().lerp(b[j], t), k = L(4);
    u.zen.value.copy(L(1)).multiplyScalar(k); u.hs.value.copy(L(2)).multiplyScalar(k); u.ha.value.copy(L(3)).multiplyScalar(k); u.sun.value.copy(s.dir); u.cl.value.copy(L(7)).multiplyScalar(k * 1.05); u.cd.value.copy(L(8)).multiplyScalar(k);
    s.sun.copy(L(5)).multiplyScalar(L(6)); u.sc.value.copy(L(5)).multiplyScalar(Math.max(L(6) / 9, e > -8 ? .12 * k : 0)); u.night.value = THREE.MathUtils.smoothstep(-e, 3, 11);
    s.lamp = L(9); s.exposure = L(10); s.sky.copy(u.zen.value).multiplyScalar(.5).addScaledVector(u.hs.value, .22).addScaledVector(u.ha.value, .28); s.sky.multiplyScalar(1 + 2.6 * u.night.value); s.sky.lerp(V(1, 1, 1).multiplyScalar(s.sky.dot(V(.3, .4, .3))), .35 * s.lamp);
    s.bounce.copy(s.sun).multiplyScalar(Math.max(s.dir.y, .08) * .045); u.ground.value.copy(s.sky).multiplyScalar(.2).add(s.bounce.clone().multiplyScalar(.9));
    this.sun.color.setRGB(s.sun.x, s.sun.y, s.sun.z); this.sun.intensity = 1; this.sun.visible = s.sun.x > .01; this.place(full);
    const f = u.hs.value.clone().lerp(u.ha.value, .5 + .24 * s.lamp).multiplyScalar(.92); this.scene.fog.color.setRGB(f.x, f.y, f.z);
    if (!full) return s; { const t = this.r.getRenderTarget(); u.tSky.value = null; this.r.setRenderTarget(this.rtS); this.bk.render(this.r); this.r.setRenderTarget(t); u.tSky.value = this.rtS.texture; } u.disc.value = 0; u.env.value = 1; const old = this.rt; this.rt = this.pm.fromScene(this.es, 0, .1, 10); this.scene.environment = this.rt.texture; old?.dispose(); u.disc.value = 1; u.env.value = 0; return s;
  }
}
