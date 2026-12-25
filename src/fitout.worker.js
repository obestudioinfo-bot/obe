import { furnish, pack, buffers } from './fitout.js'; import { setProps } from './props.js';
onmessage = e => { const { id, job, props } = e.data; if (props) return setProps(...props); try { const r = pack(furnish(job)); postMessage({ id, r }, buffers(r)); } catch (x) { postMessage({ id, err: String(x?.stack || x) }); } };
