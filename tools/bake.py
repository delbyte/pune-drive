"""Step 2: Overture vectors + rasters -> one small gzipped binary per z16 map tile (~580 m)."""
import sys,base64,math,gzip,struct,json,heapq,os,shutil,zlib,numpy as np,shapely,pyarrow.parquet as pq
from shapely import STRtree
from multiprocessing import Pool
from common import *
import plots,city
from landmarks import MARKS,ADD,MALLS
W,OUT=sys.argv[1],sys.argv[2]
def loc(g): return shapely.transform(g,lambda p:np.c_[(p[:,0]/360*C-OX)*K,(OY-np.log(np.tan(np.pi/4+np.radians(p[:,1])/2))*C/(2*np.pi))*K])
def tbl(n,cols): t=pq.read_table(f'{W}/{n}.parquet',columns=['geometry']+cols); return loc(shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False))),{c:t[c].to_pylist() for c in cols}
DEM=np.load(W+'/dem.npy'); HGT=np.load(W+'/hgt.npy',mmap_mode='r'); NDVI=np.load(W+'/ndvi.npy'); BASE=500. ; CHM=np.load(W+'/chm.npy',mmap_mode='r') if os.path.exists(W+'/chm.npy') else None
from scipy.ndimage import minimum_filter,gaussian_filter
LOW=gaussian_filter(minimum_filter(DEM[::4,::4],27),5)            # valley floor within ~800 m: tells a tekdi from the town around it
def above(x,z):return ground(x,z)-LOW[np.clip(((np.asarray(z)-LZ0)/S*HG/4).astype(int),0,LOW.shape[0]-1),np.clip(((np.asarray(x)-LX0)/S*HG/4).astype(int),0,LOW.shape[1]-1)]
def ground(x,z):
  u=np.clip((np.asarray(x)-LX0)/S*HG,0,NX*HG-1e-6);v=np.clip((np.asarray(z)-LZ0)/S*HG,0,NY*HG-1e-6);i=u.astype(int);j=v.astype(int);a=u-i;b=v-j
  return (DEM[j,i]*(1-a)+DEM[j,i+1]*a)*(1-b)+(DEM[j+1,i]*(1-a)+DEM[j+1,i+1]*a)*b
CL={'motorway':0,'trunk':1,'primary':2,'secondary':3,'tertiary':4,'unclassified':5,'residential':5,'living_street':6,'service':7,'unknown':7,'pedestrian':7,'standard_gauge':8}
WD=[14,13,12,10,8,6,5,4,3.6,9]; WD1=[10.5,10,9,7.5,6.5,5,4.5,4,3.6,9]
def chunk_of(x,z): return int((x-LX0)//S),int((z-LZ0)//S)

def roads():
  g,a=tbl('segment',['class','names','road_flags','rail_flags','connectors','access_restrictions'])
  E=[];deg={};names={}
  for ge,c,nm,rf,lf,con,ac in zip(g,a['class'],a['names'],a['road_flags'],a['rail_flags'],a['connectors'],a['access_restrictions']):
    if c not in CL or ge.geom_type!='LineString':continue
    fl=set(v for f in (rf or [])+(lf or []) for v in (f['values'] or []));cl=CL[c]
    if 'is_tunnel' in fl or 'is_abandoned' in fl or 'is_under_construction' in fl:continue
    ow=0
    for r in ac or []:
      if r['access_type']=='denied' and r['when'] and r['when'].get('heading') and not r['when'].get('mode'):
        ow=1 if r['when']['heading']=='backward' else 2
    P=shapely.get_coordinates(ge); L=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))]
    if L[-1]<1:continue
    br=[(f['between'] or [0,1]) for f in (rf or [])+(lf or []) if 'is_bridge' in (f['values'] or [])]
    cuts={0.,1.}|{min(1.,max(0.,q['at'])) for q in con or []}|{float(t) for b in br for t in b}
    for t in sorted(cuts): pass
    cs=sorted(cuts);full=[cs[0]]
    for t in cs[1:]:
      n=max(1,math.ceil((t-full[-1])*L[-1]/280));t0=full[-1];full+= [t0+(t-t0)*k/n for k in range(1,n+1)]
    n=(nm or {}).get('primary') if nm else None
    if n and n not in names:names[n]=len(names)+1
    for t0,t1 in zip(full,full[1:]):
      if (t1-t0)*L[-1]<.3:continue
      s0,s1=t0*L[-1],t1*L[-1];m=(L>s0+.2)&(L<s1-.2);ss=np.r_[s0,L[m],s1]
      Q=np.c_[np.interp(ss,L,P[:,0]),np.interp(ss,L,P[:,1])];Q=shapely.get_coordinates(shapely.simplify(shapely.linestrings(Q),.25))
      if ow==2:Q=Q[::-1]
      b=any(x0<=(t0+t1)/2<=x1 for x0,x1 in br) or cl==9
      k=[tuple(np.round(q*2).astype(int)) for q in (Q[0],Q[-1])]
      E.append(dict(p=Q,c=cl,w=(WD1 if ow else WD)[cl],ow=int(ow>0),b=b,n=names.get(n,0),k=k,len=s1-s0))
      if cl<8:
        for q in k:deg[q]=deg.get(q,0)+1
  # --- vertical profile: flyovers rise 6.5 m where a bridge crosses another road, river bridges stay level
  G=[shapely.linestrings(e['p']) for e in E];iB=[i for i,e in enumerate(E) if e['b'] and e['c']<9];iR=[i for i,e in enumerate(E) if not e['b'] and e['c']<9]
  T=STRtree([G[i] for i in iR]);par=list(range(len(E)))
  def find(i):
    while par[i]!=i:par[i]=par[par[i]];i=par[i]
    return i
  nb={}
  for i in iB:
    for q in E[i]['k']:nb.setdefault(q,[]).append(i)
  for l in nb.values():
    for i in l[1:]:par[find(i)]=find(l[0])
  comp={}
  for i in iB:comp.setdefault(find(i),[]).append(i)
  adj={}
  for i,e in enumerate(E):
    if e['c']<8:
      a_,b_=e['k'];adj.setdefault(a_,[]).append((b_,e['len'],i));adj.setdefault(b_,[]).append((a_,e['len'],i))
  off={};gnode={}
  def gy(q):return float(ground(q[0]/2,q[1]/2))
  pq_=[]
  for c,l in comp.items():
    fly=False
    for i in l:
      for j in T.query(G[i],predicate='crosses'):
        fly=True
    ns={q for i in l for q in E[i]['k']};s=set(l);bd=[q for q in ns if any(k not in s for _,_,k in adj.get(q,[]))] or list(ns)[:1]
    D={}
    for b0 in bd[:12]:
      d={b0:0};h=[(0,b0)]
      while h:
        x,q=heapq.heappop(h)
        if x>d[q]:continue
        for r,le,k in adj.get(q,[]):
          if k in s and x+le<d.get(r,1e9):d[r]=x+le;heapq.heappush(h,(d[r],r))
      D[b0]=d
    tot=sum(E[i]['len'] for i in l);H=6.5 if fly else 0.;longb=tot>260
    for q in ns:
      w=[(1/(D[b0].get(q,1e9)+1)**1.0,gy(b0),D[b0].get(q,1e9)) for b0 in D];sw=sum(x for x,_,_ in w)
      base=sum(x*y for x,y,_ in w)/sw;dm=min(x for _,_,x in w)
      gnode[q]=max(base,gy(q)); o=min(H,dm*.075) if longb else H
      off[q]=max(off.get(q,0),o)
  for q,o in off.items():
    if o>0:heapq.heappush(pq_,(-o,q))
  while pq_:
    o,q=heapq.heappop(pq_);o=-o
    if o<off.get(q,0)-1e-6:continue
    for r,le,k in adj.get(q,[]):
      if E[k]['b']:continue
      v=o-le*(.085 if E[k]['c']<5 else .14)
      if v>.15 and v>off.get(r,0):off[r]=v;heapq.heappush(pq_,(-v,r))
  for i,e in enumerate(E):
    a_,b_=e['k'];p=e['p'];e['y']=None
    if e['c']==9:
      e['p']=p=seg(p,12);e['y']=ground(*p.T)+10.5;continue
    o0,o1=off.get(a_,0),off.get(b_,0)
    if e['b'] or o0>0 or o1>0:
      e['p']=p=seg(p,8);t=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];L_=t[-1];t=t/L_
      if e['b']:
        g0,g1=gnode.get(a_,gy(a_)),gnode.get(b_,gy(b_));y=g0+(g1-g0)*t+o0+(o1-o0)*t
        if e['len']>40: y+=np.sin(np.pi*t)*min(.8,e['len']*.004)
        y=np.maximum(y,ground(*p.T))
      else:
        sl=.085 if e['c']<5 else .14; y=ground(*p.T)+np.maximum(np.maximum(o0-t*L_*sl,o1-(1-t)*L_*sl),0)
      e['y']=y
  for e in E:e['j']=[int(deg.get(q,0)>2) for q in e['k']];del e['k']
  return E,[n for n,_ in sorted(names.items(),key=lambda t:t[1])]
