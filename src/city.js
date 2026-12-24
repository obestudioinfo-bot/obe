// Neighbourhood: background buildings, hills, cars, street lamps.
import * as THREE from 'three'; import { carGeoms, PAINT } from './cars.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { U, AMB } from './materials.js';
import { inst } from './foliage.js';
let sd = 5; const R = () => (sd = (sd * 16807) % 2147483647) / 2147483647, rr = (a, b) => a + (b - a) * R();
const inR = (x, z, x0, x1, z0, z1, m) => x > x0 - m && x < x1 + m && z > z0 - m && z < z1 + m;
export const blds = [];
export const isFree = (x, z, m) => !inR(x, z, -25, 25, -56, 45, m) && !inR(x, z, -240, 240, 42, 72, m) && !inR(x, z, -90, -78, -172, 45, m) && !inR(x, z, -240, 240, -172, -160, m) && !blds.some(b => inR(x, z, b.x - b.w / 2, b.x + b.w / 2, b.z - b.d / 2, b.z + b.d / 2, m));
export function city() {
  const G = new THREE.Group(), fixed = [[262, 16, 24, 34, 46], [236, -128, 26, 22, 34], [-268, 20, 24, 34, 40], [-250, -120, 24, 28, 54], [-98, -262, 28, 20, 44], [52, -268, 22, 24, 38], [150, -240, 30, 20, 58], [-222, 176, 26, 24, 50], [214, 190, 24, 30, 60]];
  for (const [x, z, w, d, h] of fixed) blds.push({ x, z, w, d, h }); let g = 0; while (blds.length < 120 && g++ < 6000) { const a = R() * 6.283, r = 285 + 420 * R(), x = Math.cos(a) * r, z = Math.sin(a) * r, w = rr(16, 34), d = rr(16, 30); if (isFree(x, z, 16)) blds.push({ x, z, w, d, h: rr(14, r > 260 ? 85 : 48) }); }
  const parts = []; const box = (x, y, z, w, h, d, tone, win) => { const b = new THREE.BoxGeometry(w, h, d); b.translate(x, y + h / 2, z); const n = b.attributes.position.count, t = new Float32Array(n * 2); for (let i = 0; i < n; i++) { t[i * 2] = tone; t[i * 2 + 1] = win; } b.setAttribute('bd', new THREE.BufferAttribute(t, 2)); parts.push(b); };
  blds.forEach(({ x, z, w, d, h }, i) => { const t = R(); box(x, 0, z, w * .8, h, d, t, 1); box(x, 0, z, w, h - rr(0, 3), d * .62, t, 1); box(x + rr(-3, 3), h, z, w * .3, 3.6, d * .3, t, 0); box(x, h - .1, z, w * .82, 1.1, d * 1.02, t + 2, 0); if (i < 12) { for (let k = 0; k < h / 3.1 - 1; k++) for (const s of [-1, 1]) box(x + s * w * .2, k * 3.1 + 2.9, z, w * .22, .16, d * 1.09, t + 2, 0); for (const s of [-1, 1]) box(x + s * w * .4, 0, z, .5, h + 1.4, d * 1.07, t + 2, 0); } });
  const m = new THREE.MeshLambertMaterial(); m.onBeforeCompile = s => { Object.assign(s.uniforms, { uLamp: U.lamp, uSky: U.sky, uBounce: U.bounce });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec2 bd;varying vec2 vB;varying vec3 vP,vNw;').replace('#include <project_vertex>', '#include <project_vertex>\nvB=bd;vP=position;vNw=normal;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>\nuniform float uLamp;uniform vec3 uSky,uBounce;varying vec2 vB;varying vec3 vP,vNw;float hq(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}float gW;vec3 gE;`)
      .replace('#include <color_fragment>', `float t=fract(vB.x);vec3 bc=t<.3?vec3(.58,.52,.45):t<.55?vec3(.62,.60,.57):t<.75?vec3(.45,.41,.38):vec3(.66,.58,.47);if(vB.x>1.5)bc=vec3(.72,.70,.67);gW=0.;gE=vec3(0.);
        if(vB.y>.5&&abs(vNw.y)<.5){float u=abs(vNw.x)>.5?vP.z:vP.x;vec2 c=vec2(u/3.3,vP.y/3.1),i=floor(c),f=fract(c);float fw=fwidth(c.x)+fwidth(c.y);float w=step(.18,f.x)*step(f.x,.8)*step(.26,f.y)*step(f.y,.82);w=mix(w,.35,smoothstep(.5,1.6,fw));gW=w;float r=hq(i+floor(t*97.));bc=mix(bc*(.94+.06*step(.06,f.y)),vec3(.07,.09,.11)+.12*r,w);gE=w*step(.6,r)*mix(vec3(1.,.66,.34),vec3(1.,.86,.66),fract(r*9.))*(.3+.5*fract(r*31.));}
        diffuseColor.rgb=bc*mix(.62,1.,smoothstep(0.,14.,vP.y));`).replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\n' + AMB).replace('#include <emissivemap_fragment>', 'totalEmissiveRadiance+=gE*uLamp*.75;'); };
  const mesh = new THREE.Mesh(mergeGeometries(parts), m); mesh.castShadow = false; mesh.receiveShadow = false; G.add(mesh);
  // hills on the horizon
  for (const [r, hh, c, ph] of [[760, 62, 0x5d7560, 1], [860, 118, 0x5b7280, 4]]) { const P = [], I = [], n = 160; for (let i = 0; i <= n; i++) { const a = i / n * 6.2832, h = hh * (.35 + .4 * Math.abs(Math.sin(a * 2.5 + ph)) + .2 * Math.sin(a * 7 + ph * 2) ** 2 + .08 * Math.sin(a * 23)); P.push(Math.cos(a) * r, -5, Math.sin(a) * r, Math.cos(a) * r * 1.05, h, Math.sin(a) * r * 1.05); if (i < n) I.push(i * 2, i * 2 + 1, i * 2 + 2, i * 2 + 1, i * 2 + 3, i * 2 + 2); } const b = new THREE.BufferGeometry(); b.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); b.setIndex(I); b.computeVertexNormals(); G.add(new THREE.Mesh(b, new THREE.MeshStandardMaterial({ color: c, roughness: 1, side: THREE.DoubleSide }))); }
  return G;
}
export function cars(list) {
  const G = new THREE.Group(), em = (c, k, b = .25) => { const m = new THREE.MeshBasicMaterial({ color: c }); m.onBeforeCompile = s => { s.uniforms.uLamp = U.lamp; s.uniforms.uSky = U.sky; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uLamp;uniform vec3 uSky;').replace('#include <opaque_fragment>', `outgoingLight*=uSky*${b}+uLamp*${k.toFixed(1)};\n#include <opaque_fragment>`); }; return m; }, col = [0, 2, 4, 6, 5, 7];
  carGeoms().forEach((P, v) => { const mine = list.filter((c, i) => i % 3 === v); if (!mine.length) return; const L = mine.map(([x, y, z, r]) => [x, y, z, 1, 1, 1, r]), S = (c, r, m = 0) => new THREE.MeshStandardMaterial({ color: c, roughness: r, metalness: m }), paint = inst(P.paint.clone(), new THREE.MeshStandardMaterial({ roughness: .3, metalness: .35, envMapIntensity: 1.2 }), L); mine.forEach((c, i) => paint.setColorAt(i, new THREE.Color(PAINT[col[c[4]] ?? 0])));
    G.add(paint, inst(P.glass.clone(), S(0x07090b, .05), L), inst(P.tyre.clone(), S(0x111111, .9), L), inst(P.rim.clone(), S(0xaab0b5, .3, .8), L), inst(P.dark.clone(), S(0x0c0d0e, .7), L)); const road = L.filter(c => c[2] > 44); if (road.length) G.add(inst(P.hd.clone(), em(0xfff1d6, 9), road, false), inst(P.tl.clone(), em(0xff1a10, 4, .5), road, false)); }); return G;
}
export function lamps(list) {
  const pole = new THREE.CylinderGeometry(.06, .1, 8.6, 8).translate(0, 4.3, 0), arm = new THREE.CylinderGeometry(.04, .05, 2, 6).rotateX(Math.PI / 2 - .12).translate(0, 8.6, .9), head = new THREE.BoxGeometry(.26, .08, .7).translate(0, 8.66, 1.9), glow = new THREE.PlaneGeometry(.22, .6).rotateX(Math.PI / 2).translate(0, 8.6, 1.9), L = list.map(([x, y, z, r]) => [x, y, z, 1, 1, 1, r]);
  const gm = new THREE.MeshBasicMaterial({ color: 0xffe2b0 }); gm.onBeforeCompile = s => { s.uniforms.uLamp = U.lamp; s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform float uLamp;').replace('#include <opaque_fragment>', 'outgoingLight*=.2+uLamp*14.;\n#include <opaque_fragment>'); };
  const G = new THREE.Group(); G.add(inst(mergeGeometries([pole, arm, head]), new THREE.MeshStandardMaterial({ color: 0x3b3f44, roughness: .5, metalness: .6 }), L), inst(glow, gm, L, false)); return G;
}
