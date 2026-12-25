"""The outside form of the grip, as numbers. x away from the phone, y up, z towards the player."""
import numpy as np
from scipy.interpolate import PchipInterpolator as Pc, CubicSpline as Cs
TOP,HEEL=52.0,-86.0
def curve(*p): p=sorted(p); return Pc([a for a,_ in p],[b for _,b in p])
def flow(*p): p=sorted(p); return Cs([a for a,_ in p],[b for _,b in p],bc_type="natural")   # softer than curve(): no flat spots
# The numbers follow the rules in ergonomics.py, which also measures them.
# The handle leans outwards 20 degrees, so the wrist stays in line with the forearm.
X1=flow((52,45.4),(34,47),(12,49.6),(-12,52.2),(-36,54.6),(-58,56.2),(-74,56.2),(-86,55.4))
X0=curve((52,-4.5),(45,-4.7),(37,-7),(-10,-7),(-39.5,-7),(-44,-3.4),(-50,3.2),(-58,12.4),(-66,19.4),(-75,24),(-86,26))
# The face is level round the controls, then falls away, so the handle also leans back from the player.
Z1=curve((52,18.6),(30,19),(-26,19),(-40,17.8),(-52,14),(-64,9.2),(-76,4.6),(-86,1.6))
# The back is a slim shelf for the middle finger, then swells into the curl of the ring and little fingers.
Z0=curve((52,-12.4),(34,-12.6),(18,-13.6),(2,-16.4),(-14,-20.2),(-30,-23.2),(-46,-24.8),(-60,-25),(-74,-24.4),(-86,-23.2))
N_LEFT=curve((52,8),(-26,8),(-46,4.2),(-60,2.6),(-86,2.3))       # high = a crisp edge beside the phone
N_RIGHT=curve((52,3.1),(20,3),(-30,2.7),(-86,2.3))
N_PALM=curve((52,3.1),(36,2.9),(5,2.5),(-40,2.2),(-86,2.2))   # the outer back corner, which the palm wraps
# Where the thumb works: MAIN for the left stick and ABXY, SECOND for the right stick and D-pad.
MAIN,SECOND,RING=(24.6,16.4),(15.5,-17),9.5
# Pressed rarely, so they lie clear of both, and of the base of the thumb. The left grip has Share and View in the same places.
SMALLS={"home":(12,-39.5),"menu":(25,-38)}
# The rear lever runs the way the middle finger points, so short and long fingers both land on it.
LEVER_LINE=[(38.5,20.6),(33,19),(27,16.8),(21,14.2),(15.5,11.4)]; LEVER_W=[9.4,10.6,11,10.6,9.4]; LEVER_PROUD=2.6
BEND=-64
LIP_FRONT,LIP_BACK=4.5,7      # how far each lip reaches past the slot's floor, over the phone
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
    x0,x1,z0,z1=b; x,z=(x0+x1)/2+(x1-x0)/2*g(c),(z0+z1)/2+(z1-z0)/2*g(s)
    # Beside the phone, the lip in front is shorter than the one behind: it holds the phone but keeps off the screen.
    k=np.clip((z-3)/10,0,1); return np.c_[x+max(0,min(LIP_BACK-LIP_FRONT,-x0-LIP_FRONT))*k*k*(3-2*k)*np.clip(((x0+x1)/2-x)/((x1-x0)/2),0,1),z]
OY=[51.97,51.4,50,48,45,41,36,28,16,2,-12,-26,-38,-47,-55,-62,-68.5,-74.5,-79,-82,-84,-85.2,-85.8,-85.98]
IY=[49.4,48.4,46,42,36,24,8,-10,-26,-38,-48,-57,-65,-72,-78,-82]
def loft_rows(kind,grow=0.0):
    r=[]
    for y in (OY if kind=="out" else IY):
        if kind=="out":
            yy=y+(grow if y>40 else -grow if y<-76 else 0); r.append((yy,ring(box(yy,grow),y)))
        else: r.append((y,ring(box(y,-2.4,True),y,left=min(5,float(N_LEFT(y))))))
    return r
TRIGGER_X=23.6; HINGE=(42.6,0.2); SWING=16      # degrees the trigger turns, which moves its tip about 7 mm
def trigger_faces():
    """y of the trigger's front and back at height z: one long hollow for the fingertip, ending in a soft lip."""
    smooth=lambda *p:(lambda q:Cs([a for a,_ in q],[b for _,b in q]))(sorted(p))
    face=smooth((3,50.2),(-1,53.8),(-6,56),(-12,56.8),(-17,57.8),(-21,59.6))
    back=curve((3,43.9),(-4,43.9),(-6.2,45.6),(-7.8,48.4),(-9.4,50.6),(-12,51.6),(-15,52.3),(-18,53.4),(-21,55))
    return face,back
def trigger_rows():
    """Trigger, as slices from its root (z 3) to its tip."""
    face,back=trigger_faces(); half=lambda z:(14.8-0.05*(3-z)-0.002*(3-z)**2)*(1-max(0,(-9.5-z)/11.6)**2.3)**(1/2.3)
    r=[]
    for z in (3,1.6,-0.6,-3.2,-5.4,-6.8,-8,-9.2,-10.8,-13,-15.2,-17,-18.4,-19.5,-20.3,-20.8,-21):
        f,b,h=float(face(z)),float(back(z)),float(half(z))
        if z<-17: # rounds the tip
            m=(f+b)/2; k=max(0.12,(1-((-17-z)/4.05)**2)**0.5); f,b=m+(f-m)*k,m+(b-m)*k
        t=np.arange(24)/24*2*np.pi+np.pi/24; c,q=np.cos(t),np.sin(t); g=lambda v,n:np.sign(v)*np.abs(v)**(2/n)
        r.append((z,np.c_[TRIGGER_X+h*g(c,3),(f+b)/2+(f-b)/2*g(q,3)]))
    return r
def pulled(y,z,deg):
    """Where a point of the trigger goes when it is pulled."""
    a=np.radians(deg); dy,dz=y-HINGE[0],z-HINGE[1]
    return HINGE[0]+dy*np.cos(a)+dz*np.sin(a),HINGE[1]+dz*np.cos(a)-dy*np.sin(a)
def trigger_opening(z,gap=0.6):
    """Lowest y the trigger's back reaches at height z, over its whole swing."""
    _,back=trigger_faces(); Z=np.linspace(-20,3,300); lo=99.0
    for d in np.linspace(0,SWING,17):
        y,h=pulled(back(Z),Z,d); o=np.argsort(h)
        if h.min()-.3<=z<=h.max()+.3: lo=min(lo,float(np.interp(z,h[o],y[o])))
    return lo-gap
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
