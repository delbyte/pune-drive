import * as T from 'three';
export const U = { sky: { value: null }, fogC: { value: new T.Color() }, sun: { value: new T.Vector3() }, time: { value: 0 }, near: { value: 0 }, eye: { value: new T.Vector3() }, me: { value: new T.Vector2() }, look: { x: 0, y: .5, z: 1 }, hazeSun: { value: new T.Color() }, mask: { value: null }, grid: { value: new T.Vector4() } };
const L = new T.TextureLoader();
export const tex = (u, srgb = true, rep = true, an = 8) => { const t = L.load(u + '?v=' + __VT); if (srgb) t.colorSpace = T.SRGBColorSpace; if (rep) t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = an; return t; };
const NOISE = `uniform sampler2D tNz;float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}float vn(vec2 p){return texture2D(tNz,p*.03125).r;}float fbm(vec2 p){return texture2D(tNz,p*.03125).g;}`;
U.noise = { value: (() => { // smooth value noise (r) and three octaves of it (g), tiling every 32 units
  const N = 512, P = 32, h = (i, j, k) => { const t = Math.sin(i * 127.1 + j * 311.7 + k * 74.7) * 43758.5453; return t - Math.floor(t); }, L = [32, 64, 128].map((n, k) => Float32Array.from({ length: n * n }, (_, i) => h(i % n, i / n | 0, k)));
  const at = (l, n, x, y) => { let i = Math.floor(x), j = Math.floor(y), u = x - i, v = y - j; u = u * u * (3 - 2 * u); v = v * v * (3 - 2 * v); i = (i % n + n) % n; j = (j % n + n) % n; const a = (i + 1) % n, b = (j + 1) % n * n; j *= n; return (l[j + i] * (1 - u) + l[j + a] * u) * (1 - v) + (l[b + i] * (1 - u) + l[b + a] * u) * v; };
  const d = new Uint8Array(N * N * 2); for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const X = x * P / N, Y = y * P / N, v = at(L[0], 32, X, Y), o = (y * N + x) * 2; d[o] = v * 255 + .5; d[o + 1] = (v * .5 + at(L[1], 64, X * 2 + 7, Y * 2 + 7) * .3 + at(L[2], 128, X * 4 + 3, Y * 4 + 3) * .2) * 255 + .5; }
  const t = new T.DataTexture(d, N, N, T.RGFormat); t.wrapS = t.wrapT = T.RepeatWrapping; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t; })() };
// Aerial perspective: warm toward the sun, blue-grey away from it, thinner with altitude.
T.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\n varying float vFogDepth; varying vec3 vFogW;\n#endif';
T.ShaderChunk.tonemapping_fragment = '#if defined(TONE_MAPPING)\n vec3 tq=pow(toneMapping(gl_FragColor.rgb),vec3(1.14))*1.05;gl_FragColor.rgb=max(mix(vec3(dot(tq,vec3(.2126,.7152,.0722))),tq,1.16),0.);\n#endif'; // the phone tiers have no post pass: same contrast and colour, done here
T.ShaderChunk.fog_vertex = '#ifdef USE_FOG\n vFogDepth=-mvPosition.z; vFogW=(vec4(mvPosition.xyz,0.)*viewMatrix).xyz;\n#endif';
T.ShaderChunk.fog_pars_fragment = '#ifdef USE_FOG\n uniform vec3 fogColor; varying float vFogDepth; varying vec3 vFogW; uniform float fogDensity; uniform vec3 uSunD,uHazeSun;\n#endif';
T.ShaderChunk.fog_fragment = `#ifdef USE_FOG
 float fd=length(vFogW), fy=max(cameraPosition.y-560.,0.); float ff=1.-exp(-pow(fd*fogDensity*mix(1.,.42,smoothstep(25.,220.,fy)),1.35)); vec3 vd=vFogW/max(fd,.001);
 vec3 fc=mix(fogColor,uHazeSun,pow(max(dot(vd,uSunD),0.),5.)*.75); gl_FragColor.rgb=mix(gl_FragColor.rgb,fc,min(ff,.97));
#endif`;
// Shadows: a sharp map around the rider that melts into a wide one, which is redrawn only now and then. A fixed filter: per-pixel noise crawls when nothing averages it out.
{ const C = T.ShaderChunk, a = C.shadowmap_pars_fragment, i = a.indexOf('float getShadow('), j = a.indexOf('#elif defined( SHADOWMAP_TYPE_VSM )', i);
  C.shadowmap_pars_fragment = a.slice(0, i) + `float getShadow(sampler2DShadow m,vec2 size,float k,float bias,float rad,vec4 c){vec3 p=c.xyz/c.w;p.z+=bias;if(p.z>1.||any(lessThan(p.xy,vec2(0.)))||any(greaterThan(p.xy,vec2(1.))))return 1.;vec2 t=rad/size;
   return (texture(m,vec3(p.xy+t*vec2(-.35,-.9),p.z))+texture(m,vec3(p.xy+t*vec2(.9,-.35),p.z))+texture(m,vec3(p.xy+t*vec2(.35,.9),p.z))+texture(m,vec3(p.xy+t*vec2(-.9,.35),p.z)))*.25;}
  ` + a.slice(j);
  const b = C.lights_fragment_begin, u = b.indexOf('#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )'), v = b.indexOf('#if ( NUM_RECT_AREA_LIGHTS > 0 )', u); if (i < 0 || j < 0 || u < 0 || v < 0) throw Error('three.js shader layout changed');
  C.lights_fragment_begin = b.slice(0, u) + `#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
 { getDirectionalLightInfo(directionalLights[0],directLight);
 #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
  if(receiveShadow&&dot(geometryNormal,directLight.direction)>-.2){ vec2 e=abs(vDirectionalShadowCoord[0].xy*2.-1.);float w=smoothstep(.86,.98,max(e.x,e.y)),s=1.;
   if(w<1.)s=getShadow(directionalShadowMap[0],directionalLightShadows[0].shadowMapSize,1.,directionalLightShadows[0].shadowBias,directionalLightShadows[0].shadowRadius,vDirectionalShadowCoord[0]);
   #if NUM_DIR_LIGHT_SHADOWS > 1
   if(w>0.){ e=abs(vDirectionalShadowCoord[1].xy*2.-1.);float f=getShadow(directionalShadowMap[1],directionalLightShadows[1].shadowMapSize,1.,directionalLightShadows[1].shadowBias,directionalLightShadows[1].shadowRadius,vDirectionalShadowCoord[1]);s=mix(s,mix(f,1.,smoothstep(.85,1.,max(e.x,e.y))),w); }
   #else
   s=mix(s,1.,w);
   #endif
   directLight.color*=s; }
 #endif
  RE_Direct(directLight,geometryPosition,geometryNormal,geometryViewDir,geometryClearcoatNormal,material,reflectedLight); }
#endif
` + b.slice(v); }
export function patch(m, key, vs = [], fs = [], uni = {}) {
  m.onBeforeCompile = s => { Object.assign(s.uniforms, { uFar: { value: 1e6 } }, uni, { uMe: U.me, uSunD: U.sun, uHazeSun: U.hazeSun, uTime: U.time, uEye: U.eye, uMask: U.mask, uGrid: U.grid, uNear: U.near, tNz: U.noise }); for (const [a, b] of vs) s.vertexShader = s.vertexShader.replace(a, b); for (const [a, b] of fs) s.fragmentShader = s.fragmentShader.replace(a, b); };
  m.customProgramCacheKey = () => key; return m;
}
// one undefined pixel would be spread over the whole screen by the glow pass, so none may leave a material (tested on the bits: fast-math compilers drop a plain NaN test)
T.ShaderChunk.opaque_fragment += '\nif(any(equal(floatBitsToUint(gl_FragColor)&0x7f800000u,uvec4(0x7f800000u))))gl_FragColor=vec4(.2,.2,.2,1.);gl_FragColor.rgb=min(gl_FragColor.rgb,vec3(60.));';
// instanced things grow in at the edge of their range instead of popping up
export const GROW = [['#include <common>', '#include <common>\nuniform float uFar;uniform vec2 uMe;'], ['#include <begin_vertex>', '#include <begin_vertex>\n#ifdef USE_INSTANCING\ntransformed*=smoothstep(uFar,uFar*.86,distance(instanceMatrix[3].xz,uMe));\n#endif']];
export const plain = (m, uFar) => patch(m, 'plain' + (m.type), GROW, [], uFar ? { uFar } : {});
// a whole vehicle or prop in one draw: colour, roughness, metal and tint live in the vertices
export const vehMat = uFar => patch(new T.MeshStandardMaterial({ envMapIntensity: 1.3 }), 'veh', [['#include <common>', GROW[0][1] + 'attribute vec3 aC,aM;varying vec3 vK,vM;'], ['#include <begin_vertex>', GROW[1][1] + '\nvK=aC;vM=aM;']], [['#include <common>', '#include <common>\nvarying vec3 vK,vM;'], ['#include <color_fragment>', 'diffuseColor.rgb=vK;\n#ifdef USE_INSTANCING_COLOR\ndiffuseColor.rgb=mix(vK,vColor.rgb,vM.z);\n#endif'], ['#include <roughnessmap_fragment>', 'float roughnessFactor=vM.x;'], ['#include <metalnessmap_fragment>', 'float metalnessFactor=vM.y;']], { uFar: uFar || { value: 1e6 } });

