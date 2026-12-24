// Decides how much to draw while the picture is moving. Sharpness is the last thing to go: distant trees, near trees and reflection updates are cut first,
// the picture never drops below 0.6 megapixels and is always antialiased. At rest every step sharpens to full quality (post.refine).
//   mp: megapixels while moving, aa: antialiasing samples, far: share of distant trees, eco: 1 = near trees off, 2 = reflections keep their last state too
export const STEPS = [{ mp: 2.6, aa: 4, far: 1, eco: 0 }, { mp: 1.9, aa: 4, far: 1, eco: 0 }, { mp: 1.45, aa: 4, far: .8, eco: 0 }, { mp: 1.15, aa: 4, far: .65, eco: 0 }, { mp: 1.15, aa: 4, far: .4, eco: 1 }, { mp: .9, aa: 4, far: .4, eco: 1 }, { mp: .9, aa: 2, far: .25, eco: 2 }, { mp: .6, aa: 2, far: .15, eco: 2 }];
const median = a => { const s = [...a].sort((x, y) => x - y); return s[s.length >> 1]; };
export class Pace {
  constructor(start, set) { this.t = start; this.set = set; this.win = []; this.skip = 6; this.cap = 0; this.trial = null; this.good = 0; this.wait = 4; }
  go(i) { i = Math.max(0, Math.min(STEPS.length - 1, i)); if (i === this.t) return false; this.t = i; this.win = []; this.skip = 5; this.set(i); return true; }
  /** ms: time since the last moving frame; gms: measured work of the graphics chip, 0 when the browser cannot tell */
  frame(ms, gms = 0) {
    if (ms > 1500) { this.win = []; return; } if (this.skip > 0) { this.skip--; return; } this.win.push(ms); const n = this.win.length, slow = median(this.win) > 60; if (n < (slow ? 5 : 16)) return; const m = median(this.win); this.win = [];
    if (this.trial) { // did going down help? screens refresh in fixed beats, so it can take a few steps to show. If three do not help, the screen or the battery
      // saver sets the rhythm, not our picture: go back up and accept it
      const T = this.trial; if (gms || m <= T.ms * .9) this.trial = null; else if (++T.n < 3 && this.go(this.t + 1)) return; else { this.trial = null; this.cap = Math.max(this.cap, T.ms * 1.12); this.good = 0; this.go(T.from); return; } }
    const heavy = gms ? gms > 12 : m > Math.max(21, this.cap), light = gms ? gms < 6.5 : m < Math.max(17.6, this.cap / 1.05);
    if (heavy) { if (this.climbed) { this.climbed = false; this.wait = Math.min(400, this.wait * 5); } this.good = 0; const from = this.t; if (this.go(from + 1)) this.trial = { from, ms: m, n: 0 }; }
    else if (light && this.t > 0) { this.climbed = false; if (++this.good >= this.wait) { this.good = 0; if (this.go(this.t - 1)) this.climbed = true; } }
    else { this.climbed = false; this.good = 0; }
  }
}
