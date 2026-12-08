from lib import *
import math
def circ(c,x,y,r,col): c.ell(x,y,r,r,col)
def crenel(c,x0,x1,y,h,col,n):
    w=(x1-x0)/(2*n+1); x=x0
    while x+w<=x1+1e-6:
        c.rect(x,y,x+w,y+h,col); x+=2*w

@site('z-bru-atomium','brussels','האטומיום','Atomium',50.89472,4.34111,300,3.0)
def atomium(c):
    k=c.k; R=33.56; ph=math.radians(20); r=9
    N=[]  # (name,x,z,depth)
    N.append(('b',0,9,0)); N.append(('c',0,44.6,0)); N.append(('t',0,80.2,0))
    low=[];up=[]
    for i in range(3):
        th=math.radians(90)+ph+math.radians(120*i); low.append((R*math.cos(th),32.73,math.sin(th),th))
        th2=math.radians(150)+ph+math.radians(120*i); up.append((R*math.cos(th2),56.47,math.sin(th2),th2))
    pts=[('b',0,9,0),('c',0,44.6,0),('t',0,80.2,0)]+[('l%d'%i,)+tuple(low[i][:3]) for i in range(3)]+[('u%d'%i,)+tuple(up[i][:3]) for i in range(3)]
    P={p[0]:p for p in pts}
    # fix tuple order: (name,x,z,depth)
    def X(n): return P[n][1]
    def Z(n): return P[n][2]
    def Dp(n): return P[n][3]
    edges=[]
    for i in range(3): edges.append(('b','l%d'%i))
    for i in range(3):
        for j in range(3):
            da=(math.degrees(up[j][3])-math.degrees(low[i][3]))%360
            if abs(da-60)<1 or abs(da-300)<1: edges.append(('l%d'%i,'u%d'%j))
    for j in range(3): edges.append(('u%d'%j,'t'))
    for n in P:
        if n!='c': edges.append(('c',n))
    # support columns under lower spheres
    steel='#9aa1a8'; dk='#7b838b'
    for i in range(3):
        n='l%d'%i
        c.line([(X(n),0),(X(n),Z(n))],dk,2.4*k)
    for a,b in edges:
        c.line([(X(a),Z(a)),(X(b),Z(b))],steel,3.0*k)
    for n in sorted(P,key=lambda n:Dp(n)):
        x,z=X(n),Z(n)
        circ(c,x,z,r,'#7c848c'); circ(c,x-0.08*r,z+0.08*r,r*0.93,'#b4bac0')
        circ(c,x-0.18*r,z+0.18*r,r*0.62,'#c9ced3'); circ(c,x-0.36*r,z+0.42*r,r*0.2,'#eceff1')
    c.line([(0,89.2),(0,102)],'#8a9198',1.0*k)

@site('z-brg-belfry','bruges','מגדל הפעמונים של ברוז\'','Belfry of Bruges',51.20833,3.22472,250,3.0)
def belfry(c):
    br='#8d5a43'; br2='#7a4b38'; stn='#c4b9a2'; d='#3e2a22'
    c.rect(-22,0,22,21,br); c.shade(12,0,22,21,0.08)
    for i in range(7): c.arch(-18.5+i*6.2,3,2.4,8,d)
    c.rect(-22,21,22,22,stn)
    c.poly([(-22,22),(22,22),(14,28),(-14,28)],'#5a4a44')
    c.rect(-8.5,0,8.5,47,br); c.shade(3.5,0,8.5,47,0.1)
    for y in (13,25,36):
        c.rect(-8.8,y,8.8,y+0.7,stn)
    for y in (8,18,29,40):
        c.arch(0,y,1.4,5,d)
    c.arch(0,22,3.0,8,d)
    c.rect(-9.3,47,9.3,48.4,stn)
    c.rect(-6.4,48.4,6.4,69,br2); c.shade(2.5,48.4,6.4,69,0.1)
    for x in (-3.4,0,3.4): c.arch(x,52,2.0,9,d)
    for x in (-3.4,0,3.4): c.arch(x,62,1.6,5,d)
    c.rect(-7.2,69,7.2,70,stn)
    c.rect(-7,70,7,74,stn)
    crenel(c,-7,7,74,2.2,stn,4)
    for x in (-6.6,6.6): c.cone(x,70,0.9,83,stn)
