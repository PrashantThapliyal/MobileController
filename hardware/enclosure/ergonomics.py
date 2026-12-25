"""Measures the shape in form.py against the ergonomic rules. python3 ergonomics.py
Lengths are mm. Every hand size and limit has its reason beside it. The hand model is an estimate: it stands in for real hands until a
printed shell has been held, and it cannot say that something is comfortable."""
import sys, numpy as np, form as F
# Smallest and largest hand to fit: 5th percentile Indian woman (Nag 2003: hand 154, index 59) and 95th percentile Indian man
# (hand 207, from the mean and spread of 294 men, KIMS Karad 2020; index 82, FAA). Thumb = 0.356 of hand length (US Army 1988 over FAA).
HANDS={"small":dict(thumb=54.8,index=59,middle=66),"large":dict(thumb=73.7,index=82,middle=89)}     # middle = 0.43 of hand length, an estimate
FINGER=19           # breadth allowed for one large fingertip
PHONE_GAP=1.5       # rubber between the phone's end and the slot's floor
def thumb_base(hand,x1):
    """Where the thumb's knuckle rests on the face, once the index fingertip is on the trigger. An estimate."""
    y=F.TOP-7-(hand["index"]-27)-21; return np.array([float(x1(y))-4,y])
def rear_reach(hand):
    """Share of the middle finger used up between its base and the back button, with the index fingertip on the trigger. An estimate."""
    c=np.array(F.BODY.exterior.coords); c=c[::1 if c[len(c)//3,0]>0 else -1]; k=int(np.argmin(np.hypot(c[:,0]-F.TRIGGER_X,c[:,1]-F.TOP)))
    best=None
    for step in (1,-1):                                         # walk round the shoulder, not back towards the phone
        p=np.roll(c[:-1] if np.allclose(c[0],c[-1]) else c,-k,0)[::step]; L=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))]
        if p[np.searchsorted(L,20),0]>F.TRIGGER_X+5: best=p[np.searchsorted(L,hand["index"]-6+20)]
    t=np.linspace(0,1,60)[:,None]; P=best+(np.array(F.REAR_AT)-best)*t; z=np.array([F.back_z(*q) for q in P*.999+np.array(F.REAR_AT)*.001]); return 100*np.linalg.norm(np.diff(np.c_[P,z],axis=0),axis=1).sum()/hand["middle"]
def surface(n=96,ys=None):
    ys=np.linspace(F.HEEL+.05,F.TOP-.1,350) if ys is None else ys
    return ys,np.array([np.c_[(r:=F.section(y,n))[:,0],np.full(n,y),r[:,1]] for y in ys])
def girth(S,c,axis):
    """Length round the skin, cut square to the axis at c."""
    d=(S-c)@axis; P=[]
    for j in range(S.shape[1]):
        k=np.where(np.diff(np.sign(d[:,j])))[0]
        if len(k): i=k[0]; t=d[i,j]/(d[i,j]-d[i+1,j]); P.append(S[i,j]+t*(S[i+1,j]-S[i,j]))
    P=np.array(P); return np.linalg.norm(np.roll(P,-1,0)-P,axis=1).sum()
def edge_radius():
    """Smallest radius of the skin that the hand wraps: the outer side and the whole back, from the finger shelf to the heel."""
    out=99
    for y in np.linspace(F.HEEL+8,34,57):
        p=F.section(y,480); a,b=np.roll(p,4,0),np.roll(p,-4,0); u,v=p-a,b-p
        ang=np.abs(np.arctan2(u[:,0]*v[:,1]-u[:,1]*v[:,0],(u*v).sum(1))); r=(np.linalg.norm(u,axis=1)+np.linalg.norm(v,axis=1))/2/np.maximum(ang,1e-6)
        x0,x1,z0,z1=F.box(y); hand=(p[:,0]>x0+.45*(x1-x0)) if y>-46 else p[:,1]<99
        out=min(out,r[hand].min())
    return out
