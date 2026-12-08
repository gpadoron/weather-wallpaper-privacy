import math, json
PI=3.14159
class Cv:
    def __init__(s,k,cx=180.0,y0=440.0):
        s.k=k; s.cx=cx; s.y0=y0; s.ops=[]; s.x0=1e9; s.x1=-1e9; s.top=0.0
    def X(s,x): return round(s.cx+x*s.k,2)
    def Y(s,y): return round(s.y0-y*s.k,2)
    def _b(s,x,y):
        s.x0=min(s.x0,s.cx+x*s.k); s.x1=max(s.x1,s.cx+x*s.k); s.top=max(s.top,y*s.k)
    def fc(s,c): s.ops.append(["set","fillStyle",c])
    def sc(s,c,w): s.ops.append(["set","strokeStyle",c]); s.ops.append(["set","lineWidth",round(w,2)])
    def rect(s,x0,y0,x1,y1,c):
        s._b(x0,y0); s._b(x1,y1); s.fc(c)
        s.ops.append(["fillRect",s.X(x0),s.Y(y1),round((x1-x0)*s.k,2),round((y1-y0)*s.k,2)])
    def poly(s,pts,c):
        s.fc(c); s.ops.append(["beginPath"])
        for i,(x,y) in enumerate(pts):
            s._b(x,y); s.ops.append(["moveTo" if i==0 else "lineTo",s.X(x),s.Y(y)])
        s.ops.append(["closePath"]); s.ops.append(["fill"])
    def ell(s,cx,cy,rx,ry,c,top=False):
        s._b(cx-rx,cy); s._b(cx+rx,cy); s._b(cx,cy+ry); s.fc(c)
        s.ops.append(["beginPath"])
        if top: s.ops.append(["ellipse",s.X(cx),s.Y(cy),round(rx*s.k,2),round(ry*s.k,2),0,PI,0])
        else: s.ops.append(["ellipse",s.X(cx),s.Y(cy),round(rx*s.k,2),round(ry*s.k,2),0,0,6.2832])
        s.ops.append(["fill"])
    def line(s,pts,c,w=1.0,round_=False):
        s.sc(c,w)
        if round_: s.ops.append(["set","lineCap","round"])
        s.ops.append(["beginPath"])
        for i,(x,y) in enumerate(pts):
            s._b(x,y); s.ops.append(["moveTo" if i==0 else "lineTo",s.X(x),s.Y(y)])
        s.ops.append(["stroke"])
        if round_: s.ops.append(["set","lineCap","butt"])
    def quad(s,p0,pc,p1,c,w=1.0):
        s.sc(c,w); s._b(*p0); s._b(*p1)
        s.ops.append(["beginPath"]); s.ops.append(["moveTo",s.X(p0[0]),s.Y(p0[1])])
        s.ops.append(["quadraticCurveTo",s.X(pc[0]),s.Y(pc[1]),s.X(p1[0]),s.Y(p1[1])]); s.ops.append(["stroke"])
    def shade(s,x0,y0,x1,y1,a=0.09): s.rect(x0,y0,x1,y1,"rgba(0,0,0,%s)"%a)
    def light(s,x0,y0,x1,y1,a=0.10): s.rect(x0,y0,x1,y1,"rgba(255,255,255,%s)"%a)
    def grid(s,x0,x1,y0,y1,nx,ny,ww,wh,c):
        for i in range(nx):
            xc=x0+(i+0.5)*(x1-x0)/nx
            for j in range(ny):
                yc=y0+(j+0.5)*(y1-y0)/ny
                s.rect(xc-ww/2,yc-wh/2,xc+ww/2,yc+wh/2,c)
    def arch(s,xc,y0,w,h,c):
        s.rect(xc-w/2,y0,xc+w/2,y0+h-w/2,c); s.ell(xc,y0+h-w/2,w/2,w/2,c,top=True)
    def cone(s,xc,y0,hw,y1,c): s.poly([(xc-hw,y0),(xc+hw,y0),(xc,y1)],c)
    def cross(s,xc,y0,h,c,w=1.0):
        s.line([(xc,y0),(xc,y0+h)],c,w); s.line([(xc-h*0.3,y0+h*0.68),(xc+h*0.3,y0+h*0.68)],c,w)
    def out(s,anchor=0.5):
        return [["save"],["pv",s.cx,anchor,1]]+s.ops+[["restore"]]
    def clear2(s,anchor=0.5):
        hw=max(abs(s.x0-s.cx),abs(s.x1-s.cx))
        return [int(s.cx),int(math.ceil(hw))+2,int(round(s.top)),int(round(anchor*100)),100]
def qp(p0,pc,p1,t):
    return ((1-t)**2*p0[0]+2*(1-t)*t*pc[0]+t*t*p1[0],(1-t)**2*p0[1]+2*(1-t)*t*pc[1]+t*t*p1[1])
SITES=[]
def site(id,parent,he,en,lat,lon,rad,k):
    def deco(f):
        SITES.append(dict(id=id,parent=parent,he=he,en=en,lat=lat,lon=lon,rad=rad,k=k,f=f)); return f
    return deco
STONE='#cfc6b0'; STONE2='#b9af97'; DARK='#4a4036'; GLASS='#b9c8d2'; GLASS2='#8fa3b3'; WIN='#6a6560'