def seg(p,d):
  L=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];n=max(1,math.ceil(L[-1]/d));s=np.unique(np.r_[np.linspace(0,L[-1],n+1),L]);s=s[np.r_[True,np.diff(s)>.4]];s[-1]=L[-1]
  return np.c_[np.interp(s,L,p[:,0]),np.interp(s,L,p[:,1])]

def rnd(*k): return (zlib.crc32(repr(k).encode())&0xffffff)/0xffffff
# Height estimates checked against 3,038 Pune buildings with a mapped floor count: raw estimate -> height of the roof slab
def slab(e): return float(np.interp(e,[0,2.5,5.5,8,11.8,21.5,30.9,46,76,120],[0,2.8,6,9,13.5,21,30,48,84,131]))
def tagged(h,fl,e): # (height in m, floors) from map tags; tags typed in feet, or floors typed as metres, are common here
  R=slab(e) if e>2 else 0;ok=lambda v:not R or .6<=v/R<=1.7
  if fl and (fl>45 or (R>=7.5 and fl==1) or (R>9 and R>fl*9)):fl=None
  if fl:return (h,None) if h and 2.4<=h/fl<=5.5 else (None,fl)
  if h:
    if h<130 and ok(h):return h,None
    if R and h<=40 and ok(h*3):return None,round(h)
    if R and ok(h*.305):return h*.305,None
  return None,None
