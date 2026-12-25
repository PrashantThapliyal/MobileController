"""Studio pictures of the 3D model. python3 render.py built.json OUT_DIR [views] [samples] [width]

Needs `pip install bpy pillow`. For a model built with a tablet, set its size in mm: PL=211 PW=124.7 python3 render.py ...
SCHEME=white shows a white body. The dotted grip, the line around it and the game on the screen exist only in these pictures."""
import sys,json,base64,math,os,tempfile
import numpy as np, bpy, bmesh
from mathutils import Vector, Matrix
SCHEME=os.environ.get("SCHEME","carbon"); src,out=sys.argv[1],sys.argv[2]; views=(sys.argv[3] if len(sys.argv)>3 else "hero").split(","); samples=int(sys.argv[4]) if len(sys.argv)>4 else 48; W=int(sys.argv[5]) if len(sys.argv)>5 else 1600
d=json.load(open(src)); bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
arr=lambda v,t: np.frombuffer(base64.b64decode(v),t) if isinstance(v,str) else np.array(v,t)
rgb=lambda h:tuple((lambda c:c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4)(int(h[i:i+2],16)/255) for i in (1,3,5))+(1,)
def mat(name,h,rough,coat=0,metal=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value=rgb(h); b.inputs["Roughness"].default_value=rough; b.inputs["Coat Weight"].default_value=coat; b.inputs["Coat Roughness"].default_value=.12; b.inputs["Metallic"].default_value=metal; return m
def link(m,a,b): m.node_tree.links.new(a,b)
import screen as game
S={"carbon":dict(body="#222327",grip="#17181b",pull="#0c0d0f",key="#0e0f11",stick="#111214",well="#17181b",ink="#e9ebee",floor="#c9ccd1",rough=.42,exp=.55,glow=1.0),
   "white":dict(body="#eceae5",grip="#d9d7d1",pull="#1b1c1f",key="#17181a",stick="#17181a",well="#d9d7d1",ink="#e9ebee",floor="#b9bec6",rough=.36,exp=.0,glow=1.0)}[SCHEME]
def shell(name,textured):
    """Body colour. A sweeping line parts the smooth face from the handle's fine raised dots."""
    m=mat(name,S["body"],S["rough"]); n=m.node_tree.nodes; B=n["Principled BSDF"]; co=n.new("ShaderNodeTexCoord"); xyz=n.new("ShaderNodeSeparateXYZ"); link(m,co.outputs["Object"],xyz.inputs[0]); X,Y,Z=xyz.outputs
    if not textured: return m
    def M(op,*v):
        k=n.new("ShaderNodeMath"); k.operation=op
        for i,q in enumerate(v):
            if isinstance(q,(int,float)): k.inputs[i].default_value=q
            else: link(m,q,k.inputs[i])
        return k.outputs[0]
    def step(o,a,b):
        q=n.new("ShaderNodeMapRange"); q.interpolation_type="SMOOTHSTEP"; q.inputs[1].default_value=a; q.inputs[2].default_value=b; link(m,o,q.inputs[0]); return q.outputs[0]
    # signed distance to the line: x beyond LINE(y) on the face; everything on the back below the back button
    c=n.new("ShaderNodeFloatCurve"); cv=c.mapping.curves[0]; P=sorted(((y+70)/130,x/70) for y,x in LINE)
    while len(cv.points)<len(P): cv.points.new(.5,.5)
    for q,p in zip(cv.points,P): q.location=p
    c.mapping.update(); link(m,M("DIVIDE",M("ADD",Y,70.),130.),c.inputs["Value"]); front=M("SUBTRACT",M("ABSOLUTE",X),M("MULTIPLY",c.outputs[0],70.))
    back=M("MULTIPLY",M("ADD",Z,3.),-1.); low=M("SUBTRACT",6.,Y); D=M("MAXIMUM",front,M("MINIMUM",back,low)); inn=step(D,-.05,.05)
    mix=n.new("ShaderNodeMix"); mix.data_type="RGBA"; mix.inputs[6].default_value=rgb(S["body"]); mix.inputs[7].default_value=rgb(S["grip"]); link(m,inn,mix.inputs[0]); link(m,mix.outputs[2],B.inputs["Base Color"])
    rr=n.new("ShaderNodeMapRange"); rr.inputs[3].default_value=S["rough"]; rr.inputs[4].default_value=.62; link(m,inn,rr.inputs[0]); link(m,rr.outputs[0],B.inputs["Roughness"])
    groove=step(M("ABSOLUTE",D),.12,.42); b1=n.new("ShaderNodeBump"); b1.inputs["Distance"].default_value=.6; b1.inputs["Strength"].default_value=1; link(m,groove,b1.inputs["Height"])
    v=n.new("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value=.72; v.inputs["Randomness"].default_value=.12; link(m,co.outputs["Object"],v.inputs["Vector"])
    bp=n.new("ShaderNodeBump"); bp.invert=True; bp.inputs["Distance"].default_value=.35; link(m,M("MULTIPLY",step(D,.5,1.4),.55),bp.inputs["Strength"]); link(m,step(v.outputs["Distance"],.18,.5),bp.inputs["Height"]); link(m,b1.outputs[0],bp.inputs["Normal"]); link(m,bp.outputs[0],B.inputs["Normal"])
    return m
LINE=[(-70,34),(-62,31),(-52,33),(-40,39.5),(-28,44.5),(-12,47),(4,46.5),(18,45.5),(28,46),(36,52),(60,70)]
PL,PW=float(os.environ.get('PL',160)),float(os.environ.get('PW',76))
def screen():
    m=mat("screen","#010102",.05); n=m.node_tree.nodes; B=n["Principled BSDF"]; co=n.new("ShaderNodeTexCoord"); mp=n.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value=(1/(PL-4),1/(PW-4),1); mp.inputs["Location"].default_value=(.5,.5,0); link(m,co.outputs["Object"],mp.inputs[0])
    t=n.new("ShaderNodeTexImage"); p=os.path.join(tempfile.gettempdir(),f"controller-screen-{os.getpid()}.png"); game.draw(int(PL*14),int(PW*14),p); t.image=bpy.data.images.load(p); t.image.pack(); os.remove(p); t.extension="CLIP"; link(m,mp.outputs[0],t.inputs["Vector"]); link(m,t.outputs[0],B.inputs["Emission Color"]); B.inputs["Emission Strength"].default_value=S["glow"]; return m
M={"shell":shell("shell",True),"plain":mat("plain",S["pull"],.3,.3),"pull":mat("pull",S["pull"],.34,.1),"key":mat("key",S["key"],.22,.6),"stick":mat("stick",S["stick"],.6),"graph":mat("graph","#101113",.5),"ink":mat("ink",S["ink"],.5),
   "phone":mat("phone","#17181b",.25,.3),"steel":mat("steel","#4a4c52",.35,0,.8),"pcb":mat("pcb","#0a0b0c",.6),"screen":screen(),"key_a":mat("ia","#53c26a",.5),"key_b":mat("ib","#ee4b4b",.5),"key_x":mat("ix","#4d9cf5",.5),"key_y":mat("iy","#f6c243",.5)}
KIND=(("front back cap_","shell"),("bumper","plain"),("trigger rear","pull"),("menu home view share dpad key","key"),("stick","stick"),("phone","phone"),("usb_port plug slide","steel"),("board module screw ports","pcb"))
pick=lambda n:next((k for p,k in KIND if n.startswith(tuple(p.split()))),"graph")
root=bpy.data.objects.new("root",None); sc.collection.objects.link(root)
for b in d["bodies"]:
    s=d["shapes"][b["shape"]]; P=arr(s["positions"],np.float32).reshape(-1,3); I=arr(s.get("indices",s.get("triangles")),np.uint32).reshape(-1,3)
    n=b["id"].split("#")[1]; me=bpy.data.meshes.new(n); me.from_pydata(P.tolist(),[],I.tolist()); mx=Matrix(np.array(b["matrix"]).reshape(4,4).T.tolist())
    o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); o.matrix_world=mx; o.parent=root; me.materials.append(M[pick(n)])
    if mx.determinant()<0: me.flip_normals()
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.002); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(28))
    top={"home":19,"menu":19,"view":19,"share":19}.get(n,20.9 if n.startswith("key") else None)      # the floor of the engraved mark
    if n=="phone" or top:
        me.materials.append(M["screen" if n=="phone" else n if n in M else "ink"])
        for p in me.polygons:
            if p.normal.z>.99 and (n=="phone" or abs(p.center.z-top)<.01): p.material_index=1
