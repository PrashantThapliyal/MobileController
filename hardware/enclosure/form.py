"""The outside form of the grip, as numbers. x away from the phone, y up, z towards the player.
The outline is one closed curve seen from the front. Face and back are two gently domed heights that roll over to meet at the outline,
the way a console controller is moulded, so every edge under the hand has the same soft radius."""
import numpy as np, functools
from scipy.interpolate import PchipInterpolator as Pc, CubicSpline as Cs
from shapely import contains_xy, distance, points
from shapely.geometry import Polygon, LineString, box as rect
TOP,HEEL=49.0,-63.5
BACK_LIP,FRONT_LIP=7,4.5      # how far each lip reaches past the slot's floor, over the phone
def curve(*p): p=sorted(p); return Pc([a for a,_ in p],[b for _,b in p])
# From the top corner beside the phone, over the shoulder, down the outer side, round the handle's tip and back under the arch.
OUTLINE=[(-7,45),(-5.4,48),(-1.5,49),(10,49),(21,48.8),(30,47.1),(38,43),(44.4,36.6),(49,28),(52.2,17),(54.8,4),(57.2,-10),(59.6,-24),(61,-37),(60.2,-48),(56,-57),(48.8,-62.4),(41,-63.5),(33.6,-61),(27.6,-55.8),(21.8,-50),(14.5,-46),(5,-43.6),(-3,-42.6),(-6,-41.6),(-7,-39)]
_p=np.array(OUTLINE,float); _t=np.r_[0,np.cumsum(np.hypot(*np.diff(_p,axis=0).T)**.5)]
_c=Cs(_t,_p,bc_type=((1,(0,1.2)),(1,(0,1.2))))(np.linspace(0,_t[-1],1600)); _c[:,0]=np.maximum(_c[:,0],-7)
BODY=Polygon(_c)
# Heights by y: face, back, and the line where the two meet.
FACE=curve((49,17.5),(36,19),(10,20),(-18,20),(-32,18.6),(-44,15),(-54,9.2),(-63.5,3))
BACK=curve((49,-12),(34,-12.4),(18,-13.6),(2,-17),(-14,-21.6),(-28,-25),(-42,-26.2),(-54,-25.9),(-63.5,-22))
MEET=curve((49,3),(20,2.6),(-10,0),(-35,-3.5),(-63.5,-8))
R_FACE=curve((49,15),(20,17),(-20,18),(-40,21),(-63.5,21))      # how far in from the outline each surface has finished rolling over
R_BACK=curve((49,13),(20,16),(-10,20),(-40,23),(-63.5,23))
P_FACE,P_BACK=2.5,2.35                                          # 2 is a plain quarter ellipse; more keeps the middle flatter
R_PHONE=4.6                                                     # the small radius beside the phone
# Where the thumb works: MAIN for the left stick and ABXY, SECOND for the right stick and D-pad.
MAIN,SECOND,RING=(27.4,11.8),(18,-19),9.5
# Pressed rarely. View and Menu sit by the phone, between the two main controls. Share and Home sit below. {left/right share places}
SMALLS={"home":(29,-38),"menu":(7.6,-1)}
# The rear button: a compact pad under the middle fingertip, tilted the way that finger points.
REAR_AT,REAR_SIZE,REAR_TILT,REAR_PROUD=(30.5,15),(20,12),20,2.2
@functools.lru_cache(None)
def region(grow,wall):
    """The outline moved out or in, and its edge without the straight side beside the phone."""
    g=BODY.buffer(grow,quad_segs=32) if grow else BODY
    if wall: g=g.intersection(rect(2.4,-200,200,200))
    left=2.4 if wall else -7-grow; q=np.array(g.exterior.coords); far=q[:,0]>left+.02; k=int(np.argmax(far&~np.roll(far,1))); q=np.roll(q[:-1] if np.allclose(q[0],q[-1]) else q,-k,0); far=q[:,0]>left+.02
    return g,LineString(q[far]),left
def span(y,grow=0.0,wall=False):
    g,_,_=region(grow,wall); lo,hi=g.bounds[1],g.bounds[3]; y=min(max(y,lo+.02),hi-.02); b=g.intersection(LineString([(-300,y),(300,y)])).bounds; return b[0],b[2]
@functools.lru_cache(None)
def edge_points(grow,wall):
    _,e,_=region(grow,wall); n=int(e.length/.3); q=np.array([e.interpolate((i+.5)/n,normalized=True).coords[0] for i in range(n)]); return q,e.length/n
def inside(x,y,grow,wall):
    """How far points are from the outline. Between two edges the value eases over, so the skin has no ridge along the middle of the handle."""
    _,e,_=region(grow,wall); d=distance(points(x,np.full(len(x),float(y))),e); q,ds=edge_points(grow,wall)
    r2=(x[:,None]-q[None,:,0])**2+(y-q[None,:,1])**2; soft=((ds/np.maximum(r2,1e-4)**3).sum(1)/(3*np.pi/8))**-.2; k=np.clip((d-1)/2.5,0,1); k=k*k*(3-2*k); return d*(1-k)+soft*k
def heights(x,y,grow=0.0,wall=False):
    """Face and back height at points x of the section at height y."""
    x=np.asarray(x,float); _,_,left=region(grow,wall); yy=np.clip(y,HEEL,TOP); d=inside(x,y,grow,wall); m=float(MEET(yy))
    roll=lambda s,R,p:(1-np.clip(1-s/R,0,1)**p)**(1/p); l=roll(np.maximum(x-left,0),max(R_PHONE+min(grow,0)*.5,2.6),2.6)
    return m+(float(FACE(yy))+grow-m)*roll(d,float(R_FACE(yy))+grow,P_FACE)*l, m+(float(BACK(yy))-grow-m)*roll(d,float(R_BACK(yy))+grow,P_BACK)*l
