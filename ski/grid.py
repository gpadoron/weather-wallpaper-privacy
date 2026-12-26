import numpy as np
# ECMWF O1280 reduced Gaussian grid: 2560 latitudes N->S, 20+4*i points on row i from the pole
N=1280
def gl(n):
    x,_=np.polynomial.legendre.leggauss(n); return np.degrees(np.arcsin(x))[::-1]
import os
if os.path.exists('lats.npy'): LATS=np.load('lats.npy')
else:
    # Newton with good start (fast enough), avoids the big eigenproblem
    n=2*N; k=np.arange(1,n+1); x=np.cos(np.pi*(k-0.25)/(n+0.5))
    for _ in range(6):
        p0=np.ones_like(x); p1=x.copy()
        for j in range(2,n+1): p0,p1=p1,((2*j-1)*x*p1-(j-1)*p0)/j
        dp=n*(x*p1-p0)/(x*x-1); x=x-p1/dp
    LATS=np.degrees(np.arcsin(x)); np.save('lats.npy',LATS)
NL=np.array([20+4*i for i in range(N)]+[20+4*i for i in range(N)][::-1]); OFF=np.concatenate([[0],np.cumsum(NL)])
def near(lat,lon,rows=1,cols=1):
    r=int(np.argmin(abs(LATS-lat))); out=[]
    for rr in range(r-rows,r+rows+1):
        d=360/NL[rr]; c=int(round((lon%360)/d))
        for cc in range(c-cols,c+cols+1):
            cc%=NL[rr]; la=LATS[rr]; lo=cc*d; lo=lo-360 if lo>180 else lo
            out.append((int(OFF[rr]+cc),float(la),lo))
    return out
