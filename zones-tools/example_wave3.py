from lib import *
import math
def crenel(c,x0,x1,y,h,col,n):
    w=(x1-x0)/(2*n+1); x=x0
    while x+w<=x1+1e-6:
        c.rect(x,y,x+w,y+h,col); x+=2*w

@site('z-lis-belem','lisbon','מגדל בלם','Belém Tower',38.69167,-9.21611,250,5.0)
def belem(c):
    st='#e4dcc6'; d='#8a7f6a'
    wat='#6d8fa0'
    c.rect(-26,0,26,1.5,wat)
    c.poly([(-22,1.5),(22,1.5),(22,7),(-22,7)],st); c.shade(14,1.5,22,7,0.08)
    for i in range(11): c.poly([(-21+i*4,7),(-18.6+i*4,7),(-19.8+i*4,9.2)],'#d6cdb4')
    c.rect(-6.5,7,6.5,29,st); c.shade(3,7,6.5,29,0.09)
    c.rect(-7,29,7,30,'#d6cdb4')
    for x in (-6.4,6.4):
        c.rect(x-1.1,22,x+1.1,29,'#d6cdb4'); c.ell(x,29,1.1,1.5,'#cbc2a8',top=True)
    c.rect(-5,15,5,19.5,'#d9d0b8')
    for i in range(7): c.arch(-4.2+i*1.4,15.4,1.0,3.4,d)
    for y in (10,24): 
        for x in (-3,0,3): c.rect(x-0.4,y,x+0.4,y+2.4,d)
    crenel(c,-6.5,6.5,29.6,0.8,st,3)
@site('z-lis-santajusta','lisbon','מעלית סנטה ז\'וסטה','Santa Justa Lift',38.71222,-9.13944,200,3.4)
def justa(c):
    fe='#4a4a46'
    c.rect(-4.5,0,-3.5,38,fe); c.rect(3.5,0,4.5,38,fe)
    for i in range(7):
        y=i*5.4
        c.line([(-4,y),(4,y+5.4)],fe,0.5); c.line([(4,y),(-4,y+5.4)],fe,0.5)
        c.rect(-4.5,y+5.0,4.5,y+5.5,fe)
    c.rect(-5,38,5,39.2,fe)
    c.rect(-4.6,39.2,4.6,44,'#5a5a56')
    for x in (-3.2,-1.1,1.1,3.2): c.arch(x,39.6,1.4,3.6,'#8f98a0')
    c.poly([(-5.2,44),(5.2,44),(0,46)],fe)
    c.line([(0,46),(0,48)],fe,0.5)
    c.rect(4.5,28,26,29.2,fe); c.rect(4.5,29.2,26,30,'#6a6a64')
    for x in range(6,26,3): c.line([(x,28),(x,30)],fe,0.4)
@site('z-opo-clerigos','porto','מגדל קלריגוס','Clérigos Tower',41.145667,-8.614583,200,2.2)
def clerigos(c):
    st='#c9c3b4'; d='#6a6358'
    c.rect(-10,0,10,16,st); c.shade(6,0,10,16,0.08)
    c.poly([(-11,16),(11,16),(0,21)],'#bdb7a8')
    c.arch(0,0,4,9,d)
    for x in (-6.5,6.5): c.arch(x,6,2.2,5,d)
    c.rect(-3.8,16,3.8,34,st); c.shade(1.5,16,3.8,34,0.08)
    for i in range(6):
        y=18+i*(57.0-18)/6 if False else 0
    c.rect(-3.8,34,3.8,60,st)
    for y in (24,36,46,56): c.rect(-4.3,y,4.3,y+0.8,'#b4ae9f')
    for y in (27,39,49): c.arch(0,y,1.6,5,d)
    c.rect(-3.1,60,3.1,66,'#bdb7a8'); c.arch(0,61,2.2,4.5,d)
    c.rect(-3.6,66,3.6,67,'#b4ae9f')
    c.poly([(-2.6,67),(2.6,67),(0,73.5)],'#a8a295')
    c.line([(0,73.5),(0,75.6)],'#8a8478',0.5)
