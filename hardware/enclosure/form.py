"""The outside form of the grip, as numbers. x away from the phone, y up, z towards the player."""
import numpy as np
from scipy.interpolate import PchipInterpolator as Pc, CubicSpline as Cs
TOP,HEEL=52.0,-84.0
def curve(*p): p=sorted(p); return Pc([a for a,_ in p],[b for _,b in p])
# The handle leans outwards and back, swells under the palm and tapers to a round end, like a full-size gamepad's.
X1=curve((52,46.5),(35,47.8),(10,49.6),(-15,52),(-35,54.6),(-55,56.8),(-70,57),(-84,55))
X0=curve((52,-7),(-10,-7),(-38,-7),(-42,-5.6),(-50,1.4),(-58,9.4),(-66,16.4),(-84,24))
Z1=curve((52,18.6),(20,19),(-20,19),(-38,18),(-52,14.6),(-66,9.5),(-84,3))
# The back is slim behind the trigger, where the middle finger curls, and deepest under the palm.
Z0=curve((52,-12.6),(30,-12.8),(12,-14.6),(-8,-18.6),(-26,-22.6),(-42,-24.2),(-56,-23.4),(-70,-20.6),(-84,-16))
N_LEFT=curve((52,8),(-26,8),(-56,3.2),(-84,2.6))       # high = a crisp edge beside the phone
N_RIGHT=curve((52,3.3),(20,3.3),(-40,2.8),(-84,2.5))
N_PALM=curve((52,3.3),(36,3.1),(5,2.5),(-40,2.25),(-84,2.3))   # the outer back corner, which the palm wraps
BEND=-54
def inset(y,R,top): 
    u=np.clip((y-(top-R))/R,0,1); return R*(1-np.sqrt(np.maximum(1-u*u,0)))
def box(y,grow=0.0,wall=False):
    """x0, x1, z0, z1 of the section at height y; grow moves the whole skin out."""
    top,heel=TOP+grow,HEEL-grow
    yy=np.clip(y,HEEL,TOP)
    x0,x1,z0,z1=float(X0(yy))-grow,float(X1(yy))+grow,float(Z0(yy))-grow,float(Z1(yy))+grow
    x0+=inset(y,4,top); x1-=inset(y,17,top); z1-=inset(y,8,top); z0+=inset(y,10,top)
    u=np.clip((BEND-y)/(BEND-heel),0,1); f=(1-u**2.1)**(1/2.1)
    cx=(x0+x1)/2; cz=(z0+z1)/2
    x0,x1=cx+(x0-cx)*f,cx+(x1-cx)*f; z0,z1=cz+(z0-cz)*f,cz+(z1-cz)*f
    if wall: x0=max(x0,2.4)
    return x0,x1,z0,z1
def ring(b,y,N=24,left=None):
    """Points round a section. Each quarter has its own roundness."""
    yy=np.clip(y,HEEL,TOP); t=np.arange(N)/N*2*np.pi+np.pi/N; c,s=np.cos(t),np.sin(t)
    n=np.where(c<0,left or float(N_LEFT(yy)),np.where(s<0,float(N_PALM(yy)),float(N_RIGHT(yy)))); g=lambda v:np.sign(v)*np.abs(v)**(2/n)
    x0,x1,z0,z1=b
    return np.c_[(x0+x1)/2+(x1-x0)/2*g(c),(z0+z1)/2+(z1-z0)/2*g(s)]
OY=[51.97,51.4,50,48,45,41,36,28,16,2,-12,-26,-38,-47,-55,-62,-69,-75,-79.5,-82.4,-83.6,-83.96]
IY=[49.4,48.4,46,42,36,24,8,-10,-26,-38,-48,-57,-65,-72,-77.2,-80.4]
def loft_rows(kind,grow=0.0):
    r=[]
    for y in (OY if kind=="out" else IY):
        if kind=="out":
            yy=y+(grow if y>40 else -grow if y<-74 else 0); r.append((yy,ring(box(yy,grow),y)))
        else: r.append((y,ring(box(y,-2.4,True),y,left=min(5,float(N_LEFT(y))))))
    return r
def trigger_rows():
    """Trigger, as slices from its root (z 3) to its tip: swells, dips where the finger rests, flares at the end."""
    smooth=lambda *p:(lambda q:Cs([a for a,_ in q],[b for _,b in q]))(sorted(p))
    face=smooth((3,50.2),(-0.5,54.4),(-6,57),(-12,58),(-16.4,60.2),(-19.6,62.9))
    back=curve((3,43.9),(-4,43.9),(-6.2,45.6),(-7.8,49.2),(-9.2,52),(-11.5,53.6),(-14.5,55.5),(-17,58.4),(-19.6,61))
    half=lambda z:(14.8-0.075*(3-z)-0.0045*(3-z)**2)*(1-max(0,(-10.5-z)/9.2)**2.6)**(1/2.6)
    r=[]
    for z in (3,1.6,-0.6,-3.2,-5.4,-6.8,-8,-9.2,-10.6,-12.6,-14.6,-16.4,-17.6,-18.5,-19.1,-19.45,-19.6):
        f,b,h=float(face(z)),float(back(z)),float(half(z))
        if z<-17: # rounds the tip
            m=(f+b)/2; k=max(0.25,(1-((-17-z)/2.7)**2)**0.5); f,b=m+(f-m)*k,m+(b-m)*k
        t=np.arange(24)/24*2*np.pi+np.pi/24; c,q=np.cos(t),np.sin(t); g=lambda v,n:np.sign(v)*np.abs(v)**(2/n)
        r.append((z,np.c_[25+h*g(c,3),(f+b)/2+(f-b)/2*g(q,3)]))
    return r
if __name__=="__main__":
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    ys=np.linspace(HEEL+.1,51.9,300); B=np.array([box(y) for y in ys]); 
    f,a=plt.subplots(1,3,figsize=(15,7))
    a[0].plot(B[:,0],ys,B[:,1],ys); a[1].plot(B[:,2],ys,B[:,3],ys)
    for y in (48,45,16,-12,-36,-53,-66,-76): 
        p=ring(box(y),y,96); q=ring(box(y,-2.4,True),y,96,min(5,float(N_LEFT(y)))); a[2].plot(*np.r_[p,p[:1]].T); a[2].plot(*np.r_[q,q[:1]].T,"--")
        d=min(np.hypot(*(p-k).T).min() for k in q); print(y,[round(v,1) for v in box(y)],"wall",round(d,2))
    for x in a: x.set_aspect("equal"); x.grid()
    plt.savefig("/tmp/form.png",dpi=70)
