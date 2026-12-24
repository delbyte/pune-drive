"""Everything between the buildings, merged from the public layers: courts, lawns, pools and car parks; footpaths; the metro; what each building is used for."""
import math,numpy as np,shapely
from shapely import STRtree
from shapely.ops import substring
xy=shapely.get_coordinates
LAWN,PLAY,DIRT,FOOT,TENNIS,BASKET,SHUTTLE,PARK,POOL,PLAZA,TRACK,SAND,CONC=range(13)

def _clean(g,lo=12):
  for p in shapely.get_parts(shapely.make_valid(g)):
    if p.geom_type=='Polygon' and p.area>=lo:yield p
def _nohole(p,d=0):                                            # cut through holes, so that every piece is a plain outline
  h=[i for i in p.interiors if shapely.Polygon(i).area>25]
  if not h or d>5:yield shapely.Polygon(p.exterior);return
  m=shapely.Polygon(h[0]).centroid.x;a,b,c,e=p.bounds
  for s in(shapely.box(a-1,b-1,m,e+1),shapely.box(m,b-1,c+1,e+1)):
    for q in _clean(shapely.intersection(p,s),6):yield from _nohole(q,d+1)
def areas(land,infra,water):
  """each: iterable of (geometry,class,tags) -> [(type,tone,polygon,(cx,cz,angle,half length,half width))], larger ones first"""
  o=[]
  def add(t,g,tone=0,simp=.3,rect=None):
    for p in _clean(g):
      p=shapely.simplify(p,simp)
      if p.geom_type!='Polygon' or p.area<12:continue
      r=xy(shapely.oriented_envelope(p).exterior)
      if len(r)<5:continue
      a,b=r[1]-r[0],r[2]-r[1];c=r[:4].mean(0)
      if np.hypot(*a)<np.hypot(*b):a,b=b,a
      R=(c[0],c[1],math.atan2(a[1],a[0]),np.hypot(*a)/2,np.hypot(*b)/2)
      for q in _nohole(p):o.append((t,tone,q,R,p.area))
  for g,c,t in land:
    if 'Polygon' not in g.geom_type:continue
    t=dict(t or {});sp=str(t.get('sport') or '');sf=str(t.get('surface') or '');A=g.area
    if c in('grass','garden','flowerbed','village_green','green','fairway','tee') or c=='park' and A<70000:add(LAWN,g,1 if c in('green','fairway','tee','flowerbed') else 0,.6)
    elif c=='playground':add(PLAY,g,1 if 'turf' in sf or 'grass' in sf else 0)
    elif c=='recreation_ground' and A<90000:add(DIRT,g,0,.6)
    elif c=='pitch':
      hard=sf in('concrete','asphalt','paved','paving_stones','tartan')
      if 'tennis' in sp and 'table' not in sp or 'racquet' in sp:add(TENNIS,g,int(A)%3)
      elif 'basketball' in sp:add(BASKET,g,int(A)%4)
      elif 'badminton' in sp or 'volley' in sp or 'pickle' in sp:add(SHUTTLE,g,int(A)%3)
      elif 'cricket' in sp:add(DIRT,g,2 if 'turf' in sf or sf=='grass' else 1,.5)
      elif 'soccer' in sp or 'football' in sp or 'futsal' in sp or 'turf' in sf:add(FOOT if A<12000 or 'turf' in sf else DIRT,g,1 if 'turf' in sf or A<2500 else 0)
      elif 'skat' in sp:add(CONC,g)
      elif hard:add(BASKET,g,int(A)%4)
      else:add(DIRT,g,1 if A>3000 else 0,.5)
    elif c=='track' and A>800:add(TRACK,shapely.difference(g,shapely.buffer(g,-8.)) if not g.geom_type=='MultiPolygon' and not len(getattr(g,'interiors',())) else g,1 if 'horse' in sp else 0,.5)
    elif c in('bunker',):add(SAND,g)
    elif c=='pedestrian':add(PLAZA,g)
  for g,c,t in infra:
    if 'Polygon' not in g.geom_type:continue
    t=dict(t or {})
    if c in('parking','motorcycle_parking') and t.get('parking') not in('underground','multi-storey'):add(PARK,g,int(g.area)%2)
    elif c=='bus_station' and g.area>250:add(CONC,g)
    elif c=='helipad':add(CONC,g,1)
  for g,c,t in water:
    if c=='swimming_pool' and 'Polygon' in g.geom_type and 15<g.area<4000 and not dict(t or {}).get('covered') and dict(t or {}).get('location')!='roof':
      add(PLAZA,shapely.buffer(g,2.4,join_style='mitre'),1);add(POOL,g,0,.15)
  o.sort(key=lambda a:(a[0]==POOL,-a[4]));return [a[:4] for a in o]

