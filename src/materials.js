import * as T from 'three';
export const U = { sun: { value: new T.Vector3() }, time: { value: 0 }, near: { value: 0 }, eye: { value: new T.Vector3() }, hazeSun: { value: new T.Color() }, holeR: { value: 1000 }, holeC: { value: new T.Vector2() } };
const L = new T.TextureLoader();
export const tex = (u, srgb = true, rep = true, an = 8) => { const t = L.load(u); if (srgb) t.colorSpace = T.SRGBColorSpace; if (rep) t.wrapS = t.wrapT = T.RepeatWrapping; t.anisotropy = an; return t; };
const NOISE = `float h21(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h21(i),h21(i+vec2(1,0)),f.x),mix(h21(i+vec2(0,1)),h21(i+vec2(1,1)),f.x),f.y);}float fbm(vec2 p){return vn(p)*.5+vn(p*2.1+7.)*.3+vn(p*4.3+3.)*.2;}`;
// Aerial perspective: warm toward the sun, blue-grey away from it, thinner with altitude.
T.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\n varying float vFogDepth; varying vec3 vFogW;\n#endif';
T.ShaderChunk.fog_vertex = '#ifdef USE_FOG\n vFogDepth=-mvPosition.z; vFogW=(vec4(mvPosition.xyz,0.)*viewMatrix).xyz;\n#endif';
T.ShaderChunk.fog_pars_fragment = '#ifdef USE_FOG\n uniform vec3 fogColor; varying float vFogDepth; varying vec3 vFogW; uniform float fogDensity; uniform vec3 uSunD,uHazeSun;\n#endif';
T.ShaderChunk.fog_fragment = `#ifdef USE_FOG
 float fd=length(vFogW), fy=max(cameraPosition.y-560.,0.); float ff=1.-exp(-pow(fd*fogDensity*mix(1.,.45,smoothstep(40.,700.,fy)),1.35)); vec3 vd=vFogW/max(fd,.001);
 vec3 fc=mix(fogColor,uHazeSun,pow(max(dot(vd,uSunD),0.),5.)*.75); gl_FragColor.rgb=mix(gl_FragColor.rgb,fc,min(ff,.97));
#endif`;
export function patch(m, key, vs = [], fs = [], uni = {}) {
  m.onBeforeCompile = s => { Object.assign(s.uniforms, uni, { uSunD: U.sun, uHazeSun: U.hazeSun, uTime: U.time, uEye: U.eye, uHoleR: U.holeR, uHoleC: U.holeC, uNear: U.near }); for (const [a, b] of vs) s.vertexShader = s.vertexShader.replace(a, b); for (const [a, b] of fs) s.fragmentShader = s.fragmentShader.replace(a, b); };
  m.customProgramCacheKey = () => key; return m;
}
// one undefined pixel would be spread over the whole screen by the glow pass, so none may leave a material
T.ShaderChunk.opaque_fragment += '\nif(!(dot(abs(gl_FragColor),vec4(1.))<1e5))gl_FragColor=vec4(.2,.2,.2,1.);gl_FragColor.rgb=min(gl_FragColor.rgb,vec3(60.));';
export const plain = m => patch(m, 'plain' + (m.type));

