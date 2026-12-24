"""Everyday Indian cars: a smooth lofted shell plus orthographic 'blueprint' paintwork (side, front, rear, top) baked to one atlas.
usage: cars.py <public> [preview.png] -> m/cars.bin (gzip: hi and lo meshes) + t/car_{col,orm,nrm}.webp and _s copies"""
import sys,json,gzip,math,random,numpy as np
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from scipy.interpolate import PchipInterpolator as PC
from scipy.ndimage import gaussian_filter1d as g1,gaussian_filter as gf
OUT=sys.argv[1];CW,CH=1024,1344;SS=2;PX=236. # px per metre
F=lambda p:PC(*np.array(p,float).T)
# y forward = -; every curve is (y,value)
CARS=dict(
 hatch=dict(L=3.84,W=1.735,wb=(-1.22,1.21),wr=.3,zb=.21,top=[(-1.92,.66),(-1.75,.8),(-1.3,.945),(-.88,1.03),(-.5,1.27),(-.12,1.455),(.25,1.525),(.8,1.52),(1.35,1.45),(1.62,1.32),(1.8,1.08),(1.92,.92)],belt=[(-1.92,.62),(-1.5,.8),(-.9,.925),(0,.955),(1.0,1.0),(1.92,.93)],gw=[(-1.92,.7),(-.95,.74),(-.5,.66),(0,.59),(.9,.575),(1.6,.57),(1.92,.66)],ws=(-.9,-.13),bl=(1.47,1.77),pil=(.34,),cend=1.28,doors=(-.62,.34,1.2),arch=.345,lamp='swift'),
 sedan=dict(L=4.2,W=1.735,wb=(-1.33,1.25),wr=.3,zb=.2,top=[(-2.1,.64),(-1.9,.78),(-1.4,.93),(-.95,1.02),(-.55,1.27),(-.15,1.45),(.25,1.51),(.75,1.49),(1.15,1.36),(1.5,1.13),(1.72,1.07),(2.0,1.03),(2.1,.92)],belt=[(-2.1,.6),(-1.6,.8),(-.95,.915),(0,.95),(1.2,1.0),(2.1,.95)],gw=[(-2.1,.7),(-1,.74),(-.55,.66),(0,.59),(.8,.57),(1.4,.62),(1.7,.72),(2.1,.72)],ws=(-.97,-.17),bl=(.93,1.5),pil=(.32,),cend=1.13,doors=(-.66,.32,1.16),arch=.34,lamp='sedan'),
 suv=dict(L=4.3,W=1.8,wb=(-1.32,1.3),wr=.345,zb=.3,top=[(-2.15,.84),(-2.0,.98),(-1.5,1.09),(-1.0,1.15),(-.62,1.38),(-.28,1.58),(.15,1.655),(1.0,1.65),(1.65,1.59),(1.9,1.42),(2.05,1.15),(2.15,1.0)],belt=[(-2.15,.8),(-1.7,.95),(-1,1.04),(0,1.07),(1.1,1.11),(2.15,1.05)],gw=[(-2.15,.74),(-1.1,.79),(-.6,.71),(-.1,.64),(1,.63),(1.8,.61),(2.15,.7)],ws=(-1.02,-.3),bl=(1.72,2.02),pil=(.36,1.28),cend=1.8,doors=(-.7,.36,1.22),arch=.41,lamp='suv',clad=1),
 van=dict(L=3.68,W=1.48,wb=(-1.13,1.22),wr=.275,zb=.24,top=[(-1.84,.9),(-1.74,1.02),(-1.55,1.3),(-1.33,1.62),(-1.1,1.76),(-.6,1.81),(.6,1.82),(1.5,1.8),(1.74,1.7),(1.84,1.5)],belt=[(-1.84,.86),(-1.6,.98),(-1,1.03),(1.84,1.04)],gw=[(-1.84,.64),(-1.6,.63),(-1.2,.57),(-.5,.55),(1.4,.55),(1.84,.56)],ws=(-1.68,-1.26),bl=(1.76,1.84),pil=(-.42,.62),cend=1.62,doors=(-1.36,-.42,.62),arch=.31,lamp='van'))
