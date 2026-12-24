// Goods carriers, built from a side profile and panels: the small tempo and the painted Tata truck.
import * as T from 'three';
const C = { white: [.55, .55, .52], cream: [.5, .43, .3], glass: [.012, .017, .02], black: [.018, .018, .018], tarp: [.05, .06, .075], brown: [.17, .075, .035], orange: [.46, .13, .02], yellow: [.52, .32, .02], red: [.3, .02, .015], steel: [.2, .2, .2], lamp: [.75, .74, .68], tail: [.35, .01, .01], blue: [.03, .09, .26], wood: [.2, .12, .06] };
function make(parts) {
  const P = [], N = [], K = []; for (const [g0, c] of parts) { const g = g0.index ? g0.toNonIndexed() : g0; const p = g.attributes.position, n = g.attributes.normal; for (let i = 0; i < p.count; i++) { P.push(p.getX(i), p.getY(i), p.getZ(i)); N.push(n.getX(i), n.getY(i), n.getZ(i)); const s = 1 - .28 * Math.max(0, 1 - p.getY(i) / 1.1); K.push(c[0] * s, c[1] * s, c[2] * s); } } // road dust darkens the skirts
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new T.Float32BufferAttribute(N, 3)); g.setAttribute('color', new T.Float32BufferAttribute(K, 3)); g.setIndex([...Array(P.length / 3).keys()]);
  const m = new T.MeshStandardMaterial({ vertexColors: true, roughness: .55 }); m.name = 'lorry'; const s = new T.Group(); s.add(new T.Mesh(g, m)); return { scene: s };
}
const box = (x, y, z, w, h, l, rx = 0) => { const g = new T.BoxGeometry(w, h, l); if (rx) g.rotateX(rx); return g.translate(x, y, z); };
const prof = (pts, w, b = .05) => { const s = new T.Shape(pts.map(([z, y]) => new T.Vector2(z, y))), g = new T.ExtrudeGeometry(s, { depth: w - 2 * b, bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelSegments: 2, steps: 1 }); g.rotateY(-Math.PI / 2).translate(w / 2 - b, 0, 0); return g; }; // side view (z forward, y up) pulled across the width
const wheel = (x, z, r, w) => [[new T.CylinderGeometry(r, r, w, 14).rotateZ(Math.PI / 2).translate(x, r, z), C.black], [new T.CylinderGeometry(r * .52, r * .52, w + .03, 10).rotateZ(Math.PI / 2).translate(x, r, z), C.steel]];
export function tempo(body = 'cream') { // 3.8 m mini truck with high boarded sides under a tarpaulin
  const L = [[prof([[1.9, .42], [1.93, .85], [1.62, 1.0], [1.28, 1.72], [.55, 1.78], [.5, .42]], 1.46), C.white], [box(0, 1.4, 1.525, 1.24, .6, .03, -.44), C.glass], [box(0, .6, 1.95, 1.4, .2, .06), C.black], [box(0, .46, -.7, 1.3, .16, 2.5), C.black]];
  for (const s of [-1, 1]) L.push([box(s * .735, 1.32, 1.0, .02, .42, .52), C.glass], [box(s * .55, .82, 1.955, .26, .14, .03), C.lamp], [box(s * .6, .72, -1.92, .16, .2, .03), C.tail], [box(s * .86, 1.35, 1.42, .1, .22, .05), C.black], ...wheel(s * .62, 1.3, .29, .17), ...wheel(s * .62, -1.1, .29, .17));
  L.push([box(0, 1.17, -.72, 1.52, 1.12, 2.4), C[body]], [box(0, 1.82, -.72, 1.56, .22, 2.44), C.tarp]); for (let k = 0; k < 6; k++) for (const s of [-1, 1]) L.push([box(s * .77, 1.17, -1.8 + k * .43, .03, 1.12, .05), C.steel]); for (const y of [.8, 1.15, 1.5]) L.push([box(0, y, -.72, 1.56, .035, 2.43), C.wood]);
  return make(L);
}
export function truck() { // 8 m two-axle lorry: orange cab, boarded body, tarpaulin
  const L = [[prof([[4, .7], [4.02, 1.55], [3.86, 2.62], [2.5, 2.7], [2.45, .7]], 2.3, .07), C.orange], [box(0, 2.14, 3.99, 1.96, .72, .04, -.14), C.glass], [box(0, 1.3, 4.09, 1.7, .5, .04), C.yellow], [box(0, 1.3, 4.11, 1.2, .3, .04), C.black], [box(0, .72, 4.1, 2.3, .26, .16), C.black], [box(0, 2.85, 3.1, 2.1, .3, 1.1), C.yellow], [box(0, .85, -.9, .9, .24, 6.4), C.black]];
  for (const s of [-1, 1]) L.push([box(s * 1.155, 2.05, 3.3, .02, .6, .8), C.glass], [box(s * .9, .98, 4.12, .26, .2, .04), C.lamp], [box(s * 1.32, 2.0, 3.95, .16, .42, .06), C.black], [box(s * .95, .95, -4.12, .3, .16, .04), C.tail], ...wheel(s * .98, 2.95, .5, .28), ...wheel(s * .92, -2.6, .5, .5));
  L.push([box(0, 2.0, -.95, 2.42, 1.75, 6.3), C.brown], [box(0, 2.98, -.95, 2.36, .26, 6.2), C.tarp], [box(0, 1.24, -.95, 2.47, .22, 6.34), C.blue]); for (let k = 0; k < 9; k++) for (const s of [-1, 1]) L.push([box(s * 1.225, 2.0, -4 + k * .77, .05, 1.8, .09), C.orange]); for (const y of [1.65, 2.05, 2.45]) L.push([box(0, y, -.95, 2.47, .045, 6.33), C.yellow]); L.push([box(0, 1.24, -4.13, 1.7, .2, .03), C.yellow]);
  return make(L);
}
