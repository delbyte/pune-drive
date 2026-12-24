"""Step 2: Overture vectors + rasters -> one small gzipped binary per z16 map tile (~580 m)."""
import sys,math,gzip,struct,json,heapq,os,shutil,zlib,numpy as np,shapely,pyarrow.parquet as pq
from shapely import STRtree
from multiprocessing import Pool
from common import *
W,OUT=sys.argv[1],sys.argv[2]
def loc(g): return shapely.transform(g,lambda p:np.c_[(p[:,0]/360*C-OX)*K,(OY-np.log(np.tan(np.pi/4+np.radians(p[:,1])/2))*C/(2*np.pi))*K])
def tbl(n,cols): t=pq.read_table(f'{W}/{n}.parquet',columns=['geometry']+cols); return loc(shapely.from_wkb(t['geometry'].to_numpy(zero_copy_only=False))),{c:t[c].to_pylist() for c in cols}
DEM=np.load(W+'/dem.npy'); HGT=np.load(W+'/hgt.npy',mmap_mode='r'); NDVI=np.load(W+'/ndvi.npy'); BASE=500.
from scipy.ndimage import minimum_filter,gaussian_filter
LOW=gaussian_filter(minimum_filter(DEM[::4,::4],27),5)            # valley floor within ~800 m: tells a tekdi from the town around it
def above(x,z):return ground(x,z)-LOW[np.clip(((np.asarray(z)-LZ0)/S*HG/4).astype(int),0,LOW.shape[0]-1),np.clip(((np.asarray(x)-LX0)/S*HG/4).astype(int),0,LOW.shape[1]-1)]
def ground(x,z):
  u=np.clip((np.asarray(x)-LX0)/S*HG,0,NX*HG-1e-6);v=np.clip((np.asarray(z)-LZ0)/S*HG,0,NY*HG-1e-6);i=u.astype(int);j=v.astype(int);a=u-i;b=v-j
  return (DEM[j,i]*(1-a)+DEM[j,i+1]*a)*(1-b)+(DEM[j+1,i]*(1-a)+DEM[j+1,i+1]*a)*b
