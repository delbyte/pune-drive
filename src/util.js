import * as T from 'three';
import { plain } from './materials.js';
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt)), wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
export { clamp, damp, wrap };
export const prep = (g, sh = true) => { g.traverse(o => { if (o.isMesh) { o.castShadow = sh; o.receiveShadow = true; const m = o.material; if (!m.userData.p) { m.userData.p = 1; if (m.alphaMode !== 'OPAQUE' && m.name.includes('opacity')) { m.transparent = false; m.alphaTest = .4; m.side = T.DoubleSide; } plain(m); } } }); return g; };


// compressed models store small integers; expand them before baking a transform in
export const flat = m => { const g = m.geometry.clone(); for (const k of ['position', 'normal']) { const a = g.attributes[k], f = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { f[i * 3] = a.getX(i); f[i * 3 + 1] = a.getY(i); f[i * 3 + 2] = a.getZ(i); } g.setAttribute(k, new T.BufferAttribute(f, 3)); } return g.applyMatrix4(m.matrixWorld); };
