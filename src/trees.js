// Real 3D trees around the viewer: scanned trunks and limbs with leaf-sprig cards. Leaves thin out and grow with distance, card by card, so nothing jumps;
// far off the photo cut-outs take over, same tree, same pose.
import * as T from 'three';
import { MeshoptSimplifier as MS } from 'three/examples/jsm/libs/meshopt_simplifier.module.js';
import { U, patch, tex, PLANT } from './materials.js';
const MODEL = [0, 0, 2, 1, 3, 4, 5, 6, 7], SX = [1.5, 1, 1.1, 1.5, 1.05, 1, 1, 1, 1], f3 = v => v.toFixed(3);
const INST = `attribute vec4 aT;attribute vec2 aO;uniform vec3 uEye,uSunD;uniform float uTime,uNear;varying vec3 vC;varying float vK;varying float vSp;
const vec3 PL[9]=vec3[9](${PLANT.slice(0, 9).map(p => `vec3(${p.map(f3).join()})`).join()});const float SX[9]=float[9](${SX.map(f3).join()});
float hh(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}`;
const HEAD = `float sp=floor(aT.w+.0005),sd=hh(aT.xz),s2=hh(aT.zx+3.7);vec3 pl=PL[int(sp)];float tf=floor(fract(aT.w)*4096.),Ht=2.+mod(tf,64.)*.4,st=SX[int(sp)]*(.6+floor(tf/64.)*.06),ca=cos(sd*6.2831853),sa=sin(sd*6.2831853);
 vec3 org=vec3(aT.x+aO.x,aT.y-.12,aT.z+aO.y);vSp=sp;float D=length(org.xz-uEye.xz)+max(0.,uEye.y-org.y-15.)*2.5;vK=smoothstep(uNear*.93,uNear,D);vC=vec3(sd,s2,0.);
 #define ROT(v) vec3((v).x*ca-(v).z*sa,(v).y,(v).z*ca+(v).x*sa)\n`;
const SWAY = `vec3 sway(vec3 p,float a){float t=uTime;return vec3(sin(t*1.1+p.x*.21+p.z*.13)+.5*sin(t*2.3+p.z*.5),0.,cos(t*.9+p.z*.19))*a;}`;
const DITHER = 'float cl=smoothstep(3.4,1.4,length(vFogW));if(cl>0.&&fract(52.9829189*fract(dot(gl_FragCoord.xy+17.,vec2(.06711056,.00583715))))<cl)discard;if(vK>0.&&fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))<vK)discard;';
const nrm = f => [['#include <normal_fragment_begin>', f + 'vec3 nonPerturbedNormal=normal;'], ['#include <normal_fragment_maps>', '']];