async function array(url, n, size, srgb, r) { // atlas -> texture array so tiles repeat and mip cleanly
  const i = await createImageBitmap(await (await fetch(url)).blob(), { colorSpaceConversion: 'none' }), s = i.width / 4, c = new OffscreenCanvas(size, size), g = c.getContext('2d', { willReadFrequently: true }), d = new Uint8Array(size * size * 4 * n);
  for (let k = 0; k < n; k++) { g.drawImage(i, (k % 4) * s, (k / 4 | 0) * s, s, s, 0, 0, size, size); const p = g.getImageData(0, 0, size, size).data; for (let y = 0; y < size; y++) d.set(p.subarray((size - 1 - y) * size * 4, (size - y) * size * 4), (k * size * size + y * size) * 4); }
  const t = new T.DataArrayTexture(d, size, size, n); t.wrapS = t.wrapT = T.RepeatWrapping; t.minFilter = T.LinearMipmapLinearFilter; t.magFilter = T.LinearFilter; t.generateMipmaps = true; t.anisotropy = 8; if (srgb) t.colorSpace = T.SRGBColorSpace; t.needsUpdate = true; i.close(); return t;
}
export async function facade(hi, det) { const s = hi ? '' : '_s';
  const [c, m, n] = await Promise.all([array(`t/fac_col${s}.webp`, 12, hi ? 1536 : 512, true), array(`t/fac_msk${s}.webp`, 12, hi ? 1024 : 256, false), array(`t/fac_nrm${s}.webp`, 12, hi ? 1024 : 256, false)]);
  const mat = new T.MeshStandardMaterial({ side: T.DoubleSide, roughness: 1, metalness: 0, envMapIntensity: 1 });
  patch(mat, 'facade' + hi, [['#include <common>', '#include <common>\nattribute vec2 aUv;attribute vec4 aI;varying vec2 vU;flat varying vec4 vI;varying vec3 vW,vN2;'], ['#include <begin_vertex>', '#include <begin_vertex>\nvU=aUv;vI=aI;vN2=normal;vW=(modelMatrix*vec4(position,1.)).xyz;']],
    [['#include <common>', `#include <common>\nprecision highp sampler2DArray;uniform sampler2DArray tC,tM,tN;uniform sampler2D tPl,tPn;varying vec2 vU;flat varying vec4 vI;varying vec3 vW,vN2;${NOISE}
vec3 pal(float s){ // painted-plaster palette seen across Pune
 float k=fract(s*7.13);vec3 c=k<.3?vec3(.93,.91,.86):k<.52?vec3(.92,.87,.76):k<.62?vec3(.9,.8,.6):k<.69?vec3(.87,.7,.56):k<.76?vec3(.78,.83,.85):k<.83?vec3(.9,.78,.72):k<.89?vec3(.82,.84,.73):k<.95?vec3(.72,.69,.64):vec3(.8,.5,.37);return c*mix(.8,1.06,fract(s*31.7));}
float fShade=1.,fGloss=0.;vec3 fNrm;`],
    ['#include <map_fragment>', `
 float ly=vI.x,kind=vI.z;vec2 uv=vU;vec3 Nw=normalize(vN2);vec3 Tw=normalize(cross(vec3(0,1,0),Nw)+vec3(1e-5,0,0));fNrm=Nw;vec3 base=pal(vI.y/255.);float dist=length(vW-cameraPosition),wm=1.;
 if(kind<.5&&abs(Nw.y)<.5){ vec2 dx=dFdx(uv),dy=dFdy(uv);
 #if ${hi ? 1 : 0}
  if(dist<110.&&gl_FrontFacing){ vec3 V=(vW-cameraPosition)/dist;vec3 vt=vec3(dot(V,Tw),V.y,dot(V,-Nw));vec2 st=vt.xy/max(vt.z,.22)/12.8; // relief-march through balcony depth
   float dep=-1.3,pd=-1.3,sz=.115;bool hit=false; // march from the tallest relief to the deepest recess, then bisect for a clean edge
   #define HT(D) (textureGrad(tN,vec3(uv+st*(D),ly),dx,dy).b*2.6-1.3)
   for(int i=0;i<24;i++){ if(-dep<=min(HT(max(dep,0.)),0.)){hit=true;break;} pd=dep;dep+=dep<0.?1.3:sz*.6; }
   if(hit&&dep>0.){float a=max(pd,0.),b=dep;for(int i=0;i<5;i++){float mm=(a+b)*.5;if(-mm<=min(HT(mm),0.))b=mm;else a=mm;}dep=b;}
   dep=max(dep,0.);
   uv+=st*dep*smoothstep(110.,60.,dist); }
 #endif
  vec4 c=textureGrad(tC,vec3(uv,ly),dx,dy),m=textureGrad(tM,vec3(uv,ly),dx,dy),n=textureGrad(tN,vec3(uv,ly),dx,dy);
  diffuseColor.rgb=mix(c.rgb,c.rgb*base*1.18,m.r);fGloss=m.g;wm=max(m.r,.45);
  float wv=vW.y+vn(vW.xz*.3)*2.;diffuseColor.rgb*=mix(.9,1.03,vn(vec2(dot(vW.xz,Tw.xz)*.7,vW.y*.12)))*mix(.92,1.06,vn(vW.xz*.05));
  vec2 nn=(n.rg*2.-1.);fNrm=normalize(Nw*max(.25,sqrt(max(0.,1.-dot(nn,nn))))+Tw*nn.x+vec3(0,1,0)*nn.y);
  vec3 ls=vec3(dot(uSunD,Tw),uSunD.y,dot(uSunD,Nw)); if(ls.z>.02&&dist<${hi ? '400.' : '120.'}){ float h0=n.b*2.6-1.3;vec2 sd=ls.xy/ls.z/12.8;float occ=0.;const int K=${hi ? 8 : 4};for(int i=1;i<=K;i++){float z=float(i)/float(K);z=z*z*1.9;float s=textureGrad(tN,vec3(uv+sd*z,ly),dx,dy).b*2.6-1.3;occ=max(occ,smoothstep(.03,.12,s-h0-z));}fShade=1.-occ*.9; }
 } else if(kind<2.5){diffuseColor.rgb=base*.72*mix(.72,1.,fbm(vec2(dot(vW.xz,Tw.xz)*1.3,vW.y*.35)));}
 else if(kind<3.5){diffuseColor.rgb=vec3(.018);fGloss=.35;} else if(kind<4.5){diffuseColor.rgb=vec3(.72);fGloss=.3;} else if(kind<5.5){vec2 q=vec2(dot(vW.xz,Tw.xz),vW.y)*vec2(1.1,2.1);q.x+=.5*step(1.,mod(q.y,2.));vec2 b=abs(fract(q)-.5);float up=smoothstep(3.,4.,vW.y-floor(vW.y/1000.)*1000.);diffuseColor.rgb=mix(vec3(.23,.2,.18),vec3(.3,.25,.21),h21(floor(q)))*mix(.7,1.1,fbm(vW.xz+vW.y))*mix(1.,.55,step(.455,max(b.x,b.y)));}
 if(kind>5.5){ vec2 q=vU;float hgt=q.y*1.6;vec3 cc=pal(fract(vI.y/255.*3.7));cc=mix(cc,vec3(.62,.58,.52),.35);
  if(kind>8.5){ // balconies, sunshades, copings
   float st=fbm(vec2(q.x*2.1,vW.y*.9)),y=q.y;if(kind<9.5){diffuseColor.rgb=base*mix(.7,1.02,st);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.13,.12,.1),smoothstep(.55,.85,st*.75+y*.25)*.45);diffuseColor.rgb*=y>.93?1.12:y<.15?.8:1.;}
   else if(kind<10.5){float br=step(.36,abs(fract(q.x*8.)-.5)),far=smoothstep(35.,70.,dist);if(y>.15&&y<.95&&br<.5&&(far<.5||fract(52.98*fract(dot(gl_FragCoord.xy,vec2(.0671,.00584))))>.4))discard;diffuseColor.rgb=y<.15?vec3(.55,.52,.47)*mix(.6,1.,st):vec3(.06,.055,.05);fGloss=.2;}
   else if(kind<11.5){diffuseColor.rgb=y<.14?vec3(.75,.74,.71):y>.95?vec3(.4):vec3(.12,.15,.155);fGloss=y<.14?0.:.93;}
   else {diffuseColor.rgb=mix(vec3(.44,.42,.38),base*.8,.45)*mix(.55,1.,st);if(abs(Nw.y)>.5||y>.99)diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.055,.052,.045),smoothstep(.35,.75,fbm(vW.xz*1.3+vW.y))*.75);} }
  else if(kind>7.5){ float p=abs(fract(q.x/2.4+.5)-.5)*2.4,pp=min(abs(q.y-.94),abs(q.y-.52));if(p>.05&&pp>.026)discard;diffuseColor.rgb=mix(vec3(.05,.052,.055),vec3(.3,.25,.19),fbm(q*3.)*.45);fGloss=.25; }
  else if(kind<6.5&&vI.w>.5){ float ws=floor(vI.w+.5),n=fbm(vec2(q.x*1.3,q.y*2.5));
   if(ws<1.5){ float px=fract(q.x/2.4)*2.4;if(q.y>.62&&abs(Nw.y)<.5&&px>.42){ if(step(.3,abs(fract(q.x*7.)-.5))<.5&&q.y<.93&&abs(q.y-.7)>.012)discard;diffuseColor.rgb=vec3(.6,.6,.57)*mix(.5,1.,n);fGloss=.15; }
     else { vec2 b=vec2(q.x*2.4,q.y*8.4);b.x+=.5*step(1.,mod(b.y,2.));vec2 e=abs(fract(b)-.5);float h=h21(floor(b));diffuseColor.rgb=mix(vec3(.13,.125,.12),vec3(.3,.275,.24),h)*mix(.65,1.15,fbm(vW.xz*4.+vW.y*4.));diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.42,.39,.34),step(.455,max(e.x*.96,e.y))*.6); } }
   else if(ws<2.5){ diffuseColor.rgb=mix(vec3(.27,.47,.55),vec3(.5,.62,.62),n)*(q.y>.8?1.15:1.);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.12,.11,.09),smoothstep(.5,.9,n*.7+q.y*.4)*.5);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.33,.27,.2),smoothstep(.3,.0,q.y+n*.2)*.7); }
   else { float w=sin(q.x*42.);diffuseColor.rgb=q.y<.3?vec3(.6,.58,.52)*mix(.4,1.,n):vec3(.055,.17,.1)*(1.+w*.28)*mix(.7,1.15,n);fGloss=q.y<.3?0.:.3;if(q.y>.3){Nw=normalize(Nw+Tw*cos(q.x*42.)*.45);fNrm=Nw;} } }
  else if(kind<6.5){ float st=fbm(vec2(q.x*2.3,q.y*.8)),st2=fbm(vec2(q.x*.7,q.y*3.));diffuseColor.rgb=cc*mix(.62,1.,st);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.075,.07,.055),smoothstep(.5,.82,st*.7+q.y*.42)*.75); // monsoon streaks from the coping
   diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.33,.25,.17),smoothstep(.42,.0,hgt+st2*.25)*.7);diffuseColor.rgb*=mix(1.,.62,step(.93,q.y)*step(abs(Nw.y),.5)*.6);if(abs(Nw.y)>.5)diffuseColor.rgb=mix(cc*.6,vec3(.09,.085,.07),st); }
  else { float bar=step(.42,abs(fract(q.x*15.)-.5)),fr=max(step(.46,abs(q.x-.5)),max(step(.97,q.y),step(q.y,.04)))+step(abs(q.x-.5),.012)+step(abs(q.y-.45),.02);if(q.y>.45&&bar+fr<.5)discard;vec3 gc=vI.y<90.?vec3(.05,.055,.06):vI.y<170.?vec3(.09,.12,.17):vec3(.2,.085,.05);diffuseColor.rgb=gc*mix(.6,1.1,fbm(q*vec2(9.,5.)));fGloss=.25;Nw*=1.; } }
 if(!gl_FrontFacing&&kind<4.5){diffuseColor.rgb=base*.62;fGloss=0.;fNrm=Nw;fShade=1.;}
 if(dist<34.){ // plaster grain and trowel marks once you are close enough to see them
  vec2 wq=abs(Nw.y)>.5?vW.xz:vec2(dot(vW.xz,Tw.xz),vW.y);float wk=smoothstep(34.,7.,dist)*wm*(1.-smoothstep(.05,.2,fGloss));vec3 pg=texture2D(tPl,wq*.42).rgb*2.5;diffuseColor.rgb*=mix(vec3(1.),pg,.5*wk);vec2 pn=texture2D(tPn,wq*.42).xy*2.-1.;fNrm=normalize(fNrm+(Tw*pn.x+(abs(Nw.y)>.5?vec3(0.,0.,1.):vec3(0.,1.,0.))*pn.y)*.75*wk); }`],
    ['#include <roughnessmap_fragment>', 'float roughnessFactor=mix(.93,.07,fGloss);'],
    ['#include <metalnessmap_fragment>', 'float metalnessFactor=fGloss>.8?.25:0.;'],
    ['#include <normal_fragment_begin>', 'float faceDirection=vI.z>5.5?(dot(vN2,cameraPosition-vW)>0.?1.:-1.):gl_FrontFacing?1.:-1.;vec3 normal=normalize((viewMatrix*vec4(fNrm,0.)).xyz)*faceDirection;vec3 nonPerturbedNormal=normal;'],
    ['#include <normal_fragment_maps>', ''],
    ['#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directDiffuse*=fShade;reflectedLight.directSpecular*=fShade;']], { tC: { value: c }, tM: { value: m }, tN: { value: n }, tPl: { value: det.plaster }, tPn: { value: det.plasterN } });
  return mat;
}
const blank = new T.DataTexture(new Uint8Array([0, 0, 0, 255]), 1, 1); blank.needsUpdate = true;
export function groundMat(map, det, roof, near) {
  const m = new T.MeshStandardMaterial({ map, roughness: .96, metalness: 0, side: roof ? T.DoubleSide : T.FrontSide });
  return patch(m, roof ? 'roof' : 'ground', [['#include <common>', '#include <common>\nvarying vec3 vW;'], ['#include <begin_vertex>', '#include <begin_vertex>\nvW=(modelMatrix*vec4(position,1.)).xyz;']],
    [['#include <common>', `#include <common>\nuniform sampler2D tD,tG,tP,tK,tO,tDN;varying vec3 vW;${NOISE}`], ['#include <map_fragment>', `vec3 c=texture2D(map,vMapUv).rgb;float l=dot(c,vec3(.3,.59,.11));c=mix(vec3(l),c,1.05);c=pow(c,vec3(1.08))*1.32;l=dot(c,vec3(.3,.59,.11));float d=length(vW-cameraPosition);
 ${roof ? 'vec3 rk=texture2D(tK,vW.xz*.16).rgb*2.5;c=mix(c,vec3(l*1.2)*vec3(1.05,1.,.93),.4)*mix(vec3(1.),rk,.55*smoothstep(260.,40.,d));c*=mix(.8,1.08,fbm(vW.xz*.6));' : `
 // up close the photo runs out of pixels: rebuild it from real surfaces, steered by what the photo shows
 float n1=fbm(vW.xz*.11),n2=fbm(vW.xz*.9+3.),grn=clamp((c.g-max(c.r,c.b)*.97)*16.+.25,0.,1.),sat=(max(c.r,max(c.g,c.b))-min(c.r,min(c.g,c.b)))/(l+.02);
 vec3 soil=texture2D(tD,vW.xz*.37).rgb*2.5*mix(vec3(.30,.225,.15),vec3(.37,.30,.22),n1);soil*=mix(.8,1.12,n2);
 vec3 weed=texture2D(tG,vW.xz*.43).rgb*2.5*mix(vec3(.24,.2,.115),vec3(.115,.115,.052),smoothstep(.4,.85,grn*.5+n1*.5));vec3 litter=texture2D(tD,vW.xz*.61).rgb*2.5*mix(vec3(.15,.105,.062),vec3(.235,.175,.105),n2);soil=mix(soil,litter,grn*.75*smoothstep(.2,.6,n1+.15)); // green from above is mostly canopy: shade, soil and fallen leaves below
 vec3 pave=texture2D(tK,vW.xz*.2).rgb*2.5*vec3(.30,.28,.245);
 vec3 bt=texture2D(tO,vec2(vMapUv.x,1.-vMapUv.y)).rgb;float plot=smoothstep(.03,.17,bt.r+(n2-.5)*.06);vec3 yard=mix(texture2D(tK,vW.xz*.23).rgb*vec3(.34,.325,.295),texture2D(tP,vW.xz*.45).rgb*vec3(.32,.285,.24),smoothstep(.46,.52,n1))*2.5*mix(.72,1.08,n2);
 float kw=smoothstep(.5,.74,n2*.62+grn*.3)*.8,kp=(1.-smoothstep(.12,.3,sat))*smoothstep(.1,.22,l)*(1.-grn);
 vec3 nr=mix(mix(soil,weed,kw),pave,kp*.85);nr=mix(nr,mix(yard,soil,smoothstep(.55,.75,n2+n1*.2)),plot*.92);nr*=mix(1.,clamp(l/.17,.6,1.4),.4);float k=smoothstep(130.,18.,d);c=mix(c*mix(vec3(1.),texture2D(tD,vW.xz*.09).rgb*2.5,.35*smoothstep(500.,60.,d)),nr,k*.9);c*=1.-smoothstep(.0,.75,bt.g)*.5*smoothstep(400.,80.,d);`}
 diffuseColor.rgb*=c;`], ...(roof ? [] : [['#include <normal_fragment_maps>', '{float dn=length(vW-cameraPosition);if(dn<30.){vec2 q=texture2D(tDN,vW.xz*.37).xy*2.-1.;normal=normalize(normal+(viewMatrix*vec4(q.x,0.,-q.y,0.)).xyz*1.1*smoothstep(30.,6.,dn));}}']])], { tDN: { value: det.dirtN }, tD: { value: det.dirt }, tG: { value: det.grass }, tP: { value: det.paver }, tK: { value: det.conc }, tO: { value: near || blank } });
}
export function roadMat(det, bridge) {
  const m = new T.MeshStandardMaterial({ roughness: .9, transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: bridge ? -1 : -2, polygonOffsetUnits: bridge ? -4 : -12 });
  return patch(m, 'road', [['#include <common>', '#include <common>\nattribute vec4 aR;attribute float aJ;varying vec4 vR;varying float vJ;varying vec3 vW;'], ['#include <beginnormal_vertex>', 'vec3 objectNormal=vec3(0.,1.,0.);'], ['#include <begin_vertex>', '#include <begin_vertex>\nvR=aR;vJ=aJ;vW=(modelMatrix*vec4(position,1.)).xyz;']],
    [['#include <common>', `#include <common>\nuniform sampler2D tA,tAN,tP,tK,tPN,tDN;varying vec4 vR;varying float vJ;varying vec3 vW;${NOISE}float rRough=.9;float box1(float x,float w){float f=fwidth(x)+1e-4;return smoothstep(w+f,w-f*.2,abs(x));}`],
    ['#include <map_fragment>', `float a=vR.x,s=vR.y,hw=vR.z,ty=vR.w+.5,aa=abs(a);float md=floor(ty/32.),ped=step(.5,md);ty-=md*32.;float ow=step(16.,ty);float cl=floor(ty-ow*16.);float d=length(vW-cameraPosition);vec3 col;float al=1.;
 float n1=fbm(vW.xz*.16),n2=fbm(vW.xz*1.7);
 if(md>1.5){ // murum shoulder: dust, grit, leaf litter fading into the plots
  float w=cl<4.5?4.6:cl<6.5?2.7:1.4,e=(aa-hw)/w;col=texture2D(tK,vW.xz*.41).rgb*2.5*mix(vec3(.31,.245,.17),vec3(.40,.335,.25),n1)*mix(.8,1.1,n2);float lit=step(.985,h21(floor(vW.xz*9.)))*smoothstep(30.,8.,d);col=mix(col,vec3(.2,.12,.05),lit*.8);al=smoothstep(1.,.35,e+(n2-.5)*.9+(n1-.5)*.5)*.96;
 } else if(ped>.5){ // footpath with the classic black/yellow kerb
  col=texture2D(tP,vW.xz*.5).rgb*2.5*mix(vec3(.27,.235,.195),vec3(.33,.29,.245),n1)*mix(.75,1.08,n2);col=mix(col,vec3(.33,.265,.185),smoothstep(.45,.8,n1*.5+n2*.5)*.7);float kb=step(aa,hw+.32);float st=step(.5,fract(s/1.6));vec3 kc=mix(mix(vec3(.07),cl<3.?vec3(.62,.47,.09):vec3(.6),st),vec3(.36,.34,.3),cl<3.?.18+n1*.35:.45+n1*.55)*mix(.6,1.,n2);col=mix(col,kc,kb*smoothstep(160.,40.,d)+kb*.0);al=smoothstep(7.,9.5,vJ)*smoothstep(hw+2.,hw+1.6,aa);al*=step(.18,n1*.6+n2*.5);
 } else if(cl>7.5&&cl<8.5){ // railway
  col=texture2D(tK,vW.xz*.5).rgb*vec3(.62,.55,.48)*1.1;float sl=step(.55,fract(s/.62))*step(aa,1.35);col=mix(col,vec3(.3,.28,.26),sl*.8);col=mix(col,vec3(.42,.36,.32),box1(aa-.84,.05));al=smoothstep(hw,hw-.5,aa);
 } else {
  vec3 as=texture2D(tA,vW.xz*.31).rgb;float lum=dot(as,vec3(.33));col=vec3(lum)*2.5*(cl<4.5?vec3(.2,.192,.178):vec3(.245,.23,.203))*mix(.74,1.18,n1);
  col=mix(col,col*1.28+vec3(.012,.009,.004),smoothstep(.45,.75,fbm(vW.xz*.045+9.)));
  float pt=step(.8,h21(floor(vec2(s/7.,a/2.4)+vec2(cl*3.,0.))));col*=1.-pt*.2*smoothstep(90.,30.,d); // resurfaced patches
  float lw=cl<5.?3.3:hw;float tr=exp(-pow((abs(fract((a+hw)/lw)-.5)*lw-.85)/.38,2.));col*=1.-tr*.13;
  float dust=smoothstep(hw-1.5,hw,aa+n2*.7-.3);col=mix(col,vec3(.33,.265,.19)*mix(.8,1.15,n2),dust*(cl<4.?.62:.85));
  float crk=smoothstep(.035,.0,abs(vn(vW.xz*.55)-.5))*smoothstep(.5,.8,n1+.12)*smoothstep(50.,10.,d);col*=1.-crk*.22;
  float jz=smoothstep(8.,9.,vJ),w=mix(.35,.95,smoothstep(.25,.6,n2))*jz;vec3 pw=vec3(.68,.67,.62),py=vec3(.7,.5,.09);float dash=step(fract(s/6.),.5);
  if(cl<5.){ if(ow<.5){ if(cl<3.5)col=mix(col,py,(box1(aa-.16,.06))*w);else col=mix(col,pw,box1(a,.06)*dash*w); }
   float lanes=floor(2.*hw/3.2);if(lanes>1.5&&cl<3.5){float q=(a+hw)/(2.*hw)*lanes;float e=abs(fract(q+.5)-.5)*2.*hw/lanes;float inr=step(.6,q)*step(q,lanes-.6)*(ow>.5?1.:step(.6,aa));col=mix(col,pw,box1(e,.06)*dash*w*inr);}
   if(cl<3.5)col=mix(col,pw,box1(aa-hw+.35,.06)*w*.8);
   if(cl<3.5){float zb=smoothstep(8.9,9.1,vJ)*smoothstep(12.1,11.9,vJ);col=mix(col,pw,zb*step(.5,fract(a/1.05))*step(aa,hw-.4)*mix(.4,.95,n2));} }
  if(cl<4.5)col*=1.-.38*smoothstep(hw-.55,hw,aa)*jz; // the kerb's own shade, where grit collects
  al=cl>4.5?smoothstep(hw+.4,hw-.45,aa+(n2-.5)*1.1):smoothstep(hw+.02,hw-.06,aa);rRough=mix(.92,.72,tr*.6+pt*.3);
 }
 diffuseColor=vec4(col,al);if(al<.01)discard;`],
    ['#include <roughnessmap_fragment>', 'float roughnessFactor=rRough;'],
    ['#include <normal_fragment_maps>', `{float dn=length(vW-cameraPosition);if(dn<45.){vec3 q=(md>1.5?texture2D(tDN,vW.xz*.41):ped>.5?texture2D(tPN,vW.xz*.5):texture2D(tAN,vW.xz*.31)).xyz*2.-1.;normal=normalize(normal+(viewMatrix*vec4(q.x,0.,-q.y,0.)).xyz*(ped>.5?1.3:1.)*smoothstep(45.,8.,dn));}}`]], { tPN: { value: det.paverN }, tDN: { value: det.dirtN }, tA: { value: det.asphalt }, tAN: { value: det.asphaltN }, tP: { value: det.paver }, tK: { value: det.dirt } });
}
export const deckMat = det => patch(new T.MeshStandardMaterial({ roughness: .9, side: T.DoubleSide }), 'deck', [['#include <common>', '#include <common>\nvarying vec3 vW,vN2;'], ['#include <begin_vertex>', '#include <begin_vertex>\nvW=(modelMatrix*vec4(position,1.)).xyz;vN2=normal;']],
  [['#include <common>', `#include <common>\nuniform sampler2D tK;varying vec3 vW,vN2;${NOISE}`], ['#include <map_fragment>', 'vec2 q=abs(vN2.y)>.5?vW.xz:vec2(vW.x+vW.z,vW.y);diffuseColor.rgb=texture2D(tK,q*.2).rgb*2.5*vec3(.40,.38,.345)*mix(.62,1.05,fbm(vec2(q.x*1.1,q.y*.25)));']], { tK: { value: det.conc } });
