// Pieces modelled in Blender (tools/blender/props.py), unpacked from one small binary file.
import * as THREE from 'three';
let J = null, B = null; export const setProps = (j, b) => { J = j; B = b; }, hasProps = () => !!J;
/** [[material name, geometry with metric uv]] for a piece, lod 'hi' or 'lo' */
export function prop(name, lod = 'hi') {
  return (J?.[name]?.[lod] || []).map(([m, nv, ni, op, on, ou, oi]) => { const P = new Int16Array(B, op, nv * 3), N = new Int8Array(B, on, nv * 4), T = new Int16Array(B, ou, nv * 2), p = new Float32Array(nv * 3), n = new Float32Array(nv * 3), u = new Float32Array(nv * 2); for (let i = 0; i < nv; i++) { for (let k = 0; k < 3; k++) { p[i * 3 + k] = P[i * 3 + k] / 10000; n[i * 3 + k] = N[i * 4 + k] / 127; } u[i * 2] = T[i * 2] / 5000; u[i * 2 + 1] = T[i * 2 + 1] / 5000; }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(p, 3)); g.setAttribute('normal', new THREE.BufferAttribute(n, 3)); g.setAttribute('uv', new THREE.BufferAttribute(u, 2)); g.setIndex([...new Uint16Array(B, oi, ni)]); return [m, g]; });
}