def paths(it,RT,RG,RE):
  """footways, park paths and steps as (type,width,points); pieces lying on a carriageway are dropped. type 0 paved, 1 trodden earth, 2 steps, 3 pavement by the road"""
  for g,c,sub,sf in it:
    if c not in('footway','path','steps','cycleway','track') or sub=='crosswalk' or g.geom_type!='LineString' or g.length<3:continue
    sf=(sf or [{}])[0].get('value') if sf else None;t=2 if c=='steps' else 1 if c in('path','track') and sf not in('paved','asphalt','concrete','paving_stones') or sf in('unpaved','dirt','gravel') else 3 if sub=='sidewalk' else 0
    w={'track':2.8,'path':1.5,'steps':2.2,'cycleway':2.4}.get(c,2. if sub!='sidewalk' else 1.9)
    for j in range(max(1,math.ceil(g.length/250))):
      q=shapely.simplify(substring(g,j*250,min(g.length,(j+1)*250)),.25)
      if q.geom_type!='LineString':continue
      i=RT.query(q,predicate='intersects');cut=[shapely.buffer(RG[k],RE[k]['w']/2+.3,cap_style='flat') for k in i if RE[k]['c']<8 and RE[k]['y'] is None]
      if cut:q=shapely.difference(q,shapely.union_all(cut))
      for p in shapely.get_parts(q):
        if p.geom_type=='LineString' and p.length>2.5:yield t,w,xy(p)

LINES=[('Purple',0),('Aqua',1),('Line 3',2)];PAGDI=('Deccan','Sambhaji','Mandai')
def metro(it,pts,ground):
  """the two tracks of each line -> one viaduct. returns [{'line','p','y','w'}], stations [(x,z,angle,y,line,kind,half width,name)], depot tracks [points]"""
  S={0:[],1:[],2:[]};depot=[];deep=[]
  for g,n,fl in it:
    k=next((k for q,k in LINES if q in (n or '')),None);b=[f['between'] or [0,1] for f in fl or [] if 'is_bridge' in f['values']];tn=[f for f in fl or [] if 'is_tunnel' in f['values']]
    if any('is_under_construction' in f['values'] for f in fl or []):continue
    if tn:deep+=[substring(g,(f['between'] or [0,1])[0],(f['between'] or [0,1])[1],normalized=True) for f in tn]
    if not b and not tn:depot.append(xy(shapely.simplify(g,.3)))
    if k is not None and b and g.length>5000:S[k]+=[(g,b)]
  V=[];ST=[]
  for k,l in S.items():
    if not l:continue
    l.sort(key=lambda t:-t[0].length);A=l[0];other=[q[0] for q in l[1:]];a,bs=A;L=a.length
    bs=sorted(bs);m=[]
    for u,v in bs:
      if m and u-m[-1][1]<.004:m[-1][1]=max(v,m[-1][1])
      else:m.append([u,v])
    for u,v in m:
      if (v-u)*L<200:continue
      s=np.linspace(u*L,v*L,max(2,int((v-u)*L/12)));p=xy(shapely.line_interpolate_point(a,s));q=p.copy();hw=np.full(len(p),2.1)
      for o in other:
        c=xy(shapely.line_interpolate_point(o,shapely.line_locate_point(o,shapely.points(p))));d=np.hypot(*(c-p).T);ok=(d<14)&(d>2);q[ok]=c[ok];hw[ok]=d[ok]/2
      from scipy.ndimage import gaussian_filter1d as gf
      c=np.c_[gf((p+q)[:,0]/2,1.,mode='nearest'),gf((p+q)[:,1]/2,1.,mode='nearest')];hw=gf(hw,1.5,mode='nearest')
      y=gf(np.maximum(gf(ground(*c.T),14,mode='nearest'),ground(*c.T)-1.5),5,mode='nearest')+(12.6 if k==2 else 11.4);y=np.maximum(y,ground(*c.T)+8.)
      V.append(dict(line=k,p=c,y=y,w=hw+2.35))
  for x,z,n in pts:
    best=min(((float(shapely.distance(shapely.linestrings(v['p']),shapely.Point(x,z))),i) for i,v in enumerate(V)),default=(1e9,0));want=2 if 'Pink' in n else 0 if 'Purple' in n else 1 if 'Aqua' in n else None
    if want is not None:best=min(((float(shapely.distance(shapely.linestrings(v['p']),shapely.Point(x,z))),i) for i,v in enumerate(V) if v['line']==want),default=best)
    nm=''.join(c for c in n.split(' (')[0] if ord(c)<128).strip()
    if best[0]<45:
      v=V[best[1]];i=int(np.clip(np.hypot(*(v['p']-[x,z]).T).argmin(),2,len(v['p'])-3));d=v['p'][i+2]-v['p'][i-2]
      if any(s[4]==v['line'] and math.hypot(s[0]-v['p'][i][0],s[1]-v['p'][i][1])<250 for s in ST):continue
      ST.append((*v['p'][i],math.atan2(d[1],d[0]),float(v['y'][i]),v['line'],1 if any(q in nm for q in PAGDI[:2]) else 0,float(v['w'][i]),nm))
    elif any(shapely.distance(g,shapely.Point(x,z))<60 for g in deep) and not any(s[5]==2 and math.hypot(s[0]-x,s[1]-z)<200 for s in ST):ST.append((x,z,0.,0.,0,2,4.,nm))
  return V,ST,depot

