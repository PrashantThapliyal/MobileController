"""Studio pictures of the 3D model. python3 render.py built.json OUT_DIR [views] [samples]   (needs `pip install bpy`)"""
import sys,json,base64,math,os
import numpy as np
import bpy
from mathutils import Vector, Matrix
src,out=sys.argv[1],sys.argv[2]; views=sys.argv[3].split(","); samples=int(sys.argv[4]); W=int(sys.argv[5]) if len(sys.argv)>5 else 1600
clear="--clear" in sys.argv
d=json.load(open(src))
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
def arr(v,t): return np.frombuffer(base64.b64decode(v),t) if isinstance(v,str) else np.array(v,t)
def mat(name,hexc,rough,spec=0.5,coat=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; b=m.node_tree.nodes["Principled BSDF"]
    c=[(int(hexc[i:i+2],16)/255)**2.2 for i in (1,3,5)]; b.inputs["Base Color"].default_value=(*c,1); b.inputs["Roughness"].default_value=rough; b.inputs["Specular IOR Level"].default_value=spec; b.inputs["Coat Weight"].default_value=coat; return m
M={"shell":mat("shell","#efeeea",.42),"key":mat("key","#e2e1dc",.38),"graph":mat("graph","#26272a",.5),"screen":mat("screen","#0a0b0e",.08,.6),"phone":mat("phone","#1b1c20",.3),"steel":mat("steel","#3a3b3f",.45),"ink":mat("ink","#55565a",.6),"pcb":mat("pcb","#17181a",.6)}
def grain(m):
    """Fine moulded grain where the palm and fingers hold the back. It is a mould finish, so the CAD model has none."""
    n,l=m.node_tree.nodes,m.node_tree.links; add=lambda t,**k:(lambda q:[setattr(q,a,b) for a,b in k.items()] and q or q)(n.new(t))
    co=add("ShaderNodeTexCoord"); xyz=add("ShaderNodeSeparateXYZ"); l.new(co.outputs["Object"],xyz.inputs[0])
    v=add("ShaderNodeTexVoronoi"); v.inputs["Scale"].default_value=.75; l.new(co.outputs["Object"],v.inputs["Vector"])
    def ramp(out,a,b):
        q=n.new("ShaderNodeMapRange"); q.interpolation_type="SMOOTHSTEP"; q.inputs[1].default_value=a; q.inputs[2].default_value=b; l.new(out,q.inputs[0]); return q.outputs[0]
    k=n.new("ShaderNodeMath"); k.operation="MULTIPLY"; l.new(ramp(xyz.outputs[2],-3,-6),k.inputs[0]); l.new(ramp(xyz.outputs[1],24,16),k.inputs[1])
    bp=n.new("ShaderNodeBump"); bp.invert=True; bp.inputs["Distance"].default_value=.22; l.new(k.outputs[0],bp.inputs["Strength"]); l.new(v.outputs["Distance"],bp.inputs["Height"]); l.new(bp.outputs[0],n["Principled BSDF"].inputs["Normal"])
M["back"]=mat("back","#efeeea",.5); grain(M["back"])
def pick(n):
    if n.startswith("back"): return "back"
    if n.startswith(("front","back","cap_")): return "shell"
    if n.startswith(("bumper","trigger","menu","home","view","share","dpad","key")): return "key"
    if n=="phone": return "phone"
    if n in ("usb_port","plug"): return "steel"
    if n.startswith("slide"): return "steel"
    if n.startswith(("board","module","screw","ports")): return "pcb"
    return "graph"
for b in d["bodies"]:
    s=d["shapes"][b["shape"]]; P=arr(s["positions"],np.float32).reshape(-1,3); I=arr(s.get("indices",s.get("triangles")),np.uint32).reshape(-1,3)
    n=b["id"].split("#")[1]; me=bpy.data.meshes.new(n); me.from_pydata(P.tolist(),[],I.tolist()); 
    mx=Matrix(np.array(b["matrix"]).reshape(4,4).T.tolist())
    o=bpy.data.objects.new(n,me); sc.collection.objects.link(o); o.matrix_world=mx; me.materials.append(M[pick(n)])
    if mx.determinant()<0: me.flip_normals()
    import bmesh; bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=0.002); bm.to_mesh(me); bm.free()
    me.shade_smooth(); me.set_sharp_from_angle(angle=math.radians(28))
    if n=="phone":
        me.materials.append(M["screen"])
        for p in me.polygons:
            if p.normal.z>.99 and abs(p.center.z)>0: p.material_index=1
    if n in("home","menu","view","share"):
        me.materials.append(M["ink"])
        for p in me.polygons:
            if p.normal.z>.999 and abs(p.center.z-19)<.01: p.material_index=1
    if n.startswith("key"):
        me.materials.append(M["ink"])
        for p in me.polygons:
            if p.normal.z>.999 and abs(p.center.z-20.9)<.01: p.material_index=1