sc.render.engine="CYCLES"; sc.cycles.samples=samples; sc.cycles.use_denoising=True; sc.cycles.device="CPU"; sc.cycles.max_bounces=6
sc.view_settings.view_transform="AgX"; sc.view_settings.look="AgX - Medium High Contrast"; sc.view_settings.exposure=S['exp']
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; bg=w.node_tree.nodes["Background"]; bg.inputs[0].default_value=(.9,.93,1,1); bg.inputs[1].default_value=.3
pl=bpy.data.meshes.new("floor"); pl.from_pydata([(-6000,-6000,0),(6000,-6000,0),(6000,6000,0),(-6000,6000,0)],[],[(0,1,2,3)]); fl=bpy.data.objects.new("floor",pl); sc.collection.objects.link(fl); pl.materials.append(mat("floor",S["floor"],.7))
def area(loc,size,power,at=(0,0,0),col=(1,1,1)):
    l=bpy.data.lights.new("a","AREA"); l.shape="RECTANGLE"; l.size,l.size_y=size; l.energy=power; l.color=col; o=bpy.data.objects.new("a",l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat("-Z","Y").to_euler()
# position, aim, lens, face down?, lift above the table
V={"hero":((-70,-420,480),(0,-10,0),69,0,0),"front":((0,-14,900),(0,-14,0),92,0,0),"back":((110,-430,450),(0,-8,0),66,1,14),"side":((420,-60,120),(92,-14,0),75,0,0),
   "shoulder":((300,330,250),(98,20,0),95,0,0),"top":((0,520,120),(0,20,0),66,0,12),"ports":((-40,-330,60),(0,-20,-6),92,0,0),"open":((-150,-165,125),(88,-4,4),66,0,0),"wide":((-90,-560,600),(0,-8,0),66,0,0),"wideback":((130,-560,560),(0,-4,0),64,1,14),"end":((-20,430,210),(96,14,4),80,0,0)}
cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co; cam.clip_end=9000
sc.render.image_settings.file_format="PNG"; sc.render.image_settings.color_mode="RGB"
for v in views:
    loc,at,lens,flip,lift=V[v]; root.matrix_world=Matrix.Rotation(math.pi,4,"Y") if flip else Matrix.Identity(4)
    if "phone" in bpy.data.objects: bpy.data.objects["phone"].hide_render=v=="open"      # shows the plug and the rubber
    bpy.context.view_layer.update(); fl.location.z=min((o.matrix_world@Vector(q)).z for o in root.children for q in o.bound_box)-.2-lift
    for o in [o for o in sc.collection.objects if o.type=="LIGHT"]: bpy.data.objects.remove(o)
    area((-380,330,430),(160,520),2.6e6,col=(1,.985,.96)); area((430,200,230),(60,560),1.0e6,col=(.94,.97,1)); area((0,-60,900) if v!="front" else (0,900,700),(500,300),.55e6); area((0,-560,190),(640,70),.3e6)
    z=(Vector(loc)-Vector(at)).normalized(); x=Vector((0,1,0) if v=="front" else (0,0,1)).cross(z).normalized(); y=z.cross(x); co.matrix_world=Matrix(((x.x,y.x,z.x,loc[0]),(x.y,y.y,z.y,loc[1]),(x.z,y.z,z.z,loc[2]),(0,0,0,1)))
    cam.lens=lens; sc.render.resolution_x=W; sc.render.resolution_y=int(W*.6); sc.render.filepath=os.path.join(out,v+".png"); bpy.ops.render.render(write_still=True)
