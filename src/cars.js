// Cars seen on Pune's roads: one painted atlas shared by every body, tinted per car.
import * as T from 'three';
import { patch, tex, GROW } from './materials.js';
import { fewer } from './util.js';
export const CARC = [0xf3f3f0, 0xf3f3f0, 0xf3f3f0, 0xf3f3f0, 0xb4b7ba, 0xb4b7ba, 0x6c7074, 0x2b2d31, 0x101113, 0x86151a, 0x1d3566, 0x5a4636, 0xb9ab8f].map(c => new T.Color(c));
export const pick = u => u < .4 ? 0 : u < .62 ? 1 : u < .86 ? 2 : 3;
export async function loadCars(Q, an) {
  const s = Q.hi ? '' : '_s', b = await new Response((await fetch('m/cars.bin?v=' + __VM)).body.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(), hl = new Uint32Array(b, 0, 1)[0], H = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, hl))), B = 4 + hl;
  const geo = l => { const g = new T.BufferGeometry(), A = (C, [o, n], k, nm) => g.setAttribute(nm, new T.BufferAttribute(new C(b, B + o, n), k, true)); const q = new Int16Array(b, B + l.p[0], l.p[1]), f = new Float32Array(l.p[1]); for (let i = 0; i < f.length; i++) f[i] = q[i] * 2.5 / 32767; g.setAttribute('position', new T.BufferAttribute(f, 3)); A(Int8Array, l.n, 3, 'normal'); A(Uint16Array, l.t, 2, 'uv'); g.setIndex(new T.BufferAttribute(new Uint16Array(b, B + l.i[0], l.i[1]), 1)); return g; };
  const t = (n, c) => tex(`t/car_${n}${s}.webp`, c, false, an), M = Q.hi ? T.MeshPhysicalMaterial : T.MeshStandardMaterial;
  const mt = { map: t('col', true), normalMap: t('nrm', false) }, tO = t('orm', false), mat = uFar => patch(new M({ ...mt, roughness: 1, metalness: 0, envMapIntensity: .85, ...(Q.hi ? { clearcoat: 1, clearcoatRoughness: .04 } : {}) }), 'car' + Q.hi, GROW, [
    ['#include <common>', '#include <common>\nuniform sampler2D tO;vec4 cO;'],
    ['#include <map_fragment>', 'vec4 cN=texture2D(normalMap,vMapUv);if(cN.b<.5)discard;float cl=smoothstep(3.6,2.2,length(vFogW));if(cl>0.&&fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))<cl)discard;cO=texture2D(tO,vMapUv);diffuseColor.rgb=texture2D(map,vMapUv).rgb;'],
    ['#include <color_fragment>', '#ifdef USE_INSTANCING_COLOR\ndiffuseColor.rgb*=mix(vec3(1.),vColor.rgb,cO.r);\n#elif defined(USE_COLOR)||defined(USE_COLOR_ALPHA)\ndiffuseColor.rgb*=mix(vec3(1.),vColor.rgb,cO.r);\n#endif'],
    ['#include <roughnessmap_fragment>', 'float roughnessFactor=cO.g;'], ['#include <metalnessmap_fragment>', 'float metalnessFactor=cO.b;'],
    ['#include <normal_fragment_maps>', 'vec3 mapN=vec3(cN.xy*2.-1.,0.);mapN.z=sqrt(max(.05,1.-dot(mapN.xy,mapN.xy)));normal=normalize(tbn*mapN);'],
    ['#include <clearcoat_normal_fragment_begin>', '#ifdef USE_CLEARCOAT\nvec3 clearcoatNormal=nonPerturbedNormal;\n#endif'],
    ['#include <lights_physical_fragment>', '#include <lights_physical_fragment>\n#ifdef USE_CLEARCOAT\nmaterial.clearcoat*=smoothstep(.55,.3,cO.g);\n#endif']], { tO: { value: tO }, uFar: uFar || { value: 1e6 } }), one = mat();
  return H.map(h => ({ name: h.name, len: h.len, wid: h.wid, hi: geo(h.hi), lo: fewer(geo(h.lo), Q.hi ? 1 : .34), mat, one }));
}
export const carMesh = (scene, c, l, cap, sh, uFar) => { const im = new T.InstancedMesh(c[l], uFar ? c.mat(uFar) : c.one, cap); im.setColorAt(0, CARC[0]); im.count = 0; im.frustumCulled = false; im.castShadow = sh; im.receiveShadow = true; scene.add(im); return im; };
export const autoPaint = m => { if (m.name === 'canvas') { m.color.setRGB(.022, .022, .024); m.roughness = .7; } else if (m.name === 'paintblk') { const o = m.onBeforeCompile; m.onBeforeCompile = (s, r) => { o && o.call(m, s, r); s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying float vHy;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvHy=position.y;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vHy;').replace('#include <color_fragment>', '#include <color_fragment>\nif(vHy>.34&&vHy<.72)diffuseColor.rgb=vec3(.56,.31,.014);'); }; m.customProgramCacheKey = () => 'rickbody'; } else if (m.name === 'paintyel') m.color.setRGB(.58, .33, .015); }; // sun-faded rickshaw yellow