async function array(url, n, size, srgb, r) { // atlas -> texture array so tiles repeat and mip cleanly
  const i = await createImageBitmap(await (await fetch(url + '?v=' + __VT)).blob(), { colorSpaceConversion: 'none' }), s = i.width / 4, c = new OffscreenCanvas(size, size), g = c.getContext('2d', { willReadFrequently: true }), d = new Uint8Array(size * size * 4 * n);
  for (let k = 0; k < n; k++) { g.drawImage(i, (k % 4) * s, (k / 4 | 0) * s, s, s, 0, 0, size, size); const p = g.getImageData(0, 0, size, size).data; for (let y = 0; y < size; y++) d.set(p.subarray((size - 1 - y) * size * 4, (size - y) * size * 4), (k * size * size + y * size) * 4); }
  const t = new T.DataArrayTexture(d, size, size, n); t.wrapS = t.wrapT = T.RepeatWrapping; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; if (srgb) t.colorSpace = T.SRGBColorSpace; t.needsUpdate = true; i.close(); return t;
}
// the dome image, unpacked back to scene light; also mirrored in glass
const SKYF = `uniform sampler2D tSky;uniform vec3 uFogC;vec3 skyAt(vec3 v,float lod){float e=asin(clamp(v.y,-1.,1.))/1.5707963;vec2 q=vec2(atan(v.z,v.x)/6.2831853+.5,1.-(1.-max(e,-.02))/1.03125);vec3 c=-log(1.-min(textureLod(tSky,q,lod).rgb,vec3(.9991)))/.9;vec3 h=mix(uFogC,uHazeSun,pow(max(dot(v,uSunD),0.),5.)*.75);return mix(c,h,exp(-max(v.y,0.)*9.));}`;
export async function facade(hi, det) { const s = hi ? '' : '_s';
  const [c, m, n] = await Promise.all([array(`t/fac_col${s}.webp`, 12, hi ? 1536 : 512, true), array(`t/fac_msk${s}.webp`, 12, hi ? 1024 : 256, false), array(`t/fac_nrm${s}.webp`, 12, hi ? 1024 : 256, false)]);
  // one small shader per family of surfaces. Walls never cut holes, so phone GPUs can skip everything hidden behind them
  const uni = { tC: { value: c }, tM: { value: m }, tN: { value: n }, tPl: { value: det.plaster }, tPn: { value: det.plasterN }, tSg: { value: det.signs }, tWc: { value: det.walls }, tSky: U.sky, uFogC: U.fogC };
  const make = k => patch(new T.MeshStandardMaterial({ side: T.DoubleSide, roughness: 1, metalness: 0, envMapIntensity: 1 }), 'facade' + hi + k, [['#include <common>', '#include <common>\nattribute vec2 aUv;attribute vec4 aI;varying vec2 vU;flat varying vec4 vI;varying vec3 vW,vN2;'], ['#include <begin_vertex>', '#include <begin_vertex>\nvU=aUv;vI=aI;vN2=normal;vW=(modelMatrix*vec4(position,1.)).xyz;']],
    [['#include <common>', `#include <common>\n#define K0 ${k === 'W'}\n#define K13 ${k === 'G'}\n#define KS ${k === 'S'}\n#define KC ${k === 'C'}\n#define CUTOUT ${k === 'C' ? 'discard' : '{}'}\nprecision highp sampler2DArray;uniform sampler2DArray tC,tM,tN;uniform sampler2D tPl,tPn,tSg,tWc;varying vec2 vU;flat varying vec4 vI;varying vec3 vW,vN2;${NOISE}
vec3 pal(float s){vec3 c=texelFetch(tWc,ivec2(int(s*255.+.5),0),0).rgb*1.35;float l=dot(c,vec3(.33));return c*max(l,.17+l*.45)/max(l,.02);} // wall colours read off street photos

float fShade=1.,fGloss=0.;vec3 fNrm;
vec3 scheme(float k,out vec3 ac){ // two-tone paint of modern housing societies: every tower of one society shares it
 k=floor(k+.5);if(k<1.5){ac=vec3(.60,.27,.17);return vec3(.90,.85,.74);}if(k<2.5){ac=vec3(.20,.21,.23);return vec3(.90,.90,.88);}if(k<3.5){ac=vec3(.42,.29,.20);return vec3(.84,.76,.63);}if(k<4.5){ac=vec3(.78,.55,.22);return vec3(.93,.90,.82);}if(k<5.5){ac=vec3(.38,.13,.12);return vec3(.86,.78,.66);}if(k<6.5){ac=vec3(.33,.40,.48);return vec3(.86,.87,.87);}
 if(k<7.5){ac=vec3(.38,.41,.27);return vec3(.92,.89,.79);}if(k<8.5){ac=vec3(.46,.28,.15);return vec3(.94,.93,.90);}if(k<9.5){ac=vec3(.55,.52,.48);return vec3(.89,.87,.83);}if(k<10.5){ac=vec3(.14,.24,.34);return vec3(.91,.91,.89);}if(k<11.5){ac=vec3(.70,.42,.28);return vec3(.88,.83,.76);}if(k<12.5){ac=vec3(.30,.27,.25);return vec3(.80,.72,.60);}if(k<13.5){ac=vec3(.62,.60,.56);return vec3(.95,.94,.91);}ac=vec3(.52,.36,.28);return vec3(.90,.80,.70);}
float ln(float d,float w,float f){return clamp((w-d)/f+.5,0.,1.)*min(1.,2.*w/f);}
float wrp(float x,float p){return abs(fract(x/p+.5)-.5)*p;}
vec3 paint(float i){int k=int(i+.5);return k==0?vec3(.82,.82,.80):k==1?vec3(.43,.41,.375):k==2?vec3(.07,.075,.08):k==3?vec3(.24,.075,.36):k==4?vec3(.03,.36,.46):k==5?vec3(.72,.10,.32):k==6?vec3(.60,.035,.04):k==7?vec3(.84,.25,.02):k==8?vec3(.86,.62,.04):k==9?vec3(.03,.10,.40):k==10?vec3(.05,.27,.11):k==11?vec3(.86,.34,.04):k==12?vec3(.78,.68,.50):k==13?vec3(.74,.44,.38):k==14?vec3(.19,.18,.17):k==15?vec3(.68,.43,.09):k==17?vec3(.27,.155,.08):vec3(.42,.16,.09);}`],
    ['#include <map_fragment>', `
 float ly=vI.x,kind=vI.z;vec2 uv=vU;vec3 Nw=normalize(vN2);vec3 Tw=normalize(cross(vec3(0,1,0),Nw)+vec3(1e-5,0,0));fNrm=Nw;vec3 acc=vec3(.5),base=pal(vI.y/255.);bool soc=vI.w>.5&&(kind<4.5||(kind>8.5&&kind<12.5)||(kind>18.5&&kind<19.5));if(soc){scheme(vI.w,acc);acc=mix(acc*.8,base*.45,.35);}float dist=length(vW-cameraPosition),wm=1.;
 if(K0&&kind<.5&&abs(Nw.y)<.5){ vec2 dx=dFdx(uv),dy=dFdy(uv);float rev=0.,dep_=0.;vec2 rd=vec2(0.);
 #if ${hi ? 1 : 0}
  if(dist<110.&&gl_FrontFacing){ vec3 V=(vW-cameraPosition)/dist;vec3 vt=vec3(dot(V,Tw),V.y,dot(V,-Nw));vec2 st=vt.xy/max(vt.z,.22)/12.8; // relief-march through balcony depth
   float dep=-1.3,pd=-1.3,sz=.115;bool hit=false; // march from the tallest relief to the deepest recess, then bisect for a clean edge
   #define HT(D) (textureGrad(tN,vec3(uv+st*(D),ly),dx,dy).b*2.6-1.3)
   for(int i=0;i<24;i++){ if(-dep<=min(HT(max(dep,0.)),0.)){hit=true;break;} pd=dep;dep+=dep<0.?1.3:sz*.6; }
   if(hit&&dep>0.){float a=max(pd,0.),b=dep;for(int i=0;i<5;i++){float mm=(a+b)*.5;if(-mm<=min(HT(mm),0.))b=mm;else a=mm;}dep=b;vec2 e=.045*normalize(st+1e-6)/12.8*2.;vec3 ub=vec3(uv+st*b,ly);float h0=textureGrad(tN,ub-vec3(e,0.),dx,dy).b,hx=textureGrad(tN,ub+vec3(sign(st.x)*.0055,0.,0.),dx,dy).b,hy=textureGrad(tN,ub+vec3(0.,sign(st.y)*.0055,0.),dx,dy).b;rev=smoothstep(.05,.13,max(hx,hy)-h0)*step(.12,b)*smoothstep(110.,60.,dist);rd=hx>=hy?vec2(sign(st.x),0.):vec2(0.,sign(st.y));}
   dep=max(dep,0.);dep_=dep;
   uv+=st*dep*smoothstep(110.,60.,dist); }
 #endif
  vec4 c=textureGrad(tC,vec3(uv,ly),dx,dy),m=textureGrad(tM,vec3(uv,ly),dx,dy),n=textureGrad(tN,vec3(uv,ly),dx,dy);
  vec3 wc=base;if(soc){vec2 q=vU*4.;float t=mod(vI.w,4.),a=t<.5?step(mod(floor(q.x),4.),.5):t<1.5?step(mod(floor(q.x),7.),1.5):t<2.5?1.-step(.2,fract(q.y)):step(3.5,mod(floor(q.x)+floor(q.y/5.)*2.,6.));wc=mix(base,acc,a);}diffuseColor.rgb=mix(c.rgb,c.rgb*wc*1.02,m.r);fGloss=m.g;wm=max(m.r,.45);if(rev>0.){diffuseColor.rgb=mix(diffuseColor.rgb,mix(base,vec3(.5,.48,.45),.35)*mix(.62,.38,smoothstep(0.,1.3,dep_)),rev);fGloss*=1.-rev;} // the side of a recess has no picture of its own: plain plaster, not smeared shop
  float age=soc||ly>2.5&&ly<3.5?.1:mix(.12,.85,fract(vI.y*.0173+vI.w*.37+ly*.31)),sx=dot(vW.xz,Tw.xz),fz=fract(vU.y*4.); // rain grime runs down from each slab and sill; how much depends on the building
  float gs=fbm(vec2(sx*2.7,vW.y*.2))*.75+vn(vec2(sx*9.,vW.y*.35))*.25;diffuseColor.rgb*=mix(vec3(1.),vec3(.50,.47,.41),smoothstep(.46,.78,gs)*pow(fz,1.6)*age*m.r);diffuseColor.rgb*=mix(.95,1.04,vn(vec2(sx*.35,vW.y*.3)))*mix(.95,1.04,vn(vW.xz*.05));
  vec2 nn=(n.rg*2.-1.);if(rev>0.)nn=mix(nn,-rd*.93,rev);fNrm=normalize(Nw*max(.25,sqrt(max(0.,1.-dot(nn,nn))))+Tw*nn.x+vec3(0,1,0)*nn.y);
  vec3 ls=vec3(dot(uSunD,Tw),uSunD.y,dot(uSunD,Nw)); if(ls.z>.02&&dist<${hi ? '400.' : '120.'}){ float h0=n.b*2.6-1.3;vec2 sd=ls.xy/ls.z/12.8;float occ=0.;const int K=${hi ? 8 : 4};for(int i=1;i<=K;i++){float z=float(i)/float(K);z=z*z*1.9;float s=textureGrad(tN,vec3(uv+sd*z,ly),dx,dy).b*2.6-1.3;occ=max(occ,smoothstep(.03,.12,s-h0-z));}fShade=mix(1.-occ*.9,.35,rev); }
 } else if(kind<2.5){diffuseColor.rgb=base*.72*mix(.72,1.,fbm(vec2(dot(vW.xz,Tw.xz)*1.3,vW.y*.35)));}
 else if(kind<3.5){diffuseColor.rgb=vec3(.018);fGloss=.35;} else if(kind<4.5){diffuseColor.rgb=vec3(.72);fGloss=.3;} else if(kind<5.5){vec2 q=vec2(dot(vW.xz,Tw.xz),vW.y)*vec2(1.1,2.1);q.x+=.5*step(1.,mod(q.y,2.));vec2 b=abs(fract(q)-.5);float up=smoothstep(3.,4.,vW.y-floor(vW.y/1000.)*1000.);diffuseColor.rgb=mix(vec3(.23,.2,.18),vec3(.3,.25,.21),h21(floor(q)))*mix(.7,1.1,fbm(vW.xz+vW.y))*mix(1.,.55,step(.455,max(b.x,b.y)));}
 if(kind>12.5){ vec2 q=vU,fw=vec2(fwidth(q.x),fwidth(q.y))+1e-4;
  if(K13&&kind<13.5){ q*=12.8;fw*=12.8;float st=ly,fh=st>1.5&&st<2.5?4.2:3.9,flr=floor(q.y/fh),fy=q.y-flr*fh;vec3 fr=vec3(.34,.36,.37),g;float gl=.93,ends=mod(vI.w,2.);if(st<.5&&ends>.5)st=3.;
   vec2 pn=vec2(1.5,fh*.5),id=floor(q/pn);float h=h21(id+st*17.),h2=h21(id.yx*1.7+3.),sk=smoothstep(0.,46.,q.y);
   float mv=ln(wrp(q.x,1.5),.032,fw.x),mh=ln(wrp(q.y,fh),.055,fw.y);
   if(st<.5){ // pastel mosaic: sky blue, lilac, grey and cream panes, some two panes tall
    vec2 mi=vec2(id.x,floor((id.y+floor(h21(vec2(id.x,4.))*2.))*.5));float hh=h21(mi);g=hh<.40?vec3(.24,.35,.46):hh<.64?vec3(.17,.235,.35):hh<.74?vec3(.235,.235,.35):hh<.93?vec3(.36,.47,.54):vec3(.52,.53,.50);gl=hh<.93?.9:.5;g*=mix(.84,1.1,h21(mi+7.));mh=max(mh*.8,ln(wrp(q.y,.78),.016,fw.y)*.55);fr=vec3(.40,.44,.47);if(q.y<4.6){g=vec3(.026,.028,.03)*(q.y>3.?.5:1.);gl=q.y>3.?.93:.55;fr=vec3(.07,.07,.075);} }
   else if(st<1.5){ g=mix(vec3(.026,.036,.043),vec3(.038,.050,.059),h);mh=max(mh,ln(wrp(q.y,.78),.02,fw.y)*.7);fr=vec3(.16,.17,.18);if(q.y<4.){g=vec3(.08,.075,.07)*mix(.7,1.1,h);gl=.4;} }
   else if(st<2.5){ // EON: tall teal glass ruled with fine white lines, deep vertical slots, metal-framed louvred bays low down
    float slot=wrp(q.x,34.),bay=mod(floor(q.x/34.+.5),2.),fx=abs(fract(q.x/34.)-.5)*34.;g=mix(vec3(.024,.058,.066),vec3(.034,.074,.082),h);mv=ln(wrp(q.x,1.6),.028,fw.x)*.75;mh=max(ln(wrp(q.y,1.4),.022,fw.y),ln(wrp(q.y,fh),.045,fw.y));fr=vec3(.42,.46,.47);
    if(q.y<15.4&&fx<13.2&&bay>.5){ if(fx>10.6||q.y>13.6||q.y<2.2){g=vec3(.215,.20,.185)*mix(.93,1.05,h21(floor(q*vec2(.8,1.1))));gl=.35;mv=ln(wrp(q.x,1.25),.012,fw.x)*.7;mh=ln(wrp(q.y,.9),.012,fw.y)*.7;fr=vec3(.09);}
     else {g=mix(vec3(.10,.15,.17),vec3(.17,.23,.26),h);mh=ln(wrp(q.y,.47),.05,fw.y);fr=vec3(.62,.65,.66);} }
    if(slot<.75){g=vec3(.012,.016,.018);gl=.6;mv=mh=0.;} }
   else if(st<3.5){ g=mix(vec3(.36,.46,.42),vec3(.42,.52,.47),h);gl=.72;fr=vec3(.55,.62,.58);if(ly>2.5){g=mix(vec3(.075,.125,.12),vec3(.13,.195,.18),h)*mix(1.,.6,step(fy,1.));gl=.9;fr=vec3(.46,.49,.48);}mh=max(mh,ln(wrp(q.y,1.3),.02,fw.y)*.8); }
   else if(st<4.5){ // white panel bands and ribbon glazing
    if(fy<1.35){g=vec3(.80,.81,.80)*mix(.95,1.02,h21(vec2(floor(q.x/3.),flr)));gl=.25;mv=ln(wrp(q.x,3.),.012,fw.x);mh*=.4;fr=vec3(.4);}else g=mix(vec3(.035,.065,.10),vec3(.06,.10,.14),h); }
   else if(st<5.5){ // clear blue glass inside a white frame
    g=mix(vec3(.045,.10,.17),vec3(.075,.15,.23),h);float ed=ln(wrp(q.x,31.),1.1,fw.x);mh=max(mh,ln(wrp(q.y,fh*3.),.16,fw.y));if(ed>.5||q.y<4.6&&q.y>3.7){g=vec3(.84,.85,.85);gl=.2;mv=mh=0.;}fr=vec3(.5,.55,.6); }
   else if(st<6.5){ // grey-green glass behind vertical fins
    g=mix(vec3(.05,.075,.075),vec3(.085,.12,.115),h);float fin=ln(wrp(q.x,.75),.055,fw.x);mv=fin;fr=vec3(.60,.61,.60);if(fy<.7)g*=.45; }
   else if(st>11.5){ // malls and showpiece fronts: clad boxes hung with posters and shop names, glass doors below
    vec2 pq=q;float n=fbm(q*vec2(.7,.25));vec3 a,b;mv=mh=0.;gl=.18;
    if(st<12.5){a=vec3(.50,.40,.28);b=vec3(.42,.33,.225);g=mix(a,b,h21(floor(q/vec2(1.2,.6))));mv=ln(wrp(q.x,1.2),.012,fw.x);mh=ln(wrp(q.y,.6),.01,fw.y);fr=vec3(.22,.17,.12);float by=mod(floor(q.x/26.),3.);if(by>1.5){float f=wrp(q.x,1.6);if(f<.16)g=vec3(.56,.47,.35);else {g=vec3(.03,.045,.052);gl=.93;}mv=0.;}if(q.y>15.5&&by<1.5){g=mix(vec3(.05,.10,.13),vec3(.08,.15,.18),h);gl=.93;mv=ln(wrp(q.x,1.5),.03,fw.x);fr=vec3(.4);} }
    else if(st<13.5){a=vec3(.58,.49,.36);g=a*mix(.9,1.06,h21(floor(q/vec2(1.8,.9))));mv=ln(wrp(q.x,1.8),.012,fw.x);mh=ln(wrp(q.y,.9),.012,fw.y);fr=vec3(.30,.24,.17);if(mod(floor(q.x/20.),4.)>2.5&&q.y>5.){g=vec3(.33,.17,.10);} }
    else if(st<14.5){float i=floor(q.x/.42),t=h21(vec2(i,3.));g=t<.34?vec3(.36,.13,.07):t<.56?vec3(.21,.12,.075):t<.8?vec3(.38,.37,.355):vec3(.60,.57,.52);g*=mix(.55,1.05,smoothstep(.0,.2,wrp(q.x,.42)));if(mod(q.y,7.8)>6.9){g=vec3(.035,.05,.058);gl=.9;} }
    else if(st<15.5){g=vec3(.50,.505,.50)*mix(.88,1.06,h21(floor(q/vec2(1.2,1.2))));mv=ln(wrp(q.x,1.2),.012,fw.x);mh=ln(wrp(q.y,1.2),.012,fw.y);fr=vec3(.28);if(mod(floor(q.x/14.),4.)>2.5)g=mix(vec3(.02,.17,.18),vec3(.03,.22,.23),h); }
    else if(st<16.5){float t=h21(floor(q/vec2(2.4,1.8))+5.);g=t<.36?vec3(.60,.60,.58):t<.68?vec3(.26,.27,.275):t<.86?vec3(.25,.145,.085):vec3(.43,.42,.40);mv=ln(wrp(q.x,2.4),.015,fw.x);mh=ln(wrp(q.y,1.8),.015,fw.y);fr=vec3(.15); }
    else if(st<17.5){float p=wrp(q.x,6.4);if(p<.75)g=vec3(.30,.10,.06);else {vec2 l=vec2(q.x+q.y,q.x-q.y);float d=min(wrp(l.x,1.1),wrp(l.y,1.1));g=d<.11?vec3(.64,.62,.57):vec3(.05,.055,.06);}if(fy<.5)g=vec3(.58,.55,.49); }
    else {if(fy<1.2){g=vec3(.62,.61,.58);}else {g=mix(vec3(.03,.05,.06),vec3(.06,.09,.10),h);gl=.93;mv=ln(wrp(q.x,1.5),.03,fw.x);}if(q.y>4.8&&q.y<6.4)g=vec3(.42,.02,.02);fr=vec3(.45); }
    g*=mix(.72,1.06,n)*mix(1.,.8,smoothstep(.55,.8,fbm(vec2(q.x*2.1,q.y*.16))));
    if(q.y<4.5){float i=floor(q.x/3.2),s_=wrp(q.x,3.2);g=q.y>3.9?vec3(.09):s_<.12?vec3(.30):mix(vec3(.035,.04,.045),vec3(.20,.16,.10),step(.55,h21(vec2(i,2.)))*smoothstep(3.8,1.,abs(q.y-2.4)+1.));gl=q.y>3.9?.3:.9;mv=mh=0.;}
    else { vec2 cs=vec2(12.8,7.2),c0=vec2(q.x,q.y-7.),ci=floor(c0/cs),f=c0-ci*cs;float r=h21(ci+st*7.);vec2 sz=vec2(9.6,6.);vec2 u=(f-vec2(1.6,.5))/sz;
      if(ci.y>=0.&&r<(ci.y<.5?.62:.3)&&u.x>-.02&&u.x<1.02&&u.y>-.03&&u.y<1.03){float k=44.+floor(h21(ci+3.)*8.);if(k>46.5&&k<47.5)k=45.;if(u.x<0.||u.x>1.||u.y<0.||u.y>1.)g=st>14.5&&st<15.5?vec3(.50,.33,.08):vec3(.12);else g=textureGrad(tSg,vec2(mod(k-44.,4.)/4.,1.-(1408.+320.*(floor((k-44.)/4.)+1.))/2048.)+u*vec2(.25,.15625),dFdx(q)/sz*vec2(.25,.15625),dFdy(q)/sz*vec2(.25,.15625)).rgb*.6;mv=mh=0.;gl=.3;}
      vec2 bs=vec2(8.,1.5);float bi=floor(q.x/bs.x);vec2 bu=vec2((q.x-bi*bs.x-.6)/6.8,(q.y-4.9)/1.7);if(h21(vec2(bi,9.+st))<.66&&bu.x>0.&&bu.x<1.&&bu.y>0.&&bu.y<1.){float k=floor(h21(vec2(bi,1.+st))*44.);g=textureGrad(tSg,vec2(mod(k,4.)/4.,1.-(floor(k/4.)+1.)/16.)+clamp(bu,.01,.99)*vec2(.25,.0625),dFdx(q)/vec2(6.8,1.7)*vec2(.25,.0625),dFdy(q)/vec2(6.8,1.7)*vec2(.25,.0625)).rgb*.62;mv=mh=0.;gl=.3;} } }
   else if(st>7.5){ // glass homes: white slab edges, full-height dark windows, white blade walls
    float f2=floor(q.y/3.2),y2=q.y-f2*3.2;g=mix(vec3(.016,.022,.027),vec3(.04,.052,.06),h);mv=ln(wrp(q.x,1.6),.03,fw.x);mh=0.;fr=vec3(.10,.105,.11);float bx=mod(q.x,12.8);if(y2<.18||y2>2.92||bx<.4||(bx>6.1&&bx<6.95)||(bx>9.6&&bx<10.1)){g=vec3(.83,.82,.79)*mix(.88,1.02,vn(q*vec2(1.5,.4)));gl=.1;mv=0.;}else if(bx>10.1&&y2<1.05){g=vec3(.10,.12,.13);} }
   else { g=mix(vec3(.11,.065,.035),vec3(.17,.10,.055),h);fr=vec3(.18,.15,.12);float ed=ln(wrp(q.x,18.),.7,fw.x);if(ed>.5){g=vec3(.66,.62,.55);gl=.15;mv=0.;} }
   if(gl>.6){ float far=smoothstep(60.,220.,dist);g=mix(g,g*.35+vec3(.16,.15,.13),step(st<2.5?.95:.88,h2)*(st<2.5?.13:.5)*(1.-far)); // blinds half down, a few lit floors
    if(h2<(st<2.5?.025:.05))g+=vec3(.20,.17,.10)*(1.-far)*step(.35,fract(q.y/pn.y));fNrm=normalize(Nw+(Tw*(h-.5)+vec3(0.,h2-.5,0.))*.028); }
   float m=max(mv,mh);diffuseColor.rgb=mix(g,fr,m);fGloss=mix(gl,.3,m);diffuseColor.rgb*=mix(.72,1.,smoothstep(0.,2.5,q.y)); }
  else if(KS&&kind<14.5){ // kerb stones and dividers in black and yellow, booms in red and white
   if(vI.w>.5)diffuseColor.rgb=mix(vec3(.62,.04,.03),vec3(.8),step(.5,fract(q.x/.8)));
   else { float n=fbm(vW.xz*2.1+vW.y*3.),bl=.62,sb=step(.5,fract(q.x/(bl*2.)));vec3 k=mix(vec3(.045),vec3(.66,.47,.05),sb),cn=vec3(.36,.34,.30);k=mix(k,cn,smoothstep(.48,.72,n+fbm(vW.xz*.05)*.35-.12)*.8);k=mix(k,k*.35,ln(wrp(q.x,bl),.012,fw.x));k=mix(k,vec3(.30,.24,.17),smoothstep(.22,.0,q.y-.2)*.6);diffuseColor.rgb=mix(k,(k+vec3(.24,.235,.22))*.5,smoothstep(150.,400.,dist))*mix(.72,1.05,n); } }
  else if(KS&&kind<15.5){ vec2 g=mod(vW.xz,256.);float n=fbm(g*.7),n2=fbm(g*7.);vec3 so=mix(vec3(.24,.165,.10),vec3(.33,.25,.165),n2);diffuseColor.rgb=mix(so,mix(vec3(.07,.085,.03),vec3(.14,.145,.062),n2),smoothstep(.34,.52,n)); }
  else if(KC&&kind<16.5){ // clipped hedge
   vec2 hp=abs(Nw.y)>.5?mod(vW.xz,64.):vec2(dot(mod(vW.xz,64.),Tw.xz),vW.y);float t=vI.y/255.,lump=vn(hp*2.6),lay=0.,sh=0.,fl=0.;vec2 tilt=vec2(0.);
   if(dist<${hi ? '90.' : '45.'})for(int L=${hi ? 0 : 1};L<3;L++){float fL=float(L);vec2 g=hp*(15.-fL*2.)+fL*17.3,id=floor(g),o=vec2(h21(id+fL),h21(id+fL+31.))-.5;vec2 e=fract(g)-.5-o*.45;float an=h21(id+7.+fL)*6.283,ca=cos(an),sa=sin(an);e=vec2(e.x*ca+e.y*sa,(e.y*ca-e.x*sa)*1.9);float r=length(e);if(r<.5){lay=fL+1.;sh=h21(id+13.)*.6+.4*(1.-r*2.);tilt=vec2(o.x,o.y)*2.2+e;fl=step(.93-.1*lump,h21(id+51.))*step(1.5,fL);}}
   float cl_=mix(lay/3.*(.55+.45*sh),.55,smoothstep(${hi ? '35.,85.' : '20.,42.'},dist));if(dist<${hi ? '70.' : '40.'}&&(abs(Nw.y)>.5?lay<.5&&lump<.45:q.y>.5+lump*.26-(lay<.5?.12:0.)))CUTOUT;
   vec3 c0=mix(vec3(.018,.036,.010),vec3(.024,.034,.012),t),c1=mix(vec3(.13,.235,.045),vec3(.185,.225,.055),t);diffuseColor.rgb=mix(c0,c1,cl_)*mix(.45,1.08,smoothstep(0.,.55,q.y))*mix(.75,1.15,lump);if(t>.6)diffuseColor.rgb=mix(diffuseColor.rgb,mix(vec3(.58,.05,.20),vec3(.66,.16,.05),step(.85,t))*mix(.7,1.2,sh),mix(fl,.12*step(.4,lump),smoothstep(${hi ? '35.,85.' : '20.,42.'},dist)));
   fNrm=normalize(Nw+(Tw*tilt.x+(abs(Nw.y)>.5?vec3(0.,0.,1.):vec3(0.,1.,0.))*tilt.y)*.9*smoothstep(80.,20.,dist)+vec3(0.,.25,0.)); }
  else if(KC&&kind<17.5){ if(min(wrp(q.x,.14)-.012,min(abs(q.y-.58),abs(q.y-.08))-.02)>0.&&wrp(q.x,2.4)>.03)CUTOUT;diffuseColor.rgb=mix(vec3(.05,.11,.07),vec3(.25,.2,.14),fbm(q*4.)*.4);fGloss=.2; }
  else if(K13&&kind<18.5){ if(vI.w>.5){float gr=ln(wrp(dot(vW.xz,vec2(.8,.6)),.5),.03,.02);diffuseColor.rgb=mix(vec3(.062,.057,.054),vec3(.03,.028,.027),gr*step(abs(Nw.y),2.)*step(dist,120.));fGloss=.4;}else{diffuseColor.rgb=vec3(.70,.66,.59)*mix(.92,1.03,fbm(vW.xz*.4));fGloss=.45;} }
  else if(K0&&kind<19.5){ // open parking under the building: columns, shade, parked cars at the back
   q*=4.;float bx=abs(fract(q.x)-.5)*2.;vec3 V=normalize(vW-cameraPosition);float inz=max(dot(V,-Nw),.12);float yv=q.y*3.2;vec2 vp=vec2(dot(V,Tw),V.y)/inz;
   if(bx>.86||yv>2.75){diffuseColor.rgb=mix(base,acc,.25)*mix(.75,1.,fbm(vec2(q.x*2.,yv)));if(yv<.9&&bx>.86)diffuseColor.rgb=mix(vec3(.07),vec3(.6,.45,.05),step(.5,fract(yv/.45)));}
   else { float dz=7.;vec3 c=vec3(.20,.19,.175);float tf=vp.y<0.?yv/-vp.y:1e3,tc=vp.y>0.?(2.75-yv)/vp.y:1e3,t=min(dz,min(tf,tc));vec2 hp=vec2(q.x*3.2,yv)+vp*t;c=t>=dz-.01?vec3(.17,.16,.14):tf<tc?vec3(.13,.125,.12):vec3(.10,.095,.09);
    float tq=3.4;if(t>tq){vec2 p=vec2(q.x*3.2,yv)+vp*tq;float ci=floor(p.x/2.6),cx=(fract(p.x/2.6)-.5)*2.6;if(h21(vec2(ci,vI.y))<.62&&p.y>.18){float w=p.y<.85?.84:.84-(p.y-.85)*.42;if(abs(cx)<w&&p.y<1.45){float hc=h21(vec2(ci,3.+vI.y));vec3 bc=hc<.45?vec3(.42):hc<.7?vec3(.06):hc<.85?vec3(.22,.03,.03):vec3(.05,.09,.2);c=p.y>.88&&p.y<1.36&&abs(cx)<w-.12?vec3(.02,.025,.03):bc*.5;if(p.y<.7&&p.y>.55&&abs(cx)>.55)c=vec3(.3,.04,.03);t=tq;}}}
    diffuseColor.rgb=c*mix(1.,.38,smoothstep(0.,dz,t));fShade=mix(1.,.0,smoothstep(.0,1.2,t)); } }
  else if((KS||KC)&&kind>21.5){ // street furniture: dividers, steel, mesh, stalls, boards
   float st=vI.w,n=fbm(vec2(q.x*1.3,q.y*2.1)+vW.y*.3),n2=fbm(vW.xz*.7+vW.y),grit=smoothstep(.30,.0,q.y-.2)*step(abs(Nw.y),.5);vec3 k=vec3(.2);
   if(KS&&kind<22.5){ vec3 cn=vec3(.27,.255,.225)*mix(.62,1.08,n);float bl=vI.y<.5?.78:1.02,sb=step(.5,fract(q.x/(bl*2.)));k=vI.y<.5?mix(vec3(.035),vec3(.56,.37,.035),sb):vI.y<1.5?mix(vec3(.035),vec3(.60,.59,.55),sb):cn;
     k=mix(k,cn,smoothstep(.46,.74,n+fbm(vW.xz*.05)*.35-.12)*.75);k*=1.-.6*ln(wrp(q.x,3.1),.014,fw.x);k=mix(k,vec3(.045,.042,.036),smoothstep(.5,.85,n2)*.45*step(1.5,vI.y));k=mix(k,vec3(.24,.185,.125),grit*.65); }
   else if(kind<23.5){ fGloss=.42;
     if(KC&&st<.5){float yl=step(110.,vI.y);if(min(wrp(q.x,.15)-.011,min(abs(q.y-.82),abs(q.y-.12))-.022)>0.&&wrp(q.x,2.4)>.035)CUTOUT;k=mix(vec3(.30,.31,.31),vec3(.50,.36,.05),yl)*mix(.55,1.05,n);}
     else if(KC&&st<1.5){if(wrp(q.x,2.)>.07)CUTOUT;k=vec3(.27,.28,.285)*mix(.6,1.,n);}
     else if(st<2.5)k=vec3(.20,.205,.21)*mix(.6,1.05,n);
     else {float w=sin(q.y/.32*12.566);k=vec3(.34,.35,.355)*(1.+.28*w)*mix(.7,1.05,n);if(abs(Nw.y)<.5)fNrm=normalize(Nw+vec3(0.,.5*cos(q.y/.32*12.566),0.));} }
   else if(KC&&kind<24.5){ vec2 g=vec2(q.x+q.y,q.x-q.y)*9.;vec2 w=abs(fract(g)-.5);float far=smoothstep(10.,32.,dist);if(max(w.x,w.y)<.45&&wrp(q.x,2.4)>.03&&q.y<1.42&&(far<.01||fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584))))>far*.3))CUTOUT;k=vec3(.24,.245,.24)*mix(.6,1.05,n);fGloss=.3; }
   else if(KS&&kind<25.5){ float c=vI.y;vec3 p=c<.5?vec3(.035,.13,.33):c<1.5?vec3(.03,.20,.12):c<2.5?vec3(.50,.50,.47):c<3.5?vec3(.42,.05,.035):c<4.5?vec3(.56,.37,.04):vec3(.30,.31,.32);
     if(st<.5){k=p*mix(.6,1.05,n)*(1.+.22*sin(q.x*50.)*smoothstep(40.,12.,dist));k=mix(k,vec3(.17,.095,.05),smoothstep(.62,.85,n2)*.7);fGloss=.2;}
     else if(st<1.5){vec2 id=floor(q*vec2(9.,5.));float h=h21(id+c),e=max(abs(fract(q.x*9.)-.5),abs(fract(q.y*5.)-.5));vec3 g=h<.2?vec3(.45,.06,.03):h<.36?vec3(.50,.36,.03):h<.5?vec3(.04,.22,.07):h<.62?vec3(.03,.10,.33):h<.75?vec3(.45,.43,.38):vec3(.03);k=mix(g*.45,vec3(.014),step(.42,e));k*=mix(.35,1.,q.y);fShade=.35;}
     else {vec3 a=c<.5?vec3(.03,.11,.42):c<1.5?vec3(.40,.05,.04):c<2.5?vec3(.05,.24,.11):c<3.5?vec3(.03,.10,.34):vec3(.50,.40,.24);k=(c>.5&&c<2.5?mix(a,vec3(.60,.58,.52),step(.5,fract(q.x*2.2))):a)*mix(.6,1.05,n);} }
   else if(KS){ float c=floor(ly+.5);if(c>59.5)k=vec3(.17,.172,.17)*mix(.6,1.05,n);
     else {vec2 u=clamp(q,.004,.996),o=c<43.5?vec2(mod(c,4.)/4.,1.-(floor(c/4.)+1.)/16.):vec2(mod(c-44.,4.)/4.,1.-(1408.+320.*(floor((c-44.)/4.)+1.))/2048.),sz=vec2(.25,c<43.5?.0625:.15625);k=textureGrad(tSg,o+u*sz,dFdx(q)*sz,dFdy(q)*sz).rgb*.6;k=mix(k,vec3(.22,.19,.15),.10+.22*smoothstep(.45,.85,n2));fGloss=.3;} }
   diffuseColor.rgb=k; }
  else if((KS||KC)&&kind>20.5){ // painted and built things: stations, temples, fuel stations, play equipment
   float st=vI.w,n=fbm(vec2(dot(vW.xz,Tw.xz)*1.3,vW.y*.6)),n2=fbm(vW.xz*.7+vW.y);vec3 k=paint(vI.y);
   if(st<.5)k*=mix(.72,1.04,n);
   else if(st<1.5){k*=mix(.9,1.04,n);fGloss=.45;}
   else if(st<2.5){vec2 pn=vec2(1.5,2.2);float m=max(ln(wrp(q.x,pn.x),.035,fw.x),ln(wrp(q.y,pn.y),.04,fw.y)),h=h21(floor(q/pn));k=mix(mix(vec3(.05,.075,.085),vec3(.10,.14,.155),h),vec3(.62,.64,.65),m);fGloss=mix(.93,.3,m);}
   else if(st<5.5){float r=abs(Nw.y)>.35?q.x:q.x;k*=mix(.8,1.02,n2)*(1.-.16*smoothstep(.25,.5,abs(fract(r*4.)-.5))*smoothstep(90.,25.,dist));fGloss=.35;}
   else if(st<6.5){k=vec3(.44,.425,.395)*mix(.68,1.05,n);k*=1.-.35*ln(wrp(q.y,2.4),.012,fw.y);k=mix(k,vec3(.12,.115,.10),smoothstep(.55,.85,n2)*.35);}
   else if(st<7.5){float b=fract(q.y*2.2),e=abs(b-.5)*2.;k*=mix(.62,1.05,smoothstep(.0,.45,1.-e))*mix(.75,1.05,n);k*=1.-.3*smoothstep(.42,.5,abs(fract(q.x*(q.x>1.001||abs(q.x)>1.001?1.6:4.))-.5))*step(.5,mod(floor(q.y*2.2),2.));k=mix(k,k*vec3(.45,.42,.38),smoothstep(.55,.9,n2)*.5);}
   else if(KC&&st<8.5){vec2 g=vec2(q.x+q.y,q.x-q.y)*6.;vec2 w=abs(fract(g)-.5);float far=smoothstep(14.,40.,dist);if(max(w.x,w.y)<.44&&(far<.01||fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584))))>far*.28))CUTOUT;fGloss=.3;}
   else if(st<9.5){k=mix(vec3(.80,.81,.80),vec3(.16,.22,.24),step(.5,q.y)*step(.08,wrp(q.x,2.)));fGloss=.6;}
   else if(st<10.5){k*=mix(.74,1.03,n);vec2 c=vec2(wrp(q.x,3.4),q.y);float a=step(c.x,.55)*step(1.2,c.y)*step(c.y,2.6+sqrt(max(0.,.3-c.x*c.x)));if(abs(Nw.y)<.4)k=mix(k,vec3(.035,.05,.07),a);fGloss=a*.9;}
   else {float s=fract(q.x/.3);k=vec3(.42,.40,.37)*mix(.6,1.05,step(.12,s))*mix(.75,1.,n);if(s>.86)k=vec3(.6,.47,.06);}
   diffuseColor.rgb=k; }
  else if(KS){ vec3 k=vI.y<70.?vec3(.80,.77,.70):vI.y<130.?vec3(.55,.42,.32):vI.y<190.?vec3(.84,.82,.78):vec3(.42,.40,.38);float n=fbm(vec2(dot(vW.xz,Tw.xz)*2.,vW.y*1.3));diffuseColor.rgb=k*mix(.72,1.,n);
   if(vI.w>.5&&vI.w<1.5){vec2 b=vec2(q.x*2.,vW.y*3.3);b.x+=.5*step(1.,mod(b.y,2.));if(vW.y>0.&&q.y<1.5)diffuseColor.rgb=mix(vec3(.16,.15,.14),vec3(.31,.27,.23),h21(floor(b)))*mix(.7,1.1,n);}
   if(vI.w>1.5&&abs(Nw.y)<.5&&q.y>.95&&q.y<1.95&&abs(fract(q.x/1.8)-.5)<.36){diffuseColor.rgb=vec3(.03,.04,.045);fGloss=.92;} } }
 else if((KS||KC)&&kind>5.5){ vec2 q=vU;float hgt=q.y*1.6;vec3 cc=pal(fract(vI.y/255.*3.7));cc=mix(cc,vec3(.42,.39,.34),.45);
  if(kind>8.5){ // balconies, sunshades, copings
   float st=fbm(vec2(q.x*2.1,vW.y*.9)),y=q.y;if(kind<9.5){diffuseColor.rgb=base*mix(.7,1.02,st);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.13,.12,.1),smoothstep(.55,.85,st*.75+y*.25)*.45);diffuseColor.rgb*=y>.93?1.12:y<.15?.8:1.;}
   else if(KC&&kind<10.5){float br=step(.36,abs(fract(q.x*8.)-.5)),far=smoothstep(35.,70.,dist);if(y>.15&&y<.95&&br<.5&&(far<.5||fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584))))>.4))CUTOUT;diffuseColor.rgb=y<.15?vec3(.55,.52,.47)*mix(.6,1.,st):vec3(.06,.055,.05);fGloss=.2;}
   else if(kind<11.5){diffuseColor.rgb=y<.14?vec3(.75,.74,.71):y>.95?vec3(.4):vec3(.12,.15,.155);fGloss=y<.14?0.:.93;}
   else {diffuseColor.rgb=mix(vec3(.44,.42,.38),base*.8,.45)*mix(.55,1.,st);if(abs(Nw.y)>.5||y>.99)diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.055,.052,.045),smoothstep(.35,.75,fbm(vW.xz*1.3+vW.y))*.75);} }
  else if(KC&&kind>7.5){ float p=abs(fract(q.x/2.4+.5)-.5)*2.4,pp=min(abs(q.y-.94),abs(q.y-.52));if(p>.05&&pp>.026)CUTOUT;diffuseColor.rgb=mix(vec3(.05,.052,.055),vec3(.3,.25,.19),fbm(q*3.)*.45);fGloss=.25; }
  else if(kind<6.5&&vI.w>.5){ float ws=floor(vI.w+.5),n=fbm(vec2(q.x*1.3,q.y*2.5));
   if(KC&&ws<1.5){ float px=fract(q.x/2.4)*2.4;if(q.y>.62&&abs(Nw.y)<.5&&px>.42){ if(step(.3,abs(fract(q.x*7.)-.5))<.5&&q.y<.93&&abs(q.y-.7)>.012)CUTOUT;diffuseColor.rgb=(vI.y>88.&&vI.y<92.?vec3(.07,.085,.075):vec3(.6,.6,.57))*mix(.5,1.,n);fGloss=.15; }
     else if(vI.y>88.&&vI.y<92.){ // random rubble basalt with raised pointing
      vec2 b=vec2(q.x*2.6,q.y*7.),ib=floor(b);float d1=9.,d2=9.;vec2 id=ib;for(int i=-1;i<2;i++)for(int j=-1;j<2;j++){vec2 c=ib+vec2(i,j);c+=vec2(h21(c),h21(c+17.));float e=length(b-c-.0);if(e<d1){d2=d1;d1=e;id=floor(c*7.);}else d2=min(d2,e);}diffuseColor.rgb=mix(vec3(.075,.07,.066),vec3(.17,.145,.12),h21(id))*mix(.7,1.2,n);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.23,.215,.19),smoothstep(.1,.03,d2-d1)*.7); }
     else { vec2 b=vec2(q.x*2.4,q.y*8.4);b.x+=.5*step(1.,mod(b.y,2.));vec2 e=abs(fract(b)-.5);float h=h21(floor(b));diffuseColor.rgb=mix(vec3(.13,.125,.12),vec3(.3,.275,.24),h)*mix(.65,1.15,fbm(vW.xz*4.+vW.y*4.));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.42,.39,.34),step(.455,max(e.x*.96,e.y))*.6); } }
   else if(ws>3.5){ float s3=vU.x;
    if(KC&&ws<4.5){ // society wall: painted panels between pillars, steel rail on top
     float px=wrp(s3,3.),pil=step(px,.17);if(q.y>.72&&pil<.5&&abs(Nw.y)<.5){float bb=min(wrp(s3,.13)-.011,min(abs(q.y-.95),abs(q.y-.78))-.012);if(bb>0.)CUTOUT;diffuseColor.rgb=vec3(.06,.06,.065);fGloss=.3;}
     else {vec3 k=mix(cc,vec3(.62,.57,.47),.4),k2=vI.y<85.?vec3(.46,.22,.15):vI.y<170.?vec3(.38,.36,.34):vec3(.62,.47,.28);float pnl=step(.3,px)*step(.16,q.y)*step(q.y,.62);diffuseColor.rgb=mix(k,k2,pil*.0+pnl*.85)*mix(.72,1.03,n);if(q.y<.1)diffuseColor.rgb=vec3(.17,.16,.15)*mix(.7,1.1,n);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.1,.09,.075),smoothstep(.55,.85,n*.8+q.y*.25)*.4);} }
    else if(ws<5.5){ float px=wrp(s3,2.),y=q.y*2.1,j=wrp(y,.3);diffuseColor.rgb=vec3(.43,.415,.385)*mix(.62,1.08,fbm(vec2(s3*1.7,y*2.5)))*mix(.85,1.08,h21(vec2(floor(s3/2.+.5),floor(y/.3))));if(px<.075)diffuseColor.rgb*=1.16;else diffuseColor.rgb*=1.-.6*smoothstep(.02,.004,j);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.33,.25,.17),smoothstep(.16,.0,q.y)*.7); }
    else if(KC){ if(q.y>.25&&abs(Nw.y)<.5){float bb=min(wrp(s3,.12)-.012,min(abs(q.y-.9),abs(q.y-.32))-.015);if(bb>0.&&wrp(s3,2.4)>.035)CUTOUT;diffuseColor.rgb=vec3(.05,.055,.06);fGloss=.35;}else diffuseColor.rgb=mix(vec3(.12,.115,.11),vec3(.24,.225,.21),h21(floor(vec2(s3/.9,0.))))*mix(.8,1.1,n); } }
   else if(ws<2.5){ diffuseColor.rgb=mix(vec3(.27,.47,.55),vec3(.5,.62,.62),n)*(q.y>.8?1.15:1.);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.12,.11,.09),smoothstep(.5,.9,n*.7+q.y*.4)*.5);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.33,.27,.2),smoothstep(.3,.0,q.y+n*.2)*.7); }
   else { float w=sin(q.x*42.);diffuseColor.rgb=q.y<.3?vec3(.6,.58,.52)*mix(.4,1.,n):vec3(.055,.17,.1)*(1.+w*.28)*mix(.7,1.15,n);fGloss=q.y<.3?0.:.3;if(q.y>.3){Nw=normalize(Nw+Tw*cos(q.x*42.)*.45);fNrm=Nw;} } }
  else if(kind<6.5){ float st=fbm(vec2(q.x*2.3,q.y*.8)),st2=fbm(vec2(q.x*.7,q.y*3.));diffuseColor.rgb=cc*mix(.62,1.,st);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.075,.07,.055),smoothstep(.5,.82,st*.7+q.y*.42)*.75); // monsoon streaks from the coping
   diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.33,.25,.17),smoothstep(.42,.0,hgt+st2*.25)*.7);diffuseColor.rgb*=mix(1.,.62,step(.93,q.y)*step(abs(Nw.y),.5)*.6);if(abs(Nw.y)>.5)diffuseColor.rgb=mix(cc*.6,vec3(.09,.085,.07),st); }
  else if(KC){ float bar=step(.42,abs(fract(q.x*15.)-.5)),fr=max(step(.46,abs(q.x-.5)),max(step(.97,q.y),step(q.y,.04)))+step(abs(q.x-.5),.012)+step(abs(q.y-.45),.02);if(q.y>.45&&bar+fr<.5)CUTOUT;vec3 gc=vI.y<90.?vec3(.05,.055,.06):vI.y<170.?vec3(.09,.12,.17):vec3(.2,.085,.05);diffuseColor.rgb=gc*mix(.6,1.1,fbm(q*vec2(9.,5.)));fGloss=.25;Nw*=1.; } }
 if(!gl_FrontFacing&&kind<4.5){diffuseColor.rgb=base*.62;fGloss=0.;fNrm=Nw;fShade=1.;}
 if(dist<34.){ // plaster grain and trowel marks once you are close enough to see them
  vec2 wq=abs(Nw.y)>.5?vW.xz:vec2(dot(vW.xz,Tw.xz),vW.y);float wk=smoothstep(34.,7.,dist)*wm*(1.-smoothstep(.05,.2,fGloss));vec3 pg=texture2D(tPl,wq*.42).rgb*2.5;diffuseColor.rgb*=mix(vec3(1.),pg,.5*wk);vec2 pn=texture2D(tPn,wq*.42).xy*2.-1.;fNrm=normalize(fNrm+(Tw*pn.x+(abs(Nw.y)>.5?vec3(0.,0.,1.):vec3(0.,1.,0.))*pn.y)*.75*wk); }`],
    ['#include <fog_pars_fragment>', '#include <fog_pars_fragment>\n' + SKYF],
    ['#include <roughnessmap_fragment>', 'float roughnessFactor=mix(.93,.07,fGloss);'],
    ['#include <metalnessmap_fragment>', 'float metalnessFactor=fGloss>.8?.25:0.;'],
    ['#include <normal_fragment_begin>', 'float faceDirection=vI.z>5.5?(dot(vN2,cameraPosition-vW)>0.?1.:-1.):gl_FrontFacing?1.:-1.;vec3 normal=normalize((viewMatrix*vec4(fNrm,0.)).xyz)*faceDirection;vec3 nonPerturbedNormal=normal;'],
    ['#include <normal_fragment_maps>', ''],
    ['#include <lights_fragment_end>', `#include <lights_fragment_end>
reflectedLight.directDiffuse*=fShade;reflectedLight.directSpecular*=fShade;
if(fGloss>.8){ // panes mirror the real sky, and below it the blocks across the road
 vec3 vd=normalize(vW-cameraPosition),gn=fNrm*(dot(fNrm,vd)>0.?-1.:1.),rv=reflect(vd,gn);float az=atan(rv.z,rv.x)*14.+dot(vW.xz,vec2(.021,.017)),bl=floor(az),ht=.05+.3*h21(vec2(bl,3.))*h21(vec2(bl,8.))+0.02;
 vec3 up=vec3(rv.x,max(abs(rv.y),.015),rv.z),sk=skyAt(normalize(up),1.5);float tw=1.-smoothstep(ht-.006,ht+.006,rv.y);vec3 bc=mix(vec3(.16,.15,.145),vec3(.30,.27,.24),h21(vec2(bl,5.)))*mix(.55,1.2,step(.5,fract(rv.y*90.))*step(.4,fract(az*7.)));bc=mix(bc,uFogC,.3+.3*h21(vec2(bl,2.)));sk=mix(sk,rv.y<.0?mix(bc,mix(vec3(.13,.145,.115),uFogC*.62,.45)*mix(.7,1.2,vn(vec2(az*3.,rv.y*22.))),smoothstep(0.,-.2,rv.y)):bc,tw);
 float fr=pow(clamp(1.-dot(gn,-vd),0.,1.),5.);reflectedLight.indirectSpecular=sk*mix(mix(vec3(.30),clamp(diffuseColor.rgb*7.+.12,0.,.5),.55),vec3(1.),fr)*smoothstep(.8,.9,fGloss);reflectedLight.directSpecular=reflectedLight.directSpecular*1.5; }`]], uni);
  return { W: make('W'), G: make('G'), S: make('S'), C: make('C') };
}
const blank = new T.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); blank.needsUpdate = true;
export function groundMat(map, det, roof, near) {
  const m = new T.MeshStandardMaterial({ map, roughness: .96, metalness: 0, side: roof ? T.DoubleSide : T.FrontSide });
  return patch(m, roof ? 'roof' : 'ground', [['#include <common>', '#include <common>\nvarying vec3 vW;'], ['#include <begin_vertex>', '#include <begin_vertex>\nvW=(modelMatrix*vec4(position,1.)).xyz;']],
    [['#include <common>', `#include <common>\nuniform sampler2D tD,tG,tP,tK,tO,tDN;varying vec3 vW;${NOISE}`], ['#include <map_fragment>', `vec3 c=texture2D(map,vMapUv).rgb;float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,1.05);c=pow(c,vec3(1.08))*1.32;l=dot(c,vec3(.3,.59,.11));c=mix(c,l*vec3(.98,1.05,.60),clamp((c.g-c.r*1.02)*11.,0.,1.)*.72);c.b=min(c.b,max(c.r,c.g)*1.02);float d=length(vW-cameraPosition);
 ${roof ? 'vec3 rk=texture2D(tK,vW.xz*.16).rgb*2.5;c=mix(c,vec3(l*1.2)*vec3(1.05,1.,.93),.4)*mix(vec3(1.),rk,.55*smoothstep(260.,40.,d));c*=mix(.8,1.08,fbm(vW.xz*.6));c*=1./(1.+max(dot(c,vec3(.33))-.22,0.)*1.9);c*=vec3(1.03,1.,.95);' : `
 // up close the photo runs out of pixels: rebuild it from real surfaces, steered by what the photo shows
 vec3 bt=texture2D(tO,vec2(vMapUv.x,1.-vMapUv.y)).rgb;if(bt.b<.98){ // nothing to do where a road covers the ground
 float n1=fbm(vW.xz*.11),n2=fbm(vW.xz*.9+3.),grn=clamp((c.g-max(c.r,c.b)*.97)*16.+.25,0.,1.),sat=(max(c.r,max(c.g,c.b))-min(c.r,min(c.g,c.b)))/(l+.02);
 vec3 soil=texture2D(tD,vW.xz*.37).rgb*2.5*mix(vec3(.118,.092,.064),vec3(.178,.144,.105),n1);soil*=mix(.8,1.12,n2);
 vec3 weed=texture2D(tG,vW.xz*.43).rgb*2.5*mix(vec3(.15,.13,.072),vec3(.07,.082,.032),smoothstep(.4,.85,grn*.5+n1*.5));vec3 litter=texture2D(tD,vW.xz*.61).rgb*2.5*mix(vec3(.085,.062,.038),vec3(.145,.108,.068),n2);soil=mix(soil,litter,grn*.75*smoothstep(.2,.6,n1+.15)); // green from above is mostly canopy: shade, soil and fallen leaves below
 vec3 pave=texture2D(tK,vW.xz*.2).rgb*2.5*vec3(.185,.175,.158);
 float plot=smoothstep(.03,.17,bt.r+(n2-.5)*.06);vec3 yard=mix(texture2D(tK,vW.xz*.23).rgb*vec3(.34,.325,.295),texture2D(tP,vW.xz*.45).rgb*vec3(.32,.285,.24),smoothstep(.46,.52,n1))*2.5*mix(.72,1.08,n2);
 float kw=smoothstep(.5,.74,n2*.62+grn*.3)*.8,kp=(1.-smoothstep(.12,.3,sat))*smoothstep(.1,.22,l)*(1.-grn);
 vec3 nr=mix(mix(soil,weed,kw),pave,kp*.85);nr=mix(nr,mix(yard,soil,smoothstep(.55,.75,n2+n1*.2)),plot*.92);nr*=mix(1.,clamp(l/.17,.6,1.4),.4);float k=smoothstep(130.,18.,d);c=mix(c*mix(vec3(1.),texture2D(tD,vW.xz*.09).rgb*2.5,.35*smoothstep(500.,60.,d)),nr,k*.9);c*=1.-smoothstep(.0,.75,bt.g)*.5*smoothstep(400.,80.,d);}`}
 diffuseColor.rgb*=c;`], ...(roof ? [] : [['#include <normal_fragment_maps>', '{float dn=length(vW-cameraPosition);if(dn<30.){vec2 q=texture2D(tDN,vW.xz*.37).xy*2.-1.;normal=normalize(normal+(viewMatrix*vec4(q.x,0.,-q.y,0.)).xyz*1.1*smoothstep(30.,6.,dn));}}']])], { tDN: { value: det.dirtN }, tD: { value: det.dirt }, tG: { value: det.grass }, tP: { value: det.paver }, tK: { value: det.conc }, tO: { value: near || blank } });
}
export function roadMat(det, bridge, courts) {
  const m = new T.MeshStandardMaterial({ roughness: .9, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: bridge ? -1 : -2, polygonOffsetUnits: bridge ? -4 : -12 });
  return patch(m, 'road' + !!courts, [['#include <common>', '#include <common>\nattribute vec4 aR;attribute float aJ;varying vec4 vR;varying float vJ;varying vec3 vW;'], ['#include <beginnormal_vertex>', 'vec3 objectNormal=vec3(0.,1.,0.);'], ['#include <begin_vertex>', '#include <begin_vertex>\nvR=aR;vJ=aJ;vW=(modelMatrix*vec4(position,1.)).xyz;']],
    [['#include <common>', `#include <common>\n#define RC ${!!courts}\nuniform sampler2D tA,tAN,tP,tK,tPN,tDN,tGr;uniform float uTime;float wrp1(float x,float p){return abs(fract(x/p+.5)-.5)*p;}varying vec4 vR;varying float vJ;varying vec3 vW;${NOISE}float rRough=.9;float box1(float x,float w){float f=fwidth(x)+1e-4;return smoothstep(w+f,w-f*.2,abs(x));}`],
    ['#include <map_fragment>', `float a=vR.x,s=vR.y,hw=vR.z,ty=vR.w+.5,aa=abs(a);float md=floor(ty/32.),ped=step(.5,md);ty-=md*32.;float ow=step(16.,ty);float cl=floor(ty-ow*16.);float d=length(vW-cameraPosition);vec3 col;float al=1.;
 float n1=fbm(vW.xz*.16),n2=fbm(vW.xz*1.7);
 if(RC){ // courts, lawns, pools, car parks
  float hl=vJ,e=min(hw-aa,hl-abs(s)),as=abs(s);vec3 gs=texture2D(tGr,vW.xz*.43).rgb*2.5,dt=texture2D(tK,vW.xz*.41).rgb*2.5,cn=texture2D(tA,vW.xz*.31).rgb;float cl_=dot(cn,vec3(.33))*2.5,wl=smoothstep(.2,.6,n2);vec3 wh=vec3(.78);
  #define LN(d,w) (1.-smoothstep((w),(w)+fwidth(d)*1.2+.002,abs(d)))
  if(cl<.5){ // lawn, worn to earth where people walk
   vec3 g=gs*mix(vec3(.105,.145,.04),vec3(.17,.185,.07),n1);float bare=smoothstep(.56,.78,n1*.55+n2*.45)*(ow>.5?.15:.8);col=mix(g,dt*vec3(.33,.25,.165),bare);al=.94; }
  else if(cl<1.5){ col=ow>.5?gs*vec3(.10,.17,.05):dt*mix(vec3(.46,.355,.225),vec3(.40,.29,.18),n1);al=.95; }
  else if(cl<2.5){ // maidan: red earth, a rolled strip in the middle if it is a cricket ground
   col=mix(dt*mix(vec3(.30,.205,.13),vec3(.36,.265,.175),n1),gs*vec3(.17,.17,.07),smoothstep(.5,.75,n1*.5+n2*.5)*smoothstep(0.,18.,18.-min(18.,length(vec2(a,s))-min(hw,30.)*.3))*.7);
   if(ow>.5){float p=step(aa,1.6)*step(as,11.);col=mix(col,dt*vec3(.60,.50,.36),p*.9);col=mix(col,wh,p*(LN(as-8.84,.03)+LN(as-10.06,.03))*.7);} al=.93; }
  else if(cl<3.5){ // football
   float sc=min(hl/50.,hw/32.);col=(ow>.5?vec3(.045,.17,.045)*mix(.85,1.1,cl_):gs*vec3(.095,.155,.04))*mix(.86,1.1,step(.5,fract(s/11.)));float in_=step(0.,e-.8),l=LN(e-1.,.06)+in_*(LN(as,.06)+LN(length(vec2(a,s))-9.15*sc,.06)+step(length(vec2(a,s)),.2));float bx=hl-1.-as;l+=in_*(LN(aa-20.*sc,.06)*step(bx,16.5*sc)+LN(bx-16.5*sc,.06)*step(aa,20.*sc)+LN(aa-9.*sc,.06)*step(bx,5.5*sc)+LN(bx-5.5*sc,.06)*step(aa,9.*sc));col=mix(col,wh,min(l,1.)*mix(.35,.85,wl)); }
  else if(cl<4.5){ // tennis, one court or a row of them
   float nc=max(1.,floor(2.*hw/17.+.5)),cw=2.*hw/nc,x=abs(mod(a+hw,cw)-cw*.5),bl=step(x,5.49)*step(as,11.89);vec3 o_=ow>.5?vec3(.05,.17,.10):vec3(.07,.21,.13),i_=ow>.5?vec3(.33,.13,.075):vec3(.055,.15,.33);col=mix(o_,i_,bl)*mix(.8,1.1,cl_)*mix(.9,1.05,n1);
   float l=bl*(LN(as-11.86,.05)+LN(x-5.46,.03)+LN(x-4.115,.03)+step(x,4.115)*LN(as-6.4,.03)+step(as,6.4)*LN(x,.03));l+=LN(x-5.49,.025)*step(as,11.89)+LN(as-11.89,.025)*step(x,5.49);col=mix(col,wh,min(l,1.)*.88); }
  else if(cl<5.5){ // basketball
   float L=min(hl-.5,14.),W=min(hw-.4,7.5),q_=L-as,bl=step(as,L)*step(aa,W),key=step(aa,2.45)*step(q_,5.8)*step(0.,q_);vec3 o_=ow>.5?vec3(.05,.16,.26):vec3(.24,.06,.045),i_=ow>.5?vec3(.36,.15,.06):vec3(.075,.22,.15);col=mix(o_,mix(i_,o_,key),bl)*mix(.8,1.1,cl_)*mix(.88,1.05,n1);vec2 r=vec2(a,q_-1.575);float r3=min(6.75,W-.3);
   float l=LN(max(as-L,aa-W),.04)+bl*(LN(as,.03)+LN(length(vec2(a,s))-1.8,.03)+LN(aa-2.45,.03)*step(q_,5.8)+LN(q_-5.8,.03)*step(aa,2.45)+LN(length(vec2(a,q_-5.8))-1.8,.03)*step(5.8,q_)+LN(length(r)-r3,.03)*step(0.,r.y)+LN(aa-r3,.03)*step(q_,1.575));col=mix(col,wh,min(l,1.)*.85); }
  else if(cl<6.5){ float nc=max(1.,floor(2.*hw/9.+.5)),cw=2.*hw/nc,x=abs(mod(a+hw,cw)-cw*.5),bl=step(x,3.05)*step(as,6.7);col=mix(vec3(.05,.15,.09),ow>.5?vec3(.05,.16,.30):vec3(.09,.25,.14),bl)*mix(.8,1.1,cl_);float l=LN(max(as-6.7,x-3.05),.035)+bl*(LN(x-2.59,.02)+LN(as-1.98,.02)+LN(as-5.94,.02)+LN(x,.02)*step(1.98,as));col=mix(col,wh,min(l,1.)*.85); }
  else if(cl<7.5){ // car park
   float two=step(hw*hl,ow>.5?260.:90.),pr=mix(16.,5.,two),rows=max(1.,floor(2.*hw/pr+.35)),rw=2.*hw/rows,y=abs(mod(a+hw,rw)-rw*.5),bay=step(rw*.5-mix(5.2,2.4,two),y),bw=mix(2.6,.85,two);col=mix(vec3(cl_)*vec3(.185,.178,.166),texture2D(tP,vW.xz*.45).rgb*2.5*vec3(.30,.275,.24),ow)*mix(.75,1.12,n1);col=mix(col,vec3(.62,.61,.56),bay*LN(wrp1(s-hl,bw),.045)*mix(.15,.75,wl));col*=1.-.4*smoothstep(.6,.9,n2)*bay; }
  else if(cl<8.5){ // pool
   vec2 t=abs(fract(vW.xz*3.3)-.5);float ca_=vn(vW.xz*1.4+uTime*vec2(.35,.22))*vn(vW.xz*1.9-uTime*vec2(.2,.3));col=mix(vec3(.035,.30,.42),vec3(.08,.45,.55),n1)*(1.-.18*step(.46,max(t.x,t.y))*smoothstep(25.,6.,d))+vec3(.35,.5,.5)*pow(ca_,1.6)*.9;if(hw>5.&&hl>11.)col=mix(col,vec3(.02,.08,.2),LN(wrp1(a,2.5),.11)*step(as,hl-1.5)*.7);rRough=.06; }
  else if(cl<9.5){ col=ow>.5?texture2D(tP,vW.xz*.4).rgb*2.5*mix(vec3(.46,.42,.35),vec3(.52,.48,.41),n1):texture2D(tP,vW.xz*.5).rgb*2.5*mix(vec3(.33,.27,.22),vec3(.40,.35,.29),n1);col*=mix(.82,1.05,n2); }
  else if(cl<10.5){ col=ow>.5?mix(dt*vec3(.42,.33,.21),gs*vec3(.13,.17,.05),smoothstep(.4,.6,n1)):mix(vec3(.36,.105,.06)*mix(.8,1.1,cl_),dt*vec3(.42,.27,.17),.35*n1);al=.95; }
  else if(cl<11.5)col=dt*mix(vec3(.62,.53,.38),vec3(.68,.6,.45),n1);
  else col=vec3(cl_)*mix(vec3(.30,.29,.265),vec3(.36,.345,.315),n1)*mix(.75,1.08,n2)*(1.-.3*LN(wrp1(s,4.),.012))*(1.-.3*LN(wrp1(a,4.),.012));
 } else if(!RC&&md>1.5){ // murum shoulder: dust, grit, leaf litter fading into the plots
  float w=cl<4.5?4.6:cl<6.5?2.7:1.4,e=(aa-hw)/w;col=texture2D(tK,vW.xz*.41).rgb*2.5*mix(vec3(.105,.087,.066),vec3(.165,.137,.104),n1)*mix(.75,1.12,n2);float lit=step(.985,h21(floor(vW.xz*9.)))*smoothstep(30.,8.,d);col=mix(col,vec3(.2,.12,.05),lit*.8);al=smoothstep(1.,.35,e+(n2-.5)*.9+(n1-.5)*.5)*.96;
 } else if(!RC&&ped>.5){ // footpath with the classic black/yellow kerb
  col=texture2D(tP,vW.xz*.5).rgb*2.5*mix(vec3(.185,.162,.138),vec3(.235,.21,.18),n1)*mix(.75,1.08,n2);col=mix(col,vec3(.21,.17,.122),smoothstep(.45,.8,n1*.5+n2*.5)*.7);float kb=step(aa,hw+.32);float st=step(.5,fract(s/1.6));vec3 kc=mix(mix(vec3(.07),cl<3.?vec3(.62,.47,.09):vec3(.6),st),vec3(.36,.34,.3),cl<3.?.18+n1*.35:.45+n1*.55)*mix(.6,1.,n2);col=mix(col,kc,kb*smoothstep(160.,40.,d)+kb*.0);al=smoothstep(7.,9.5,vJ)*smoothstep(hw+2.,hw+1.6,aa);al*=step(.18,n1*.6+n2*.5);
 } else if(!RC&&cl>9.5){ // footpaths: pavers with a stone edge, trodden earth, steps
  if(cl<10.5||cl>12.5){col=texture2D(tP,vW.xz*.5).rgb*2.5*mix(vec3(.36,.27,.215),vec3(.40,.345,.285),n1)*mix(.78,1.06,n2);col=mix(col,vec3(.40,.385,.35)*mix(.7,1.05,n2),step(hw-.13,aa));al=smoothstep(hw+.01,hw-.03,aa);}
  else if(cl<11.5){col=texture2D(tK,vW.xz*.41).rgb*2.5*mix(vec3(.37,.27,.175),vec3(.44,.34,.23),n1);al=smoothstep(hw+.3,hw-.5,aa+(n2-.5)*.9)*.92;}
  else {float q=fract(s/.32);col=texture2D(tP,vW.xz*.4).rgb*2.5*vec3(.40,.375,.335)*mix(.45,1.06,smoothstep(0.,.16,q));al=smoothstep(hw+.01,hw-.03,aa);}
 } else if(!RC&&cl>8.5){ // metro deck: slab track, two pairs of rails, a walkway along the edge
  float tc=hw-2.35,x=abs(aa-tc);vec3 c0=texture2D(tA,vW.xz*.2).rgb;col=vec3(dot(c0,vec3(.33)))*2.5*mix(vec3(.30,.29,.27),vec3(.38,.365,.34),n1);col*=1.-.35*step(x,1.25)*step(.72,fract(s/.65));col=mix(col,vec3(.40,.30,.24),box1(x-.735,.16)*.5);col=mix(col,vec3(.62,.63,.64),box1(x-.735,.035));al=smoothstep(hw,hw-.05,aa);
 } else if(!RC&&cl>7.5&&cl<8.5){ // railway
  col=texture2D(tK,vW.xz*.5).rgb*vec3(.62,.55,.48)*1.1;float sl=step(.55,fract(s/.62))*step(aa,1.35);col=mix(col,vec3(.3,.28,.26),sl*.8);col=mix(col,vec3(.42,.36,.32),box1(aa-.84,.05));al=smoothstep(hw,hw-.5,aa);
 } else if(!RC){
  vec3 as=texture2D(tA,vW.xz*.31).rgb;float lum=dot(as,vec3(.33));col=vec3(lum)*2.5*(cl<4.5?vec3(.080,.073,.064):vec3(.102,.092,.079))*mix(.74,1.2,n1);
  col=mix(col,col*1.28+vec3(.012,.009,.004),smoothstep(.45,.75,fbm(vW.xz*.045+9.)));
  float pt=step(.8,h21(floor(vec2(s/7.,a/2.4)+vec2(cl*3.,0.))));col*=1.-pt*.2*smoothstep(90.,30.,d); // resurfaced patches
  float lw=cl<5.?3.3:hw;float trq=(abs(fract((a+hw)/lw)-.5)*lw-.85)/.38,tr=exp(-trq*trq);col*=1.-tr*.13;
  float dust=smoothstep(hw-1.5,hw,aa+n2*.7-.3);col=mix(col,vec3(.185,.152,.114)*mix(.8,1.15,n2),dust*(cl<4.?.5:.7));
  float crk=smoothstep(.035,.0,abs(vn(vW.xz*.55)-.5))*smoothstep(.5,.8,n1+.12)*smoothstep(50.,10.,d);col*=1.-crk*.22;
  float jz=smoothstep(8.,9.,vJ),w=mix(.35,.95,smoothstep(.25,.6,n2))*jz;vec3 pw=vec3(.36,.355,.335),py=vec3(.50,.35,.07);float dash=step(fract(s/6.),.5);
  if(cl<5.){ if(ow<.5){ if(cl<2.5)col=mix(col,py,(box1(aa-.16,.06))*w*.7);else if(hw>4.5)col=mix(col,pw,box1(a,.06)*dash*w*.8); }
   float lanes=floor(2.*hw/3.2);if(lanes>1.5&&cl<3.5){float q=(a+hw)/(2.*hw)*lanes;float e=abs(fract(q+.5)-.5)*2.*hw/lanes;float inr=step(.6,q)*step(q,lanes-.6)*(ow>.5?1.:step(.6,aa));col=mix(col,pw,box1(e,.06)*dash*w*inr);}
   if(cl<3.5)col=mix(col,pw,box1(aa-hw+.35,.06)*w*.8);
   if(cl<3.5){float zb=smoothstep(8.9,9.1,vJ)*smoothstep(12.1,11.9,vJ);col=mix(col,pw,zb*step(.5,fract(a/1.05))*step(aa,hw-.4)*mix(.05,.75,smoothstep(.25,.75,n2)));} }
  if(cl<4.5)col*=1.-.38*smoothstep(hw-.55,hw,aa)*jz; // the kerb's own shade, where grit collects
  al=cl>4.5?smoothstep(hw+.4,hw-.45,aa+(n2-.5)*1.1):smoothstep(hw+.02,hw-.06,aa);rRough=mix(.92,.72,tr*.6+pt*.3);
 }
 diffuseColor=vec4(col,al);if(al<.01)discard;`],
    ['#include <roughnessmap_fragment>', 'float roughnessFactor=rRough;'],
    ['#include <normal_fragment_maps>', `{float dn=length(vW-cameraPosition);if(dn<45.){vec3 q=RC&&cl>7.5&&cl<8.5?vec3(.5+.12*(vn(vW.xz*2.1+uTime*.6)-.5),.5+.12*(vn(vW.zx*2.3-uTime*.5)-.5),1.):(md>1.5?texture2D(tDN,vW.xz*.41):ped>.5?texture2D(tPN,vW.xz*.5):texture2D(tAN,vW.xz*.31)).xyz*2.-1.;normal=normalize(normal+(viewMatrix*vec4(q.x,0.,-q.y,0.)).xyz*(ped>.5?1.3:1.)*smoothstep(45.,8.,dn));}}`]], { tPN: { value: det.paverN }, tDN: { value: det.dirtN }, tGr: { value: det.grass }, tA: { value: det.asphalt }, tAN: { value: det.asphaltN }, tP: { value: det.paver }, tK: { value: det.dirt } });
}
export const deckMat = det => patch(new T.MeshStandardMaterial({ roughness: .9, side: T.DoubleSide }), 'deck', [['#include <common>', '#include <common>\nvarying vec3 vW,vN2;'], ['#include <begin_vertex>', '#include <begin_vertex>\nvW=(modelMatrix*vec4(position,1.)).xyz;vN2=normal;']],
  [['#include <common>', `#include <common>\nuniform sampler2D tK;varying vec3 vW,vN2;${NOISE}`], ['#include <map_fragment>', 'vec2 q=abs(vN2.y)>.5?vW.xz:vec2(vW.x+vW.z,vW.y);diffuseColor.rgb=mix(vec3(dot(texture2D(tK,q*.2).rgb,vec3(.33))),texture2D(tK,q*.2).rgb,.3)*2.5*(vN2.y<-.5?vec3(.27,.29,.31):vec3(.25,.247,.235))*mix(.62,1.05,fbm(vec2(q.x*1.1,q.y*.25)));']], { tK: { value: det.conc } });