sc.render.engine="CYCLES"; sc.cycles.samples=samples; sc.cycles.use_denoising=True; sc.cycles.device="CPU"; sc.cycles.max_bounces=6
sc.view_settings.view_transform="AgX"; sc.view_settings.look="AgX - Medium High Contrast"; sc.view_settings.exposure=1
w=bpy.data.worlds.new("w"); sc.world=w; w.use_nodes=True; w.node_tree.nodes["Background"].inputs[0].default_value=(.93,.94,.96,1); w.node_tree.nodes["Background"].inputs[1].default_value=.4
def area(loc,size,power,at=(0,0,0)):
    l=bpy.data.lights.new("a","AREA"); l.shape="RECTANGLE"; l.size,l.size_y=size; l.energy=power; o=bpy.data.objects.new("a",l); sc.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(at)-Vector(loc)).to_track_quat("-Z","Y").to_euler()
V={"hero":((-150,-330,300),(4,-10,0),46),"front":((0,0,900),(0,-6,0),82),"back":((130,330,-230),(0,-2,-2),42),"shoulder":((235,190,95),(103,34,2),50),"grip":((250,-215,-160),(104,-10,-4),50),"ports":((-70,-300,-95),(12,-22,-3),78),"open":((-150,-165,125),(88,-4,4),66),"low":((60,-420,140),(40,-20,0),62),"palm":((330,-200,-190),(104,-14,-4),50),"side":((560,40,-10),(100,0,0),82),"top":((104,430,20),(104,0,0),82)}
cam=bpy.data.cameras.new("c"); co=bpy.data.objects.new("c",cam); sc.collection.objects.link(co); sc.camera=co; cam.clip_end=5000
sc.render.film_transparent=clear; sc.render.image_settings.file_format="PNG"; sc.render.image_settings.color_mode="RGBA" if clear else "RGB"
for v in views:
    for o in [o for o in sc.collection.objects if o.type=="LIGHT"]: bpy.data.objects.remove(o)
    if "phone" in bpy.data.objects: bpy.data.objects["phone"].hide_render=v=="open"      # shows the plug and the rubber
    loc,at,lens=V[v]; f=-1 if loc[2]<-50 or v=="back" else 1
    area((-260,220,420*f),(420,260),1.5e6,at); area((420,-40,180*f),(120,420),0.55e6,at); area((-60,-420,120*f),(500,120),0.3e6,at)
    co.location=loc; dr=Vector(at)-Vector(loc); up="Y"; co.rotation_euler=dr.to_track_quat("-Z",up).to_euler()
    if v in("front","hero","back","shoulder","grip","side","top","ports","open","low","palm"):
        # keep the phone's screen side up or towards the viewer
        z=-dr.normalized(); upv=Vector((0,0,1)) if v not in("back","front","hero") else Vector((0,1,0)); 
        if v in("grip","palm"): upv=Vector((0,1,0))
        x=upv.cross(z).normalized(); y=z.cross(x); co.matrix_world=Matrix(((x.x,y.x,z.x,loc[0]),(x.y,y.y,z.y,loc[1]),(x.z,y.z,z.z,loc[2]),(0,0,0,1)))
    cam.lens=lens; sc.render.resolution_x=W; sc.render.resolution_y=int(W*.62); sc.render.filepath=os.path.join(out,v+".png"); bpy.ops.render.render(write_still=True)