@site('z-cph-radhus','copenhagen','בית העירייה של קופנהגן','Copenhagen City Hall',55.67528,12.57028,300,2.2)
def cphhall(c):
    br='#9c4a3a'; st='#c9c0ac'; grn='#6f9c88'; d='#3a2a26'
    c.rect(-45,0,45,26,br); c.shade(32,0,45,26,0.07)
    for i in range(15): c.arch(-42+i*6,1,2.6,7,d)
    for i in range(15): c.rect(-42+i*6-1,12,-42+i*6+1,16,d); c.rect(-42+i*6-1,19,-42+i*6+1,23,d)
    c.rect(-45,26,45,27.2,st)
    c.poly([(-46,27.2),(46,27.2),(38,36),(-38,36)],grn)
    c.rect(-5,10,5,13,st); c.rect(-4,13,4,14,'#d4b24a'); c.rect(-0.7,14,0.7,18,'#d4b24a')
    c.rect(-6.5,0,6.5,70,br); c.shade(3,0,6.5,70,0.1)
    c.rect(-7,70,7,71.2,st)
    for y in (22,34,46,58): c.rect(-7,y,7,y+0.6,st)
    for y in (30,42,54): c.arch(0,y,1.6,6,d)
    circ(c,0,62,3.6,'#e8e2cc'); circ(c,0,62,3.0,'#f3efe0'); c.line([(0,62),(0,64.2)],d,1.0); c.line([(0,62),(1.6,62)],d,1.0)
    c.rect(-5.2,71.2,5.2,84,br); c.shade(2.5,71.2,5.2,84,0.1)
    for x in (-2.4,0,2.4): c.arch(x,74,1.5,7,d)
    c.rect(-5.8,84,5.8,85,st)
    c.rect(-4.4,85,4.4,91,grn)
    c.poly([(-4.4,91),(4.4,91),(0,105)],grn)
    c.line([(0,105),(0,105.6)],'#d4b24a',0.8)
@site('z-osl-radhus','oslo','בית העירייה של אוסלו','Oslo City Hall',59.9117639,10.7335833,300,2.5)
def oslohall(c):
    br='#a05a45'; st='#c7b9a3'; d='#3a2a26'
    c.rect(-46,0,46,24,br); c.shade(34,0,46,24,0.07)
    for i in range(11): c.arch(-40+i*8,2,3,9,d)
    c.rect(-46,24,46,25.2,st)
    c.rect(-15,25.2,15,30,br)
    c.rect(-31,0,-14,66,br); c.shade(-20,0,-14,66,0.1)
    c.rect(14,0,31,63,br); c.shade(24,0,31,63,0.1)
    for tx,h in ((-22.5,66),(22.5,63)):
        for y in (34,46,56): c.rect(tx-5,y,tx-3.2,y+6,d); c.rect(tx+3.2,y,tx+5,y+6,d)
        c.rect(tx-8.8,h-1.6,tx+8.8,h,st)
    circ(c,-22.5,50,3.4,'#e6dfc9'); c.line([(-22.5,50),(-22.5,52.4)],d,1.0)
    c.arch(0,2,6,13,d)
    for x in (-9,9): c.rect(x-1.2,8,x+1.2,18,st)
@site('z-dub-spire','dublin','צריח דבלין','Spire of Dublin',53.34972,-6.26028,250,3.4)
def spire(c):
    c.rect(-2.2,0,2.2,0.5,'#8e949a')
    c.poly([(-1.5,0.5),(1.5,0.5),(0.075,120),(-0.075,120)],'#c4c9ce')
    c.poly([(0.1,0.5),(1.5,0.5),(0.075,120)],'rgba(0,0,0,0.14)')
@site('z-edi-scott','edinburgh','אנדרטת סקוט','Scott Monument',55.952415,-3.193278,200,3.4)
def scott(c):
    s='#6e6a64'; s2='#8a857c'; d='#3a3733'; w='#e9e6df'
    for i,(hw,y) in enumerate(((11,0),(10,1),(9,2))): c.rect(-hw,y,hw,y+1,s2)
    c.rect(-8.2,3,8.2,24,s); c.shade(4,3,8.2,24,0.1)
    c.poly([(-5.2,3),(5.2,3),(5.2,17),(0,21.5),(-5.2,17)],d)
    c.rect(-1.4,3,1.4,8,w); circ(c,0,9,1.0,w); c.rect(-2.4,3,-1.4,5.5,w)
    c.rect(-9.2,24,9.2,26,s2)
    for x in (-8.6,8.6): c.cone(x,26,0.9,32,s2)
    c.rect(-5.4,26,5.4,48,s); c.shade(2.7,26,5.4,48,0.1)
    for y in (31,38,44): c.arch(0,y,1.4,5,d)
    c.rect(-6.4,48,6.4,49.6,s2)
    for x in (-5.8,5.8): c.cone(x,49.6,0.7,56,s2)
    c.rect(-3.6,49.6,3.6,52,s)
    c.poly([(-3.6,52),(3.6,52),(0,61.11)],s)
    c.line([(0,52),(0,61.1)],s2,0.5)
@site('z-ath-parthenon','athens','הפרתנון','Parthenon',37.9715,23.7266,300,6.0)
def parthenon(c):
    m='#d8ceb8'; sh='#bfb49c'; d='#6a5f4c'
    c.poly([(-27,0),(-19,8),(19,8),(27,0)],'#8c7f66')
    for i,(hw,y) in enumerate(((16.4,8),(16.0,9.0),(15.6,10.0))): c.rect(-hw,y,hw,y+1.0,m)
    base=11.0
    for i in range(8):
        x=-14.95+i*4.27
        c.rect(x-0.95,base,x+0.95,base+10.4,m); c.rect(x+0.1,base,x+0.95,base+10.4,sh)
        c.rect(x-1.15,base+10.4,x+1.15,base+10.9,sh)
    c.rect(-15.9,base+10.9,15.9,base+13.4,m)
    for i in range(10): c.rect(-14.4+i*3.2,base+11.5+0.6,-14.4+i*3.2+1.6,base+13.0,sh)
    c.rect(-16.2,base+13.4,16.2,base+14.0,sh)
    c.poly([(-16.2,base+14),(16.2,base+14),(0,base+17.9)],m)
    c.poly([(-13.6,base+14.5),(13.6,base+14.5),(0,base+17.0)],d)
    c.rect(-15.6,base,15.6,base+0.01,d)