def section(y,N=26,grow=0.0,wall=False):
    """Closed curve of points round the grip at height y, closer together at its ends."""
    x0,x1=span(y,grow,wall); t=np.arange(720)/720*2*np.pi; x=(x0+x1)/2+(x1-x0)/2*np.cos(t); f,b=heights(x,y,grow,wall); z=np.where(np.sin(t)>=0,f,b)
    # Beside the phone, the lip in front is shorter than the one behind: it holds the phone but keeps off the screen.
    if not wall: k=np.clip((z-3)/9,0,1); x=x+np.clip(-FRONT_LIP-grow-x0,0,BACK_LIP-FRONT_LIP)*k*k*(3-2*k)*np.clip((14-x)/21,0,1)
    p=np.c_[x,z]; out=[]
    for h in (slice(0,361),slice(360,721)):                    # face, then back, each with the same share of points. More where it bends
        q=np.r_[p,p[:1]][h]; q=q[np.r_[True,np.hypot(*np.diff(q,axis=0).T)>1e-6]]; g=np.diff(q,axis=0); L=np.hypot(*g.T); a=np.unwrap(np.arctan2(g[:,1],g[:,0])); turn=np.r_[0,np.abs(np.diff(a))]
        w=np.r_[0,np.cumsum(.5*L/L.sum()+.5*turn/turn.sum())]; u=(np.arange(N//2)+.5)/(N//2); out.append(np.c_[np.interp(u,w,q[:,0]),np.interp(u,w,q[:,1])])
    return np.r_[out[0],out[1]]
def box(y,grow=0.0,wall=False): p=section(y,96,grow,wall); return p[:,0].min(),p[:,0].max(),p[:,1].min(),p[:,1].max()
def X1(y): return span(float(y))[1]
def face_z(x,y): return float(heights([x],y)[0][0])
def back_z(x,y): return float(heights([x],y)[1][0])
OUT_Y=[48.97,48.2,46.4,43,38,30,18,4,-10,-22,-31,-37,-40.6,-42.4,-43.6,-45.2,-47.6,-50.8,-54.4,-58,-60.8,-62.6,-63.4]
IN_Y=[46.5,45.2,42,36,24,8,-10,-24,-33,-38,-40.2,-42.4,-46,-51,-56,-59.4,-60.8]
def loft_rows(kind,grow=0.0):
    r=[]
    for y in (OUT_Y if kind=="out" else IN_Y):
        if kind=="out": yy=y+(grow if y>43 else -grow if y<-57 else 0); r.append((yy,section(yy,26,grow)))
        else: r.append((y,section(y,20,-2.4,True)))
    return r
def rear_outline(grow=0.0,n=48):
    """Outline of the rear button, between a rectangle and an ellipse, grown by a gap on every side."""
    t=np.arange(n)/n*2*np.pi; g=lambda v:np.sign(v)*np.abs(v)**(2/3.4); a=np.radians(REAR_TILT); u,v=(REAR_SIZE[0]/2+grow)*g(np.cos(t)),(REAR_SIZE[1]/2+grow)*g(np.sin(t))
    return np.c_[REAR_AT[0]+u*np.cos(a)-v*np.sin(a),REAR_AT[1]+u*np.sin(a)+v*np.cos(a)]
DY=TOP-52                                                       # the trigger hangs from the top edge
TRIGGER_X,TRIGGER_HALF=21.2,13.0; HINGE=(42.6+DY,0.2); SWING=16      # degrees the trigger turns, which moves its tip about 7 mm
def trigger_faces():
    """y of the trigger's front and back at height z: one long hollow for the fingertip, ending in a soft lip."""
    smooth=lambda *p:(lambda q:Cs([a for a,_ in q],[b+DY for _,b in q]))(sorted(p))
    face=smooth((3,50.4),(-1,53.8),(-6,56.2),(-12,57.2),(-17,58.6),(-21,60.8))
    back=curve(*[(a,b+DY) for a,b in ((3,43.9),(-4,43.9),(-6.2,45.6),(-7.8,48.4),(-9.4,50.6),(-12,51.8),(-15,52.8),(-18,54.2),(-21,56.2))])
    return face,back
def trigger_rows():
    """Trigger, as slices from its root (z 3) to its tip. It stays wide to the end and flares there."""
    face,back=trigger_faces(); half=lambda z:(TRIGGER_HALF-0.02*(3-z))*(1-max(0,(-13-z)/8.1)**3)**(1/3)
    r=[]
    for z in (3,1.6,-0.6,-3.2,-5.4,-6.8,-8,-9.2,-10.8,-13,-15.2,-17,-18.4,-19.5,-20.3,-20.8,-21):
        f,b,h=float(face(z)),float(back(z)),float(half(z))
        if z<-17: m=(f+b)/2; k=max(0.12,(1-((-17-z)/4.05)**2)**0.5); f,b=m+(f-m)*k,m+(b-m)*k      # rounds the tip
        t=np.arange(24)/24*2*np.pi+np.pi/24; c,q=np.cos(t),np.sin(t); g=lambda v,n:np.sign(v)*np.abs(v)**(2/n); n=3+2*np.clip((z+9)/9,0,1)     # square at the root, so it fills its opening
        r.append((z,np.c_[TRIGGER_X+h*g(c,n),(f+b)/2+(f-b)/2*g(q,n)]))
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
