"""Step 2b: what stands between things. Road dividers from pairs of carriageways, compound walls and gates from society outlines."""
import math,numpy as np,shapely
from shapely import STRtree
from scipy.spatial import cKDTree
from collections import defaultdict
OLD=[(0,550,1250),(1300,900,900),(2500,750,1050)]           # the Peths and Camp: buildings meet the street, narrow roads have no divider
def old(x,z): return np.any([np.hypot(x-a,z-b)<r for a,b,r in OLD],axis=0)

def medians(E):
  """-> list of (points, half widths). India drives on the left, so the opposite carriageway is always to the right."""
  sx=[];sd=[];sh=[]                                          # every flat street as short pieces, to find what crosses a divider
  for e in E:
    if e['c']<8 and e['y'] is None:
      p=e['p'];d=np.diff(p,axis=0);L=np.hypot(*d.T)
      for a,v,l in zip(p,d,L):
        if l<.05:continue
        n=max(1,int(l//5)+1);t=(np.arange(n)+.5)/n;sx.append(a+v*t[:,None]);sd.append(np.repeat((v/l)[None],n,0));sh.append(np.full(n,e['w']/2))
  AX,AD,AH=map(np.concatenate,(sx,sd,sh));AT=cKDTree(AX)
  P=[];D=[];H=[];I=[]
  samp={}
  for i,e in enumerate(E):
    if e['y'] is not None or e['c']>5 or e['len']<4:continue
    if not e['ow'] and (e['c']>3 or e['len']<18 or (e['c']==3 and old(*e['p'][0]))):continue
    p=e['p'];L=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];n=max(2,int(L[-1]//5)+2);s=np.unique(np.r_[np.linspace(0,L[-1],n),L]);q=np.c_[np.interp(s,L,p[:,0]),np.interp(s,L,p[:,1])]
    d=np.gradient(q,axis=0);d/=np.hypot(*d.T)[:,None]+1e-9;samp[i]=(q,d,s)
    if e['ow']:P.append(q);D.append(d);H.append(np.full(len(q),e['w']/2));I.append(np.full(len(q),i))
  P,D,H,I=map(np.concatenate,(P,D,H,I));T=cKDTree(P);out=[]
  def crossed(q,d,hw):                                       # a side street or a link between the carriageways
    r=np.zeros(len(q),bool)
    for k,nb in enumerate(AT.query_ball_point(q,11)):
      nb=np.array(nb);
      if len(nb):
        cr=abs(AD[nb]@d[k])<.82;r[k]=np.any(cr&(np.hypot(*(AX[nb]-q[k]).T)<AH[nb]+2.6))
    return r
  def emit(q,h,ok):
    k=0
    while k<len(q):
      if not ok[k]:k+=1;continue
      j=k
      while j+1<len(q) and ok[j+1]:j+=1
      if j>k and np.hypot(*(q[j]-q[k]))>7:
        a,b=q[k:j+1],h[k:j+1].copy();Lr=np.hypot(*np.diff(a,axis=0).T).sum();out.append((a,b))
      k=j+1
  c20,s20=math.cos(.35),math.sin(.35)
  for i,(q,d,s) in samp.items():
    e=E[i]
    if not e['ow']:
      h=np.full(len(q),.34 if e['c']>2 else .42);ok=~crossed(q,d,h)&(s>3)&(s<s[-1]-3)
      if s[-1]>200:ok&=abs(s-s[-1]*.5)>5                     # a gap for U-turns, as every long divider has
      emit(q,h,ok);continue
    nb=T.query_ball_point(q,27);C=np.zeros_like(q);h=np.zeros(len(q));ok=np.zeros(len(q),bool)
    for k,l in enumerate(nb):
      l=np.array(l);l=l[I[l]!=i]
      if not len(l):continue
      v=P[l]-q[k];r=np.array([-d[k,1],d[k,0]]);la=v@r;al=abs(v@d[k]);m=(D[l]@d[k]<-.93)&(la>2.5)&(al<4)
      if not m.any():continue
      l,la=l[m],la[m];b=np.argmin(la);hp,hq=e['w']/2,H[l[b]];gap=la[b]-hp-hq
      if gap>15 or la[b]<(hp+hq)*.62 or d[k,0]*c20+d[k,1]*s20<0:continue   # each pair is drawn once, from its eastbound side
      C[k]=q[k]+r*(hp+gap/2);h[k]=np.clip(gap/2-.2,.32,7);ok[k]=True
    ok[ok]=~crossed(C[ok],d[ok],h[ok]);
    if ok.any():emit(C,h,ok)
  isl=[]                                                     # roundabouts
  ln=[shapely.linestrings(e['p']) for e in E if e['ow'] and e['y'] is None and e['c']<8 and e['len']<160]
  for g in shapely.get_parts(shapely.polygonize(shapely.get_parts(shapely.node(shapely.union_all(ln))))):
    if 40<g.area<2600 and 4*math.pi*g.area/g.length**2>.8:
      w=min((2*x for x in AH[AT.query(shapely.get_coordinates(g.exterior))[1]]),default=6);k=shapely.simplify(shapely.buffer(g,-w/2-.2),.25)
      if k.geom_type=='Polygon' and k.area>4:isl.append(shapely.get_coordinates(shapely.orient_polygons(k).exterior)[:-1])
  return out,isl

KIND={'residential':0,'commercial':1,'retail':1,'industrial':2,'works':2,'school':3,'college':3,'university':3,'education':3,'hospital':3,'religious':3,'construction':4,'military':5,'park':6,'garden':6,'playground':6,'recreation_ground':6}
def compounds(E,LU,GT,BG,BH):
  """LU [(polygon,class,name)], GT gate points, BG building polygons, BH rough heights -> walls [(style,tone,height,points)], gates, and a colour seed per building"""
  from multiprocessing import Pool
  R=[e for e in E if e['c']<8 and e['y'] is None];G=[shapely.linestrings(e['p']) for e in R];RT=STRtree(G);BT=STRtree(BG);GTt=STRtree(GT);seed=np.full(len(BG),-1,int)
  polys=[]
  for g,c,n in LU:
    if c in KIND and 250<g.area<(420000 if c in('military','university','commercial','industrial') else 130000):polys.append((g,KIND[c],n))
  polys.sort(key=lambda t:t[0].area);LT=STRtree([p[0] for p in polys])
  ctr=shapely.centroid(BG);cx,cz=shapely.get_x(ctr),shapely.get_y(ctr);ar=shapely.area(BG)
  tall=np.nonzero((BH>10.5)&(ar>190)&~old(cx,cz))[0];hit=np.unique(LT.query(ctr[tall],predicate='within')[0]);m=np.ones(len(tall),bool);m[hit]=False;tall=tall[m]
  cl=shapely.union_all(shapely.buffer(BG[tall],6.5,join_style='mitre'));print('mapped plots',len(polys),'apartment clusters',len(shapely.get_parts(cl)),flush=True)
  for g in shapely.get_parts(cl):
    if 380<g.area<60000:polys.append((shapely.Polygon(g.exterior),7,None))
  global _C;_C=(R,G,RT,BT,BG,GT,GTt,polys)
  with Pool(4) as p:rings=p.map(_ring,range(len(polys)),chunksize=16)
  fl=[(i,r) for i,l in enumerate(rings) for r in l];_C=_C+(fl,STRtree([shapely.boundary(r[0]) for _,r in fl]))
  with Pool(4) as p:res=p.map(_wall,range(len(fl)),chunksize=16)
  for k,(i,r) in enumerate(fl):seed[BT.query(r[0],predicate='contains')]=(i*89+17)%256
  return [w for a,_ in res for w in a],[g for _,b in res for g in b],seed
def _ring(i):
  R,G,RT,BT,BG,GT,GTt,polys=_C;g,k,n=polys[i];g=shapely.make_valid(g);inn=shapely.buffer(g,-7);sub=[];cut=[]
  for j in RT.query(g,predicate='intersects'):
    e=R[j];mid=shapely.line_interpolate_point(G[j],.5,normalized=True)
    if e['c']==7 or (e['c']>=5 and not e['n'] and k not in(5,7) and inn.contains(mid)) or (k!=7 and e['c']>=5 and g.area<60000 and inn.contains(G[j])):cut.append((G[j],e['w']))
    else:sub.append(shapely.buffer(G[j],e['w']/2+(2.7 if e['c']<5 else 1.1),cap_style='flat' if k!=7 else 'round',quad_segs=2))
  for j in RT.query(shapely.buffer(g,9),predicate='intersects'):
    e=R[j]
    if e['c']<7 and not G[j].intersects(g):sub.append(shapely.buffer(G[j],e['w']/2+(2.7 if e['c']<5 else 1.1),quad_segs=2))
  if sub:g=shapely.difference(g,shapely.union_all(sub))
  o=[]
  for p in shapely.get_parts(g):
    if p.geom_type!='Polygon' or p.area<260:continue
    p=shapely.simplify(shapely.Polygon(p.exterior),1. if k==7 else .5)
    if k==7:
      q=shapely.buffer(shapely.buffer(p,5,join_style='mitre'),-5,join_style='mitre')
      if q.geom_type=='Polygon':p=shapely.simplify(shapely.Polygon(q.exterior),1.4)
    if p.is_valid and p.area>240:o.append((p,k,n,cut))
  o.sort(key=lambda t:-t[0].area);return [(p,k,n if q==0 else None,c) for q,(p,k,n,c) in enumerate(o)]
def _wall(a):
  R,G,RT,BT,BG,GT,GTt,polys,fl,FT=_C;i,(p,k,n,cut)=fl[a];p=shapely.orient_polygons(p);ring=p.exterior;r=((i*7919)%1000)/1000;L=ring.length;gates=[]
  def add(s,w):
    s%=L
    if all(min(abs(s-t),L-abs(s-t))>14 for t,_ in gates):gates.append((s,w))
  for l,w in cut:
    x=shapely.intersection(l,ring)
    for q in shapely.get_parts(x):
      if q.geom_type=='Point':add(ring.project(q),max(5.2,w+1.4))
  for j in GTt.query(ring,predicate='dwithin',distance=7):add(ring.project(GT[j]),5.6)
  if not gates:
    b=None
    for j in RT.query(p,predicate='dwithin',distance=22):
      e=R[j]
      if e['c']<8:
        u=shapely.shortest_line(ring,G[j]);sc=u.length+(6 if e['c']<4 else 0)
        if b is None or sc<b[0]:b=(sc,shapely.get_coordinates(u)[0])
    if b is None:return [],[]                                # nothing leads here
    s=ring.project(shapely.Point(b[1]));C=shapely.get_coordinates(ring);S_=np.r_[0,np.cumsum(np.hypot(*np.diff(C,axis=0).T))];j=min(np.searchsorted(S_,s,'right')-1,len(S_)-2);add((S_[j]+S_[j+1])/2 if S_[j+1]-S_[j]<40 else s+7,5.6)
  gates=gates[:9];cutg=[];og=[]
  st,H={0:[(4,2.05),(4,2.05),(0,1.75),(1,1.75)],1:[(6,1.9)],2:[(5,2.3),(0,2.2)],3:[(4,2.1),(0,1.9)],4:[(3,2.4),(2,2.4)],5:[(1,2.3)],6:[(6,1.5)],7:[(4,1.95),(0,1.65),(1,1.75),(0,1.5),(4,1.95)]}[k][int(r*97)%{0:4,1:1,2:2,3:2,4:2,5:1,6:1,7:5}[k]];tone=int(r*255)
  if n and 'EON' in n:st,H,tone=1,2.5,90                      # black basalt, a fence and thick planting
  if n and 'World Trade' in n:st,H=6,1.2
  for q,(s,w) in enumerate(gates):
    c=np.array(ring.interpolate(s).coords[0]);u=np.array(ring.interpolate((s-1.2)%L).coords[0]);v=np.array(ring.interpolate((s+1.2)%L).coords[0]);d=(v-u)/(np.hypot(*(v-u))+1e-9);nr=np.array([d[1],-d[0]])
    if p.contains(shapely.Point(*(c+nr*1.5))):nr=-nr          # outward
    if len(BT.query(shapely.Point(*c).buffer(w/2),predicate='intersects')):continue
    cutg.append(shapely.Point(*c).buffer(w/2));og.append((c[0],c[1],math.atan2(nr[0],nr[1]),w,{0:0,7:0,1:1,3:0,5:1}.get(k,2),tone,n if q==0 and n and len(n)<40 else ''))
  keep=ring;sub=list(cutg);bi=BT.query(ring,predicate='dwithin',distance=.8)
  if len(bi):sub.append(shapely.buffer(shapely.union_all(BG[bi]),.8,quad_segs=1))
  for j in RT.query(ring,predicate='dwithin',distance=9):
    e=R[j]
    if G[j].distance(ring)<e['w']/2+.3:sub.append(shapely.buffer(G[j],e['w']/2+.5,quad_segs=2))
  for j in FT.query(ring,predicate='dwithin',distance=1.3):
    if j<a:sub.append(shapely.buffer(fl[j][1][0].exterior,1.3,quad_segs=1))
  keep=shapely.difference(ring,shapely.union_all(sub)) if sub else ring
  ls=shapely.get_parts(shapely.line_merge(keep,directed=True)) if keep.geom_type!='LinearRing' else [shapely.LineString(ring.coords)]
  return [(st|(128 if k==7 else 0),tone,H,shapely.get_coordinates(l)) for l in ls if l.geom_type=='LineString' and l.length>(4 if k==7 else 2.4)],og

KD=['K','B','Y','C','F','R']                                 # planted kerb, black-and-white, yellow-and-black, bare concrete, steel railing on a base, crash barrier
def kinds(E,MD,loc):
  """what each divider is made of, read off 420 street photos (tools/dividers.json) and carried along the road; -1 where the photos show none"""
  import json,os
  D=json.load(open(os.path.join(os.path.dirname(__file__),'dividers.json')));X=loc([d[1] for d in D],[d[0] for d in D]);T=cKDTree(X)
  R=[e for e in E if e['c']<6 and e['y'] is None];RP=np.concatenate([e['p'] for e in R]);RI=np.concatenate([np.full(len(e['p']),i) for i,e in enumerate(R)]);RT=cKDTree(RP);o=[];cnt=defaultdict(float)
  for p,h in MD:
    m=p[len(p)//2];e=R[RI[RT.query(m)[1]]];L=np.hypot(*np.diff(p,axis=0).T).sum();k=None
    d,j=T.query(m,k=12)
    for a,i in zip(d,j):
      if a<140 or (D[i][3]==e['n'] and e['n'] and a<2600):k=D[i][2];break
    r=abs(math.sin(m[0]*.0031+m[1]*.0047+e['n']))
    if k is None:
      if not e['ow']:k='N' if e['c']>1 or r<.7 else 'K'      # an undivided road is undivided
      elif e['c']<=1:k='R' if r<.6 else 'C'
      elif d[0]<700 and D[j[0]][2]!='N':k=D[j[0]][2]
      else:k='C' if r<.28 else 'Ch' if r<.45 else 'K' if r<.72 else 'Bh' if r<.82 else 'Yh' if r<.92 else 'F'
    if k=='N' and e['ow']:k='K' if h.mean()>.8 else 'C'      # two mapped carriageways: something does stand between them
    cnt[k]+=L/1000;o.append(-1 if k=='N' else 10+KD.index(k[0])*2+(len(k)>1))
  print('divider kinds km',{a:round(b) for a,b in cnt.items()},flush=True);return o
