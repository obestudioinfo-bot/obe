// Small life in the air: dust in the sunlight, fireflies over the garden after dark, a few drifting leaves and a flock of birds above the roof.
// Drawn over the finished picture, so it keeps moving while the sharp picture underneath stays untouched.
import * as THREE from 'three';
import { U } from './materials.js';
const rnd = (() => { let s = 77; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
export class Life {
  constructor(cls) {
    this.scene = new THREE.Scene(); this.on = 1; const N = [420, 180, 260, 90][cls], u = this.u = { time: U.time, sun: U.sunDir, sunC: U.sunCol, lamp: U.lamp, box: { value: new THREE.Vector3(18, 9, 18) }, dust: { value: 1 }, fly: { value: 0 }, px: { value: 600 }, fl: { value: 9.6 } };
    const g = new THREE.BufferGeometry(), a = new Float32Array(N * 4); for (let i = 0; i < a.length; i++) a[i] = rnd(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3)); g.setAttribute('s', new THREE.BufferAttribute(a, 4));
    // dust wraps around the camera; every fifth point becomes a firefly at night
    const m = new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending, premultipliedAlpha: true, vertexShader: `attribute vec4 s;uniform float time,px,lamp,dust,fly,fl;uniform vec3 box,sun,sunC;varying vec4 c;varying float f;
      void main(){float k=step(s.w,.36);vec3 d=vec3(sin(time*.11+s.x*40.),sin(time*.07+s.y*50.)*.6,cos(time*.09+s.z*45.))*.7+vec3(.10,.03,.06)*time;vec3 p=s.xyz*box+d*mix(1.,.35,k);if(k>.5)p.y=fl+.3+s.y*1.6+.25*sin(time*.9+s.x*30.);vec3 q=mod(p-cameraPosition+box*.5,box)-box*.5;if(k>.5)q.y=p.y-cameraPosition.y;vec3 w=cameraPosition+q;vec4 v=viewMatrix*vec4(w,1.);float r=length(q),fade=smoothstep(.5,.28,max(abs(q.x)/box.x,abs(q.z)/box.z))*smoothstep(.35,1.1,r);
        float fw=pow(max(dot(normalize(q),sun),0.),5.);float day=dust*(1.-k)*fade*(.05+.75*fw)*smoothstep(-.02,.10,sun.y);float bl=pow(max(0.,sin(time*(.7+s.x)+s.y*60.)),1.6);float ng=fly*k*lamp*fade*bl*3.2;
        c=vec4(sunC*.085*day+vec3(.95,1.,.35)*ng*1.1,1.);f=k;gl_Position=projectionMatrix*v;gl_PointSize=clamp(px*mix(.0065+.007*s.w,.05,k*step(.01,ng))/max(-v.z,.1),1.,26.);}`,
      fragmentShader: 'varying vec4 c;varying float f;void main(){float r=length(gl_PointCoord-.5)*2.;float a=exp(-r*r*3.2)*(1.-smoothstep(.8,1.,r))+f*.6*smoothstep(.28,.05,r);gl_FragColor=vec4(c.rgb*a,0.);}' });
    this.dots = new THREE.Points(g, m); this.dots.frustumCulled = false; this.scene.add(this.dots);
    // birds: two wings of three triangles, beating in the vertex shader, circling high over the roof
    const B = [16, 9, 12, 6][cls], P = [], W = [], I = []; for (const s of [-1, 1]) { const b = P.length / 3; P.push(0, 0, -.34, 0, 0, .26, s * .55, 0, -.1, s * .5, 0, .16, s * 1.18, 0, .12); W.push(0, 0, .5, .5, 1); I.push(b, b + 1, b + 3, b, b + 3, b + 2, b + 2, b + 3, b + 4); }
    const bg = new THREE.InstancedBufferGeometry(); bg.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); bg.setAttribute('wing', new THREE.Float32BufferAttribute(W, 1)); bg.setIndex(I); const bs = new Float32Array(B * 4); for (let i = 0; i < bs.length; i++) bs[i] = rnd(); bg.setAttribute('s', new THREE.InstancedBufferAttribute(bs, 4)); bg.instanceCount = B;
    this.birds = new THREE.Mesh(bg, new THREE.ShaderMaterial({ uniforms: u, side: THREE.DoubleSide, transparent: true, depthTest: false, depthWrite: false, vertexShader: `attribute float wing;attribute vec4 s;uniform float time,lamp;varying float a;void main(){float t=time*.075+s.x*.55,R=30.+s.y*14.;vec3 c=vec3(cos(t)*R,65.+s.z*6.+2.*sin(time*.3+s.w*9.),sin(t)*R*1.1-6.),d=normalize(vec3(-sin(t),0.,cos(t))),r=vec3(d.z,0.,-d.x);float gl=smoothstep(.2,.7,sin(time*.35+s.w*20.)*.5+.5),b=sin(time*(8.5+s.w*2.)+s.x*30.)*mix(.18,1.,gl)*wing;vec3 p=position;p.y+=b*.42*wing+.04*wing;vec3 w=c+r*p.x+vec3(0.,1.,0.)*p.y-d*p.z;a=(1.-lamp*.92);gl_Position=projectionMatrix*viewMatrix*vec4(w,1.);}`, fragmentShader: 'varying float a;void main(){gl_FragColor=vec4(vec3(.035,.04,.05),a*.86);}' })); this.birds.frustumCulled = false; this.scene.add(this.birds);
  }
  /** mode: 'far' the whole building, 'out' garden or courts, 'in' inside a home, 'off' */
  mode(m, y) { const v = this.u; this.on = m !== 'off'; this.birds.visible = m === 'far' || m === 'out'; v.fly.value = m === 'out' ? 1 : 0; v.dust.value = m === 'in' ? .8 : m === 'far' ? .9 : 1; m === 'in' ? v.box.value.set(6, 3.2, 6) : v.box.value.set(20, 10, 20); if (y != null) v.fl.value = y; this.dots.visible = m !== 'far'; }
  draw(r, cam, h) { if (!this.on) return; this.u.px.value = h / (2 * Math.tan(cam.fov * .00872665)); const a = r.autoClear; r.autoClear = false; r.setRenderTarget(null); r.render(this.scene, cam); r.autoClear = a; }
}
