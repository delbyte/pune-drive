// Metro trains on the real lines: accelerate, stop at every station, turn back at the ends. Where each one is depends only on the clock.
import * as T from 'three';
const COL = ['#5b2c86', '#0b8ba6', '#c81e63'], CAR = 21.6, GAP = 22.2, DT = .5;
function skin(col) { // one coach side: brushed steel, line-colour band, dark windows, four pairs of doors. right end holds the cab front
  const c = document.createElement('canvas'); c.width = 1024; c.height = 256; const g = c.getContext('2d'), W = 840; g.fillStyle = '#c9ced2'; g.fillRect(0, 0, 1024, 256); for (let i = 0; i < 40; i++) { g.fillStyle = `rgba(90,100,110,${.03 + (i * 37 % 7) * .006})`; g.fillRect(0, i * 6.4, W, 1.5); }
  g.fillStyle = col; g.fillRect(0, 172, W, 26); g.fillRect(0, 26, W, 12); g.fillStyle = '#e9ecee'; g.fillRect(0, 164, W, 5); g.fillStyle = '#10161b'; g.fillRect(0, 62, W, 74);
  for (let d = 0; d < 4; d++) { const x = (d + .5) * W / 4; g.fillStyle = '#d8dcdf'; g.fillRect(x - 34, 44, 68, 176); g.fillStyle = '#141b21'; g.fillRect(x - 28, 60, 25, 88); g.fillRect(x + 3, 60, 25, 88); g.strokeStyle = '#59626a'; g.lineWidth = 2; g.strokeRect(x - 34, 44, 68, 176); g.beginPath(); g.moveTo(x, 44); g.lineTo(x, 220); g.stroke(); g.fillStyle = col; g.fillRect(x - 34, 176, 68, 18); }
  g.fillStyle = '#3a4046'; g.fillRect(0, 232, W, 24); g.fillStyle = col; g.fillRect(848, 0, 176, 256); g.fillStyle = '#0c1116'; g.beginPath(); g.roundRect(862, 40, 148, 104, 18); g.fill(); g.fillStyle = '#ffb347'; g.font = '700 22px Arial'; g.textAlign = 'center'; g.fillText('PUNE METRO', 936, 32, 140); g.fillStyle = '#fff8e0'; for (const x of [874, 974]) g.fillRect(x, 172, 26, 14); g.fillStyle = '#20262b'; g.fillRect(848, 214, 176, 42);
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; return t;
}
function coach() { // rounded section swept along the length; the ends show the cab
  const S = [[-1.3, .25], [-1.45, .5], [-1.45, 2.6], [-1.3, 3.35], [-.8, 3.72], [0, 3.82], [.8, 3.72], [1.3, 3.35], [1.45, 2.6], [1.45, .5], [1.3, .25]], P = [], U = [], I = [], H = CAR / 2; const v = y => (y - .25) / 3.6;
  for (let k = 0; k + 1 < S.length; k++) { const a = S[k], b = S[k + 1], n = P.length / 3; for (const [x, y, z, u] of [[...a, -H, 0], [...a, H, .82], [...b, H, .82], [...b, -H, 0]]) { P.push(x, y, z); U.push(u, k > 2 && k < 7 ? .99 : Math.min(.9, v(y))); } I.push(n, n + 1, n + 2, n, n + 2, n + 3); }
  for (const e of [-1, 1]) { const n = P.length / 3; P.push(0, 1.9, H * e); U.push(.914, .5); for (const [x, y] of S) { P.push(x, y, H * e); U.push(.914 + x / 1.45 * .085 * e, Math.min(.99, v(y))); } for (let k = 0; k < S.length; k++) { const a = n + 1 + k, b = n + 1 + (k + 1) % S.length; e > 0 ? I.push(n, b, a) : I.push(n, a, b); } }
  const g = new T.BufferGeometry(); g.setAttribute('position', new T.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new T.Float32BufferAttribute(U, 2)); g.setIndex(I); const q = g.toNonIndexed(); q.computeVertexNormals(); return q;
}
export async function metro(scene, base, plain) {
  const L = await (await fetch('metro.json')).json(), g = coach(), lines = L.map(l => {
    const n = l.p.length / 4, s = new Float32Array(n); for (let i = 1; i < n; i++) s[i] = s[i - 1] + Math.hypot(l.p[i * 4] - l.p[i * 4 - 4], l.p[i * 4 + 1] - l.p[i * 4 - 3]); const len = s[n - 1];
    const st = l.s.map(([x, z]) => { let b = 0, d = 1e9; for (let i = 0; i < n; i++) { const q = Math.hypot(l.p[i * 4] - x, l.p[i * 4 + 1] - z); if (q < d) { d = q; b = s[i]; } } return Math.min(len - 40, Math.max(40, b)); }).sort((a, b) => a - b);
    const run = stops => { const o = []; for (let k = 0; k + 1 < stops.length; k++) { for (let t = 0; t < 22; t += DT) o.push(stops[k]); let x = stops[k], v = 0; const e = stops[k + 1], D = Math.sign(e - x); while ((e - x) * D > .4) { const r = Math.abs(e - x); v = Math.min(v + .9 * DT, 21, Math.max(.6, Math.sqrt(1.7 * r))); x += D * Math.min(v * DT, r); o.push(x); } } return o; };
    const a = run(st), b = run([...st].reverse()), tt = Float32Array.from([...a, ...b]), half = a.length, N = Math.max(2, Math.round(tt.length * DT / 270));
    const m = plain(new T.MeshStandardMaterial({ map: skin(COL[l.l]), roughness: .32, metalness: .35, side: T.DoubleSide })), im = new T.InstancedMesh(g, m, 12); im.count = 0; im.frustumCulled = false; im.castShadow = true; scene.add(im); return { p: l.p, s, n, tt, half, N, im };
  });
  const M = new T.Matrix4(), E = new T.Euler(0, 0, 0, 'YXZ'), q = new T.Quaternion(), v = new T.Vector3(), one = new T.Vector3(1, 1, 1);
  const at = (l, d, side) => { let lo = 0, hi = l.n - 2; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (l.s[m] <= d) lo = m; else hi = m - 1; } const i = lo, t = Math.max(0, Math.min(1, (d - l.s[i]) / (l.s[i + 1] - l.s[i] || 1))), k = i * 4, P = l.p, f = o => P[k + o] + (P[k + 4 + o] - P[k + o]) * t, dx = P[k + 4] - P[k], dz = P[k + 5] - P[k + 1], r = Math.hypot(dx, dz) || 1, w = f(3) * side; return [f(0) + dz / r * w, base + f(2) + .2, f(1) - dx / r * w]; };
  return { lines, step(now, x, z, R) { for (const l of lines) { let c = 0; const T_ = l.tt.length * DT; for (let k = 0; k < l.N && c < 10; k++) { const t = (now + 400 + k * T_ / l.N) % T_, i = t / DT | 0, j = Math.min(l.tt.length - 1, i + 1), fw = i < l.half, D = fw ? 1 : -1, d = l.tt[i] + (Math.abs(l.tt[j] - l.tt[i]) < 20 ? l.tt[j] - l.tt[i] : 0) * (t / DT - i), sd = fw ? 1 : -1; const mid = at(l, d, 0); if (Math.hypot(mid[0] - x, mid[2] - z) > R) continue;
    for (let e = -1; e <= 1; e++) { const a = at(l, d + e * GAP - 7.5, sd), b = at(l, d + e * GAP + 7.5, sd); E.set(-Math.atan2(b[1] - a[1], 15), Math.atan2(b[0] - a[0], b[2] - a[2]), 0); M.compose(v.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2), q.setFromEuler(E), one); l.im.setMatrixAt(c++, M); } }
    l.im.count = c; l.im.visible = c > 0; if (c) l.im.instanceMatrix.needsUpdate = true; } } };
}
