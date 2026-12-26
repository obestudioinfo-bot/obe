// Material library. Every material gets its indirect light from the Cycles bakes (sky + lamps).
import * as THREE from 'three';
import * as X from './tex.js';
export const U = { sky: { value: new THREE.Vector3(1, 1, 1) }, bounce: { value: new THREE.Vector3() }, lamp: { value: 0 }, led: { value: .36 }, time: { value: 0 }, sunDir: { value: new THREE.Vector3(0, 1, 0) }, sunCol: { value: new THREE.Vector3() }, inside: { value: 1e4 }, win: { value: new Float32Array(12) }, winF: { value: -1 }, /* stairwell cut out of the slabs while inside a lift lobby: x0, z0, x1, z1 and heights */ hole: { value: new THREE.Vector4(1, 1, 0, 0) }, holeY: { value: new THREE.Vector2(0, 0) } };
const LAMP = 'vec3(1.,.66,.36)';
const white = new THREE.DataTexture(new Uint8Array([200]), 1, 1, THREE.RedFormat); white.needsUpdate = true; const black = new THREE.DataTexture(new Uint8Array([0]), 1, 1, THREE.RedFormat); black.needsUpdate = true;
export const LM = {}; for (const k of ['shell', 'struct', 'site', 'deck']) LM[k] = { sky: { value: white }, lamp: { value: black }, led: { value: black } };
export const clip = new THREE.Plane(new THREE.Vector3(0, -1, 0), 1e4);