def shell(c,ns,nt):
  L=c['L'];h=L/2;s=np.linspace(-1,1,ns);y=h*np.sign(s)*(1-(1-np.abs(s))**1.35);top,belt,gw=F(c['top']),F(c['belt']),F(c['gw']);r=.3;e=np.clip((np.abs(y)-(h-r))/r,0,1);rd=(1-e**2.6)**(1/2.6);hw=c['W']/2*(.955+.045*np.cos(np.clip(y/h,-1,1)*1.5))
  R=[]
  for i,yy in enumerate(y):
    zt,zl,g=float(top(yy)),float(belt(yy)),float(gw(yy));w=hw[i]*(.80+.20*rd[i]);zb=c['zb']+.10*(1-rd[i]);zl=min(zl,zt-.03);g=min(g,w*.93)*(.9+.1*rd[i]);k=np.clip((zt-zl)/.3,0,1);rc=.035+.05*k
    P=np.array([(0,zb),(w*.55,zb),(w*.9,zb),(w*.972,zb+.045),(w*.99,zb+.2),(w,zb+(zl-zb)*.55),(w*.985,zl-.1),(w*.968,zl-.03),(w*.94-.01*k,zl+.012),(g+(w*.94-g)*.5,zl+(zt-rc-zl)*.5),(g+.012,zt-rc),(g-.05,zt-.018),(g*.55,zt-.004),(0,zt)])
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T)+1e-4)];u=np.linspace(0,d[-1],160);Q=np.stack([np.interp(u,d,P[:,0]),np.interp(u,d,P[:,1])],1);Q2=np.r_[Q[::-1]*[-1,1],Q,Q[::-1]*[-1,1]];Q=np.stack([g1(Q2[:,0],2.6),g1(Q2[:,1],2.6)],1)[160:320];Q[0,0]=Q[-1,0]=0
    v=np.r_[np.linspace(0,.2,max(3,nt//7),endpoint=False),np.linspace(.2,1,nt-max(3,nt//7))]*159;Q=np.stack([np.interp(v,np.arange(160),Q[:,k]) for k in(0,1)],1);q=Q[:,0]
    yy2=yy-math.copysign(1,yy)*(.13 if yy<0 else .09)*(np.abs(q)/(c['W']/2))**2.4*np.clip((abs(yy)-(h-.75))/.75,0,1) # nose and tail bow in plan
    R.append(np.stack([q,np.full(len(q),0)+yy2,Q[:,1]],1))
  return np.array(R)
FONT=lambda s:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',s)
class Paint:
  def __init__(s,c):
    s.c=c;Z=(CW*SS,CH*SS);s.col=Image.new('RGB',Z,(255,255,255));s.t=Image.new('L',Z,255);s.r=Image.new('L',Z,62);s.m=Image.new('L',Z,20);s.h=Image.new('L',Z,128);s.a=Image.new('L',Z,255);s.D=[ImageDraw.Draw(q) for q in(s.col,s.t,s.r,s.m,s.h,s.a)]
  # panel -> pixels.  side: (y,z)  front/rear: (x,z)  top: (y,|x|)
  def uv(s,p,a,b):
    a=np.asarray(a,float);b=np.asarray(b,float)
    if p=='side':return 512+a*PX,414-b*PX
    if p=='front':return 256+a*PX,424+414-b*PX
    if p=='rear':return 768-a*PX,424+414-b*PX
    return 512+a*PX,858+b*PX*1.18
  def px(s,p,P):x,y=s.uv(p,[q[0] for q in P],[q[1] for q in P]);return [(float(u)*SS,float(v)*SS) for u,v in zip(x,y)]
  def fill(s,p,P,col=None,tint=0,r=None,m=None,h=None,a=None,line=None,mir=False):
    for sg in((1,-1) if mir else (1,)):
      Q=s.px(p,[(q[0]*sg,q[1]) for q in P]);V=(col,tint if col is not None else None,r,m,h,a)
      for d,v in zip(s.D,V):
        if v is None:continue
        if line:d.line(Q,fill=v,width=max(1,int(line*PX*SS)),joint='curve')
        else:d.polygon(Q,fill=v)
  def disc(s,p,x,z,rx,rz=None,mir=False,**k):t=np.linspace(0,6.2832,40);s.fill(p,[(x+math.cos(q)*rx,z+math.sin(q)*(rz or rx)) for q in t],mir=mir,**k)
  def rbox(s,p,x0,x1,z0,z1,R_,mir=False,**k):
    P=[]
    for cx,cz,a0 in((x1-R_,z1-R_,0),(x0+R_,z1-R_,90),(x0+R_,z0+R_,180),(x1-R_,z0+R_,270)):P+=[(cx+R_*math.cos(math.radians(a0+q)),cz+R_*math.sin(math.radians(a0+q))) for q in range(0,91,15)]
    s.fill(p,P,mir=mir,**k)
  def text(s,p,x,z,t,size,col):u,v=s.uv(p,x,z);s.D[0].text((float(u)*SS,float(v)*SS),t,font=FONT(int(size*PX*SS)),fill=col,anchor='mm')
  def plate(s,p,x,z,t,yel=False):s.rbox(p,x-.255,x+.255,z-.062,z+.062,.012,col=(20,20,20),r=120,m=0,h=140);s.rbox(p,x-.245,x+.245,z-.053,z+.053,.01,col=(222,170,30) if yel else (226,226,220),r=110,m=0,h=142);s.text(p,x,z,t,.056,(16,16,18))
GLASS=dict(col=(9,12,14),r=14,m=0,h=104)
def draw(n,c,rs):
  s=Paint(c);top,belt,gw=F(c['top']),F(c['belt']),F(c['gw']);W=c['W']/2;h=c['L']/2;SH=dict(col=(12,12,12),r=200,m=0,h=60);K=dict(col=(22,22,23),r=150,m=0);CR=dict(col=(190,192,195),r=36,m=235);gt=lambda a:dict(col=a,r=26,m=0)
  Y=np.linspace(-h,h,300)
  # --- side glass, with seats and headrests just visible behind it
  lo=lambda y:belt(y)+.035;up=lambda y:top(y)-.095;y0=c['ws'][0]+.10;Yg=[y for y in Y if y0<y<c['cend'] and up(y)>lo(y)+.03];poly=[(y,up(y)) for y in Yg]+[(y,lo(y)) for y in Yg[::-1]]
  g2=[(y,up(y)+.022) for y in Yg]+[(Yg[-1]+.02,lo(Yg[-1])-.02)]+[(y,lo(y)-.022) for y in Yg[::-1]];s.fill('side',g2,**{**K,'h':118});s.fill('side',poly,**GLASS)
  for yb in(c['ws'][1]+.42,c['ws'][1]+1.3):
    if yb+.3>c['cend']:continue
    zt=min(up(yb+.1)-.05,lo(yb)+.34);s.fill('side',[(yb-.02,lo(yb)+.004),(yb+.05,zt-.12),(yb+.2,zt-.12),(yb+.26,lo(yb)+.004)],col=(25,25,25),r=14);s.rbox('side',yb+.06,yb+.2,zt-.12,zt,.03,col=(28,27,26),r=14)
  s.fill('side',[(y,lo(y)-.03) for y in Yg],**({**CR,'r':60} if n in('sedan','suv') else K),line=.02)
  for p in c['pil']:s.fill('side',[(p-.045,lo(p)-.01),(p-.03,up(p)+.01),(p+.045,up(p)+.01),(p+.045,lo(p)-.01)],**{**K,'r':70,'h':112})
  if n=='van':s.fill('side',[(y0+.27,lo(y0)),(y0+.27,up(y0+.27))],**K,line=.03)
  # --- shut lines, handles, sills, arches
  d=c['doors'];zs=c['zb']+.1
  def shut(a,z1=None):s.fill('side',a,**SH,line=.009)
  shut([(d[0]-.02,lo(d[0])-.03),(d[0]-.06,.7),(d[0]-.03,.45),(d[0]+.05,zs),(d[1]-.02,zs)]);shut([(d[1],lo(d[1])),(d[1],zs)])
  if n!='van':shut([(d[1],zs),(d[2]-.32,zs),(d[2]-.24,.5),(d[2]-.02,.72),(d[2]+.03,lo(d[2]))])
  else:shut([(d[1],zs),(d[2]+.35,zs),(d[2]+.35,1.02)]);s.fill('side',[(d[1]+.1,.99),(h-.12,.99)],**SH,line=.014)
  for a in((d[1]-.13,),(d[2]-.10,) if n!='van' else (d[1]+.14,)):
    z=belt(a[0])-.10;s.disc('side',a[0],z,.052,.03,h=92);s.rbox('side',a[0]-.10,a[0]+.085,z-.013,z+.015,.012,col=(255,255,255) if n!='van' else (20,20,20),tint=255 if n!='van' else 0,r=70,m=20,h=170)
  s.fill('side',[(y,belt(y)-.13-.02*math.cos(y*1.2)) for y in Y if abs(y)<h-.35],h=150,line=.012);s.fill('side',[(y,c['zb']+.27+.02*y) for y in Y if d[0]+.05<y<d[2]-.35],h=104,line=.02)
  s.fill('side',[(-h,0),(h,0),(h,zs-.02),(-h,zs-.02)],**{**K,'h':120})
  for wy in c['wb']:
    if c.get('clad'):s.disc('side',wy,c['wr']+.01,c['arch']+.075,**K)
    s.disc('side',wy,c['wr']+.01,c['arch']+.022,h=165);s.disc('side',wy,c['wr']+.01,c['arch'],col=(5,5,5),r=250,m=0,h=20,a=0)
  if c.get('clad'):s.fill('side',[(-h,0),(h,0),(h,.47),(-h,.47)],**K);[s.disc('side',wy,c['wr']+.01,c['arch'],col=(5,5,5),r=250,m=0,a=0) for wy in c['wb']]
  s.fill('side',[(-h,.0),(-h,.52),(-h+.42,.5),(-h+.36,.2)],h=122,line=.008);s.rbox('side',c['wb'][0]+c['arch']+.05,c['wb'][0]+c['arch']+.12,.74,.77,.012,**gt((200,90,10)));s.disc('side',c['wb'][1]+.12,.86,.072,h=70);s.disc('side',c['wb'][1]+.12,.86,.066,h=128)
  # --- top: windscreen, roof, bonnet, rear glass
  a,b=c['ws'];ws=[(y,gw(y)-.055) for y in np.linspace(a,b,12)];pts=lambda q:[(y,x) for y,x in q]+[(q[-1][0],-.035),(q[0][0],-.035)]
  s.fill('top',pts([(a-.05,gw(a)+.0)]+ws+[(b+.03,gw(b)-.05)]),**{**K,'h':118});s.fill('top',pts(ws),**GLASS);s.fill('top',[(a+.05,0),(a+.05,.6),(a+.2,.58),(a+.2,0)],col=(20,20,20),r=14);[s.fill('top',[(a+.05,x),(a+.11,x+.42)],**{**K,'h':170},line=.016) for x in(.12,)]
  bg=[(y,gw(y)-.075) for y in np.linspace(*c['bl'],8)];s.fill('top',pts([(c['bl'][0]-.03,gw(c['bl'][0])-.05)]+bg+[(c['bl'][1]+.03,gw(c['bl'][1])-.05)]),**{**K,'h':118});s.fill('top',pts(bg),**GLASS);[s.fill('top',[(y,0),(y,gw(y)-.14)],col=(60,38,20),r=14,line=.004) for y in np.linspace(c['bl'][0]+.05,c['bl'][1]-.03,9)]
  if n!='van':
    s.fill('top',[(a-.10,gw(a)+.02),(-h+.62,.74),(-h+.27,.62),(-h+.2,0)],**SH,line=.009);s.fill('top',[(a-.15,.42),(-h+.4,.36)],h=165,line=.04);s.fill('top',[(a-.10,0),(a-.10,.66)],**K,line=.05)
  s.fill('top',[(b+.08,gw(b)-.045),(c['bl'][0]-.1,gw(c['bl'][0])-.045)],**{**K,'h':90},line=.014)
  if n=='suv':s.fill('top',[(b+.12,.545),(1.5,.53)],col=(150,152,155),r=80,m=180,h=210,line=.035)
  if n=='sedan':s.fill('top',[(1.62,0),(1.62,.62),(1.95,.66),(2.08,.5)],**SH,line=.009)
  if n!='van':s.fill('top',[(b+.95,0),(b+.95,.03),(b+1.09,.012),(b+1.09,0)],**{**K,'h':200})
  # --- front
  zt=lambda y:float(top(y));zf=zt(-h);
  s.fill('front',[(-(gw(a)-.05),zt(a)),(-(gw(b)-.055),zt(b)-.03),(gw(b)-.055,zt(b)-.03),(gw(a)-.05,zt(a))],**GLASS)
  def lampf(P,cx,cz,r=.055):s.fill('front',P,mir=True,**{**K,'h':90});s.fill('front',[((x-cx)*.93+cx,(z-cz)*.88+cz) for x,z in P],mir=True,col=(120,124,128),r=10,m=170,h=84);s.disc('front',cx,cz,r+.014,mir=True,col=(210,212,214),r=14,m=235);s.disc('front',cx,cz,r,mir=True,col=(30,34,38),r=8,m=60);s.disc('front',cx-.012,cz+.014,r*.4,mir=True,col=(235,240,245),r=8)
  def grille(P,n_,bar=(150,152,155)):
    s.fill('front',P,col=(10,10,10),r=190,m=0,h=66);z0,z1=min(z for _,z in P),max(z for _,z in P)
    for k in range(1,n_):
      z=z0+(z1-z0)*k/n_;w=max(abs(x) for x,q in P)*(.96-.1*abs(k/n_-.5));s.fill('front',[(-w,z),(w,z)],col=(38,38,40),r=90,m=60,h=110,line=.012)
  def low(z0,z1,w,fog=True):
    grille([(-w,z0),(-w*.92,z1),(w*.92,z1),(w,z0)],4)
    if fog:s.fill('front',[(w+.05,z0+.02),(w+.07,z1),(w+.24,z1+.03),(w+.2,z0+.05)],mir=True,**{**K,'h':80});s.disc('front',w+.14,(z0+z1)/2+.02,.036,mir=True,col=(225,228,230),r=10,m=90)
  if n=='hatch':grille([(-.4,.60),(-.36,.72),(.36,.72),(.4,.6),(.3,.5),(-.3,.5)],5);s.fill('front',[(-.37,.61),(0,.585),(.37,.61)],**CR,line=.016);s.disc('front',0,.625,.045,**CR);lampf([(.42,.66),(.47,.77),(.62,.85),(.74,.88),(.75,.74),(.66,.66)],.56,.735);low(.29,.43,.42)
  if n=='sedan':grille([(-.42,.58),(-.4,.71),(.4,.71),(.42,.58),(.34,.49),(-.34,.49)],6);s.fill('front',[(-.42,.58),(-.4,.71),(.4,.71),(.42,.58),(.34,.49),(-.34,.49),(-.42,.58)],**CR,line=.018);s.disc('front',0,.62,.045,**CR);lampf([(.43,.64),(.46,.72),(.62,.79),(.77,.81),(.76,.7),(.66,.63)],.57,.70,.05);low(.28,.41,.45)
  if n=='suv':grille([(-.5,.70),(-.48,.92),(.48,.92),(.5,.7),(.42,.64),(-.42,.64)],4);[s.fill('front',[(-.49,z),(.49,z)],**CR,line=.02) for z in(.76,.85)];s.disc('front',0,.81,.05,**CR);lampf([(.52,.82),(.52,.93),(.7,1.0),(.8,1.0),(.8,.85),(.7,.8)],.63,.885);s.fill('front',[(-.9,.3),(-.9,.52),(.9,.52),(.9,.3)],**K);low(.38,.52,.45);s.fill('front',[(-.42,.33),(.42,.33)],col=(140,142,145),r=90,m=150,line=.05)
  if n=='van':s.fill('front',[(-.68,.72),(-.68,.86),(.68,.86),(.68,.72)],**K);s.rbox('front',.4,.64,.71,.87,.02,mir=True,**{**CR,'r':50});s.rbox('front',.42,.62,.725,.855,.02,mir=True,col=(190,196,200),r=12,m=110);s.disc('front',.52,.79,.05,mir=True,col=(120,124,126),r=8,m=150);s.disc('front',0,.79,.045,**CR);s.fill('front',[(-.74,.26),(-.74,.5),(.74,.5),(.74,.26)],**K);s.rbox('front',.5,.6,.55,.59,.01,mir=True,**gt((200,90,10)))
  num=['MH 12 KN 4827','MH 14 GH 9035','MH 12 SQ 1168','MH 12 DE 7340'][list(CARS).index(n)];s.plate('front',0,.44 if n!='suv' else .57,num)
  if n!='van':s.fill('front',[(-.8,zf*.62+.03),(-.3,.475),(.3,.475),(.8,zf*.62+.03)],h=108,line=.008)
  # --- rear
  B0,B1=c['bl'];s.fill('rear',[(-(gw(B1)-.07),zt(B1)+.0),(-(gw(B0)-.075),zt(B0)-.035),(gw(B0)-.075,zt(B0)-.035),(gw(B1)-.07,zt(B1))],**{**K,'h':118})
  if n!='sedan':
    q=[(-(gw(B1)-.1),zt(B1)+.03 if n!='van' else 1.12),(-(gw(B0)-.1),zt(B0)-.07),(gw(B0)-.1,zt(B0)-.07),(gw(B1)-.1,zt(B1)+.03 if n!='van' else 1.12)];s.fill('rear',q,**GLASS);[s.fill('rear',[(q[0][0]+.05,z),(-q[0][0]-.05,z)],col=(60,38,20),r=14,line=.004) for z in np.linspace(q[0][1]+.03,q[1][1]-.03,9)];s.fill('rear',[(-.05,q[0][1]),(.32,q[0][1]+.05)],**{**K,'h':170},line=.016)
    s.fill('rear',[(-.62,q[1][1]+.03),(-.66,1.0),(-.58,.62),(.58,.62),(.66,1.0),(.62,q[1][1]+.03)],**SH,line=.009)
  RL=lambda P:(s.fill('rear',P,mir=True,**{**K,'h':90}),s.fill('rear',[((x-np.mean([q[0] for q in P]))*.92+np.mean([q[0] for q in P]),(z-np.mean([q[1] for q in P]))*.93+np.mean([q[1] for q in P])) for x,z in P],mir=True,**gt((120,5,6))))
  if n=='hatch':RL([(.56,.78),(.6,1.02),(.75,1.06),(.8,.8),(.74,.74)]);s.disc('rear',.685,.84,.035,mir=True,**gt((210,205,200)));s.disc('rear',.69,.92,.03,mir=True,**gt((205,95,12)))
  if n=='sedan':RL([(.44,.8),(.45,.96),(.76,.99),(.82,.84),(.74,.78)]);s.rbox('rear',.5,.62,.82,.86,.01,mir=True,**gt((210,205,200)));s.fill('rear',[(-.43,.93),(.43,.93)],**CR,line=.025);s.fill('rear',[(-.62,1.03),(-.6,.6),(.6,.6),(.62,1.03)],**SH,line=.009)
  if n=='suv':RL([(.62,.86),(.63,1.14),(.8,1.2),(.86,.98),(.8,.84)]);s.rbox('rear',.67,.78,.89,.94,.01,mir=True,**gt((210,205,200)));s.fill('rear',[(-.9,.3),(-.9,.56),(.9,.56),(.9,.3)],**K);s.fill('rear',[(-.4,.4),(.4,.4)],col=(140,142,145),r=90,m=150,line=.07)
  if n=='van':RL([(.55,.62),(.55,.92),(.7,.92),(.7,.62)]);s.rbox('rear',.57,.68,.7,.77,.01,mir=True,**gt((210,205,200)));s.rbox('rear',.57,.68,.63,.69,.01,mir=True,**gt((205,95,12)));s.fill('rear',[(-.74,.26),(-.74,.46),(.74,.46),(.74,.26)],**K)
  zp={'hatch':.70,'sedan':.72,'suv':.82,'van':.55}[n];s.rbox('rear',-.3,.3,zp-.075,zp+.085,.02,h=104);s.plate('rear',0,zp-.005,num);s.disc('rear',0,zp+.16,.04,**CR);s.rbox('rear',.5,.66,.36,.395,.01,mir=True,**gt((130,8,8)));s.fill('rear',[(-.86,.56 if n!='van' else .48),(.86,.56 if n!='van' else .48)],**SH,line=.008);s.text('rear',-.46,zp+.02,{'hatch':'VXi','sedan':'VDi','suv':'RxL','van':'5 STR'}[n],.045,(150,152,155))
  return s
def finish(s,c,rng):
  Z=(CW,CH);A=lambda q:np.asarray(q.resize(Z,Image.LANCZOS),'f4')/255;col,t,r,m,h,a=map(A,(s.col,s.t,s.r,s.m,s.h,s.a))
  no=gf(rng.normal(size=(CH,CW)),6);no/=no.std();n2=gf(rng.normal(size=(CH,CW)),(18,2));n2/=n2.std() # film of road dust, heavier low down
  yy=np.arange(CH)[:,None]*np.ones((1,CW));z=np.where(yy<424,(414-yy)/PX,np.where(yy<848,(838-yy)/PX,9));du=np.clip((.75-z)/.55,0,1)**1.4*(.42+.1*no+.07*n2);du=np.clip(du+np.where(z>8,.035+.01*no,.02),0,.7);gl=(r<.08)&(t<.5);du=np.where(gl,du*.35,np.where(t<.5,du*.4,du))[...,None]
  col=(col**2.2)*(1-du)+np.array([.23,.175,.12])*du;t=t*(1-du[...,0]);r=np.clip(r+du[...,0]*1.1,0,1);m=m*(1-du[...,0]);hh=gf(h,.7);gx=(np.roll(hh,-1,1)-np.roll(hh,1,1))*3.2;gy=(np.roll(hh,-1,0)-np.roll(hh,1,0))*3.2;k=np.sqrt(gx**2+gy**2+1)
  return np.dstack([np.clip(col,0,1)**(1/2.2),a]),np.dstack([t,r,m]),np.dstack([-gx/k*.5+.5,gy/k*.5+.5,1/k*.5+.5])
def wheeltex(steel):
  S=192*4;I=Image.new('RGB',(S,S),(12,12,12));O=Image.new('RGB',(S,S),(0,235,0));d,e=ImageDraw.Draw(I),ImageDraw.Draw(O);c=S/2;D=lambda r,f,o:(d.ellipse((c-r*c,c-r*c,c+r*c,c+r*c),fill=f),e.ellipse((c-r*c,c-r*c,c+r*c,c+r*c),fill=o))
  D(.99,(17,17,17),(0,225,0));D(.90,(22,22,22),(0,215,0));D(.70,(150,152,155),(0,70,190));D(.655,(14,14,14),(0,200,20))
  if steel:D(.64,(120,122,124),(0,110,130));[d.ellipse((c+math.cos(q)*c*.44-c*.07,c+math.sin(q)*c*.44-c*.07,c+math.cos(q)*c*.44+c*.07,c+math.sin(q)*c*.44+c*.07),fill=(10,10,10)) for q in np.arange(10)*.6283]
  else:
    for k in range(5):
      q=k*1.2566-1.5708
      for off in(-.13,.13):P=[(c+math.cos(q+off*2.2)*c*.12,c+math.sin(q+off*2.2)*c*.12),(c+math.cos(q+off-.075)*c*.67,c+math.sin(q+off-.075)*c*.67),(c+math.cos(q+off+.075)*c*.67,c+math.sin(q+off+.075)*c*.67)];d.polygon(P,fill=(168,170,173));e.polygon(P,fill=(0,75,190))
  D(.17,(130,132,135),(0,80,180));D(.10,(60,62,64),(0,90,120));return I.resize((192,192),Image.LANCZOS),O.resize((192,192),Image.LANCZOS)
def mesh(n,c,ns,nt,wn):
  G=shell(c,ns,nt);V=[];N=[];U=[];I=[];s=Paint.__new__(Paint);col=list(CARS).index(n);ox,oy=(col%2)*CW,(col//2)*CH
  gu,gv=np.gradient(G,axis=0),np.gradient(G,axis=1);nr=np.cross(gu,gv);nr/=np.linalg.norm(nr,axis=2,keepdims=True)+1e-9;ctr=G-np.array([0,0,.8]);nr*=np.where((nr*ctr).sum(2,keepdims=True)<0,-1,1);nr[:,0]=[0,0,-1];nr[:,-1,0]=0;nr/=np.linalg.norm(nr,axis=2,keepdims=True)+1e-9
  def panel(q,m):
    ax,ay,az=abs(m[0]),abs(m[1]),abs(m[2])
    if m[2]<-.75:return 'black'
    if ax>.62 and ax>=ay*.9 and ax>az*.62:return 'side'
    if az*.92>ay and az>.2:return 'top'
    if ay>=ax*.8:return 'front' if m[1]<0 else 'rear'
    return 'side'
  key={}
  def vert(sg,i,j,p):
    k=(sg,i,j,p)
    if k in key:return key[k]
    x,y,z=G[i,j];x*=sg;q=(y,z) if p=='side' else (x,z) if p in('front','rear') else (y,abs(x))
    if p=='black':u,v=512,412
    else:u,v=Paint.uv(s,p,*q)
    key[k]=len(V);V.append((x,y,z));N.append((nr[i,j,0]*sg,nr[i,j,1],nr[i,j,2]));U.append((ox+np.clip(float(u),2,CW-2),oy+np.clip(float(v),2,CH-2)));return key[k]
  for sg in(1,-1):
    for i in range(ns-1):
      for j in range(nt-1):
        m=nr[i:i+2,j:j+2].mean((0,1));p=panel(G[i,j],m);a,b,d,e=[vert(sg,*q,p) for q in((i,j),(i+1,j),(i+1,j+1),(i,j+1))];I+=[(a,b,d),(a,d,e)] if sg>0 else [(a,d,b),(a,e,d)]
    for i,p in((0,'front'),(ns-1,'rear')): # end caps
      cn=-1 if i==0 else 1;K=[];[(K.append(len(V)),V.append((G[i,j,0]*sg,G[i,j,1],G[i,j,2])),N.append(tuple(np.array([nr[i,j,0]*sg*.5,cn,max(0,nr[i,j,2])*.5])/np.linalg.norm([nr[i,j,0]*.5,cn,max(0,nr[i,j,2])*.5]))),U.append((ox+float(Paint.uv(s,p,G[i,j,0]*sg,G[i,j,2])[0]),oy+float(Paint.uv(s,p,0,G[i,j,2])[1])))) for j in range(nt)];x=len(V);z=G[i,:,2].mean();u,v=Paint.uv(s,p,0,z);V.append((0,G[i,0,1],z));N.append((0,-1 if i==0 else 1,0));U.append((ox+float(u),oy+float(v)));I+=[(x,K[j],K[j+1]) if (sg>0)==(i>0) else (x,K[j+1],K[j]) for j in range(nt-1)]
  W=c['W']/2;wr=c['wr'];blk=(ox+512.,oy+412.);tx=(ox+CW-196,oy+CH-196)
  def ring(P,cy,sg): # lathe about the axle: (x offset outward, radius, u radius or None)
    b=len(V)
    for k in range(wn+1):
      q=k*6.28319/wn
      for a,(x,r,ur) in enumerate(P):
        V.append((sg*x,cy+math.cos(q)*r,wr+math.sin(q)*r));o=P[min(a+1,len(P)-1)];l=P[max(a-1,0)];dx,dr=o[0]-l[0],o[1]-l[1];nn=np.array([-dr,dx]);nn=nn/(np.linalg.norm(nn)+1e-9);N.append((sg*nn[0],math.cos(q)*nn[1],math.sin(q)*nn[1]));U.append((tx[0]+96+math.cos(q)*94*ur,tx[1]+96+math.sin(q)*94*ur))
    for k in range(wn):
      for a in range(len(P)-1):
        A,B,C,D=b+k*len(P)+a,b+k*len(P)+a+1,b+(k+1)*len(P)+a+1,b+(k+1)*len(P)+a;I.extend([(A,B,C),(A,C,D)] if sg>0 else [(A,C,B),(A,D,C)])
  for cy in c['wb']:
    for sg in(1,-1):
      xo=W-.028;ring([(xo-.19,wr*.86,.95),(xo-.185,wr*.98,.97),(xo-.16,wr,.98),(xo-.03,wr,.98),(xo-.005,wr*.965,.95),(xo,wr*.86,.86),(xo-.006,wr*.7,.71),(xo-.03,wr*.66,.655),(xo-.045,wr*.3,.3),(xo-.03,wr*.14,.14),(xo-.028,0,0)],cy,sg)
      # wheel well: a dark half drum behind the cut arch
      b=len(V);R=c['arch']+.01;m=9
      for k in range(m+1):
        q=-.25+k*(math.pi+.5)/m
        for x in(W-.045,W-.36):V.append((sg*x,cy+math.cos(q)*R,wr+.01+math.sin(q)*R));N.append((0,-math.cos(q),-math.sin(q)));U.append(blk)
      for k in range(m):A=b+k*2;I.extend([(A,A+1,A+3),(A,A+3,A+2),(A,A+3,A+1),(A,A+2,A+3)])
  # mirrors
  gy=c['ws'][0]+.3;gz=float(F(c['belt'])(gy))+.09;pt=(ox+512+gy*PX,oy+414-.62*PX)
  for sg in(1,-1):
    b=len(V);r,sl=(8,6) if ns>40 else (6,4)
    for i in range(sl+1):
      t=-math.pi/2+math.pi*i/sl
      for k in range(r):
        q=k*6.28319/r;d=np.array([math.sin(t),math.cos(t)*math.cos(q),math.cos(t)*math.sin(q)]);V.append((sg*(W+.06+d[0]*.105),gy-.02+d[1]*.055,gz+d[2]*.065));N.append((sg*d[0],d[1],d[2]));U.append(blk if n=='van' or d[1]>.45 else pt)
    for i in range(sl):
      for k in range(r):A,B,C,D=b+i*r+k,b+i*r+(k+1)%r,b+(i+1)*r+(k+1)%r,b+(i+1)*r+k;I.extend([(A,B,C),(A,C,D)] if sg<0 else [(A,C,B),(A,D,C)])
  V,N,U,I=np.array(V,'f4'),np.array(N,'f4'),np.array(U,'f4'),np.array(I);fn=np.cross(V[I[:,1]]-V[I[:,0]],V[I[:,2]]-V[I[:,0]]);bad=(fn*N[I].mean(1)).sum(1)<0;I[bad]=I[bad][:,::-1];ok=np.linalg.norm(fn,axis=1)>1e-9;I=I[ok]
  return V,N,U/np.array([CW*2,CH*2]),I
if __name__=='__main__':
  A=[np.zeros((CH*2,CW*2,k),'f4') for k in(4,3,3)];rng=np.random.default_rng(3);H=[];blob=b''
  def put(a):
    global blob
    blob+=b'\0'*(-len(blob)%4);o=len(blob);blob+=a.tobytes();return [o,int(a.size)]
  for k,(n,c) in enumerate(CARS.items()):
    T=list(finish(draw(n,c,None),c,rng));w,o=wheeltex(n=='van');T[0][-196:-4,-196:-4,:3]=np.asarray(w,'f4')/255;T[0][-196:-4,-196:-4,3]=1;T[1][-196:-4,-196:-4]=np.asarray(o,'f4')/255;T[2][-196:-4,-196:-4]=[.5,.5,1];T[0][408:418,500:524]=[.02,.02,.02,1];T[1][408:418,500:524]=[0,.9,0]
    y,x=(k//2)*CH,(k%2)*CW
    for a,t in zip(A,T):a[y:y+CH,x:x+CW]=t
    e=dict(name=n,len=c['L'],wid=c['W'])
    for l,q in(('hi',(56,40,28)),('lo',(24,20,12))):
      V,N,U,I=mesh(n,c,*q);P=np.c_[V[:,0],V[:,2],-V[:,1]];M=np.c_[N[:,0],N[:,2],-N[:,1]];e[l]=dict(tris=len(I),nv=len(V),p=put(np.round(P/2.5*32767).astype('<i2')),n=put(np.round(M*127).astype('i1')),t=put(np.round(np.clip(np.c_[U[:,0],1-U[:,1]],0,1)*65535).astype('<u2')),i=put(I.astype('<u2').ravel()));print(n,l,'tris',len(I),'verts',len(V))
    H.append(e)
  j=json.dumps(H,separators=(',',':')).encode();j+=b' '*(-len(j)%4);open(OUT+'/m/cars.bin','wb').write(gzip.compress(np.array([len(j)],'<u4').tobytes()+j+blob,9))
  q=lambda a:Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1'));C,O,N=q(A[0][...,:3]),q(np.dstack([A[1][...,0],A[1][...,1],A[1][...,2]])),q(np.dstack([A[2][...,:2],A[0][...,3]])) # normal.b carries the wheel-arch cut-out
  for sf,z in(('',1),('_s',2)):
    for i,m,Q in((C,'col',86),(O,'orm',84),(N,'nrm',88)):i.resize((CW*2//z,CH*2//z),Image.LANCZOS).save(f'{OUT}/t/car_{m}{sf}.webp',quality=Q,method=6)
  if len(sys.argv)>2:C.save(sys.argv[2])
