// The lift lobby of a residential floor: corridor, three lifts, fire lift, two staircases and the front doors of all homes.
import * as THREE from 'three';
import { json } from './loader.js'; import { rng } from './style.js'; import { signKey } from './fitout.js'; import { Flat, addTex, specs } from './interior.js';
let META; const VL = { typical: 'y', podium: 'p', refuge: 'r', top: 't' }, done = new Set(), load = () => json('model/lobby.json').then(m => META = m);
export const initLobby = load, lobbyInfo = (variant, wing) => META['L' + wing + VL[variant]];
function plate(k, big, small, w = 512, h = 192) { if (done.has(k)) return; done.add(k); const c = document.createElement('canvas'); c.width = w; c.height = h; const x = c.getContext('2d'); x.fillStyle = '#14171a'; x.fillRect(0, 0, w, h); x.fillStyle = '#f0d9a8'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `600 ${small ? 104 : 118}px Georgia,"Times New Roman",serif`; x.fillText(big, w / 2, small ? h * .42 : h * .54, w * .92); if (small) { x.font = '500 34px "Segoe UI",Arial,sans-serif'; x.fillText(small, w / 2, h * .82); } const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; addTex(k, t, [.3, .27, .2]); }
/** looks of the four floors: wall, lift wall [tex, tint], floor, wood */
const LOOK = { 3: ['#f1ebdf', ['m_traver'], 'm_beige', 'oak'], 11: ['#f3eee6', ['f_walnut'], 'm_statuario', 'walnut'], 13: ['#eceae2', ['m_calacatta'], 'm_traver', 'ash'], 18: ['#f2ece2', ['f_oak'], 'm_calacatta', 'walnut'] };
export class Lobby extends Flat {
  constructor(floor, wing, variant, y) {
    const m = lobbyInfo(variant, wing), L = LOOK[floor] || LOOK[11], F = { plant: floor % 4, artset: 1 }; super(floor, wing, variant, y, { id: m.id, meta: m, design: m.rooms.map((r, i) => ({ t: r.t, name: 'Lobby', wall: L[0], feat: L[1], floor: L[2], wood: L[3], metal: 'brass', ac: ['#8c9a7c', '#c9b48e', '#efe8da'], art: ['a' + i % 6, 'a' + (i + 7) % 24, 'a' + (i + 14) % 24], F, leaf: 'v_oak', door: 0, seed: rng('l', floor, wing, i)() })) });
    this.lobby = true; this.tag = `${wing}|${floor}`; this.look = r => ({ bo: r.t === 'stair' ? 1.5 : 1.25, least: r.t === 'stair' ? .24 : .06 }); this.extra = { rail: { t: null, c: '#c9a25a', r: .3, m: 1 } }; plate(signKey('lv|' + this.tag), String(floor)); plate(signKey('Stairs'), 'STAIRS', '', 768, 144); plate(signKey('Fire lift'), 'FIRE LIFT', '', 768, 144); for (const d of m.ld) if (d.u) plate(signKey(this.tag + '|' + d.u), d.u[0] + '-' + floor + d.u.slice(1), '', 512, 236);
  }
  specs(i) { const S = this.design[i], o = specs({ ...S, t: 'living' }); o.rev = o.jamb = o.sill = o.wall; o.tray = o.ceil; if (S.t === 'stair') { o.floor = { t: 'm_grey', c: '#e9e4da' }; o.feat = o.wall; } return o; }
}