def job(a):
  cx,cz,B,R,PL,WT,TR,MD,WL,GA,CR,AR,PA,ST,GR=a; x0,z0=LX0+cx*S,LZ0+cz*S; from rasterio.features import rasterize; from rasterio.transform import from_origin; from scipy import ndimage
  buf=bytearray(); q=lambda v:int(np.clip(round(v*10),-32768,32767)); lines=[(shapely.linestrings(e['p']),e) for e in R if e['c']<9]
  drv=[(l,e) for l,e in lines if e['y'] is None or e['c']<8]
  cor=[shapely.buffer(l,e['w']/2+(.8 if e['c']<5 else .2),cap_style='flat',quad_segs=2) for l,e in drv]; ct=STRtree(cor) if cor else None
  bs=[]
  for g,h,fl,cls,mk,sd,us in B:
    g=shapely.simplify(shapely.make_valid(g),.45)
    if ct is not None:
      ii=ct.query(g,predicate='intersects')
      if len(ii):g=shapely.difference(g,shapely.union_all([cor[i] for i in ii]))
    if g.geom_type!='Polygon':
      ps=[p for p in getattr(g,'geoms',[]) if p.geom_type=='Polygon']
      if not ps:continue
      g=max(ps,key=lambda p:p.area)
    if g.area<9:continue
    g=shapely.simplify(shapely.Polygon(g.exterior),.35)
    if g.is_empty or not g.is_valid or len(g.exterior.coords)>250:continue
    bs.append((shapely.orient_polygons(g),h,fl,cls,mk,sd,us))
  n=290; T=from_origin(0,0,1,1)
  occ=np.zeros((n,n),'u1')
  if bs:
    lab=rasterize([(shapely.transform(b[0],lambda p:(p-[x0,z0])/2),i+1) for i,b in enumerate(bs)],(n,n),transform=rasterio_id(),all_touched=True,dtype='int32')
    hh=np.asarray(HGT[cz*n:(cz+1)*n,cx*n:(cx+1)*n]).astype('f4')/2; occ=(lab>0).astype('u1'); idx=np.arange(1,len(bs)+1)
    m=lab>0; o=np.argsort(lab[m],kind='stable');la=lab[m][o];va=hh[m][o];st=np.searchsorted(la,idx);en=np.searchsorted(la,idx,'right')
  out=[]
  for i,(g,h,fl,cls,mk,(sd,wc_,gl_),(use,shop,tn)) in enumerate(bs):
    A=g.area;r=rnd(round(g.centroid.x),round(g.centroid.y));v=va[st[i]:en[i]];v=v[v>1.5]
    e=float(np.percentile(v,75)) if len(v) else 0
    h,fl=tagged(h,fl,e)
    if mk:H=mk[0]
    elif h:H=h
    elif fl:H=fl*3.+.9
    elif e>2:H=slab(e)+.9
    else:H=3.2+(r*1.5 if A<60 else r*6)
    H=max(2.8,min(H,130)); el=math.sqrt(A)
    if A<25:H=min(H,4)
    if cls in('fort','castle') and A>3000:out.append((1e9,g,9.,8,0));continue
    if use==12:out.append((H*A**.5,g,max(4.6,min(H,6.2)),12,tn));continue
    if use in(13,14,15):H=min(H,9 if use>13 else 6.5);out.append((H*A**.5+50,g,H,use,tn));continue
    if cls in('industrial','warehouse','shed','hangar') or (A>1500 and H<11):s=4
    elif H>11 and (cls in('commercial','office','retail','hospital') or use==2 and A>260 or use==0 and A>1100 and r>.8):s=3
    elif H>30:s=2
    elif H>9.5:s=1
    elif A<45 and H<5:s=5
    else:s=0
    if s in(0,1,2,3):p=.9 if s else .5;f_=3.6 if s==3 and not fl else 3.;H=(fl or max(1,round((H-p)/f_)))*f_+p
    if mk and mk[1]==11:out.append((1e8,g,H,11,0));continue
    if mk and mk[1] is not None:out.append((H*A**.5,g,H,9,mk[1]));continue
    sh=32 if shop else 0
    if s==3 and (gl_>0 or gl_<0 and r<.45):s=9                                # most offices get one of the glass fronts instead of the same tile
    if s==2 and H>52 and r<.24 and abs(cx-28)>9:s=9;out.append((H*A**.5,g,H,9,8));continue   # some new towers are all glass
    out.append((H*A**.5,g,H,s|sh,int(r*997)%5+3 if s==9 else wc_))
  out.sort(key=lambda t:-t[0]); T_=STRtree([o[1] for o in out]) if out else None
  P=[(shapely.get_coordinates(o[1].exterior)[:-1]) for o in out]
  # y0: lowest ground under footprint
  buf+=struct.pack('<H',len(out))
  for (_,g,H,s,c),p in zip(out,P):
    y=ground(p[:,0],p[:,1]); buf+=struct.pack('<BBBBHH',len(p),s,c,min(255,int((y.max()-y.min())*10)),int(H*10),int((y.min()-BASE)*10)); buf+=np.clip(np.round((p-[x0,z0])*10),-32768,32767).astype('<i2').tobytes()
  buf+=struct.pack('<H',len(R))
  for e in R:
    p=e['p'][:255];f=e['ow']|(e['b']<<1)|(e['j'][0]<<2)|(e['j'][1]<<3)|((e['y'] is not None)<<4); buf+=struct.pack('<BBBBH',e['c'],int(e['w']*10),f,len(p),e['n']); buf+=np.clip(np.round((p-[x0,z0])*10),-32768,32767).astype('<i2').tobytes()
    if e['y'] is not None:buf+=np.clip(np.round((e['y'][:255]-BASE)*10),0,65535).astype('<u2').tobytes()
  # water
  buf+=struct.pack('<H',len(WT))
  for p in WT: buf+=struct.pack('<H',len(p))+np.clip(np.round((p-[x0,z0])*10),-32768,32767).astype('<i2').tobytes()
  # trees: real vegetation from Sentinel NDVI, never on roads / roofs / water
  gl_=[(shapely.linestrings(p),{'w':w}) for _,w,p in GR if len(p)>1]
  if lines or gl_:                                           # a road counts whichever tile it is filed under
    rr=rasterize([(shapely.transform(shapely.buffer(l,e['w']/2+1.2),lambda p:(p-[x0,z0])/2),1) for l,e in lines+gl_],(n,n),transform=rasterio_id(),all_touched=True,dtype='u1');occ|=rr
  if WT: occ|=rasterize([(shapely.Polygon((p-[x0,z0])/2),1) for p in WT],(n,n),transform=rasterio_id(),all_touched=True,dtype='u1')
  hard=[(shapely.transform(g,lambda p:(p-[x0,z0])/2),1) for t,_,g,_ in AR if t in(3,4,5,6,8,10,12)]
  if hard:occ|=rasterize(hard,(n,n),transform=rasterio_id(),dtype='u1')
  rg=np.random.default_rng(cx*1000+cz); nd=NDVI[cz*58:(cz+1)*58,cx*58:(cx+1)*58]
  # trees stand where the 1 m canopy map sees a crown, as tall and as wide as it is; the species follows from its shape and its place (PMC tree census + hill flora)
  def near(l,p,r):
    if l is None or not len(p):return np.full(len(p),1e3)
    i,d=l.query_nearest(shapely.points(p),max_distance=r,return_distance=True,all_matches=False);o=np.full(len(p),1e3);o[i[0]]=d;return o
  big=[l for l,e in lines if e['c']<5];sml=[l for l,e in lines if 5<=e['c']<8];T1=STRtree(big) if big else None;T2=STRtree(sml) if sml else None;T3=STRtree([shapely.Polygon(p) for p in WT]) if WT else None
  Q=np.asarray(CR,'f8').reshape(-1,4)-[x0,z0,0,0];Q[:,2]=Q[:,2]*1.18+.8;Q[:,3]*=1.12   # the canopy map reads crowns low and lean; matched against street photos
  SP=np.full(len(Q),-1)
  if len(TR):                                                # mapped trees keep their mapped species, and take their size from the crown above them
    M=np.array([(x-x0,z-z0) for x,z,_ in TR]);K_=np.array([k for _,_,k in TR]);sz=np.c_[rg.uniform(5,10,len(M)),rg.uniform(5,9,len(M))];gone=np.zeros(len(Q),bool)
    if len(Q):
      from scipy.spatial import cKDTree;d,i=cKDTree(Q[:,:2]).query(M);ok=d<5;sz[ok]=Q[i[ok],2:];gone[i[ok]]=True
    Q=np.r_[np.c_[M,sz],Q[~gone]];SP=np.r_[K_,np.full((~gone).sum(),-1)]
  # where the canopy map has a hole (cloud, seam) but the satellite still sees dense green, fill in; dry hillsides get their scrub
  cn=np.zeros((58,58));k=(Q[:,:2]/S*58).astype(int).clip(0,57);np.add.at(cn,(k[:,1],k[:,0]),1);cn=ndimage.uniform_filter(cn,3)*9
  gz,gx=np.mgrid[0:58,0:58];hl=above(x0+(gx+.5)*S/58,z0+(gz+.5)*S/58)>42
  for pr,scr in((np.where((nd>.46)&(cn<1),.34,0),False),(np.where(hl&(nd>.24),np.clip((nd-.2)*2,0,.4),np.where((nd>.3)&(cn<3),.05,0)),True)):
    j,i=np.nonzero(rg.random(pr.shape)<pr);m=len(i)
    if m:Q=np.r_[Q,np.c_[(i+rg.random(m))*S/58,(j+rg.random(m))*S/58,rg.uniform(4,9,m),rg.uniform(4,9,m)]];SP=np.r_[SP,np.full(m,9 if scr else -1)]
  ok=(Q[:,:2]>=0).all(1)&(Q[:,:2]<S-.01).all(1);Q=Q[ok];SP=SP[ok]
  if len(Q):                                                 # a crown may hang over a road or a roof, its trunk may not stand there
    ds,ix=ndimage.distance_transform_edt(occ,return_indices=True);c=np.minimum((Q[:,:2]/2).astype(int),n-1);d=ds[c[:,1],c[:,0]]*2;inr=occ[c[:,1],c[:,0]]>0;lb=lab[c[:,1],c[:,0]]>0 if bs else np.zeros(len(Q),bool)
    mv=inr&(d<np.where(lb,4.5,7.5));t=ix[:,c[:,1],c[:,0]].T[:,::-1]*2+.4+rg.random((len(Q),2))*1.2;Q[mv,:2]=t[mv];ok=~inr|mv;Q=Q[ok];SP=SP[ok]
    ok=(Q[:,:2]>=0).all(1)&(Q[:,:2]<S-.01).all(1);Q=Q[ok];SP=SP[ok]
    o=np.argsort(np.where(SP>8,99,-Q[:,2]),kind='stable');Q=Q[o];SP=SP[o];g_=set();kp=[]
    for i,(x,z) in enumerate(Q[:,:2]):
      k=(int(x/2.6),int(z/2.6))
      if k in g_:continue
      g_.add(k);kp.append(i)
    Q=Q[kp][:1500];SP=SP[kp][:1500]
    if CHM is not None:                                      # whatever canopy the crowns so far leave bare gets trees of its own, so shade falls where it does in life
      ii=np.minimum((np.arange(n)*2+1)/S*512,511).astype(int);cz_=np.asarray(CHM[cz*512:(cz+1)*512,cx*512:(cx+1)*512])
      if cz_.shape==(512,512):
        cz_=cz_[ii][:,ii]/4.;cov=np.zeros((n,n),bool);yy,xx=np.mgrid[-7:8,-7:8];rr_=xx*xx+yy*yy
        def disc(x,z,r):
          j,i=int(z/2),int(x/2);a,b,c_,d_=max(0,j-7),min(n,j+8),max(0,i-7),min(n,i+8);cov[a:b,c_:d_]|=rr_[a-j+7:b-j+7,c_-i+7:d_-i+7]<=(r/2)**2
        for x,z,_,w in Q:disc(x,z,min(14,w/2+.6))
        jj,ii_=np.nonzero((cz_>3.2)&~cov);ad=[];tk=set()
        for q_ in rg.permutation(len(jj)):
          j,i=jj[q_],ii_[q_]
          if cov[j,i] or len(ad)>900:continue
          H_=float(cz_[j,i])*1.12+.8;w=min(11,3.2+H_*.42);disc(i*2+1,j*2+1,w*.42)
          a,b=(ix[:,j,i]) if occ[j,i] else (j,i)
          if occ[j,i] and ds[j,i]*2>8 or (a//2,b//2) in tk:continue
          tk.add((a//2,b//2));ad.append((b*2+.4+rg.random()*1.2,a*2+.4+rg.random()*1.2,H_,w))
        if ad:ad=np.array(ad);ad=ad[(ad[:,:2]<S-.01).all(1)];Q=np.r_[Q,ad];SP=np.r_[SP,np.full(len(ad),-1)]
    o=np.argsort(rg.random(len(Q))-Q[:,2]*.03);Q=Q[o];SP=SP[o]
    W_=Q[:,:2]+[x0,z0];dA,dB,dW=near(T1,W_,12),near(T2,W_,30),near(T3,W_,70)
    gr=np.hypot(ground(W_[:,0]+20,W_[:,1])-ground(W_[:,0]-20,W_[:,1]),ground(W_[:,0],W_[:,1]+20)-ground(W_[:,0],W_[:,1]-20))/40;city_=np.hypot(W_[:,0]+800,W_[:,1]-300);up=above(W_[:,0],W_[:,1])
    #          rain/gulmohar pelto/neem mango banyan almond glirici ashoka coco royal scrub bougain
    MIX={'hill':[.04,.07,.03,.01,.12,.72,0,0,0,0,0],'river':[.12,.12,.06,.06,.18,.42,0,.03,0,0,0],'avenue':[.34,.27,.08,.12,.10,.02,.05,0,.02,0,0],'lane':[.10,.19,.17,.04,.16,.08,.14,.10,.02,0,0],'open':[.12,.18,.16,.06,.15,.25,.03,.05,0,0,0]}
    ml=[shapely.linestrings(e['p']) for e in R if e['c']==9];dM=near(STRtree(ml) if ml else None,W_,16);u_=dM<5.5+Q[:,3]*.35;Q[u_,2]=np.minimum(Q[u_,2],6.5);Q[u_,3]=np.minimum(Q[u_,3],np.maximum(5,(dM[u_]-4)*2))   # nothing grows up through the metro deck
    WR=np.array([1.9,1.35,1.5,1.5,.95,.95,.38,.55,.5]);HM=np.array([12.5,12,8.5,13,12,6,10,11,12]);st=np.ones(len(Q))
    for i in range(len(Q)):
      H_,D_=Q[i,2:]
      if SP[i]<0:
        k='hill' if (gr[i]>.12 or up[i]>42) and dA[i]>11 else 'avenue' if dA[i]<11 else 'river' if dW[i]<60 else 'lane' if dB[i]<9 or city_[i]<9000 and dB[i]<30 else 'open'
        w=np.array(MIX[k][:9])*np.exp(-(np.log(D_/H_/WR)/.55)**2-(np.log(H_/HM)/.7)**2)+1e-9
        if H_>13:w[6]=0                                      # false ashoka is a slim roadside tree, never a giant cone
        SP[i]=int(np.searchsorted(np.cumsum(w)/w.sum(),rg.random()))
      if SP[i]==6:Q[i,2]=min(H_,13);H_=Q[i,2];st[i]=np.clip(D_/H_/.38,.7,1.25)
      elif SP[i]<9:st[i]=D_/H_/WR[SP[i]]
  buf+=struct.pack('<H',len(Q))
  for (x,z,H_,_),k,w in zip(Q,SP,st if len(Q) else []):buf+=struct.pack('<HHH',int(x*10),int(z*10),int(min(k,11))|(int(np.clip(round((H_-2)/.4),0,63))<<4)|(int(np.clip(round((w-.6)/.06),0,15))<<10))
  tr=Q
  # shop signs: real places snapped to the nearest road-facing wall
  sg=[]
  if out and drv:
    rt=STRtree([l for l,_ in drv])
    for x,z,nm in PL:
      pt=shapely.Point(x,z);bi=T_.query_nearest(pt,max_distance=14)
      if not len(bi):continue
      b=out[bi[0]];p=P[bi[0]];best=None
      if b[2]<3:continue
      for k in range(len(p)):
        u,v=p[k],p[(k+1)%len(p)];d=v-u;L=np.hypot(*d)
        if L<2.6:continue
        nrm=np.array([d[1],-d[0]])/L;mid=(u+v)/2
        if b[1].contains(shapely.Point(*(mid+nrm*.3))):nrm=-nrm
        ri=rt.query_nearest(shapely.Point(*mid),max_distance=22)
        if not len(ri):continue
        l=drv[ri[0]][0];c_=np.array(l.interpolate(l.project(shapely.Point(*mid))).coords[0]);w=c_-mid;D=np.hypot(*w)
        if D<.1 or (w@nrm)/D<.6:continue
        sc=D+shapely.distance(shapely.linestrings([u,v]),pt)
        if best is None or sc<best[0]:best=(sc,u,d,L,nrm)
      if best is None:continue
      _,u,d,L,nrm=best;w=min(L*.92,3.2+len(nm)*.16,7);t=np.clip(((np.array([x,z])-u)@d)/L/L,w/2/L,1-w/2/L);c=u+d*t+nrm*.12
      if any((s[0]-c[0])**2+(s[1]-c[1])**2<((s[3]+w)/2)**2 for s in sg):continue
      sg.append((c[0],c[1],math.atan2(nrm[0],nrm[1]),w,nm))
  buf+=struct.pack('<H',len(sg))
  for x,z,a_,w,nm in sg:
    b=nm.encode()[:60].decode('utf8','ignore').encode();buf+=struct.pack('<hhhBB',q(x-x0),q(z-z0),int(a_*10000),int(w*20),len(b))+b
  I2=lambda p:np.clip(np.round((np.asarray(p)-[x0,z0])*10),-32768,32767).astype('<i2').tobytes()
  buf+=struct.pack('<H',len(MD))
  for t,p,h in MD:
    buf+=struct.pack('<BB',t,len(p))+I2(p)
    if t!=1:buf+=np.round(h*20).astype('u1').tobytes()
  buf+=struct.pack('<H',len(WL))
  for st,tn,h,p in WL:buf+=struct.pack('<BBBB',st,tn,int(h*20),len(p))+I2(p)
  buf+=struct.pack('<H',len(GA))
  for x,z,an,w,t,tn,nm in GA:b=nm.encode()[:60].decode('utf8','ignore').encode();buf+=struct.pack('<hhhBBBB',q(x-x0),q(z-z0),int(an*10000),int(w*20),t,tn,len(b))+b
  buf+=struct.pack('<H',len(AR))
  for t,tn,g,(ax,az,an,hl_,hw_) in AR:
    p=shapely.get_coordinates(shapely.orient_polygons(g).exterior)[:-1];buf+=struct.pack('<BBHhhhHH',t,tn,len(p),q(ax-x0),q(az-z0),int(an*10000),int(hl_*10),int(hw_*10))+I2(p)
  buf+=struct.pack('<H',len(PA))
  for t,w,p in PA:buf+=struct.pack('<BBB',t,int(w*10),len(p))+I2(p)
  buf+=struct.pack('<B',len(ST))
  for x,z,an,y,li,ki,hw_,nm in ST:b=nm.encode()[:60].decode('utf8','ignore').encode();buf+=struct.pack('<hhhHBBBB',q(x-x0),q(z-z0),int(an*10000),int(max(0,y-BASE)*10),li,ki,int(hw_*10),len(b))+b
  buf+=struct.pack('<H',len(GR))
  for c_,w,p in GR:buf+=struct.pack('<BBB',c_,int(w*10),len(p))+I2(p)
  d=gzip.compress(bytes(buf),9,mtime=0);open(f'{OUT}/c/{cx}_{cz}.bin','wb').write(d);
  far=[]
  for _,g,H,st_,c in out:
    st_&=31
    if H<12 or st_ in(8,11) or st_>11 or g.area<90:continue
    r_=shapely.get_coordinates(shapely.oriented_envelope(g).exterior);a_=r_[1]-r_[0];b_=r_[2]-r_[1];m_=r_[:4].mean(0)
    st_={9:3}.get(st_,st_);far.append((H,m_[0],m_[1],np.hypot(*a_),np.hypot(*b_),math.atan2(a_[1],a_[0]),float(ground(*m_)),c,st_))
  return len(d),len(out),len(tr),len(sg),far

WGAIN=.62;PAL=np.zeros((256,3),'u1')
def wallmap(CT,SD):
  """palette index of every building: what the photos show, else what the same society or the nearest photographed neighbours wear"""
  from scipy.spatial import cKDTree;from scipy.cluster.vq import kmeans2
  F=np.load(W+'/walls.npy') if os.path.exists(W+'/walls.npy') else np.zeros((0,7));n=len(CT);rg=np.random.default_rng(5);O=F[:,1:4]/255.
  O=np.where(O<=.04045,O/12.92,((O+.055)/1.055)**2.4)*WGAIN;O=np.clip(O,.02,.82);km,l=kmeans2(np.sqrt(O),256,minit='++',seed=3,iter=12);PAL[:]=np.round(np.clip(km,0,1)**2*255).astype('u1')
  ix=F[:,0].astype(int);T=cKDTree(CT[ix]);k=T.query(CT,k=9)[1];o=l[k[np.arange(n),rg.integers(0,9,n)]];o[ix]=l
  sd=np.asarray(SD);u=np.setdiff1d(np.nonzero(sd>=0)[0],ix);d,k=T.query(CT[u],k=24,distance_upper_bound=170)
  k=np.where(np.isfinite(d),k,0);same=np.isfinite(d)&(sd[ix[k]]==sd[u][:,None]);h=same.any(1);o[u[h]]=l[k[np.arange(len(u)),same.argmax(1)]][h]   # one society, one paint
  gl=np.full(n,-1);gl[ix]=(F[:,6]>5)|(F[:,1:4].mean(1)<72)&(F[:,6]>-8)
  print('walls seen',len(ix),'palette',PAL[:4].tolist(),flush=True);return o,gl
def rasterio_id():
  from rasterio.transform import Affine;return Affine(1,0,0,0,1,0)

if __name__=='__main__':
  only=eval(sys.argv[3]) if len(sys.argv)>3 else None
  E,names=roads()
  g,a=tbl('segment',['class','subclass','names','rail_flags','road_surface']);nm_=lambda n:(n or {}).get('primary') or ''
  gi,ai=tbl('infrastructure',['class','source_tags','names'])
  MV,MS,DP=city.metro([(G,nm_(n),f) for G,c,n,f in zip(g,a['class'],a['names'],a['rail_flags']) if c=='subway' and G.geom_type=='LineString'],[(G.centroid.x,G.centroid.y,nm_(n)) for G,c,n in zip(gi,ai['class'],ai['names']) if c=='subway_station' and n],ground)
  print('metro km',[(v['line'],round(np.hypot(*np.diff(v['p'],axis=0).T).sum()/1000,1)) for v in MV],'stations',len(MS),'underground',sum(s_[5]==2 for s_ in MS),'depot tracks',len(DP),flush=True)
  for v in MV:
    for i in range(0,len(v['p'])-1,20):k=slice(i,i+21);E.append(dict(p=v['p'][k],c=9,w=float(v['w'][k].mean()*2),ow=0,b=True,n=0,y=v['y'][k],j=[0,0],len=240.))
  for p in DP:
    for i in range(0,len(p)-1,60):E.append(dict(p=p[i:i+61],c=8,w=3.6,ow=0,b=False,n=0,y=None,j=[0,0],len=1.))
  print('edges',len(E),'elevated',sum(e['y'] is not None for e in E),flush=True)
  shutil.rmtree(OUT+'/c',ignore_errors=True);os.makedirs(OUT+'/c')
  CH={}
  def put(x,z,i,v):
    c=chunk_of(x,z)
    if 0<=c[0]<NX and 0<=c[1]<NY:CH.setdefault(c,tuple([] for _ in range(13)))[i].append(v)
  for e in E:m=e['p'][len(e['p'])//2] if len(e['p'])>2 else e['p'].mean(0);put(*m,1,e)
  g,a=tbl('building',['height','num_floors','class','is_underground','names'])
  a['class']=['fort' if n and n.get('primary')=='Shaniwar Wada' else c for n,c in zip(a['names'],a['class'])]
  P=[[x,h,f,c,None,-1] for G,h,f,c,u in zip(g,a['height'],a['num_floors'],a['class'],a['is_underground']) if not u for x in (G.geoms if G.geom_type=='MultiPolygon' else [G])]
  ll=lambda a,b:(a/2**26*360-180,math.degrees(math.atan(math.sinh(math.pi*(1-2*b/2**26)))))
  nw=[[loc(np.array([shapely.Polygon([ll(X+a,Y+b) for a,b in q])]))[0],None,None,'warehouse' if k=='shed' else 'apartments' if k is None else None,(H,None if k=='shed' else k),-1] for X,Y,L in ADD for H,k,q in L]
  st=STRtree([p[0] for p in P]);gone=set()
  for w in nw:
    for i in st.query(w[0],predicate='intersects'):
      a_=shapely.intersection(w[0],P[i][0]).area
      if a_>.35*P[i][0].area:gone.add(i)
      elif a_>1:w[0]=max(shapely.get_parts(shapely.difference(w[0],P[i][0])),key=lambda g:g.area)
  P=[p for i,p in enumerate(P) if i not in gone]+nw;print('traced in',len(nw),'replacing fragments',len(gone),flush=True)
  for lo,la,H,k in MARKS:
    if k==11:                                                # 64 x 17 m, lying as the satellite shows it
      m=shapely.get_coordinates(loc(np.array([shapely.Point(lo,la)])))[0];u=np.array([-.482,.876]);v=np.array([.876,.482]);cp=shapely.Polygon([m+u*a*32+v*b*8.5 for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]);P=[p for p in P if not p[0].intersects(cp)]+[[cp,None,None,None,(H,11),-1]]
  BG=np.array([p[0] for p in P],object);CT=shapely.get_coordinates(shapely.centroid(BG));bt=STRtree(BG)
  for lo,la,H,k in MARKS:
    if k==11:continue
    j=bt.query_nearest(loc(np.array([shapely.Point(lo,la)]))[0],all_matches=False);P[j[0]][4]=(H,k)
  ii=lambda d:tuple(np.clip(((CT[:,a]+d[a]-o)/2).astype(int),0,m-1) for a,o,m in((1,LZ0,NY*290),(0,LX0,NX*290)))
  BH=np.max([HGT[ii(d)] for d in((0,0),(4,4),(-4,4),(4,-4),(-4,-4))],axis=0)/2.
  for i,p in enumerate(P):h,fl=tagged(p[1],p[2],BH[i]);BH[i]=p[4][0] if p[4] else h or (fl or 0)*3. or slab(BH[i])
  g,a=tbl('land_use',['class','names']);LU=[(G,c,(n or {}).get('primary')) for G_,c,n in zip(g,a['class'],a['names']) if 'Polygon' in G_.geom_type for G in shapely.get_parts(G_)]
  g,a=tbl('infrastructure',['class']);GT=np.array([G for G,c in zip(g,a['class']) if c in('gate','lift_gate') and G.geom_type=='Point'],object)
  WL,GA,SD=plots.compounds(E,LU,GT,BG,BH);MD,IS=plots.medians(E);km=lambda l:round(sum(np.hypot(*np.diff(p,axis=0).T).sum() for p in l)/1000);print('walls km',km([w[3] for w in WL]),'gates',len(GA),'dividers km',km([m[0] for m in MD]),'roundabouts',len(IS),flush=True)
  g,a=tbl('place',['names','confidence','basic_category'])
  US=city.uses(BG,BH,[p[3] for p in P],[(G.x,G.y,b,nm_(n),c or 0) for G,b,n,c in zip(g,a['basic_category'],a['names'],a['confidence'])],LU);print('uses',{int(k):int((US[0]==k).sum()) for k in np.unique(US[0])},'shops',int(US[1].sum()),'fuel',US[3],flush=True)
  AR_=shapely.area(BG);nm=0
  for lo,la,k in MALLS:
    for i in bt.query(shapely.buffer(loc(np.array([shapely.Point(lo,la)]))[0],90)):
      if AR_[i]>1500 and not P[i][4]:P[i][4]=(max(BH[i],14.),k);BH[i]=max(BH[i],14.);nm+=1
  for G,b,c in zip(g,a['basic_category'],a['confidence']):                # every mapped mall is a clad box with posters, never a block of flats
    if (b=='shopping_mall' and (c or 0)>.55 or b in('department_store','movie_theater') and (c or 0)>.8):
      j=[i for i in bt.query(shapely.buffer(G,22)) if AR_[i]>(1400 if b=='shopping_mall' else 2200) and not P[i][4]]
      if j:i=max(j,key=lambda i:AR_[i]);BH[i]=max(BH[i],10.);P[i][4]=(BH[i],(12,13,15,16,18,17,14)[int(AR_[i])%7]);nm+=1
  print('malls',nm,flush=True)
  if os.environ.get('DUMP'):import pickle;pickle.dump((shapely.to_wkb(BG),BH,CT,np.asarray(SD)),open(W+'/bld.pkl','wb'));sys.exit()
  WC,GL=wallmap(CT,SD)
  # metro stations and flyovers are also mapped as buildings, right across the road below: where road fills over a fifth of a footprint, nothing stands there
  rd=[e for e in E if e['c']<6 and e['y'] is None and len(e['p'])>1];rl=np.array([shapely.LineString(e['p']) for e in rd],object);i_,j_=bt.query(rl,predicate='intersects');cv=np.zeros(len(P))
  np.add.at(cv,j_,shapely.length(shapely.intersection(rl[i_],shapely.buffer(BG[j_],-.5)))*np.array([e['w'] for e in rd])[i_]);OR={int(i) for i in np.nonzero(cv>np.maximum(.2*AR_,20))[0] if not P[i][4]};print('footprints that are really road',len(OR),flush=True)
  for i,(p,c,s_) in enumerate(zip(P,CT,SD)):p[5]=(int(s_),int(WC[i]),int(GL[i]));i in OR or put(*c,0,p+[(0 if p[4] else int(US[0][i]),bool(US[1][i]),int(US[2][i]))])
  def split(p):                                              # cut a line where it leaves its tile
    p=np.asarray(p);v=np.diff(p,axis=0);k=[chunk_of(*(a+d/2)) for a,d in zip(p,v)];i=0
    while i<len(k):
      j=i
      while j+1<len(k) and k[j+1]==k[i] and j-i<240:j+=1
      yield k[i],i,j+2;i=j+1
  def dense(p,d):return shapely.get_coordinates(shapely.segmentize(shapely.linestrings(p),d))
  def at(c,i,v):
    if 0<=c[0]<NX and 0<=c[1]<NY:CH.setdefault(c,tuple([] for _ in range(13)))[i].append(v)
  DK=plots.kinds(E,MD,lambda lo,la:shapely.get_coordinates(loc(shapely.points(lo,la))))
  for (p,h),dk in zip(MD,DK):
    if dk<0:continue
    for c,i,j in split(p):at(c,5,(dk,p[i:j],h[i:j]))
  for e in E:                                                # a road that reaches into the next tile is told to that tile too, so nothing is built on it
    if e['c']>8 or e['y'] is not None:continue
    p=e['p'];home=chunk_of(*(p[len(p)//2] if len(p)>2 else p.mean(0)));q=dense(p,40);r=e['w']/2+6;cs={chunk_of(x+a,z+b) for x,z in q for a in(-r,r) for b in(-r,r)}-{home}
    for c in cs:
      x0,z0=LX0+c[0]*S,LZ0+c[1]*S;m=(q[:,0]>x0-45)&(q[:,0]<x0+S+45)&(q[:,1]>z0-45)&(q[:,1]<z0+S+45);i=np.nonzero(m)[0]
      if len(i):at(c,12,(e['c'],e['w'],q[max(0,i[0]-1):i[-1]+2][:250]))
  for p in IS:at(chunk_of(*p.mean(0)),5,(1,p[:255],None))
  for st,tn,h,p in WL:
    p=dense(p,40)
    for c,i,j in split(p):at(c,6,(st,tn,h,p[i:j]))
  for g_ in GA:at(chunk_of(g_[0],g_[1]),7,g_)
  g,a=tbl('place',['names','confidence'])
  for G,n,c in zip(g,a['names'],a['confidence']):
    if c and c>.55 and n and n.get('primary') and 2<len(n['primary'])<34:put(G.x,G.y,2,(G.x,G.y,n['primary']))
  g,a=tbl('water',['class'])
  boxes=[(i,j,shapely.box(LX0+i*S,LZ0+j*S,LX0+(i+1)*S,LZ0+(j+1)*S)) for i in range(NX) for j in range(NY)]
  ps=[shapely.make_valid(G) for G,c in zip(g,a['class']) if 'Polygon' in G.geom_type and c not in('swimming_pool',) and G.area>150];wt=STRtree(ps)
  for i,j,b in boxes:
    for k in wt.query(b,predicate='intersects'):
      r=shapely.intersection(ps[k],b)
      for q_ in getattr(r,'geoms',[r]):
        if q_.geom_type=='Polygon' and q_.area>20:CH.setdefault((i,j),tuple([] for _ in range(13)))[3].append(shapely.get_coordinates(shapely.segmentize(shapely.simplify(q_,.8),40).exterior)[:-1])
  g,a=tbl('land',['class','source_tags'])
  def species(t):  # mapped trees keep their mapped species
    t=dict(t or {});q=' '.join(str(t.get(k,'')) for k in('species','genus','taxon','species:en','name','leaf_type')).lower()
    for w,k in(('cocos',7),('coconut',7),('roystonea',8),('longifoli',6),('monoon',6),('polyalthia',6),('ficus',3),('banyan',3),('religiosa',3),('benghal',3),('delonix',0),('samanea',0),('albizia',0),('azadirachta',1),('neem',1),('peltophorum',1),('jacaranda',1),('tamarind',1),('mangifera',2),('mango',2),('terminalia',4),('gliricidia',5),('leucaena',5),('palm',7)):
      if w in q:return k
    return -1
  for G,c,t in zip(g,a['class'],a['source_tags']):
    if c=='tree' and G.geom_type=='Point':put(G.x,G.y,4,(G.x,G.y,species(t)))
  g,a=tbl('land_use',['class','source_tags']);gw,aw=tbl('water',['class','source_tags'])
  AR=city.areas(zip(g,a['class'],a['source_tags']),zip(gi,ai['class'],ai['source_tags']),zip(gw,aw['class'],aw['source_tags']));na=0
  for t,tn,G,R_ in AR:
    a0,b0,a1,b1=G.bounds
    for i in range(int((a0-LX0)//S),int((a1-LX0)//S)+1):
      for j in range(int((b0-LZ0)//S),int((b1-LZ0)//S)+1):
        if 0<=i<NX and 0<=j<NY:
          bx=shapely.box(LX0+i*S,LZ0+j*S,LX0+(i+1)*S,LZ0+(j+1)*S)
          for q_ in shapely.get_parts(G if bx.contains(G) else shapely.intersection(G,bx)):
            if q_.geom_type=='Polygon' and q_.area>8:CH.setdefault((i,j),tuple([] for _ in range(13)))[9].append((t,tn,q_,R_));na+=1
  g,a=tbl('segment',['class','subclass','road_surface']);re_=[e for e in E if e['c']<8];rg_=[shapely.linestrings(e['p']) for e in re_];np_=0
  for t,w,p in city.paths(zip(g,a['class'],a['subclass'],a['road_surface']),STRtree(rg_),rg_,re_):
    for c,i,j in split(p):at(c,10,(t,w,p[i:j]));np_+=np.hypot(*np.diff(p[i:j],axis=0).T).sum()
  for s_ in MS:at(chunk_of(*s_[:2]),11,s_)
  cr=np.load(W+'/crowns.npy');k=((cr[:,0]-LX0)//S).astype(int)*1000+((cr[:,1]-LZ0)//S).astype(int);o=np.argsort(k,kind='stable');cr=cr[o];k=k[o];u,i0=np.unique(k,return_index=True)
  for k_,a_,b_ in zip(u,i0,np.r_[i0[1:],len(k)]):
    if (k_//1000,k_%1000) in CH:CH[(int(k_//1000),int(k_%1000))][8].append(cr[a_:b_])
  for v in CH.values():
    if v[8]:v[8][:]=list(v[8][0])
  print('areas',{int(t):sum(1 for x in AR if x[0]==t) for t in range(13)},'pieces',na,'paths km',round(np_/1000),flush=True)
  json.dump([dict(l=v['line'],p=[round(float(x),1) for x in np.c_[v['p'],v['y']-BASE,v['w']-2.35].ravel()],s=[[round(float(s_[0]),1),round(float(s_[1]),1)] for s_ in MS if s_[5]<2 and s_[4]==v['line']]) for v in MV],open(OUT+'/metro.json','w'),separators=(',',':'))
  J=[(cx,cz,*v) for (cx,cz),v in CH.items() if only is None or (cx,cz) in only];J.sort(key=lambda j:-len(j[2]))
  with Pool(4) as p:r=p.map(job,J,chunksize=4)
  print('chunks',len(r),'MB',sum(x[0] for x in r)/1e6,'buildings',sum(x[1] for x in r),'trees',sum(x[2] for x in r),'signs',sum(x[3] for x in r),'max',max(x[:4] for x in r))
  F=sorted([f for x in r for f in x[4]],key=lambda f:-f[0]);print('far',len(F))
  A=np.array(F,'f8');b=np.column_stack([A[:,1]/.6,A[:,2]/.6,A[:,3]*10,A[:,4]*10,A[:,5]*5000,(A[:,6]-BASE)*10,A[:,0]*10,A[:,7]+256*A[:,8]]).round().astype('<i4').astype('<i2');open(OUT+'/far.bin','wb').write(gzip.compress(b.tobytes(),9,mtime=0))
  H=np.round((DEM-BASE)*10).astype('i4');d=np.pad(H,((1,0),(1,0)));d=(d[1:,1:]-d[1:,:-1]-d[:-1,1:]+d[:-1,:-1]).astype('<i2');b=np.concatenate([(d&255).astype('u1').ravel(),((d>>8)&255).astype('u1').ravel()]);open(OUT+'/height.bin','wb').write(gzip.compress(b.tobytes(),9,mtime=0))
  ex=[f'{k[0]}_{k[1]}' for k in CH]
  json.dump(dict(nx=NX,ny=NY,s=S,x0=LX0,z0=LZ0,tx0=TX0,ty0=TY0,hg=HG,base=BASE,k=K,ox=OX,oy=OY,names=names,wc=base64.b64encode(PAL.tobytes()).decode()),open(OUT+'/meta.json','w'),ensure_ascii=False,separators=(',',':'))