const GRAIN = 'float hv(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}float vn2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hv(i),hv(i+vec2(1.,0.)),f.x),mix(hv(i+vec2(0.,1.)),hv(i+vec2(1.,1.)),f.x),f.y);}';
/** Patch a standard material: indirect diffuse = baked sky visibility * sky colour + baked lamps */
export function lit(m, set, o = {}) {
  const lm = LM[set], flat = m.isMeshLambertMaterial; m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { uSky: U.sky, uBounce: U.bounce, uLamp: U.lamp, uTime: U.time, uCutY: U.inside, tSky: lm.sky, tLamp: lm.lamp, tLed: lm.led, uLed: U.led, uHole: U.hole, uHoleY: U.holeY });
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec2 lmuv;varying vec2 vLm;varying vec3 vW;\n#ifdef USE_INSTANCING\nattribute vec2 cell;\n#endif`).replace('#include <project_vertex>', `#include <project_vertex>\nvLm=lmuv;\n#ifdef USE_INSTANCING\nvLm=lmuv.x+lmuv.y<1e-5?vec2(0.):(lmuv+cell)*.25;vW=(modelMatrix*instanceMatrix*vec4(transformed,1.)).xyz;\n#else\nvW=(modelMatrix*vec4(transformed,1.)).xyz;\n#endif`);
    let f = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform vec3 uSky,uBounce;uniform float uLamp,uTime,uCutY,uLed;uniform sampler2D tSky,tLamp,tLed;varying vec2 vLm;varying vec3 vW;`);
    f = f.replace('#include <lights_fragment_maps>', `#include <lights_fragment_maps>
      {bool nl=vLm.x+vLm.y<1e-5;float sv=nl?${o.open||.6}:texture2D(tSky,vLm).r;sv*=sv*2.;if(vW.y>uCutY)sv=max(sv,.55);float lv=nl?0.:texture2D(tLamp,vLm).r;lv*=lv*4.;float ev=nl?0.:texture2D(tLed,vLm).r;ev*=ev*4.;ev*=smoothstep(.02,.16,ev);
      ${flat ? 'vec3 tint=uSky;' : 'vec3 dir=irradiance;float dl=max(dot(dir,vec3(.333)),1e-4),sl=max(dot(uSky,vec3(.333)),1e-4);vec3 tint=mix(uSky,dir/dl*sl,.55);'}
      irradiance=PI*(sv*(tint+uBounce)+(lv*${{ shell: '1.3', struct: '1.7', site: '1.6', deck: '1.7' }[set]}*${LAMP}+ev*uLed*vec3(1.,.52,.20))*uLamp);
      ${flat ? '' : 'radiance*=smoothstep(-.05,.55,sv+.15);'}}`);
    if (set === 'shell' || set === 'struct') f = f.replace('#include <common>', '#include <common>\nuniform vec4 uHole;uniform vec2 uHoleY;').replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif(vW.x>uHole.x&&vW.x<uHole.z&&vW.z>uHole.y&&vW.z<uHole.w&&vW.y>uHoleY.x&&vW.y<uHoleY.y)discard;');
    if (o.frag) f = f.replace('#include <color_fragment>', '#include <color_fragment>\n' + o.frag);
    if (o.grain) f = f.replace('#include <common>', '#include <common>\n' + GRAIN).replace('#include <normal_fragment_begin>', `#include <normal_fragment_begin>
      {float vd=length(vViewPosition),fd=smoothstep(70.,6.,vd);if(fd>.01){vec3 nW=normalize((vec4(normal,0.)*viewMatrix).xyz);vec2 q=abs(nW.y)>.7?vW.xz:vec2(abs(nW.x)>abs(nW.z)?vW.z:vW.x,vW.y);float h=vn2(q*7.)*.5+vn2(q*23.)*.3+vn2(q*71.)*.2;vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition),r1=cross(sy,normal),r2=cross(normal,sx);float dt=dot(sx,r1);vec2 dh=vec2(dFdx(h),dFdy(h))*${(o.grain * .012).toFixed(5)}*fd;normal=normalize(abs(dt)*normal-sign(dt)*(dh.x*r1+dh.y*r2));}}`)
      .replace('#include <color_fragment>', `#include <color_fragment>\n{float a=vn2(vec2((vW.x+vW.z)*1.9,vW.y*.16)),e=vn2(vec2(vW.x+vW.z*.7,vW.y)*.23+3.),m=vn2(vec2(vW.x+vW.z,vW.y)*3.1);diffuseColor.rgb*=1.-${(o.grain * .16).toFixed(3)}*smoothstep(.45,.95,a)*(.5+.5*e)-${(o.grain * .07).toFixed(3)}*m;diffuseColor.rgb*=mix(vec3(1.),vec3(1.03,1.,.95),e);}`);
    if (o.rough) f = f.replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\n' + o.rough);
    s.fragmentShader = f;
  }; m.customProgramCacheKey = () => set + (flat ? 'L' : '') + (o.grain || '') + (o.open || '') + (o.frag || '') + (o.rough || ''); return m;
}
/** matte finishes use the light material: no reflections to look up, a fraction of the cost per pixel */
const S = (p, set, o) => { const m = S_(p, set, o); m.userData.make = s => S_(p, s, o); return m; }, S_ = (p, set, o) => { const { roughness = .8, metalness = 0, envMapIntensity, ...q } = p; return lit(roughness >= .58 && !metalness ? new THREE.MeshLambertMaterial(q) : new THREE.MeshStandardMaterial({ roughness, metalness, ...(envMapIntensity != null && { envMapIntensity }), ...q }), set, o); };
/** sky light for matte things without a lightmap */
export const AMB = 'reflectedLight.indirectDiffuse+=diffuseColor.rgb*mix(uSky*.22+uBounce*.9,uSky,normalize((vec4(normal,0.)*viewMatrix).xyz).y*.5+.5)*mix(1.,.55,uLamp);';
const nz = `float hh(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}`;

