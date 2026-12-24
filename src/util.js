import * as T from 'three';
import { MeshoptSimplifier as MS } from 'three/examples/jsm/libs/meshopt_simplifier.module.js';
import { plain } from './materials.js';
const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), damp = (a, b, k, dt) => a + (b - a) * (1 - Math.exp(-k * dt)), wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
export { clamp, damp, wrap };
export const prep = (g, sh = true) => { g.traverse(o => { if (o.isMesh) { o.castShadow = sh; o.receiveShadow = true; const m = o.material; if (!m.userData.p) { m.userData.p = 1; if (m.alphaMode !== 'OPAQUE' && m.name.includes('opacity')) { m.transparent = false; m.alphaTest = .4; m.side = T.DoubleSide; } plain(m); } } }); return g; };


// compressed models store small integers; expand them before baking a transform in
export const flat = m => { const g = m.geometry.clone(); for (const k of ['position', 'normal']) { const a = g.attributes[k], f = new Float32Array(a.count * 3); for (let i = 0; i < a.count; i++) { f[i * 3] = a.getX(i); f[i * 3 + 1] = a.getY(i); f[i * 3 + 2] = a.getZ(i); } g.setAttribute(k, new T.BufferAttribute(f, 3)); } return g.applyMatrix4(m.matrixWorld); };
export const fewer = (g, k) => { // same vertices, fewer triangles
  if (!g.index) return g; const I = Uint32Array.from(g.index.array), p = g.attributes.position, F = p.array instanceof Float32Array ? p.array : Float32Array.from({ length: p.count * 3 }, (_, i) => p.getComponent(i / 3 | 0, i % 3)), want = Math.max(4, I.length / 3 * k | 0) * 3; if (want >= I.length) return g;
  let r = MS.simplify(I, F, 3, want, 1, [])[0]; if (r.length > want * 1.7) r = MS.simplifySloppy(I, F, 3, null, want, 1)[0]; const o = new T.BufferGeometry(); for (const n in g.attributes) o.setAttribute(n, g.attributes[n]); o.setIndex(new T.BufferAttribute(r, 1)); return o; };
const mean = t => { try { const c = document.createElement('canvas'); c.width = c.height = 1; const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(t.image, 0, 0, 1, 1); const d = x.getImageData(0, 0, 1, 1).data; return new T.Color().setRGB(d[0] / 255, d[1] / 255, d[2] / 255, T.SRGBColorSpace); } catch { return new T.Color(.3, .3, .3); } };
export const merged = (root, k = 1, only) => { // every painted part of a model baked into one geometry
  const P = [], N = [], C = [], M = [], I = []; root.updateMatrixWorld(true); root.traverse(o => { if (!o.isMesh || only && !only(o)) return; const m = o.material, g = fewer(flat(o), m.vertexColors ? 1 : k), p = g.attributes.position, n = g.attributes.normal, vc = m.vertexColors && g.attributes.color, col = m.name === 'canvas' ? new T.Color(.022, .022, .024) : m.name === 'paintyel' ? new T.Color(.58, .33, .015) : m.map ? mean(m.map) : m.color, tint = /^(paint\b|paint\.|moto$)/.test(m.name) ? 1 : 0, ix = g.index ? g.index.array : Array.from({ length: p.count }, (_, i) => i), at = new Map();
    for (const v of ix) { let q = at.get(v); if (q === undefined) { at.set(v, q = P.length / 3); const y = p.getY(v), c = m.name === 'paintblk' && y > .34 && y < .72 ? { r: .56, g: .31, b: .014 } : col; P.push(p.getX(v), y, p.getZ(v)); N.push(n.getX(v), n.getY(v), n.getZ(v)); C.push(c.r * (vc ? vc.getX(v) : 1), c.g * (vc ? vc.getY(v) : 1), c.b * (vc ? vc.getZ(v) : 1)); M.push(m.map ? .85 : m.roughness, m.map ? 0 : m.metalness, tint); } I.push(q); } });
  const g = new T.BufferGeometry(); for (const [n, a] of [['position', P], ['normal', N], ['aC', C], ['aM', M]]) g.setAttribute(n, new T.Float32BufferAttribute(a, 3)); g.setIndex(I); return g; };
export const upload = im => { const a = im.instanceMatrix, c = im.instanceColor; a.clearUpdateRanges(); a.addUpdateRange(0, im.count * 16); a.needsUpdate = im.count > 0; if (c) { c.clearUpdateRanges(); c.addUpdateRange(0, im.count * 3); c.needsUpdate = im.count > 0; } };