@site('z-sev-giralda','seville','הג\'ילדה','Giralda',37.386194,-5.992417,250,1.7)
def giralda(c):
    br='#d2b48a'; d='#6a5a46'; st='#e0cba8'
    c.rect(-6.8,0,6.8,50.5,br); c.shade(3,0,6.8,50.5,0.09)
    for y in (12,24,36):
        c.rect(-6.8,y,6.8,y+0.4,'#bfa070')
    for i in range(3):
        for j in (-1,1): c.rect(j*3.4-1.2,10+i*13,j*3.4+1.2,15+i*13,'#c4a574')
    c.rect(-7,50.5,7,52,'#c4a574')
    c.rect(-6,52,6,66,st); c.shade(3,52,6,66,0.08)
    for x in (-3.6,0,3.6): c.arch(x,54,2.4,9,d)
    c.rect(-6.4,66,6.4,67.4,'#c4a574')
    c.rect(-4.5,67.4,4.5,76,st)
    for x in (-2.4,0,2.4): c.arch(x,68.5,1.6,5,d)
    c.rect(-5,76,5,77,'#c4a574')
    c.rect(-3.2,77,3.2,85,st); c.arch(0,78,1.8,4.5,d)
    c.ell(0,85,3.2,3.6,'#cdb48c',top=True)
    c.rect(-0.4,88.6,0.4,92,'#9a8a6a'); c.rect(-1.2,92,1.2,96,'#8a7f50')
@site('z-sev-torredeloro','seville','טורה דל אורו','Torre del Oro',37.38240,-5.99632,200,4.2)
def oro(c):
    g='#cdb27a'; d='#6a5a3a'
    c.rect(-20,0,20,1.5,'#5f8196')
    c.poly([(-7.6,1.5),(7.6,1.5),(7.6,22),(-7.6,22)],g); c.shade(4,1.5,7.6,22,0.1)
    for x in (-5,-1.7,1.7,5): c.line([(x,1.5),(x,22)],d,0.3)
    for x in (-3.4,0,3.4): c.rect(x-0.5,10,x+0.5,13,d)
    c.rect(-8,22,8,23,'#bfa66a')
    crenel(c,-8,8,23,1.2,g,5)
    c.rect(-6,24.2,6,30,g); c.shade(3,24.2,6,30,0.08)
    for x in (-2.4,0,2.4): c.rect(x-0.4,26,x+0.4,28.6,d)
    c.rect(-6.4,30,6.4,30.8,'#bfa66a')
    c.rect(-3.4,30.8,3.4,34,g)
    c.ell(0,34,3.5,2.75,'#d4ae3a',top=True)
@site('z-vlc-hemisferic','valencia','ל\'המיספריק','L\'Hemisfèric',39.45417,-0.35,350,2.4)
def hemis(c):
    w='#e8e6e0'; pool='#7fa6b8'
    c.rect(-60,0,60,1.2,pool)
    c.ell(0,1.2,22,22,'#d9d7d0',top=True)
    c.ell(0,1.2,55,26,w,top=True)
    c.ell(0,1.2,50,19,'#f2f1ec',top=True)
    c.ell(0,1.2,16,16,'#b8c4cc',top=True)
    c.ell(0,1.2,55,26,'rgba(0,0,0,0.0)',top=True)
@site('z-mrs-ndg','marseille','נוטר-דאם דה לה גארד','Notre-Dame de la Garde',43.2841,5.3710,350,2.6)
def ndg(c):
    wh='#e8e2d2'; gr='#7e9484'; rk='#a8a090'
    c.poly([(-26,0),(26,0),(18,9),(-18,9)],rk)
    c.rect(-16,9,16,26,wh)
    for y in [9+i*1.7 for i in range(10)]: c.rect(-16,y,16,y+0.85,gr)
    for x in (-10,0,10): c.arch(x,11,3.4,8,'#4a4a46')
    c.rect(-16,26,16,27.5,'#d6cfbc')
    c.rect(-4.8,27.5,4.8,50,wh)
    for y in [27.5+i*1.6 for i in range(14)]: c.rect(-4.8,y,4.8,y+0.8,gr)
    c.shade(2.5,27.5,4.8,50,0.1)
    c.rect(-5.4,50,5.4,51.2,'#d6cfbc')
    c.rect(-3.8,51.2,3.8,62.2,'#d8cfb6')
    for x in (-3,-1,1,3): c.rect(x-0.35,51.6,x+0.35,61.6,'#a85a50')
    c.rect(-4.2,62.2,4.2,63.2,'#c9c0a8')
    c.rect(-1.1,63.2,1.1,69.6,'#d4b24a'); c.ell(0,70.6,1.9,2.2,'#d4b24a')
    c.rect(-0.6,72.2,0.6,74,'#d4b24a')
