import math
Z=16; LON0,LAT0=73.8553,18.5196; C=40075016.685578488; TM=C/2**Z; K=math.cos(math.radians(LAT0)); S=TM*K; HG=40
def merc(lon,lat): return lon/360*C, math.log(math.tan(math.pi/4+math.radians(lat)/2))*C/(2*math.pi)
OX,OY=merc(LON0,LAT0)
def tile(lon,lat): x,y=merc(lon,lat); return int((x+C/2)/TM),int((C/2-y)/TM)
TX0,TY0=tile(73.685,18.625); TX1,TY1=tile(73.985,18.425); NX,NY=TX1-TX0+1,TY1-TY0+1
MX0=TX0*TM-C/2; MY1=C/2-TY0*TM
LX0=(MX0-OX)*K; LZ0=(OY-MY1)*K   # local metres (x east, z south) of the grid's NW corner