@site('z-ist-galata','istanbul','מגדל גלאטה','Galata Tower',41.0256556,28.9741556,250,4.2)
def galata(c):
    s='#c6b894'; s2='#b5a681'; d='#4a3f2e'; rf='#6c6761'
    c.poly([(-8.8,0),(8.8,0),(8.1,49),(-8.1,49)],s); c.shade(3.5,0,8.8,49,0.1)
    for y in (6,15,24,33,41): c.arch(0,y,1.1,3.4,d)
    c.rect(-8.4,48,8.4,49.4,s2)
    c.rect(-10.4,49.4,10.4,51.65,s2)
    for x in range(-9,10,3): c.rect(x-0.6,48.6,x+0.6,49.4,d)
    c.rect(-10.6,51.65,10.6,52.4,'#7c6f58')
    c.rect(-7.4,52.4,7.4,56,s); c.shade(3.5,52.4,7.4,56,0.1)
    for x in (-4.2,-1.4,1.4,4.2): c.arch(x,53,1.2,2.6,d)
    c.poly([(-8.2,56),(8.2,56),(0,62.59)],rf)
@site('z-war-pkin','warsaw','ארמון התרבות והמדע','Palace of Culture and Science',52.23167,21.00639,350,1.7)
def pkin(c):
    st='#bdb2a0'; sh='#a69b89'; d='#4a443c'; gold='#d6b768'
    c.rect(-62,0,62,32,st); c.shade(44,0,62,32,0.07)
    for i in range(14): c.arch(-57+i*8.8,2,3.4,12,d)
    c.rect(-62,32,62,33.4,sh)
    for sx in (-1,1):
        c.rect(sx*52-8,33.4,sx*52+8,56,st); c.rect(sx*52-6,56,sx*52+6,70,st); c.rect(sx*52-4,70,sx*52+4,82,st)
        c.cone(sx*52,82,2.2,92,sh)
    c.rect(-36,33.4,36,48,st)
    c.rect(-26,48,26,64,st); c.shade(16,48,26,64,0.08)
    c.rect(-20,64,20,86,st)
    c.rect(-15.5,86,15.5,112,st)
    for x in (-9,0,9): c.arch(x,90,3,12,d)
    c.rect(-16.2,112,16.2,113.2,sh)
    c.rect(-11.6,113.2,11.6,140,st); c.shade(6,113.2,11.6,140,0.08)
    for sx in (-1,1): circ(c,sx*0,126,3.15,'#ece6d3')
    c.rect(-8.6,140,8.6,162,st)
    c.rect(-9.2,162,9.2,163.2,sh)
    c.rect(-6.6,163.2,6.6,187.68,st); c.shade(3,163.2,6.6,187.68,0.08)
    c.rect(-7.4,187.68,7.4,189,sh)
    c.poly([(-4,189),(4,189),(0.5,225),(-0.5,225)],sh)
    c.line([(0,225),(0,237)],'#8a8a8a',0.6)
@site('z-rkv-hallgrims','reykjavik','הלגרימסקירקיה','Hallgrímskirkja',64.1417,-21.9266,250,4.4)
def hallg(c):
    cn='#d9d6d0'; sh='#bfbbb4'; d='#4a4742'
    steps=[(8,14),(10.5,20),(13,28),(15.5,36),(18,43),(20.5,50)]
    for sx in (-1,1):
        for hw,h in steps:
            x0=sx*hw
            c.rect(min(x0,sx*(hw-2.5)),0,max(x0,sx*(hw-2.5)),h,cn)
        c.rect(min(sx*8,sx*26),0,max(sx*8,sx*26),7,cn)
    for sx in (-1,1):
        c.poly([(sx*6.2,50),(sx*8,50),(sx*8,14),(sx*6.2,14)],sh)
    c.rect(-8,0,8,56,cn); c.shade(3,0,8,56,0.08)
    c.arch(0,0,7,13,d)
    for x in (-4.4,0,4.4): c.rect(x-0.45,18,x+0.45,50,sh)
    c.rect(-6.6,56,6.6,66,cn)
    for x in (-3.4,0,3.4): c.rect(x-0.7,57,x+0.7,66,d)
    c.rect(-7.2,66,7.2,67,sh)
    c.poly([(-6.4,67),(6.4,67),(0.6,74.5),(-0.6,74.5)],cn)
    c.poly([(0,67),(6.4,67),(0.6,74.5)],'rgba(0,0,0,0.1)')