@site('z-muc-frauenkirche','munich','הפראונקירכה','Frauenkirche, Munich',48.13861,11.57389,300,1.6)
def frauen(c):
    br='#b0644a'; dm='#5d6b62'
    c.rect(-20,0,20,37,br)
    c.poly([(-20,37),(20,37),(14,58),(-14,58)],'#8a5040')
    c.rect(-2,0,2,12,'#6a4030')
    for x in (-13.5,13.5):
        c.poly([(x-6.5,0),(x+6.5,0),(x+5.4,80),(x-5.4,80)],br); c.shade(x+2,0,x+6.5,80,0.1) if x>0 else None
        for y in (10,24,38,52): c.rect(x-1.2,y,x+1.2,y+5,'#6a4030')
        c.rect(x-5.8,80,x+5.8,81.6,'#8a5040')
        c.ell(x,81.6,6.2,8.6,dm,top=True)
        c.ell(x,90.2,3.6,3.4,dm,top=True)
        c.rect(x-0.3,93.6,x+0.3,98.57,'#c9a84a'); c.ell(x,98.7,0.9,0.9,'#c9a84a')
@site('z-muc-rathaus','munich','הראטהאוז החדש','Neues Rathaus, Munich',48.13750,11.57556,300,1.7)
def rathaus(c):
    st='#cfc9bb'; d='#5a5448'; rf='#6a6058'
    c.rect(-50,0,50,34,st); c.shade(36,0,50,34,0.07)
    for y in (12,24): c.rect(-50,y,50,y+0.5,'#bdb7a7')
    for i in range(20):
        x=-47.5+i*5
        c.arch(x,2,2.2,6.5,d); c.arch(x,14,2.0,6.5,d); c.arch(x,26,2.0,5.5,d)
    c.poly([(-50,34),(50,34),(46,42),(-46,42)],rf)
    for i in range(9): c.cone(-44+i*11,42,1.6,50,st)
    c.rect(-7,34,7,58,st); c.shade(3,34,7,58,0.08)
    c.arch(0,2,5,10,d)
    for x in (-3,3): c.arch(x,38,2.0,6,d)
    c.rect(-6,58,6,76,st)
    for x in (-3.2,0,3.2): c.arch(x,60,1.8,9,d)
    c.rect(-6.5,76,6.5,77,'#bdb7a7')
    c.poly([(-5.2,77),(5.2,77),(0,85)],rf)
    for x in (-5,5): c.cone(x,70,1.2,78,st)
@site('z-sto-cityhall','stockholm','בית העירייה של שטוקהולם','Stockholm City Hall',59.3275,18.055,300,1.6)
def sthlm(c):
    br='#8f3a2c'; d='#4a2a24'; g='#d4b24a'
    c.rect(-48,0,8,26,br); c.shade(-8,0,8,26,0.1)
    for i in range(14): c.arch(-45+i*4,2,2.4,8,d); c.arch(-45+i*4,14,2.4,8,d)
    c.poly([(-48,26),(8,26),(4,32),(-44,32)],'#6a3a30')
    c.rect(8,0,26,26,br)
    c.rect(11.5,26,22.5,90,br); c.shade(18,26,22.5,90,0.1)
    for y in (36,50,64): 
        for x in (14.5,17,19.5): c.arch(x,y,1.4,6,d)
    c.rect(10.5,90,23.5,92,'#6a3a30')
    c.rect(12.6,92,21.4,96,br)
    c.rect(14,96,20,100,'#7a3a2e')
    c.poly([(14,100),(20,100),(17,106)],g)
    c.cone(17,96,2,100,g)
    for dx in (-3,0,3): c.ell(17+dx,100.6+(0.8 if dx==0 else 0),0.9,0.7,g)
