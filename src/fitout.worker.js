import { furnish, pack, buffers } from './fitout.js';
onmessage = e => { const { id, job } = e.data; try { const r = pack(furnish(job)); postMessage({ id, r }, buffers(r)); } catch (x) { postMessage({ id, err: String(x?.stack || x) }); } };