export function glassMaterial(instanced, night = 1) {
  const m = new THREE.MeshStandardMaterial({ color: 0x0b0f13, roughness: .06, metalness: 0, envMapIntensity: 1 });
  m.onBeforeCompile = s => { Object.assign(s.uniforms, { uSky: U.sky, uLamp: U.lamp, uSunD: U.sunDir, uSunC: U.sunCol, uWin: U.win, uWinF: U.winF });
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec4 aux;flat varying vec4 vAux;varying vec2 vQ;varying vec3 vV;flat varying float vF;\n#ifdef USE_INSTANCING\nattribute float floorId;\n#endif`)
      .replace('#include <project_vertex>', `#include <project_vertex>\nvAux=aux;vQ=uv;\n#ifdef USE_INSTANCING\nvF=floorId;vec3 wp=(instanceMatrix*vec4(transformed,1.)).xyz;\n#else\nvF=0.;vec3 wp=transformed;\n#endif\nvec3 E=wp-cameraPosition,Nn=normalize(normal),Tn=normalize(cross(vec3(0,1,0),Nn));vV=vec3(dot(E,Tn),E.y,-dot(E,Nn));`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform vec3 uSky,uSunD,uSunC;uniform float uLamp,uWinF,uWin[12];flat varying vec4 vAux;varying vec2 vQ;varying vec3 vV;flat varying float vF;
      float hs(float n){return fract(sin(n*12.9898)*43758.5453);}
      vec3 roomCol(vec3 v,out float cur){ // interior mapping: ray v enters a box shaped room through the pane
        float id=vAux.z+vF*131.;float w=vAux.x+1.1,h=2.62,dep=3.1+hs(id*1.7)*1.3;vec3 o=vec3(vQ.x+.55,vQ.y+(h-vAux.y)*.2,0.),d=normalize(v);d.z=max(d.z,.02);
        vec3 t=(mix(vec3(0),vec3(w,h,dep),step(0.,d))-o)/(d+sign(d)*1e-4);float k=min(t.x,min(t.y,t.z));vec3 p=o+d*k;
        float on=step(.38,hs(id*3.1+floor(vF*.5)));float warm=hs(id*5.3);vec3 lc=mix(vec3(1.,.52,.19),vec3(1.,.72,.40),warm);
        vec3 wall=mix(vec3(.74,.69,.62),vec3(.6,.64,.66),step(.7,hs(id*9.1)));vec3 c=wall;
        if(t.y<=k){c=d.y>0.?vec3(.85):mix(vec3(.42,.3,.2),vec3(.6,.56,.5),step(.5,hs(id*2.3)));}
        else if(t.z<=k){float q=hs(id*7.7);vec2 a=vec2(p.x/w,p.y/h);c=mix(c,vec3(.16,.13,.12),step(abs(a.x-.25-q*.5),.15)*step(a.y,.76)*step(.35,q));c=mix(c,mix(vec3(.5,.22,.14),vec3(.14,.26,.32),q),step(abs(a.x-.5),.24)*step(a.y,.29));}
        float ao=.45+.55*smoothstep(0.,.6,min(min(p.x,w-p.x),min(p.y,h-p.y)));float fall=exp(-p.z*.42);
        vec3 day=c*uSky*(.07+.36*fall)*ao;vec3 lp=p-vec3(w*.5,h-.25,dep*.45);vec3 eve=c*lc*(on*(1.15/(1.+dot(lp,lp)*.42)+.18)*ao+.012);
        vec3 col=day+eve*vec3(1.,.9,.72)*uLamp*1.9;
        // curtains just behind the pane
        float side=.13+.3*hs(id*4.4);float u=vQ.x/vAux.x;float closed=step(.86,hs(id*6.1));cur=max(closed*.86,max(1.-smoothstep(side-.02,side,u),smoothstep(1.-side*.8,1.02-side*.8,u))*step(.2,hs(id*8.8)));if(vAux.w>1.5)cur=0.;
        float fold=.72+.28*sin(vQ.x*34.+sin(vQ.x*9.)*2.);vec3 cc=mix(vec3(.82,.78,.7),vec3(.62,.6,.6),step(.6,hs(id*1.3)))*fold;
        col=mix(col,cc*(uSky*.30+uSunC*.03)+cc*lc*uLamp*(on*.8+.01),cur*.93);
        if(vAux.w>2.5)col=vec3(.5)*uSky*.10+vec3(1.,.84,.6)*uLamp*.42*(.6+.4*smoothstep(0.,1.,vQ.y));return col;}`)
      .replace('#include <emissivemap_fragment>', `if(abs(vF-uWinF)<.5)for(int i=0;i<12;i++)if(abs(uWin[i]-vAux.z)<.5)discard;float cu;totalEmissiveRadiance=roomCol(vV,cu);`)
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>\nmaterial.specularColor=vec3(.13,.14,.15);material.specularColorBlended=vec3(.13,.14,.15);`); };
  m.customProgramCacheKey = () => 'glass' + instanced; return m;
}
export const waterNormal = { value: null };
/** pool water: the surface ripples, the view ray is bent into the water and meets a tiled floor lit by moving caustics; depth takes the red out; lamps in the pool walls after dark */
export function waterMaterial(depth = 1.25) {
  waterNormal.value ??= X.waves(); const m = new THREE.MeshStandardMaterial({ color: 0x000000, roughness: .05, envMapIntensity: 1.15 });
  m.onBeforeCompile = s => { Object.assign(s.uniforms, { uTime: U.time, uLamp: U.lamp, uSky: U.sky, uSunC: U.sunCol, uSunD: U.sunDir, tW: waterNormal });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vP;').replace('#include <project_vertex>', '#include <project_vertex>\nvP=(modelMatrix*vec4(transformed,1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform float uTime,uLamp;uniform vec3 uSky,uSunC,uSunD;uniform sampler2D tW;varying vec3 vP;
      vec2 rip(vec2 p){return texture2D(tW,p*.21+uTime*vec2(.017,.011)).xy+texture2D(tW,p*.53-uTime*vec2(.013,.024)).xy+.6*texture2D(tW,p*1.31+uTime*vec2(-.03,.02)).xy-1.3;}
      float caus(vec2 p){vec2 q=p*1.7;float c=0.,t=uTime*.55;mat2 r=mat2(.8,-.6,.6,.8);for(int i=0;i<3;i++){q=r*q*1.22+vec2(t*.21,-t*.16);vec2 w=q+vec2(sin(q.y*1.7+t),cos(q.x*1.9-t*.9))*.55;c+=1.-abs(sin(w.x*1.5)*cos(w.y*1.5));}c/=3.;return pow(c,7.)*3.2;}`)
      .replace('#include <normal_fragment_begin>', '#include <normal_fragment_begin>\nvec2 rp=rip(vP.xz);vec3 nw=normalize(vec3(-rp.x*.16,1.,-rp.y*.16));normal=normalize((viewMatrix*vec4(nw,0.)).xyz);')
      .replace('#include <emissivemap_fragment>', `{vec3 V=normalize(vP-cameraPosition),T=refract(V,nw,.752);float D=${depth.toFixed(2)},L=D/max(-T.y,.25);vec2 f=vP.xz+T.xz*L;vec2 g=f/.16,c=floor(g),q=fract(g);float fw=clamp(max(fwidth(g.x),fwidth(g.y))*1.4,0.,1.),gr=mix(step(.07,q.x)*step(.07,q.y),.86,fw);float h=fract(sin(dot(c,vec2(12.9898,78.233)))*43758.5);vec3 tile=mix(vec3(.20,.50,.55),vec3(.34,.66,.69),h*(1.-fw)+.5*fw);tile=mix(vec3(.62,.72,.70),tile,gr);tile*=mix(1.,.72,step(abs(fract(f.x/6.)-.5),.018));
        float sun=max(uSunD.y,0.),cs=caus(f+uSunD.xz/max(uSunD.y,.2)*D*.6);vec3 day=uSky*(.62+.10*cs)+uSunC*sun*(.10+.17*cs);float lp=exp(-abs(fract(f.y/4.)-.5)*5.);vec3 night=vec3(.13,.40,.46)*uLamp*(.35+.9*lp)*(.75+.5*cs);
        vec3 ab=exp(-L*vec3(.62,.12,.075));vec3 sc=vec3(.02,.16,.19)*(1.-exp(-L*.5));totalEmissiveRadiance=(tile*(day+night)*ab+sc*(uSky+uSunC*sun*.12+vec3(.15,.45,.5)*uLamp*.3));float Fr=.02+.98*pow(1.-max(dot(-V,nw),0.),5.);totalEmissiveRadiance*=1.-Fr;}`)
      .replace('#include <lights_physical_fragment>', '#include <lights_physical_fragment>\nmaterial.specularColor=vec3(.02);material.specularColorBlended=vec3(.02);'); };
  m.customProgramCacheKey = () => 'water' + depth; return m;
}
const serif = "'Playfair Display','Liberation Serif',Georgia,'Times New Roman',serif";
export function build() {
  const wood = X.planks(24, 42, 34), stone = X.tiles({ nx: 1, ny: 4, size: [2.4, .75], col: [38, 14, 66], jit: 2, gap: 4, grout: '#4c463e' }), std = {};
  const mk = set => ({
    white: S({ ...X.plaster(40, 6, 92, 5, .03), roughness: .62 }, set, { grain: 1 }), wall: S({ ...X.plaster(24, 9, 45, 4), roughness: .85 }, set, { grain: 1.3 }), dark: S({ ...X.plaster(225, 6, 24, 4), color: new THREE.Color(set === 'shell' ? 2.3 : 1, set === 'shell' ? 2.2 : 1, set === 'shell' ? 2.05 : 1), roughness: .8 }, set),
    bslab: S({ ...X.plaster(40, 6, 92, 5, .03), roughness: .7 }, set, { open: .55 }), brail: S({ color: 0x2a2c2f, roughness: .45, metalness: .5 }, set, { open: .7 }), stripe: S({ ...X.stripes(), roughness: .7 }, set), deck: S({ ...X.plaster(30, 5, 74, 3, .06), roughness: .8 }, set), alu: S({ color: 0x1a1c1f, roughness: .42, metalness: .55 }, set) });
  const sh = mk('shell'), st = mk('struct'), si = mk('site');
  // own window frames step aside while you are inside that flat, so the balcony doors are really open
  { const m = sh.alu, base = m.onBeforeCompile; m.onBeforeCompile = s => { base(s); Object.assign(s.uniforms, { uWin: U.win, uWinF: U.winF }); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aux;attribute float floorId;flat varying vec2 vOwn;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvOwn=vec2(aux.z,floorId);'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uWin[12],uWinF;flat varying vec2 vOwn;').replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\nif(abs(vOwn.y-uWinF)<.5&&vOwn.x>.5)for(int i=0;i<12;i++)if(abs(uWin[i]-vOwn.x)<.5)discard;'); }; const k = m.customProgramCacheKey(); m.customProgramCacheKey = () => k + 'own'; }
  sh.bglass = new THREE.MeshStandardMaterial({ color: 0x9fb8b4, roughness: .05, transparent: true, opacity: .16, depthWrite: false, side: THREE.DoubleSide, envMapIntensity: .9 });
  st.bglass = sh.bglass; st.brail = sh.brail;
  const led = new THREE.MeshBasicMaterial({ color: 0xffffff }); led.onBeforeCompile = s => { s.uniforms.uLamp = U.lamp; s.uniforms.uSky = U.sky; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uLamp;uniform vec3 uSky;').replace('#include <opaque_fragment>', 'outgoingLight=mix(uSky*.75,vec3(1.,.42,.085)*.78,uLamp);\n#include <opaque_fragment>'); };
  const names = [['CAFÉ', 'ORGANIC', 'BAKERY', 'PHARMA+', 'OPTICS', 'SUPERMART', 'FLORIST', 'BOOKS', 'FASHION', 'SALON'], ['STUDIO', 'FITNESS', 'DENTAL', 'TUTORS', 'TRAVEL', 'HOME DÉCOR', 'JEWELS', 'KIDS', 'ELECTRONICS', 'SPA']], SX = [0, 43, 90, 137, 180, 222, 292, 335, 377, 447, 490];
  const sign = l => { const t = X.text(4096, 108, (x, w, h) => { x.fillStyle = '#000'; x.fillRect(0, 0, w, h); x.fillStyle = '#fff'; x.textAlign = 'center'; x.textBaseline = 'middle'; names[l].forEach((n, i) => { x.font = `${i % 3 ? 600 : 400} ${i % 2 ? 58 : 62}px ${i % 4 === 1 ? serif : "'Montserrat','Liberation Sans',Arial,sans-serif"}`; x.fillText(n, (SX[i] + SX[i + 1]) / 2 / 490 * w, h / 2, (SX[i + 1] - SX[i]) / 490 * w * .84); }); });
    const m = new THREE.MeshBasicMaterial({ map: t, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false }); m.onBeforeCompile = s => { s.uniforms.uLamp = U.lamp; s.uniforms.uSky = U.sky; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uLamp;uniform vec3 uSky;').replace('#include <opaque_fragment>', 'outgoingLight*=uSky*.9+uLamp*1.3;\n#include <opaque_fragment>'); }; return m; };
  const crownText = lit_ => X.text(2048, 768, (x, w, h) => { const g = x.createLinearGradient(0, 0, w, h); g.addColorStop(0, '#3c6d9c'); g.addColorStop(1, '#8dc0e4'); x.fillStyle = lit_ ? '#05080b' : g; x.fillRect(0, 0, w, h); x.strokeStyle = 'rgba(10,20,30,.6)'; x.lineWidth = 5; for (let i = 0; i <= 10; i++) { x.beginPath(); x.moveTo(i * w / 10, 0); x.lineTo(i * w / 10, h); x.stroke(); } for (let i = 1; i < 4; i++) { x.beginPath(); x.moveTo(0, i * h / 4); x.lineTo(w, i * h / 4); x.stroke(); } x.textBaseline = 'middle'; x.font = `700 216px ${serif}`; const a = x.measureText('SHREEJI ').width, b = x.measureText('GREENS').width, k = Math.min(1, w * .9 / (a + b)); x.save(); x.translate((w - (a + b) * k) / 2, h * .52); x.scale(k, 1.25); x.fillStyle = 'rgba(0,0,0,.35)'; x.fillText('SHREEJI GREENS', 8, 8); x.fillStyle = '#fff'; x.fillText('SHREEJI ', 0, 0); x.fillStyle = '#25c02c'; x.fillText('GREENS', a, 0); x.restore(); }), crown = crownText(false), crownE = crownText(true);
  const signglass = new THREE.MeshStandardMaterial({ map: crown, roughness: .1, emissiveMap: crownE, emissive: 0xffffff, emissiveIntensity: .1 }), green = X.text(660, 780, (x, w, h) => { x.fillStyle = '#23401a'; x.fillRect(0, 0, w, h); for (let i = 0; i < 9000; i++) { x.fillStyle = `hsl(${80 + X.rand() * 35},${45 + X.rand() * 25}%,${12 + X.rand() * 34}%)`; x.beginPath(); x.ellipse(X.rand() * w, X.rand() * h, 3 + X.rand() * 9, 2 + X.rand() * 4, X.rand() * 3, 0, 7); x.fill(); } x.fillStyle = '#fff'; x.shadowColor = 'rgba(0,0,0,.7)'; x.shadowBlur = 14; x.font = `700 104px ${serif}`; x.textAlign = 'center'; x.fillText('SHREEJI', w / 2, h * .46, w * .86); x.fillText('GREENS', w / 2, h * .64, w * .86); });
  const greensign = new THREE.MeshStandardMaterial({ map: green, roughness: .8, emissiveMap: green, emissive: 0xffffff, emissiveIntensity: 0 });
  // shop interiors use the same interior-mapping idea with bright retail light
  const shop = new THREE.MeshStandardMaterial({ color: 0x0c1014, roughness: .07 }); shop.onBeforeCompile = s => { Object.assign(s.uniforms, { uSky: U.sky, uLamp: U.lamp });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec4 aux;flat varying vec4 vA;varying vec2 vQ;varying vec3 vV;').replace('#include <project_vertex>', '#include <project_vertex>\nvA=aux;vQ=uv;vec3 E=transformed-cameraPosition;vV=vec3(E.x,E.y,-E.z);');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform vec3 uSky;uniform float uLamp;flat varying vec4 vA;varying vec2 vQ;varying vec3 vV;${nz}
      vec3 pal(float h){return .5+.5*cos(6.283*(h+vec3(0.,.33,.67)));}
      vec3 shelf(vec2 p,float id){vec2 c=vec2(p.x*3.2,p.y*2.3),i=floor(c),f=fract(c);float a=hh(i+id);vec3 k=mix(pal(hh(i.yx+id*1.7)),vec3(.9,.87,.8),.55)*(.35+.65*a);float m=step(.12,f.x)*step(f.x,.88)*step(.1,f.y)*step(f.y,.35+.5*a);return mix(vec3(.5,.42,.33)*.7,k,m)*(.8+.2*step(.06,f.y));}`)
      .replace('#include <emissivemap_fragment>', `{vec3 d=normalize(vV);d.z=max(d.z,.02);float id=vA.z,w=vA.x,h=vA.y+.25,dp=5.5;vec3 o=vec3(vQ,0.);vec3 t=(mix(vec3(0),vec3(w,h,dp),step(0.,d))-o)/(d+sign(d)*1e-4);float k=min(t.x,min(t.y,t.z));vec3 p=o+d*k,c;
        vec3 base=mix(vec3(.95,.86,.72),mix(vec3(.75,.85,.95),vec3(.95,.8,.8),hh(vec2(id,2.))),step(.5,hh(vec2(id,5.))));
        if(t.y<=k)c=d.y>0.?base*(.8+1.3*step(.9,fract(p.x*.8))*step(.8,fract(p.z*.7))):vec3(.6,.54,.46)*(.8+.2*step(.03,fract(p.x))*step(.03,fract(p.z)));else if(t.z<=k)c=mix(shelf(p.xy,id),base,step(h*.72,p.y));else c=mix(shelf(p.zy,id+3.),base,step(h*.7,p.y));
        // display figures close to the glass
        for(int i=0;i<3;i++){float z=.7+.5*float(i);vec3 q=o+d*(z/d.z);if(q.x>.2&&q.x<w-.2&&z<p.z){float cx=floor(q.x/.95),r=hh(vec2(cx,id+float(i)*7.));vec2 l=vec2(fract(q.x/.95)-.5,q.y);float body=step(abs(l.x),.12+.07*smoothstep(1.2,.4,l.y)-.05*smoothstep(1.3,1.5,l.y))*step(l.y,1.45)*step(.05,l.y)+step(length(l-vec2(0.,1.62)),.1);if(r>.62&&body>0.){c=mix(pal(r*7.),vec3(.85,.8,.75),.45)*(.45+.4*r);break;}}}
        c*=exp(-p.z*.12);totalEmissiveRadiance=c*(uSky*.30+vec3(1.,.9,.76)*(.18+uLamp*.62));}`)
      .replace('#include <lights_physical_fragment>', `#include <lights_physical_fragment>\nmaterial.specularColor=vec3(.1);material.specularColorBlended=vec3(.1);`); };
  const wet = 'roughnessFactor*=mix(.55,1.05,smoothstep(.35,.7,texture2D(map,vW.xz*.013).g*2.6));';
  const slat = S({ color: 0x4a3a34, roughness: .6 }, 'struct'), teak = S({ color: 0x8a5a38, roughness: .6 }, 'struct');
  const variation = `diffuseColor.rgb*=.82+.36*texture2D(map,vW.xz*.021).g*1.6;`;
  Object.assign(st, { led, slat, teak, signglass, shop, signs0: sign(0), signs1: sign(1), marble: S({ ...X.marbleDark(), roughness: .16 }, 'struct'), rooftile: S({ ...X.tiles({ nx: 4, ny: 4, size: [2.4, 2.4], col: [[18, 12, 55], [18, 10, 62], [15, 12, 48]], jit: 4 }), roughness: .8 }, 'struct'), plinth: S({ ...X.tiles({ nx: 4, ny: 4, size: [2.4, 2.4], col: [30, 4, 62], jit: 4 }), roughness: .5 }, 'struct'),
    dtile: S({ ...X.tiles({ nx: 2, ny: 2, size: [1.2, 1.2], col: [35, 30, 70], jit: 3, grout: '#a8997f' }), roughness: .55 }, 'struct'), path: S({ ...X.tiles({ nx: 2, ny: 5, size: [1.6, 1.6], col: [[35, 8, 58], [35, 10, 66], [30, 6, 50]], brick: true }), roughness: .6 }, 'struct'), wood: S({ ...wood, roughness: .55 }, 'struct'), lawn: null, rubber: S({ color: 0xa8443c, roughness: .9 }, 'struct', { frag: 'float rg=length(vW.xz-vec2(-2.1,15.1));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.03,.27,.30),step(1.6,mod(rg+.4*sin(atan(vW.z-15.1,vW.x+2.1)*3.),2.6)));' }),
    stone: S({ ...stone, roughness: .65 }, 'struct'), pooltile: S({ ...X.tiles({ nx: 16, ny: 16, size: [.8, .8], col: [[184, 62, 44], [180, 55, 52], [192, 60, 38], [176, 50, 60]], jit: 5, gap: 3, grout: '#9fc4c4' }), roughness: .25 }, 'struct', { frag: 'diffuseColor.rgb*=vec3(.35,.8,.8);' }), water: waterMaterial(), spill: waterMaterial(.35), granite: S({ ...X.plaster(20, 5, 42, 1.2, .05), roughness: .3 }, 'struct'), playpost: S({ color: 0xe6cf9f, roughness: .5 }, 'struct'), playgreen: S({ color: 0x35a583, roughness: .4 }, 'struct'), playroof: S({ color: 0xb06fd0, roughness: .45 }, 'struct'), bollard: S({ color: 0x55504a, roughness: .5 }, 'struct') });
  Object.assign(si, { greensign, paver: S({ ...X.tiles({ nx: 6, ny: 12, size: [2.4, 2.4], col: [[21, 27, 53], [19, 24, 46], [25, 28, 60]], brick: true, jit: 5, grout: '#5b463c' }), roughness: .75 }, 'site', { frag: variation }), mosaic: S({ ...X.tiles({ nx: 4, ny: 16, size: [4, 4], col: [[30, 3, 80], [30, 3, 34], [30, 4, 60], [30, 3, 22]], jit: 3 }), roughness: .5 }, 'site'), court: S({ color: 0x1d7f8a, roughness: .7 }, 'site', { frag: 'vec2 q=abs(vW.xz-vec2(-5.3,-49.3));if(q.x>6.9||q.y>3.6)diffuseColor.rgb=vec3(.055,.07,.33);if(length(q)<1.5)diffuseColor.rgb=vec3(.62,.03,.03);' }), turf: null, lawn: null, line: S({ color: 0xe8e8e4, roughness: .6, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }, 'site'), concrete: S({ ...X.plaster(30, 4, 48, 6, .1), roughness: .7 }, 'site', { grain: 1.6 }), soffit: S({ color: 0xc9c6c0 }, 'site'), granite: S({ ...X.plaster(20, 5, 46, 1.2, .05), roughness: .4 }, 'site'), marble: S({ ...X.marbleDark(), roughness: .2 }, 'site'),
    asphalt: S({ ...X.asphalt(), roughness: .62 }, 'site', { rough: wet }), kerb: S({ ...X.tiles({ nx: 4, ny: 4, size: [1.6, 1.6], col: [40, 8, 62], jit: 5 }), roughness: .8 }, 'site'), terrain: null });
  si.asphalt2 = si.asphalt; return { sh, st, si, glass: glassMaterial(true) };
}
export function grass(tex, set, tint, { dirt, terrain } = {}) {
  tex.repeat.set(1 / 3, 1 / 3); const m = S({ map: tex, color: tint, roughness: .95 }, set, { open: terrain ? .76 : 0, frag: terrain ? `diffuseColor.rgb*=2.1;float a=texture2D(map,vW.xz*.011).g,b=texture2D(map,vW.xz*.0031+.3).g,cn=texture2D(map,vW.xz*.034+.1).g,fr=smoothstep(60.,240.,length(vW.xz));diffuseColor.rgb*=.55+1.5*b;diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.20,.15,.09)*(.6+a),smoothstep(.44,.56,a*.6+b*.5)*.7*(1.-fr));diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.035,.065,.018),vec3(.15,.22,.06),smoothstep(.12,.42,cn*.75+a*.35))*(.7+b),fr*.92);` : `diffuseColor.rgb*=1.9+1.6*texture2D(map,vW.xz*.05).g;` }); return m; }