export const waterMat = () => patch(new T.MeshStandardMaterial({ color: 0x1d2a1e, roughness: .09, transparent: true, opacity: .8, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -8 }), 'water', [['#include <common>', '#include <common>\nvarying vec3 vW;'], ['#include <beginnormal_vertex>', 'vec3 objectNormal=vec3(0.,1.,0.);'], ['#include <begin_vertex>', '#include <begin_vertex>\nvW=(modelMatrix*vec4(position,1.)).xyz;']],
  [['#include <common>', `#include <common>\nuniform float uTime;varying vec3 vW;${NOISE}`], ['#include <map_fragment>', 'diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.09,.15,.05),smoothstep(.52,.7,fbm(vW.xz*.03))*.8);'], ['#include <normal_fragment_maps>', 'vec2 wq=vW.xz*.7+uTime*vec2(.12,.08);vec2 wn=vec2(vn(wq)-vn(wq+vec2(.3,0.)),vn(wq)-vn(wq+vec2(0.,.3)));normal=normalize(normal+(viewMatrix*vec4(wn.x,0.,wn.y,0.)).xyz*.25);']]);
export const PLANT = [[11, 16.5, 2.101], [10, 16.5, 1.401], [7, 11.5, 1.712], [11, 17, 1.62], [11, 18, 1.063], [4.5, 8.5, 1.064], [7, 13, 1.01], [9, 14, 1.01], [10, 15, 1.01], [1.2, 2.6, 1.692], [1.2, 2.4, 1.672], [.35, .85, 2.244]]; // height range, frame size / height
export function treeMats(col, nrm, scat) { // photoscanned plants seen from 8 sides, blended by view angle; the sun's shadow pass faces them to the light
  const HV = `attribute vec4 aT;uniform float uNear,uScat;varying float vFar;uniform vec3 uEye,uSunD;varying vec3 vTu;varying float vTv;varying vec3 vTx,vTz;varying vec3 vTs;varying float vNr;const vec3 PL[12]=vec3[12](${PLANT.map(p => `vec3(${p.map(v => v.toFixed(3)).join()})`).join()});float hh(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}`;
  const begin = sh => `float sp=floor(aT.w+.0005),sd=hh(aT.xz),s2=hh(aT.zx+3.7);vec3 tw=(modelMatrix*vec4(aT.xyz,1.)).xyz;vec3 pl=PL[int(sp)];float tf=floor(fract(aT.w)*4096.),big=step(sp,8.5);float sz=mix(mix(pl.x,pl.y,fract(aT.w)*.7+sd*.3),2.+mod(tf,64.)*.4,big)*pl.z;
 ${sh ? 'vec3 f=normalize(vec3(uSunD.x,0.,uSunD.z));' : 'vec3 f=uEye-tw;f=normalize(vec3(f.x,0.,f.z)+1e-5);'}float an=(atan(f.x,f.z)/6.2831853+sd)*8.;an=mod(an+64.,8.);float v0=floor(an),fr=an-v0;
 vec3 rx=vec3(f.z,0.,-f.x);float sq=mix(mix(.9,1.12,s2),.6+floor(tf/64.)*.06,big);vec3 transformed=aT.xyz+rx*position.x*sz*sq+vec3(0.,position.y*sz-.12,0.);vTu=vec3(position.x+.5,position.y,sp);vTv=v0+clamp((fr-.5)*2.6+.5,0.,.999);vTx=rx;vTz=f;vTs=vec3(sd,s2,sp);vNr=length(tw.xz-uEye.xz)/(sp>10.5?1.2:sp>8.5?4.6:2.2);vFar=sp>8.5||uNear<1.?1.:smoothstep(uNear*.93,uNear,length(tw.xz-uEye.xz)+max(0.,uEye.y-tw.y+.12-15.)*2.5);if(sp>8.5&&uScat>0.)transformed=aT.xyz+(transformed-aT.xyz)*smoothstep(uScat,uScat*.6,length(tw.xz-uEye.xz));${sh ? 'if(vFar<.5)transformed.y-=900.;' : 'if(vFar<=0.)transformed.y-=900.;'}`;
  const SMP = `vec4 tap(sampler2D t,float v){vec2 q=clamp(vTu.xy,.004,.996);return textureGrad(t,vec2((mod(v,8.)+q.x)/8.,1.-(vTu.z+1.-q.y)/12.),dFdx(vTu.xy)/vec2(8.,12.),dFdy(vTu.xy)/vec2(8.,12.));}`;
  const m = new T.MeshStandardMaterial({ roughness: .95, side: T.DoubleSide }), d = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, side: T.DoubleSide }), u = { tC: { value: col }, tN: { value: nrm }, uScat: { value: 0 } };
  const FH = `#include <common>\nuniform sampler2D tC,tN;varying vec3 vTu;varying float vTv;varying vec3 vTx,vTz;varying vec3 vTs;varying float vNr,vFar;${SMP}${NOISE}`;
  patch(m, 'tree', [['#include <common>', '#include <common>\n' + HV], ['#include <beginnormal_vertex>', 'vec3 objectNormal=vec3(0.,1.,0.);'], ['#include <begin_vertex>', begin(false)], ['#include <shadowmap_vertex>', 'worldPosition.xyz+=uSunD*sz*(sp>8.5?.6:.55);\n#include <shadowmap_vertex>']], [['#include <common>', FH],
    ['#include <map_fragment>', `if(vFar<1.&&fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))>=vFar)discard;if(vNr<1.&&fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))>vNr*vNr*vNr)discard;float v0=floor(vTv),vf=vTv-v0;vec4 tc=mix(tap(tC,v0),tap(tC,v0+1.),vf);float ql=length(fwidth(vTu.xy))*60.;float mg=smoothstep(.02,.0035,length(fwidth(vTu.xy)))*step(vTs.z,8.5);vec2 lq=vTu.xy*vec2(150.,150.);float lf0=vn(lq)*.6+vn(lq*2.3+5.)*.4;float cn=smoothstep(.02,.1,tc.g-tc.r*.96);tc.a+=(lf0-.5)*.9*mg*cn;tc.rgb*=mix(1.,.62+.78*lf0,mg*cn);if(tc.a<mix(.46,.3,clamp(ql,0.,1.)))discard;vec3 g=vTs.z<1.5?vec3(.84,.92,.78):vTs.z<4.5?vec3(.66,.73,.60):vTs.z<5.5?vec3(.68,.70,.58):vTs.z<8.5?vec3(.74,.78,.66):vTs.z>10.5?mix(vec3(.55,.6,.62),vec3(.74,.66,.66),vTs.y):vec3(1.5,1.45,1.15);
 g*=mix(vec3(.78,.86,.8),vec3(1.22,1.1,.95),vTs.x);if(vTs.z>9.5&&vTs.z<10.5){float lf=smoothstep(.35,.6,vTu.y);vec3 bg=vTs.y>.55?vec3(.62,.05,.22):vTs.y>.4?vec3(.75,.32,.05):vec3(.1,.16,.04);tc.rgb=mix(tc.rgb,bg*(.5+dot(tc.rgb,vec3(4.))),lf);}
 if(vTs.z<8.5)g=mix(vec3(dot(g,vec3(.31))),g,smoothstep(-.01,.05,tc.g-tc.r)); // bark keeps its own colour
 diffuseColor.rgb=tc.rgb*g;if(vTs.z<8.5)diffuseColor.rgb=mix(vec3(dot(diffuseColor.rgb,vec3(.33)))*vec3(1.,1.02,.86),diffuseColor.rgb,.62);`], ['#include <normal_fragment_begin>', 'float faceDirection=1.;vec3 tn=tap(tN,floor(vTv+.5)).xyz*2.-1.;if(vTs.z>10.5)tn=vec3(tn.xy*.3+vec2(0.,1.),tn.z*.3);vec3 nw=normalize(vTx*tn.x+vec3(0,1,0)*(tn.y+.25)+vTz*tn.z);vec3 normal=normalize((viewMatrix*vec4(nw,0.)).xyz);vec3 nonPerturbedNormal=normal;'], ['#include <normal_fragment_maps>', ''],
    ['#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directDiffuse+=diffuseColor.rgb*vec3(.6,.64,.3)*pow(max(dot(normalize(-vTz),uSunD),0.),2.)*.75*smoothstep(.2,.6,vTu.y);reflectedLight.indirectDiffuse*=vec3(1.5,1.36,.92);reflectedLight.directSpecular*=.15;']], u); // sun glowing through leaves
  patch(d, 'treeD', [['#include <common>', '#include <common>\n' + HV], ['#include <begin_vertex>', begin(true)]], [['#include <common>', FH], ['#include <map_fragment>', 'if(tap(tC,floor(vTv)).a<.42)discard;']], u);
  // the same plants scattered around the rider: they grow out of the ground at the edge of the ring
  const w = m.clone(), us = { ...u, uScat: { value: scat } }, f0 = m.onBeforeCompile; w.onBeforeCompile = x => { f0(x); Object.assign(x.uniforms, us); }; w.customProgramCacheKey = () => 'tree';
  return [m, d, w];
}
export function skyMat() { // photographed sky; the horizon melts into the same haze the city fades into
  return new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, fog: false, /* drawn last, only where nothing stands in front */ uniforms: { tSky: U.sky, uFogC: U.fogC, uSunD: U.sun, uHazeSun: U.hazeSun }, vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=(projectionMatrix*modelViewMatrix*vec4(position,1.)).xyww;}',
    fragmentShader: `uniform vec3 uSunD,uHazeSun;varying vec3 d;${SKYF}void main(){vec3 v=normalize(d);float sd=max(dot(v,uSunD),0.);vec3 c=skyAt(v,0.);c+=vec3(1.,.82,.55)*(pow(sd,1400.)*14.+pow(sd,60.)*.4+pow(sd,9.)*.12);gl_FragColor=vec4(c,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` });
}
export const skylineMat = () => patch(new T.MeshStandardMaterial({ roughness: .9 }), 'far', [['#include <common>', '#include <common>\nattribute vec4 aA,aB;uniform sampler2D uMask;uniform vec4 uGrid;varying vec3 vW;varying vec3 vQ;varying float vS;'], ['#include <beginnormal_vertex>', 'float ca=cos(aB.x),sa=sin(aB.x);vec3 objectNormal=vec3(normal.x*ca-normal.z*sa,normal.y,normal.x*sa+normal.z*ca);'],
  ['#include <begin_vertex>', 'vec3 q=vec3(position.x*aA.z,position.y*aB.z,position.z*aA.w);float vis=1.-step(.5,texture2D(uMask,(aA.xy-uGrid.xy)*uGrid.zw).r);vec3 transformed=vec3(q.x*ca-q.z*sa+aA.x,aB.y-3.+q.y*vis,q.x*sa+q.z*ca+aA.y)*(vis);vQ=vec3((abs(normal.x)>.5?q.z:q.x),q.y,abs(normal.y));vS=aB.w;vW=transformed;']],
  [['#include <common>', `#include <common>\nvarying vec3 vW,vQ;varying float vS;${NOISE}`], ['#include <map_fragment>', 'float sd=mod(vS,256.)/255.;vec3 b=mix(vec3(.62,.58,.5),vec3(.72,.7,.68),sd);float w=step(.45,fract(vQ.y/3.2))*step(.4,fract(vQ.x/3.2+.2))*(1.-step(.5,vQ.z));diffuseColor.rgb=mix(b,vec3(.14,.16,.18),w*.7);']]);