export const waterMat = () => patch(new T.MeshStandardMaterial({ color: 0x1d2a1e, roughness: .09, transparent: true, opacity: .8, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -8 }), 'water', [['#include <common>', '#include <common>\nvarying vec3 vW;'], ['#include <beginnormal_vertex>', 'vec3 objectNormal=vec3(0.,1.,0.);'], ['#include <begin_vertex>', '#include <begin_vertex>\nvW=(modelMatrix*vec4(position,1.)).xyz;']],
  [['#include <common>', `#include <common>\nuniform float uTime;varying vec3 vW;${NOISE}`], ['#include <map_fragment>', 'diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.09,.15,.05),smoothstep(.52,.7,fbm(vW.xz*.03))*.8);'], ['#include <normal_fragment_maps>', 'vec2 wq=vW.xz*.7+uTime*vec2(.12,.08);vec2 wn=vec2(vn(wq)-vn(wq+vec2(.3,0.)),vn(wq)-vn(wq+vec2(0.,.3)));normal=normalize(normal+(viewMatrix*vec4(wn.x,0.,wn.y,0.)).xyz*.25);']]);
export const PLANT = [[11, 16.5, 2.101], [10, 16.5, 1.401], [7, 11.5, 1.712], [11, 17, 1.62], [11, 18, 1.063], [4.5, 8.5, 1.064], [7, 13, 1.01], [9, 14, 1.01], [10, 15, 1.01], [1.2, 2.6, 1.692], [1.2, 2.4, 1.672], [.35, .85, 2.244]]; // height range, frame size / height
export function treeMats(col, nrm) { // photoscanned plants seen from 8 sides, blended by view angle; the sun's shadow pass faces them to the light
  const HV = `attribute vec4 aT;uniform float uNear;varying float vFar;uniform vec3 uEye,uSunD;varying vec3 vTu;varying float vTv;varying vec3 vTx,vTz;varying vec3 vTs;varying float vNr;const vec3 PL[12]=vec3[12](${PLANT.map(p => `vec3(${p.map(v => v.toFixed(3)).join()})`).join()});float hh(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}`;
  const begin = sh => `float sp=floor(aT.w+.0005),sd=hh(aT.xz),s2=hh(aT.zx+3.7);vec3 tw=(modelMatrix*vec4(aT.xyz,1.)).xyz;vec3 pl=PL[int(sp)];float sz=mix(pl.x,pl.y,fract(aT.w)*.7+sd*.3)*pl.z;
 ${sh ? 'vec3 f=normalize(vec3(uSunD.x,0.,uSunD.z));' : 'vec3 f=uEye-tw;f=normalize(vec3(f.x,0.,f.z)+1e-5);'}float an=(atan(f.x,f.z)/6.2831853+sd)*8.;an=mod(an+64.,8.);float v0=floor(an),fr=an-v0;
 vec3 rx=vec3(f.z,0.,-f.x);float sq=mix(.9,1.12,s2);vec3 transformed=aT.xyz+rx*position.x*sz*sq+vec3(0.,position.y*sz-.12,0.);vTu=vec3(position.x+.5,position.y,sp);vTv=v0+clamp((fr-.5)*2.6+.5,0.,.999);vTx=rx;vTz=f;vTs=vec3(sd,s2,sp);vNr=length(tw.xz-uEye.xz)/(sp>10.5?1.2:sp>8.5?4.6:2.2);vFar=sp>8.5||uNear<1.?1.:smoothstep(uNear-5.,uNear,length(tw.xz-uEye.xz)+max(0.,uEye.y-tw.y+.12-15.));${sh ? 'if(vFar<.5)transformed.y-=900.;' : 'if(vFar<=0.)transformed.y-=900.;'}`;
  const SMP = `vec4 tap(sampler2D t,float v){vec2 q=clamp(vTu.xy,.004,.996);return textureGrad(t,vec2((mod(v,8.)+q.x)/8.,1.-(vTu.z+1.-q.y)/12.),dFdx(vTu.xy)/vec2(8.,12.),dFdy(vTu.xy)/vec2(8.,12.));}`;
  const m = new T.MeshStandardMaterial({ roughness: .95, side: T.DoubleSide }), d = new T.MeshDepthMaterial({ depthPacking: T.RGBADepthPacking, side: T.DoubleSide }), u = { tC: { value: col }, tN: { value: nrm } };
  const FH = `#include <common>\nuniform sampler2D tC,tN;varying vec3 vTu;varying float vTv;varying vec3 vTx,vTz;varying vec3 vTs;varying float vNr,vFar;${SMP}${NOISE}`;
  patch(m, 'tree', [['#include <common>', '#include <common>\n' + HV], ['#include <beginnormal_vertex>', 'vec3 objectNormal=vec3(0.,1.,0.);'], ['#include <begin_vertex>', begin(false)], ['#include <shadowmap_vertex>', 'worldPosition.xyz+=uSunD*sz*(sp>8.5?.6:.55);\n#include <shadowmap_vertex>']], [['#include <common>', FH],
    ['#include <map_fragment>', `if(vFar<1.&&fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))>=vFar)discard;if(vNr<1.&&fract(52.9829189*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))))>vNr*vNr*vNr)discard;float v0=floor(vTv),vf=vTv-v0;vec4 tc=mix(tap(tC,v0),tap(tC,v0+1.),vf);float ql=length(fwidth(vTu.xy))*60.;float mg=smoothstep(.02,.0035,length(fwidth(vTu.xy)))*step(vTs.z,8.5);vec2 lq=vTu.xy*vec2(150.,150.);float lf0=vn(lq)*.6+vn(lq*2.3+5.)*.4;float cn=smoothstep(.02,.1,tc.g-tc.r*.96);tc.a+=(lf0-.5)*.9*mg*cn;tc.rgb*=mix(1.,.62+.78*lf0,mg*cn);if(tc.a<mix(.46,.3,clamp(ql,0.,1.)))discard;vec3 g=vTs.z<1.5?vec3(1.5,1.72,1.3):vTs.z<4.5?vec3(1.15,1.32,1.0):vTs.z<5.5?vec3(1.2,1.25,.95):vTs.z<8.5?vec3(1.3,1.4,1.1):vTs.z>10.5?mix(vec3(.85,.95,1.1),vec3(1.2,1.08,1.2),vTs.y):vec3(1.5,1.45,1.15);
 g*=mix(vec3(.78,.86,.8),vec3(1.22,1.1,.95),vTs.x);if(vTs.z>9.5&&vTs.z<10.5){float lf=smoothstep(.35,.6,vTu.y);vec3 bg=vTs.y>.55?vec3(.62,.05,.22):vTs.y>.4?vec3(.75,.32,.05):vec3(.1,.16,.04);tc.rgb=mix(tc.rgb,bg*(.5+dot(tc.rgb,vec3(4.))),lf);}
 if(vTs.z<8.5)g=mix(vec3(dot(g,vec3(.31))),g,smoothstep(-.01,.05,tc.g-tc.r)); // bark keeps its own colour
 diffuseColor.rgb=tc.rgb*g;`], ['#include <normal_fragment_begin>', 'float faceDirection=1.;vec3 tn=tap(tN,floor(vTv+.5)).xyz*2.-1.;if(vTs.z>10.5)tn=vec3(tn.xy*.3+vec2(0.,1.),tn.z*.3);vec3 nw=normalize(vTx*tn.x+vec3(0,1,0)*(tn.y+.25)+vTz*tn.z);vec3 normal=normalize((viewMatrix*vec4(nw,0.)).xyz);vec3 nonPerturbedNormal=normal;'], ['#include <normal_fragment_maps>', ''],
    ['#include <lights_fragment_end>', '#include <lights_fragment_end>\nreflectedLight.directDiffuse+=diffuseColor.rgb*vec3(.95,1.05,.4)*pow(max(dot(normalize(-vTz),uSunD),0.),2.)*.3*smoothstep(.2,.6,vTu.y);reflectedLight.directSpecular*=.15;']], u); // sun glowing through leaves
  patch(d, 'treeD', [['#include <common>', '#include <common>\n' + HV], ['#include <begin_vertex>', begin(true)]], [['#include <common>', FH], ['#include <map_fragment>', 'if(tap(tC,floor(vTv)).a<.42)discard;']], u);
  return [m, d];
}
export function skyMat(t) { // photographed sky; the horizon melts into the same haze the city fades into
  return new T.ShaderMaterial({ side: T.BackSide, depthWrite: false, fog: false, uniforms: { t: { value: t }, uSunD: U.sun, uHazeSun: U.hazeSun, fogC: { value: new T.Color() } }, vertexShader: 'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader: `uniform sampler2D t;uniform vec3 uSunD,uHazeSun,fogC;varying vec3 d;void main(){vec3 v=normalize(d);float e=asin(clamp(v.y,-1.,1.))/1.5707963;vec2 q=vec2(atan(v.z,v.x)/6.2831853+.5,1.-(1.-max(e,-.02))/1.03125);vec3 c=textureLod(t,q,0.).rgb*1.55;c=mix(vec3(dot(c,vec3(.33))),c,.86);vec3 h=mix(fogC,uHazeSun,pow(max(dot(v,uSunD),0.),5.)*.75);c=mix(c,h,exp(-max(v.y,0.)*9.));c+=vec3(1.,.93,.8)*(pow(max(dot(v,uSunD),0.),900.)*9.+pow(max(dot(v,uSunD),0.),40.)*.25);gl_FragColor=vec4(c,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` });
}
export const skylineMat = () => patch(new T.MeshStandardMaterial({ roughness: .9 }), 'far', [['#include <common>', '#include <common>\nattribute vec4 aA,aB;uniform float uHoleR;uniform vec2 uHoleC;varying vec3 vW;varying vec3 vQ;varying float vS;'], ['#include <beginnormal_vertex>', 'float ca=cos(aB.x),sa=sin(aB.x);vec3 objectNormal=vec3(normal.x*ca-normal.z*sa,normal.y,normal.x*sa+normal.z*ca);'],
  ['#include <begin_vertex>', 'vec3 q=vec3(position.x*aA.z,position.y*aB.z,position.z*aA.w);vec2 pd=abs(aA.xy-uHoleC);float vis=step(uHoleR,max(pd.x,pd.y));vec3 transformed=vec3(q.x*ca-q.z*sa+aA.x,aB.y-3.+q.y*vis,q.x*sa+q.z*ca+aA.y)*(vis);vQ=vec3((abs(normal.x)>.5?q.z:q.x),q.y,abs(normal.y));vS=aB.w;vW=transformed;']],
  [['#include <common>', `#include <common>\nvarying vec3 vW,vQ;varying float vS;${NOISE}`], ['#include <map_fragment>', 'float sd=mod(vS,256.)/255.;vec3 b=mix(vec3(.62,.58,.5),vec3(.72,.7,.68),sd);float w=step(.45,fract(vQ.y/3.2))*step(.4,fract(vQ.x/3.2+.2))*(1.-step(.5,vQ.z));diffuseColor.rgb=mix(b,vec3(.14,.16,.18),w*.7);']]);