FOOD={'restaurant','casual_eatery','cafe','fast_food_restaurant','bar','coffee_shop','food_service','food_and_drink','lounge','non_alcoholic_beverage_venue'}
SHOP=FOOD|{'shopping','fashion_and_apparel_store','personal_or_beauty_service','bank_or_credit_union','hardware_home_and_garden_store','electronics_store','food_and_beverage_store','automotive_service','atm','pharmacy_and_drug_store','vehicle_parts_store','specialty_store','sporting_goods_store','flowers_and_gifts_store','laundry_service','arts_crafts_and_hobby_store','books_music_and_video_store','travel_service','printing_service','animal_and_pet_store','personal_care_and_beauty_store','warehouse_club_store','vehicle_dealer','auto_dealer','diagnostics_imaging_or_lab_service','dental_clinic','vision_or_eye_care_clinic'}
WORK={'corporate_or_business_office','technical_service','b2b_office_and_professional_service','b2b_service','design_service','media_service','research_institute'}
def uses(BG,BH,cls,places,LU):
  """what stands in each footprint, from the mapped places and land use -> (use, shop flag, tone). use: 0 unknown 1 homes 2 offices 12 canopy 13 temple 14 church 15 mosque"""
  n=len(BG);U=np.zeros(n,int);SH=np.zeros(n,bool);TN=np.zeros(n,int);W=np.zeros(n);A=shapely.area(BG);T=STRtree(BG);C=shapely.centroid(BG)
  lp=[(g,c) for g,c,_ in LU if c in('residential','commercial','retail','industrial','education','college','university','school')];lt=STRtree([g for g,_ in lp]);q=lt.query(C,predicate='within')
  for i,j in sorted(zip(*q),key=lambda t:-lp[t[1]][0].area):U[i]={'residential':1,'commercial':2,'retail':2,'industrial':2}.get(lp[j][1],0)
  for i,c in enumerate(cls):
    if c in('apartments','residential','house','detached','terrace','dormitory','bungalow'):U[i]=1
    elif c in('office','commercial'):U[i]=2
    elif c in('roof','carport','shelter') and A[i]<2500:U[i]=12
    elif c=='temple' and A[i]<900:U[i]=13
    elif c=='church':U[i]=14
    elif c=='mosque':U[i]=15
  P=shapely.points([p[:2] for p in places]);ix=T.query_nearest(P,max_distance=9,all_matches=False);tk=set()
  for a,b in zip(*ix):
    _,_,c,nm,cf=places[a];l=(nm or '').lower()
    if c in SHOP:SH[b]=1
    if c in WORK and BH[b]>10:W[b]+=1
    if cf<.6:continue
    if c=='hindu_place_of_worship' and A[b]<420 and BH[b]<11 and U[b]<12:U[b]=13;TN[b]=int(A[b])%4
    elif c=='christian_place_of_worship' and 90<A[b]<1500 and ('church' in l or 'cathedral' in l) and U[b]<12:U[b]=14
    elif ('masjid' in l or 'mosque' in l) and 60<A[b]<1500 and U[b]<12:U[b]=15
  for j,p in enumerate(places):
    if p[2]!='gas_station' or p[4]<.5 or any(w in p[3].lower() for w in('service','care','garage','ev ','charg')):continue
    c=[i for i in T.query(shapely.buffer(P[j],38)) if 60<A[i]<700 and BH[i]<9 and U[i]!=12 and i not in tk]
    if not c:continue
    b=min(c,key=lambda i:float(shapely.distance(BG[i],P[j]))+abs(A[i]-230)/25);l=p[3].lower();U[b]=12;tk.add(b);TN[b]=1 if 'hindustan' in l or 'hp' in l else 2 if 'indian' in l else 3 if 'bharat' in l or 'bp' in l and 'jio' not in l else 4 if 'shell' in l else 5
  U[(W>=3)&(U==0)]=2
  return U,SH,TN,len(tk)