CL={'motorway':0,'trunk':1,'primary':2,'secondary':3,'tertiary':4,'unclassified':5,'residential':5,'living_street':6,'service':7,'unknown':7,'pedestrian':7,'standard_gauge':8,'subway':9}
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
def job(a):
  cx,cz,B,R,PL,WT,TR=a; x0,z0=LX0+cx*S,LZ0+cz*S; from rasterio.features import rasterize; from rasterio.transform import from_origin; from scipy import ndimage
  buf=bytearray(); q=lambda v:int(np.clip(round(v*10),-32768,32767)); lines=[(shapely.linestrings(e['p']),e) for e in R if e['c']<9]
  drv=[(l,e) for l,e in lines if e['y'] is None or e['c']<8]
  cor=[shapely.buffer(l,e['w']/2+(.8 if e['c']<5 else .2),cap_style='flat',quad_segs=2) for l,e in drv]; ct=STRtree(cor) if cor else None
  bs=[]
  for g,h,fl,cls in B:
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
    bs.append((shapely.orient_polygons(g),h,fl,cls))
  n=290; T=from_origin(0,0,1,1)
  occ=np.zeros((n,n),'u1')
  if bs:
    lab=rasterize([(shapely.transform(b[0],lambda p:(p-[x0,z0])/2),i+1) for i,b in enumerate(bs)],(n,n),transform=rasterio_id(),all_touched=True,dtype='int32')
    hh=np.asarray(HGT[cz*n:(cz+1)*n,cx*n:(cx+1)*n]).astype('f4')/2; occ=(lab>0).astype('u1'); idx=np.arange(1,len(bs)+1)
    m=lab>0; o=np.argsort(lab[m],kind='stable');la=lab[m][o];va=hh[m][o];st=np.searchsorted(la,idx);en=np.searchsorted(la,idx,'right')
  out=[]
  for i,(g,h,fl,cls) in enumerate(bs):
    A=g.area;r=rnd(round(g.centroid.x),round(g.centroid.y));v=va[st[i]:en[i]];v=v[v>1.5]
    e=float(np.percentile(v,75)) if len(v) else 0
    if h and h<130 and not(fl and h/fl>6):H=h
    elif fl and fl<45:H=fl*3.1+.6
    elif e>2:H=e*(1.12 if e>18 else 1)                 # dataset is known to run low on towers
    else:H=3.2+(r*1.5 if A<60 else r*6)
    H=max(2.8,min(H,130)); el=math.sqrt(A)
    if A<25:H=min(H,4)
    if cls in('fort','castle') and A>3000:out.append((1e9,g,9.,8,0));continue
    if cls in('industrial','warehouse','shed','hangar') or (A>1500 and H<11):s=4
    elif H>11 and (cls in('commercial','office','retail','hospital') or (A>900 and r>.72)):s=3
    elif H>30:s=2
    elif H>9.5:s=1
    elif A<45 and H<5:s=5
    else:s=0
    if s in(0,1,2,3):H=max(1,round(H/3.2))*3.2+(.9 if s else .5)
    out.append((H*A**.5,g,H,s,int(r*255)))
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
  if lines: 
    rr=rasterize([(shapely.transform(shapely.buffer(l,e['w']/2+1.2),lambda p:(p-[x0,z0])/2),1) for l,e in lines],(n,n),transform=rasterio_id(),all_touched=True,dtype='u1');occ|=rr
  if WT: occ|=rasterize([(shapely.Polygon((p-[x0,z0])/2),1) for p in WT],(n,n),transform=rasterio_id(),all_touched=True,dtype='u1')
  occ=ndimage.binary_dilation(occ,iterations=1); rg=np.random.default_rng(cx*1000+cz); nd=NDVI[cz*58:(cz+1)*58,cx*58:(cx+1)*58]
  pr=np.clip((nd-.34)*1.5,0,.62)
  # what grows where (PMC tree census + hill flora): avenues get shade trees, societies ashoka columns, palms and mango, hills Gliricidia / Subabul scrub
  def near(l,p,r):
    if l is None or not len(p):return np.full(len(p),1e3)
    i,d=l.query_nearest(shapely.points(p),max_distance=r,return_distance=True,all_matches=False);o=np.full(len(p),1e3);o[i[0]]=d;return o
  big=[l for l,e in lines if e['c']<5];sml=[l for l,e in lines if 5<=e['c']<8];T1=STRtree(big) if big else None;T2=STRtree(sml) if sml else None;T3=STRtree([shapely.Polygon(p) for p in WT]) if WT else None
  gz,gx=np.mgrid[0:58,0:58];hl=above(x0+(gx+.5)*S/58,z0+(gz+.5)*S/58)>42;pr=np.where(hl,np.clip((nd-.2)*2.6,0,.75),pr)
  P_=[(x-x0,z-z0) for x,z,_ in TR];SP=[k for _,_,k in TR]
  for _ in range(2):
    j,i=np.nonzero(rg.random(pr.shape)<pr*.75);P_+=list(zip((i+rg.random(len(i)))*S/58,(j+rg.random(len(j)))*S/58))
  for l,e in lines:                                          # rows along the streets, only where the satellite sees green nearby
    if e['c']>6 or e['y'] is not None or l.length<14:continue
    for t in np.arange(7,l.length-7,rg.uniform(6,9)):
      p=np.array(l.interpolate(t).coords[0]);d=np.array(l.interpolate(t+.5).coords[0])-p;d/=np.hypot(*d)+1e-9
      for sg in(-1,1):
        w_=p+np.array([-d[1],d[0]])*sg*(e['w']/2+(1.5 if e['c']<5 else 1.9));u=(w_-[x0,z0])/S*58
        if 1<=u[0]<57 and 1<=u[1]<57 and rg.random()<np.clip((nd[int(u[1])-1:int(u[1])+2,int(u[0])-1:int(u[0])+2].max()-.13)*2.6,.1,.86):P_.append(tuple(w_-[x0,z0]))
  Q=np.array(P_,'f8').reshape(-1,2);SP=np.r_[np.array(SP,int),np.full(len(Q)-len(SP),-1)];ok=(Q>=0).all(1)&(Q<S-.01).all(1);Q=Q[ok];SP=SP[ok]
  if len(Q):
    occ2=ndimage.binary_erosion(occ,iterations=1);ok=(SP>=0)|~occ2[np.minimum((Q[:,1]/2).astype(int),n-1),np.minimum((Q[:,0]/2).astype(int),n-1)];Q=Q[ok];SP=SP[ok]
    o=rg.permutation(len(Q));o=o[np.argsort(SP[o]<0,kind='stable')];Q=Q[o];SP=SP[o];g_=set();kp=[]
    for i,(x,z) in enumerate(Q):
      k=(int(x/3.4),int(z/3.4))
      if k in g_:continue
      g_.add(k);kp.append(i)
    Q=Q[kp][:1150];SP=SP[kp][:1150];W_=Q+[x0,z0];dA,dB,dW=near(T1,W_,12),near(T2,W_,30),near(T3,W_,70)
    gr=np.hypot(ground(W_[:,0]+20,W_[:,1])-ground(W_[:,0]-20,W_[:,1]),ground(W_[:,0],W_[:,1]+20)-ground(W_[:,0],W_[:,1]-20))/40;city=np.hypot(W_[:,0]+800,W_[:,1]-300);up=above(W_[:,0],W_[:,1])
    #          rain/gulmohar pelto/neem mango banyan almond glirici ashoka coco royal scrub bougain
    MIX={'hill':[.02,.05,.02,.01,.08,.62,0,0,0,.20,0],'river':[.10,.10,.05,.04,.16,.42,0,.03,0,.10,0],'avenue':[.34,.27,.08,.12,.10,.02,.05,0,.02,0,0],'lane':[.08,.17,.16,.03,.14,.06,.17,.12,.02,0,.05],'open':[.10,.16,.14,.05,.13,.27,.03,.05,0,.07,0]}
    M_={k:np.cumsum(v)/sum(v) for k,v in MIX.items()}
    for i in range(len(Q)):
      if SP[i]<0:
        k='hill' if (gr[i]>.12 or up[i]>42) and dA[i]>11 else 'avenue' if dA[i]<11 else 'river' if dW[i]<60 else 'lane' if dB[i]<9 or city[i]<9000 and dB[i]<30 else 'open';SP[i]=int(np.searchsorted(M_[k],rg.random()))
  buf+=struct.pack('<H',len(Q))
  for (x,z),k in zip(Q,SP):buf+=struct.pack('<HHB',int(x*10),int(z*10),int(k)|(int(rg.random()*15.99)<<4))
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
  d=gzip.compress(bytes(buf),9,mtime=0);open(f'{OUT}/c/{cx}_{cz}.bin','wb').write(d);
  far=[]
  for _,g,H,st_,c in out:
    if H<12 or st_==8 or g.area<90:continue
    r_=shapely.get_coordinates(shapely.oriented_envelope(g).exterior);a_=r_[1]-r_[0];b_=r_[2]-r_[1];m_=r_[:4].mean(0)
    far.append((H,m_[0],m_[1],np.hypot(*a_),np.hypot(*b_),math.atan2(a_[1],a_[0]),float(ground(*m_)),c,st_))
  return len(d),len(out),len(tr),len(sg),far
