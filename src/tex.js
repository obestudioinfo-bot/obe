// Tiled exterior textures, painted ahead of time by texgen.js and loaded as images so starting the 3D never stalls the page.
import * as THREE from 'three';
import list from './textures.json'; import { tex } from './loader.js';
export { text, frond, rand, rr } from './texgen.js';
const jobs = [];
const one = ([file, rx, ry, srgb]) => { const t = new THREE.Texture(); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 12; t.flipY = false; if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.repeat.set(rx, ry); jobs.push(tex(`tex/ext/${file}.webp`, { flip: true }).then(q => { t.image = q.image; t.needsUpdate = true; })); return t; };
const get = (name, args) => { const k = name + JSON.stringify(args), e = list[k]; if (!e) { (globalThis.__texmiss ??= []).push([name, args, k]); return name === 'waves' ? new THREE.Texture() : { map: new THREE.Texture(), normalMap: new THREE.Texture() }; } return Array.isArray(e) ? one(e) : Object.fromEntries(Object.entries(e).map(([n, v]) => [n, one(v)])); };
const gen = n => (...a) => get(n, a);
export const tiles = gen('tiles'), stripes = gen('stripes'), plaster = gen('plaster'), marbleDark = gen('marbleDark'), marbleLight = gen('marbleLight'), planks = gen('planks'), asphalt = gen('asphalt'), waves = gen('waves'), ready = () => Promise.all(jobs);