def measure(main,second,ring,smalls,rear,trigger_tip,trigger_rest,swing,shelf_top):
    M={}
    cross=[(ring*a,ring*b) for a,b in((0,0),(1,0),(-1,0),(0,1),(0,-1))]
    for h,d in HANDS.items():
        b=thumb_base(d,F.X1); pct=lambda p:100*np.hypot(*(np.array(p)-b))/d["thumb"]
        v=[pct((main[0]+x,main[1]+y)) for x,y in cross]+[pct(second)]; M[f"reach_{h}"]=(min(v),max(v)); M[f"rare_{h}"]=max(pct(p) for p in smalls)
    ys,S=surface(); mid=lambda y:np.array([(F.box(y)[0]+F.box(y)[1])/2,y,(F.box(y)[2]+F.box(y)[3])/2])
    a,b=mid(F.HEEL+16.5),mid(F.HEEL+5.5); ax=(b-a)/np.linalg.norm(b-a)
    M["lean_out"]=np.degrees(np.arctan2(ax[0],-ax[1])); M["lean_back"]=np.degrees(np.arctan2(-ax[2],-ax[1]))
    M["girth_d"]=girth(S,mid(F.HEEL+12),ax)/np.pi
    M["length"]=shelf_top-F.HEEL; M["edge"]=edge_radius()
    M["pull"]=np.hypot(trigger_tip[0]-F.HINGE[0],trigger_tip[1]-F.HINGE[1])*np.radians(swing)
    M["bumper"]=np.hypot(trigger_rest[0]-F.TOP+1,trigger_rest[1]-10)
    M["shelf"]=shelf_top-rear[:,1].max(); d=np.linalg.norm(rear[:,None]-rear[None],axis=2); M["rear_long"]=d.max(); M["rear_tall"]=np.ptp(rear[:,1])
    v=[rear_reach(d) for d in HANDS.values()]; M["rear_reach"]=(min(v),max(v))
    p=F.section(0,480); M["screen"]=-p[p[:,1]>15][:,0].min()-PHONE_GAP
    M["apart"]=np.hypot(main[0]-second[0],main[1]-second[1])
    M["stray"]=min(min(np.hypot(p[0]-second[0],p[1]-second[1])-9.1-r,np.hypot(max(abs(p[0]-second[0])-4.15,0),max(abs(p[1]-second[1])-11.7,0))-r) for p,r in zip(smalls,(4.6,2.7)))
    return M
RULES=[("Thumb reach, small hand","reach_small",50,85,"% of thumb"),("Thumb reach, large hand","reach_large",50,85,"% of thumb"),
 ("Rare buttons, small hand","rare_small",0,100,"% of thumb"),("Rare buttons, large hand","rare_large",0,100,"% of thumb"),
 ("Stick to D-pad or ABXY, centre to centre","apart",32,40,"mm"),("Gap from rare buttons to a control in use","stray",5,99,"mm"),
 ("Handle thickness (as a round bar)","girth_d",35,44,"mm"),("Handle leans out","lean_out",15,25,"deg"),("Handle leans back","lean_back",8,20,"deg"),
 ("Handle length below the trigger","length",100,135,"mm"),("Sharpest edge under the hand","edge",5,99,"mm radius"),
 ("Trigger pull at the tip","pull",6,9,"mm"),("Trigger to bumper","bumper",0,24,"mm"),
 ("Middle finger room above the back button","shelf",FINGER,99,"mm"),("Back button reach, both hands","rear_reach",40,90,"% of finger"),("Back button length along the finger","rear_long",16,24,"mm"),("Back button height across the fingers","rear_tall",0,18,"mm"),
 ("Screen hidden at each end","screen",0,3,"mm")]
def report(M):
    bad=0
    for name,k,lo,hi,u in RULES:
        v=M[k]; a,b=v if isinstance(v,tuple) else (v,v); ok=a>=lo-.05 and b<=hi+.05; bad+=not ok
        print(f"{'pass' if ok else 'FAIL'}  {name:44s}{a:6.1f}"+(f" to {b:.1f}" if isinstance(v,tuple) else "")+f" {u}   (rule {lo} to {hi})")
    return bad
if __name__=="__main__":
    face,back=F.trigger_faces()
    M=measure(F.MAIN,F.SECOND,F.RING,list(F.SMALLS.values()),F.rear_outline(),(float(face(-21)),-21),(float(face(-12)),-12),F.SWING,F.trigger_opening(-12))
    sys.exit(report(M)>0)
