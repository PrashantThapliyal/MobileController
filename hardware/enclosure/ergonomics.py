"""Measures the shape in form.py against the ergonomic rules. python3 ergonomics.py
Lengths are mm. Every hand size and limit has its reason beside it. The hand model is an estimate: it stands in for real hands until a
printed shell has been held, and it cannot say that something is comfortable."""
import sys, numpy as np, form as F
# Smallest and largest hand to fit: 5th percentile Indian woman (Nag 2003: hand 154, index 59) and 95th percentile Indian man
# (hand 207, from the mean and spread of 294 men, KIMS Karad 2020; index 82, FAA). Thumb = 0.356 of hand length (US Army 1988 over FAA).
HANDS={"small":dict(thumb=54.8,index=59),"large":dict(thumb=73.7,index=82)}
FINGER=19           # breadth allowed for one large fingertip
PHONE_GAP=1.5       # rubber between the phone's end and the slot's floor
def thumb_base(hand,x1):
    """Where the thumb's knuckle rests on the face, once the index fingertip is on the trigger. An estimate."""
    y=45-(hand["index"]-27)-21; return np.array([float(x1(y))-4,y])
def surface(n=96,ys=None):
    ys=np.linspace(F.HEEL+.05,51.9,700) if ys is None else ys
    return ys,np.array([np.c_[(r:=F.ring(F.box(y),y,n))[:,0],np.full(n,y),r[:,1]] for y in ys])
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
    for y in np.linspace(-78,34,57):
        p=F.ring(F.box(y),y,480); a,b=np.roll(p,4,0),np.roll(p,-4,0); u,v=p-a,b-p
        ang=np.abs(np.arctan2(u[:,0]*v[:,1]-u[:,1]*v[:,0],(u*v).sum(1))); r=(np.linalg.norm(u,axis=1)+np.linalg.norm(v,axis=1))/2/np.maximum(ang,1e-6)
        x0,x1,z0,z1=F.box(y); hand=(p[:,0]>x0+.45*(x1-x0)) if y>-40 else p[:,1]<99
        out=min(out,r[hand].min())
    return out
def measure(main,second,ring,smalls,lever,lever_w,trigger_tip,trigger_rest,swing,shelf_top):
    M={}
    cross=[(ring*a,ring*b) for a,b in((0,0),(1,0),(-1,0),(0,1),(0,-1))]
    for h,d in HANDS.items():
        b=thumb_base(d,F.X1); pct=lambda p:100*np.hypot(*(np.array(p)-b))/d["thumb"]
        v=[pct((main[0]+x,main[1]+y)) for x,y in cross]+[pct(second)]; M[f"reach_{h}"]=(min(v),max(v)); M[f"rare_{h}"]=max(pct(p) for p in smalls)
    ys,S=surface(); mid=lambda y:np.array([(F.box(y)[0]+F.box(y)[1])/2,y,(F.box(y)[2]+F.box(y)[3])/2])
    a,b=mid(-48),mid(-74); ax=(b-a)/np.linalg.norm(b-a)
    M["lean_out"]=np.degrees(np.arctan2(ax[0],-ax[1])); M["lean_back"]=np.degrees(np.arctan2(-ax[2],-ax[1]))
    M["girth_d"]=girth(S,mid(-58),ax)/np.pi
    M["length"]=shelf_top-F.HEEL; M["edge"]=edge_radius()
    M["pull"]=np.hypot(trigger_tip[0]-42.6,trigger_tip[1]-.2)*np.radians(swing)
    M["bumper"]=np.hypot(trigger_rest[0]-51,trigger_rest[1]-10)
    top=max(y+w/2 for (x,y),w in zip(lever,lever_w) if 18<x<36); M["shelf"]=shelf_top-top
    M["lever"]=np.hypot(*(np.array(lever[0])-lever[-1]))+(lever_w[0]+lever_w[-1])/2
    Y=[(y+w/2,y-w/2) for (_,y),w in zip(lever,lever_w)]; M["one_finger"]=max(a for a,_ in Y)-min(b for _,b in Y)
    p=F.ring(F.box(0),0,480); M["screen"]=-p[p[:,1]>15][:,0].min()-PHONE_GAP
    M["apart"]=np.hypot(main[0]-second[0],main[1]-second[1])
    M["stray"]=min(min(np.hypot(p[0]-second[0],p[1]-second[1])-9.1-r,np.hypot(max(abs(p[0]-second[0])-4.15,0),max(abs(p[1]-second[1])-11.7,0))-r) for p,r in zip(smalls,(4.6,2.7)))
    return M
RULES=[("Thumb reach, small hand","reach_small",50,85,"% of thumb"),("Thumb reach, large hand","reach_large",50,85,"% of thumb"),
 ("Rare buttons, small hand","rare_small",0,100,"% of thumb"),("Rare buttons, large hand","rare_large",0,100,"% of thumb"),
 ("Stick to D-pad or ABXY, centre to centre","apart",32,40,"mm"),("Gap from rare buttons to a control in use","stray",5,99,"mm"),
 ("Handle thickness (as a round bar)","girth_d",35,44,"mm"),("Handle leans out","lean_out",15,25,"deg"),("Handle leans back","lean_back",8,20,"deg"),
 ("Handle length below the trigger","length",100,135,"mm"),("Sharpest edge under the hand","edge",5,99,"mm radius"),
 ("Trigger pull at the tip","pull",6,9,"mm"),("Trigger to bumper","bumper",0,24,"mm"),
 ("Middle finger room above the lever","shelf",FINGER,99,"mm"),("Lever length along the finger","lever",24,99,"mm"),("Lever height across the fingers","one_finger",0,22,"mm"),
 ("Screen hidden at each end","screen",0,3,"mm")]
def report(M):
    bad=0
    for name,k,lo,hi,u in RULES:
        v=M[k]; a,b=v if isinstance(v,tuple) else (v,v); ok=a>=lo-.05 and b<=hi+.05; bad+=not ok
        print(f"{'pass' if ok else 'FAIL'}  {name:44s}{a:6.1f}"+(f" to {b:.1f}" if isinstance(v,tuple) else "")+f" {u}   (rule {lo} to {hi})")
    return bad
if __name__=="__main__":
    face,back=F.trigger_faces()
    M=measure(F.MAIN,F.SECOND,F.RING,list(F.SMALLS.values()),F.LEVER_LINE,F.LEVER_W,(float(face(-21)),-21),(float(face(-12)),-12),F.SWING,F.trigger_opening(-12))
    sys.exit(report(M)>0)