export async function nearTrees(scene, Q, an) {
  const s = Q.hi ? '' : '_s', b = await new Response((await fetch('m/trees.bin?v=' + __VM)).body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(), hl = new Uint32Array(b, 0, 1)[0], M = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, hl))), base = 4 + hl;
  const leafT = tex(`t/leaf${s}.webp`, true, false, an), barkT = tex(`t/bark${s}.webp`, true, false, an); leafT.premultiplyAlpha = false;
  const u = { tL: { value: leafT }, tB: { value: barkT }, uNear: U.near, uCell: { value: Q.hi ? 512 : 256 } }, cap0 = Q.nearN, N = Math.ceil(cap0 * 1.3), keep = Q.cards, set = n => ({ aT: new Float32Array(n * 4), aO: new Float32Array(n * 2), max: n, n: 0, geo: [], a: [] }), sets = M.map(() => [set(Math.min(N, Q.fullN)), set(N)]); await MS.ready;
  const inst = (g, S) => { const a = new T.InstancedBufferAttribute(S.aT, 4), o = new T.InstancedBufferAttribute(S.aO, 2); a.setUsage(T.DynamicDrawUsage); o.setUsage(T.DynamicDrawUsage); g.setAttribute('aT', a); g.setAttribute('aO', o); g.instanceCount = 0; S.geo.push(g); S.a.push(a, o); };
  const mesh = (g, m, d) => { const o = new T.Mesh(g, m); o.customDepthMaterial = d; o.frustumCulled = false; o.receiveShadow = true; o.castShadow = Q.radius > 1 || !/^wood/.test(m.customProgramCacheKey()); o.visible = false; scene.add(o); g.userData.o = o; return o; };
  // --- wood (and palm fronds)
  const wv = `#include <common>\n${INST}attribute vec3 aP,aN,aCol;attribute vec2 aU;uniform float uTx;varying vec2 vU;varying vec3 vCol,vNw;${SWAY}`, wood = {};
  const woodM = (tx, leaf, U4) => { const uu = { ...u, uR: { value: new T.Vector4(...U4) }, uTx: { value: tx } };
    const V = [['#include <common>', wv.replace('uniform float uTx;', 'uniform float uTx;uniform vec4 uR;')], ['#include <beginnormal_vertex>', `${HEAD}vec3 objectNormal=ROT(aN);vNw=objectNormal;vU=uR.xy+aU*uR.zw;vCol=aCol*aCol;`], ['#include <begin_vertex>', `vec3 q=aP*1.63835*vec3(st,1.,st);vec3 transformed=org+ROT(q)*Ht;transformed+=sway(transformed,.05*q.y*q.y*${leaf ? '2.2' : '1.'});`]];
    const VD = [['#include <common>', V[0][1]], ['#include <begin_vertex>', HEAD + V[2][1]]]; V[2] = [V[2][0], V[2][1] + 'vK=max(vK,smoothstep(3.6,2.5,length(org.xz-uEye.xz))*step(q.y*Ht,5.5));']; // a trunk the camera is backing into melts away
    const m = patch(new T.MeshStandardMaterial({ roughness: .95, side: leaf ? T.DoubleSide : T.FrontSide }), 'wood' + leaf + (tx < 0), V, [['#include <common>', `#include <common>\nuniform sampler2D tB;uniform float uTx;varying vec2 vU;varying vec3 vC,vCol,vNw;varying float vK,vSp;`],
      ['#include <map_fragment>', DITHER.replace('3.4,1.4', '1.5,.8') + (tx < 0 ? `diffuseColor.rgb=vCol*${leaf ? 'mix(vec3(1.1,1.25,.9),vec3(1.7,1.65,1.1),vC.x)' : '1.1'};` : `vec2 c=vec2(mod(uTx,3.),floor(uTx/3.)),q=clamp(fract(vU),.002,.998);diffuseColor.rgb=textureGrad(tB,vec2((c.x+q.x)/3.,1.-(c.y+1.-q.y)/3.),dFdx(vU)/3.,dFdy(vU)/3.).rgb*mix(vec3(.8,.76,.7),vec3(1.05,1.,.92),vC.y);`)],
      ...nrm(leaf ? 'float faceDirection=1.;vec3 nn=normalize(vNw);if(dot(nn,vFogW)>0.)nn=-nn;nn=normalize(nn+vec3(0.,.5,0.)+uSunD*.35);vec3 normal=normalize((viewMatrix*vec4(nn,0.)).xyz);' : 'float faceDirection=1.;vec3 normal=normalize((viewMatrix*vec4(normalize(vNw),0.)).xyz);')], uu);
    const d = patch(new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, side: T.DoubleSide }), 'woodD', VD, [['#include <common>', '#include <common>\nvarying float vK;'], ['#include <map_fragment>', 'if(vK>.5)discard;']], uu); return [m, d]; };
  // --- leaves
  const LV = `#include <common>\n${INST}attribute vec3 aP,aF,aN,aK;attribute vec2 aU;varying vec2 vU,vQ;varying vec3 vNw;${SWAY}`, big = f3(1 / Math.sqrt(keep));
  const LB = `float kf=mix(1.,${f3(Q.thin[2])},smoothstep(${f3(Q.thin[0])},${f3(Q.thin[1])},D)),cs=clamp((kf-aK.z)/(kf*.14),0.,1.)/sqrt(kf);vec3 q=aP*1.63835*vec3(st,1.,st);vec3 transformed=org+ROT(q)*Ht;vec3 off=ROT(aF)*1.63835*Ht*mix(1.,st,.35)*${big}*cs;transformed+=sway(transformed,.05*q.y*q.y)+off;transformed.y+=sin(uTime*3.1+aP.x*90.+aU.x*2.)*.018;if(sp<4.5&&q.y*Ht<min(3.4,Ht*.3))transformed=vec3(0.,-9999.,0.);vU=vec2((aK.x+aU.x)/4.,1.-(float(${'MI'})+1.-aU.y)/6.);vQ=vec2(aK.y,q.y);`;
  const cardM = i => { const V = [['#include <common>', LV], ['#include <beginnormal_vertex>', `${HEAD}vec3 objectNormal=ROT(aN);vNw=objectNormal;`], ['#include <begin_vertex>', LB.replace('MI', i)]], key = 'card' + i + big;
    const AL = 'vec4 tc=texture2D(tL,vU);float lv=max(0.,log2(max(length(dFdx(vU)*vec2(4.,6.)),length(dFdy(vU)*vec2(4.,6.)))*uCell));tc.a*=1.+lv*.13;';
    const m = patch(new T.MeshStandardMaterial({ roughness: .62, side: T.DoubleSide }), key, V, [['#include <common>', '#include <common>\nuniform sampler2D tL,tNz;uniform float uCell;float ln(vec2 p){return texture2D(tNz,p*.03125).r;}varying vec2 vU,vQ;varying vec3 vC,vNw;varying float vK,vSp;'], ['#include <map_fragment>', `${DITHER}${AL}vec2 lq=vU*vec2(4.,6.)*17.+vQ.y*31.;float lg=ln(lq),lb=smoothstep(.5,2.5,lv);tc.a-=smoothstep(.5,.85,lg)*.75*mix(.35,1.,lb);if(tc.a<.5)discard;tc.rgb*=mix(1.,.55+1.05*ln(lq*1.7+9.),.35+.65*lb);
     vec3 g=vSp<.5?vec3(1.7,1.95,1.02):vSp<1.5?vec3(1.8,1.95,1.08):vSp<2.5?vec3(.84,.96,.6):vSp<3.5?vec3(.7,.84,.54):vSp<4.5?vec3(.95,1.02,.55):vSp<5.5?vec3(.78,.8,.46):vec3(1.,1.06,.76);g*=mix(vec3(.8,.87,.82),vec3(1.2,1.08,.95),vC.x);
     tc.rgb*=g;diffuseColor.rgb=mix(vec3(dot(tc.rgb,vec3(.33)))*vec3(1.,1.02,.86),tc.rgb,.62)*mix(.5,1.2,vQ.x);`],
      ...nrm('float faceDirection=1.;vec3 normal=normalize((viewMatrix*vec4(normalize(normalize(vNw)+uSunD*.3),0.)).xyz);'),
      ['#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directDiffuse+=diffuseColor.rgb*vec3(1.35,1.3,.32)*(pow(max(dot(normalize(vFogW),uSunD),0.),3.)*1.3+smoothstep(-.1,.8,normalize(vFogW).y)*.6)*mix(.35,1.,vQ.x);reflectedLight.indirectDiffuse*=mix(.95,1.6,vQ.x);reflectedLight.indirectSpecular*=.15;reflectedLight.directSpecular*=.1;']], u);
    const d = patch(new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, side: T.DoubleSide }), key + 'D', [['#include <common>', LV], ['#include <begin_vertex>', HEAD + LB.replace('MI', i)]], [['#include <common>', '#include <common>\nuniform sampler2D tL;varying vec2 vU;varying float vK;'], ['#include <map_fragment>', 'if(vK>.5||texture2D(tL,vU).a<.4)discard;']], u); return [m, d]; };
  M.forEach((h, i) => { const at = (o, C, k, n) => new T.BufferAttribute(new C(b, base + h.o + o[0], o[1]), k, n);
    for (const q of h.bark) { const n = q.nv, mats = woodM(q.tex, q.leaf ? 1 : 0, q.uv), P = at(q.p, Int16Array, 3, true), I = Uint32Array.from(at(q.i, n > 65535 ? Uint32Array : Uint16Array, 1).array), F = Float32Array.from(P.array, v => v / 32767), A = { position: P, aP: P, aN: at(q.n, Int8Array, 3, true), aU: at(q.t, Uint16Array, 2, true), aCol: q.c ? at(q.c, Uint8Array, 3, true) : new T.BufferAttribute(new Uint8Array(n * 3).fill(255), 3, true) };
      const less = k => { const want = Math.max(90, I.length / 3 * k | 0) * 3; if (want >= I.length) return I; const r = MS.simplify(I, F, 3, want, 1, [])[0]; return r.length > want * 1.7 && !q.leaf ? MS.simplifySloppy(I, F, 3, null, want, 1)[0] : r; };
      sets[i].forEach((S, far) => { const g = new T.InstancedBufferGeometry(); for (const k in A) g.setAttribute(k, A[k]); g.setIndex(new T.BufferAttribute(less(far ? (q.leaf ? .4 : Q.barkFar) : Q.bark), 1)); inst(g, S); mesh(g, ...mats); }); }
    if (h.card) { const c = h.card, n = Math.floor(c.n * keep), P = new Int16Array(n * 12), K = new Uint8Array(n * 8), UV = new Uint8Array(n * 8), I = new Uint16Array(n * 6), p = new Int16Array(b, base + h.o + c.p[0], c.p[1]), k = new Uint8Array(b, base + h.o + c.k[0], c.k[1]);
      for (let j = 0; j < n; j++) for (let v = 0; v < 4; v++) { const o = j * 4 + v; P.set([p[j * 3], p[j * 3 + 1], p[j * 3 + 2]], o * 3); K.set([k[j * 2], k[j * 2 + 1]], o * 2); UV.set([v === 1 || v === 2 ? 1 : 0, v > 1 ? 1 : 0], o * 2); if (!v) I.set([o, o + 1, o + 2, o, o + 2, o + 3], j * 6); }
      const kf = new Float32Array(n * 12); for (let j = 0; j < n * 4; j++) { kf[j * 3] = K[j * 2]; kf[j * 3 + 1] = K[j * 2 + 1] / 255; kf[j * 3 + 2] = (j >> 2) / n; }
      const mats = cardM(i), pa = new T.BufferAttribute(P, 3, true), A = { position: pa, aP: pa, aF: new T.BufferAttribute(new Int16Array(b, base + h.o + c.o[0], n * 12), 3, true), aN: new T.BufferAttribute(new Int8Array(b, base + h.o + c.nr[0], n * 12), 3, true), aK: new T.BufferAttribute(kf, 3), aU: new T.BufferAttribute(UV, 2) }, ix = new T.BufferAttribute(I, 1);
      sets[i].forEach((S, far) => { const g = new T.InstancedBufferGeometry(); for (const k in A) g.setAttribute(k, A[k]); g.setIndex(ix); if (far) g.setDrawRange(0, Math.ceil(n * Q.thin[2]) * 6); inst(g, S); mesh(g, ...mats); }); } });
  let lx = 1e9, lz = 1e9, ln = -1, cap = cap0, R = Q.nearR, want = 0;
  return { slim(f) { cap = Math.max(8, cap * f | 0); R *= Math.sqrt(f); lx = 1e9; },
    ease(dt) { U.near.value += Math.min(14 * dt, Math.max(-14 * dt, want - U.near.value)); },
    update(x, z, chunks) {
      const mv = Math.hypot(x - lx, z - lz); if (mv < 4 && ln === chunks.size) return; lx = x; lz = z; ln = chunks.size; const L = [], n = Math.min(N, Math.ceil(cap * 1.3));
      for (const c of chunks.values()) { if (Math.max(c.X0 - x, x - c.X0 - 580, c.Z0 - z, z - c.Z0 - 580) > R + 6) continue; const t = c.o.trees, m = c.tree ? c.tree.geometry.instanceCount : 0; for (let i = 0; i < m; i++) { const o = i * 4; if (t[o + 3] >= 9) continue; const d = Math.hypot(t[o] + c.X0 - x, t[o + 2] + c.Z0 - z); if (d < R + 6) L.push([d, t, o, c]); } }
      L.sort((a, b) => a[0] - b[0]); want = L.length > cap ? Math.max(8, L[cap][0] - 5) : R; const max = L.length > n ? L[n][0] - 4.5 : R; if (mv > 60 || U.near.value > max) U.near.value = Math.min(want, max); if (L.length > n) L.length = n;
      for (const [a, b] of sets) a.n = b.n = 0;
      for (const [d, t, o, c] of L) { const [a, b] = sets[MODEL[t[o + 3] | 0]], S = d < Q.thin[1] + 5 && a.n < a.max ? a : b; S.aT.set(t.subarray(o, o + 4), S.n * 4); S.aO.set([c.X0, c.Z0], S.n * 2); S.n++; }
      for (const S of sets.flat()) { for (const g of S.geo) { g.instanceCount = S.n; g.userData.o.visible = S.n > 0; } for (const a of S.a) { a.clearUpdateRanges(); a.addUpdateRange(0, S.n * a.itemSize); a.needsUpdate = S.n > 0; } }
    } };
}