def rasterio_id():
  from rasterio.transform import Affine;return Affine(1,0,0,0,1,0)

if __name__=='__main__':
  only=eval(sys.argv[3]) if len(sys.argv)>3 else None
  E,names=roads();print('edges',len(E),'elevated',sum(e['y'] is not None for e in E),flush=True)
  shutil.rmtree(OUT+'/c',ignore_errors=True);os.makedirs(OUT+'/c')
  CH={}
  def put(x,z,i,v):
    c=chunk_of(x,z)
    if 0<=c[0]<NX and 0<=c[1]<NY:CH.setdefault(c,([],[],[],[],[]))[i].append(v)
  for e in E:m=e['p'][len(e['p'])//2] if len(e['p'])>2 else e['p'].mean(0);put(*m,1,e)
  g,a=tbl('building',['height','num_floors','class','is_underground','names'])
  a['class']=['fort' if n and n.get('primary')=='Shaniwar Wada' else c for n,c in zip(a['names'],a['class'])]
  P=[(x,h,f,c) for G,h,f,c,u in zip(g,a['height'],a['num_floors'],a['class'],a['is_underground']) if not u for x in (G.geoms if G.geom_type=='MultiPolygon' else [G])]
  for p,c in zip(P,shapely.get_coordinates(shapely.centroid([p[0] for p in P]))):put(*c,0,p)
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
        if q_.geom_type=='Polygon' and q_.area>20:CH.setdefault((i,j),([],[],[],[],[]))[3].append(shapely.get_coordinates(shapely.segmentize(shapely.simplify(q_,.8),40).exterior)[:-1])
  g,a=tbl('land',['class','source_tags'])
  def species(t):  # mapped trees keep their mapped species
    t=dict(t or {});q=' '.join(str(t.get(k,'')) for k in('species','genus','taxon','species:en','name','leaf_type')).lower()
    for w,k in(('cocos',7),('coconut',7),('roystonea',8),('longifoli',6),('monoon',6),('polyalthia',6),('ficus',3),('banyan',3),('religiosa',3),('benghal',3),('delonix',0),('samanea',0),('albizia',0),('azadirachta',1),('neem',1),('peltophorum',1),('jacaranda',1),('tamarind',1),('mangifera',2),('mango',2),('terminalia',4),('gliricidia',5),('leucaena',5),('palm',7)):
      if w in q:return k
    return -1
  for G,c,t in zip(g,a['class'],a['source_tags']):
    if c=='tree' and G.geom_type=='Point':put(G.x,G.y,4,(G.x,G.y,species(t)))
  J=[(cx,cz,*v) for (cx,cz),v in CH.items() if only is None or (cx,cz) in only];J.sort(key=lambda j:-len(j[2]))
  with Pool(4) as p:r=p.map(job,J,chunksize=4)
  print('chunks',len(r),'MB',sum(x[0] for x in r)/1e6,'buildings',sum(x[1] for x in r),'trees',sum(x[2] for x in r),'signs',sum(x[3] for x in r),'max',max(x[:4] for x in r))
  F=sorted([f for x in r for f in x[4]],key=lambda f:-f[0]);print('far',len(F))
  A=np.array(F,'f8');b=np.column_stack([A[:,1]/.6,A[:,2]/.6,A[:,3]*10,A[:,4]*10,A[:,5]*5000,(A[:,6]-BASE)*10,A[:,0]*10,A[:,7]+256*A[:,8]]).round().astype('<i4').astype('<i2');open(OUT+'/far.bin','wb').write(gzip.compress(b.tobytes(),9,mtime=0))
  H=np.round((DEM-BASE)*10).astype('i4');d=np.pad(H,((1,0),(1,0)));d=(d[1:,1:]-d[1:,:-1]-d[:-1,1:]+d[:-1,:-1]).astype('<i2');b=np.concatenate([(d&255).astype('u1').ravel(),((d>>8)&255).astype('u1').ravel()]);open(OUT+'/height.bin','wb').write(gzip.compress(b.tobytes(),9,mtime=0))
  ex=[f'{k[0]}_{k[1]}' for k in CH]
  json.dump(dict(nx=NX,ny=NY,s=S,x0=LX0,z0=LZ0,tx0=TX0,ty0=TY0,hg=HG,base=BASE,k=K,ox=OX,oy=OY,names=names),open(OUT+'/meta.json','w'),ensure_ascii=False,separators=(',',':'))
