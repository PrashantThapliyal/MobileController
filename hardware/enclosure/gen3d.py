"""Writes the 3D model source. Set CAD_PROJECT to choose the output folder."""
import os
import numpy as np
from form import face_z, back_z, loft_rows, trigger_rows, trigger_opening, MAIN, SECOND, SMALLS, rear_outline, REAR_AT, REAR_PROUD, TRIGGER_X, TRIGGER_HALF, HINGE, SWING, TOP, DY
P=os.environ.get("CAD_PROJECT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "source"))+"/"
os.makedirs(P,exist_ok=True)
def w(n,s): open(P+n+".txt","w").write("partdown 2\n"+s.strip()+"\n")

# Black, like the finished product. The parts that fingers press are a shade darker than the shell.
SHELL='color "#2a2c30"'; KEY='color "#131417"'; DARK='color "#1b1c1f"'; PULL='color "#101113"'; GRAPH='color "#232427"'
INK={"A":"#53c26a","B":"#ee4b4b","X":"#4d9cf5","Y":"#f6c243"}; MARK="#e9ebee"
MADE='made by injection_mold\n  or made by print, material "PETG"'
def loft(pfx,kind,grow=0.0):
    rows=loft_rows(kind,grow)
    sk="\n".join(f"  sketch {pfx}{i} on xz({-y:.3f}) {{ s = spline([{', '.join(f'[{a:.2f}, {b:.2f}]' for a,b in p)}]) }}" for i,(y,p) in enumerate(rows))
    return sk,"["+", ".join(f"{pfx}{i}" for i in range(len(rows)))+"]"
OUT_S,OUT_L=loft("o","out"); IN_S,IN_L=loft("i","in")
# The line, seen from the front, where the bumper leaves the shell.
# Outline of both grip boards. It is a copy of GRIP in ../electronics/design.py, so change both.
BOARD=[(8.8,35),(31,35),(40,27),(45.5,12),(48,-4),(49.5,-20),(49,-33),(44,-40),(37.5,-42.6),(24,-42.6),(19,-37.8),(8.8,-37.5),(8.8,-28.6),(4,-28.6),(4,31),(8.8,31)]
# The bridge, seen along its length: (lowest y, highest y, lowest z, highest z). The steel slide runs in a channel of the sleeve.
# why: the flex cable folds up inside the slide. The channel is as tall as the grips allow, so that the fold is as round as possible.
SLEEVE,CHANNEL,SLIDE=(-26.2,27.2,-11.5,-2.3),(-10.2,24.8,-9.9,-3.9),(-10,24.6,-9.7,-4.1)
STEEL=0.8                               # thickness of the slide's sheet
FLEX_Y=(14.75,23.25)                    # the 16-way cable, in line with the sockets on both boards
FLEX_TIP,FLEX_LONG,FLEX_T=118,280,0.15  # where the slide turns the cable back, its free length between the sockets, its thickness
def bar(b,g=0,corner=""): return f"rect({b[1]-b[0]+2*g:.2f}, {b[3]-b[2]+2*g:.2f}, center: [{(b[0]+b[1])/2:.2f}, {(b[2]+b[3])/2:.2f}]{corner})"
SEAM=[(16,41.6),(23,41),(30,38.9),(36.4,35),(41.4,30),(45.4,25.4),(60,16)]      # runs beside the shoulder's curve, then leaves it
def seam_line(d):
    (x,y),*Q,(u,v)=SEAM; a=3.2+d; return f"path([{a}, {y+d}], line([{x}, {y+d}]), spline([{', '.join(f'[{a}, {b+d}]' for a,b in Q)}, [{u}, {v+d}]]), line([60, {v+d}]), line([60, 70]), line([{a}, 70]))"
# A compact button on the back of each grip, under the middle fingertip.
rear=lambda grow:"spline(["+", ".join(f"[{x:.2f}, {y:.2f}]" for x,y in rear_outline(grow))+"])"
PADDLE,PADDLE_IN=rear(0.5),rear(0)
# Charging port on the lower edge of the bridge, away from both hands. It sits in a housing that is part of the bridge
# sleeve, in the middle for a 160 mm phone. u runs along the bridge, v into it.
PORT_AT=(-81.5,-37.6)
def uv(u,v,z=None):
    x,y=PORT_AT[0]+u,PORT_AT[1]+v
    return f"[{x:.3f}, {y:.3f}]" if z is None else f"[{x:.3f}, {y:.3f}, {z:.2f}]"
def patch(u0,u1,v0,v1): return f"polygon([{uv(u0,v0)}, {uv(u1,v0)}, {uv(u1,v1)}, {uv(u0,v1)}])"
USB_U,BOARD_TOP=0,-7.85                 # leaves 3.8 mm behind the board for the 5-way cable connector
USB_Z=BOARD_TOP+1.6
BOARD_L,BOARD_D=26,19                  # charging board: length along the bridge, depth into it
B=BOARD_L/2
PORT_OUTLINE=[(-B,3),(B,3),(B,3+BOARD_D),(-B,3+BOARD_D)]
POD=(PORT_AT[0]-B-7.5,PORT_AT[0]+B+7.5)  # ends of the port housing, measured from the right grip
COVER_SCREWS=[(PORT_AT[0]-B-3.8,-20),(PORT_AT[0]+B+3.8,-31)]
SCREWS=[(5,34.2),(5,-33),(42,-45.5)]
def post(x,y,lo,hi):
    """Bottom and height of a screw post that always ends inside the skin."""
    P=[(x+a,y+b) for a in(-3,3) for b in(-3,3)]; lo=max([lo]+[back_z(*p)+1.3 for p in P]); return lo,min([hi]+[face_z(*p)-1.3 for p in P])-lo
POST=[post(x,y,-26,16.8) for x,y in SCREWS]
GRIP=f"""part "Grip shell" {{
  material "ABS"
  {SHELL}
  {MADE}
  param half: count = 1 in 0..1 "0 back, 1 front"
  param floor_gap: length = 12 in 10..12 "Phone slot opening"
  param seam_z: length = -2 "Height of the seam"
  let up = [{MAIN[0]}, {MAIN[1]}]
  let low = [{SECOND[0]}, {SECOND[1]}]
{OUT_S}
  // why: one continuous skin, so the bumper, rear paddle and screw caps are cut from this same form.
  body = loft({OUT_L})
{IN_S}
  hollow = cut(loft: {IN_L})
  // Shallow seats for the rubber lining, so the opening stays 12 mm high.
  sketch seat_plan on yz {{ s = rect(78, 2, center: [0, 3.2]) }}
  lining_seat = cut(seat_plan, depth: 5.6)
  sketch front_seat_plan on yz {{ s = rect(70, 1.5, center: [0, 14.45]) }}
  front_seat = cut(front_seat_plan, depth: 3.1)
  // why: the slot runs out at the top and the bottom, so a tablet taller than the grip can slide in.
  sketch slot_plan on yz {{ s = rect(200, floor_gap, center: [0, 3 + floor_gap / 2]) }}
  phone_slot = cut(slot_plan, depth: 20)
  let screws = [{', '.join(f'[{a}, {b}]' for a,b in SCREWS)}]
  sketch post_a on xy({POST[0][0]:.2f}) {{ s = circle(d: 6, center: screws[0]) }}
  post_1 = extrude(post_a, {POST[0][1]:.2f})
  sketch post_b on xy({POST[1][0]:.2f}) {{ s = circle(d: 6, center: screws[1]) }}
  post_2 = extrude(post_b, {POST[1][1]:.2f})
  sketch post_c on xy({POST[2][0]:.2f}) {{ s = circle(d: 6, center: screws[2]) }}
  post_3 = extrude(post_c, {POST[2][1]:.2f})
  sketch pilot_plan on xy(5.5) {{ s = repeat(circle(d: 1.8), at: screws) }}
  pilots = cut(pilot_plan, depth: 14)
  sketch clear_plan on xy(seam_z) {{ s = repeat(circle(d: 2.5), at: screws) }}
  clears = cut(clear_plan, depth: 10)
  sketch head_plan on xy(-7) {{ s = repeat(circle(d: 5), at: screws) }}
  heads = cut(head_plan, depth: 30)
  sketch bridge_plan on yz(3) {{ s = BRIDGE_PLAN }}
  bridge_pocket = cut(bridge_plan, depth: 25)
  // Way for the flex cable from the bridge up to the socket on the board.
  sketch cable_plan on yz(5) {{ s = {bar((FLEX_Y[0]-.4,FLEX_Y[1]+.4,-9.6,-2.4))} }}
  cable_way = cut(cable_plan, depth: 4)
  sketch stick_plan on xy(40) {{ s = circle(d: 20.4, center: STICK) }}
  stick_hole = cut(stick_plan, depth: 29)
CONTROLS
  sketch small_plan on xy(40) {{ s = repeat(circle(d: 6), at: SMALL) }}
  small_holes = cut(small_plan, depth: 29)
  // The bumper takes the whole top edge, with one even gap.
  sketch bumper_plan on xy(40) {{ s = {seam_line(-0.7)} }}
  bumper_gap = cut(bumper_plan, depth: 36)
  // The trigger comes out of the back of the top edge. The opening follows the trigger's own back,
  // with room for its 16 degree swing, so no dark hollow shows behind it.
TRIGGER_HOLE
  sketch rear_plan on xy(-7.5) {{ s = {PADDLE} }}
  rear_hole = cut(rear_plan, depth: 30)
  seam = split(by: xy(seam_z), half: half)
  frame base = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
  frame rail = place(origin: [0, 0, 0], z: [1, 0, 0], x: [0, 1, 0])
  frame push = place(origin: [0, 0, 0], z: [0, 1, 0], x: [1, 0, 0])
  frame hinge = place(origin: [0, {HINGE[0]}, {HINGE[1]}], z: [1, 0, 0], x: [0, 1, 0])
  frame stick_pivot = place(origin: [STICKX, 8], z: [0, 0, 1], x: [1, 0, 0])
}}"""
# Points on a circle round the trigger's hinge. 0 degrees is straight back.
arc=lambda r,A: [f"[{HINGE[0]+r*np.sin(np.radians(a)):.3f}, {0.2-r*np.cos(np.radians(a)):.3f}]" for a in A]
TRIG=[(4.3,42.2+DY,TRIGGER_HALF+.6)]+[(z,round(min(trigger_opening(z),51+DY),2),round(TRIGGER_HALF+g,2)) for z,g in ((0,.5),(-3.5,.4),(-5.6,.3),(-7.4,.2),(-9.4,.1),(-12,.1),(-14,.1))]+[(-20,round(min(trigger_opening(-14),51+DY),2),round(TRIGGER_HALF+.1,2))]
TRIG_S="\n".join(f"  sketch h{i} on xy({z}) {{ s = rect({2*h}, {74-f:.2f}, center: [{TRIGGER_X}, {(74+f)/2:.2f}], corner: 3) }}" for i,(z,f,h) in enumerate(TRIG))+"\n  trigger_hole = cut(loft: ["+", ".join(f"h{i}" for i in range(len(TRIG)))+"])"+f"""
  // Room for the trigger's skirt to turn in.
  sketch skirt_room_plan on yz({TRIGGER_X+TRIGGER_HALF-3.1:.2f}) {{ s = polygon([{", ".join(arc(10.1,range(-20,61,5)))}, [{44+DY}, -4], [{39+DY}, -4]]) }}
  skirt_room = cut(skirt_room_plan, depth: {2*TRIGGER_HALF-4:.2f})"""
def bevel(c,r0,r1,deep,name="rim"):
    """A sloping rim round a stick's hole or the D-pad, cut to the height of the face there."""
    z=face_z(*c); return f"""  sketch {name}_plan on xz({-c[1]}) {{ s = polygon([[{c[0]}, 40], [{c[0]+r1+4}, 40], [{c[0]+r1}, {z+.3:.2f}], [{c[0]+r0}, {z-deep:.2f}], [{c[0]}, {z-deep:.2f}]]) }}
  {name} = cut({name}_plan, axis: y, at: {c[0]} mm)"""
def grip(name,title,stick,ctrl,small,bridge):
    ctrl=ctrl.replace("LIGHT",str([SMALLS["home"][0]+8,SMALLS["home"][1]])).replace("HOME",str(list(SMALLS["home"])))
    w(name,GRIP.replace("SMALL",small).replace("BRIDGE_PLAN",bridge).replace("TRIGGER_HOLE",TRIG_S).replace("Grip shell",title).replace("STICKX","%s, %s"%{"up":MAIN,"low":SECOND}[stick]).replace("STICK",stick).replace("CONTROLS",ctrl))
grip("grip_right.part","Right grip shell","low",bevel(SECOND,10.2,12.4,1.7)+"""
  sketch face_plan on xy(40) { s = repeat(circle(d: 11), at: ring(center: up, d: 19, count: 4)) }
  face_holes = cut(face_plan, depth: 29)
  sketch port_plan on yz(6) { s = rect(15, 7.6, center: [0, 7.4], corner: 2) }
  port_hole = cut(port_plan, depth: 13)
  sketch light_plan on xy(40) { s = circle(d: 1.2, center: LIGHT) }
  light_hole = cut(light_plan, depth: 29)
  sketch home_plan on xy(40) { s = circle(d: 9.8, center: HOME) }
  home_hole = cut(home_plan, depth: 31)""",str([list(SMALLS["menu"])]),bar(SLEEVE,.3,", corner: 3"))
grip("grip_left.part","Left grip shell","up",bevel(MAIN,10.2,12.4,1.7)+"\n"+bevel(SECOND,14,15.4,.9,"well")+"""
  sketch pad_plan on xy(40) { s = rect(24, 9, center: low, corner: 3.3) + rect(9, 24, center: low, corner: 3.3) }
  pad_hole = cut(pad_plan, depth: 29)""",str([list(p) for p in SMALLS.values()]),bar(SLIDE,.5,", corner: 0.8"))
w("stick.part",f"""part "Thumbstick" {{
  material "ABS"
  {DARK}
  {MADE}
  // The profile turns about the pivot, which is at the origin.
  sketch prof on xz {{ s = path([0, 10.9], line([3, 10.9]), line([8, 7]), line([sqrt(12.8 * 12.8 - 49), 7]), arc([4, sqrt(12.8 * 12.8 - 16)], radius: 12.8, way: ccw), line([3.7, 14.8]), line([8.2, 15.7]), arc([9.1, 16.7], radius: 1, way: ccw), line([9.1, 17.9]), arc([8.1, 18.9], radius: 1, way: ccw), line([0, 17.7])) }}
  cap = revolve(prof, axis: y)
  sketch post_plan on xy(5.2) {{ s = circle(d: 5) }}
  post = extrude(post_plan, 8)
  frame pivot = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}""")
w("stick_module.part",f"""part "Stick module" {{
  bought
  mass 9 g
  color "#c9ccd2"
  designation "16 mm stick module"
  // rough: outline only, to be replaced with the supplier's model.
  sketch b on xy(3.8) {{ s = rect(16, 16, corner: 1) }}
  can = extrude(b, 6.2)
  sketch c on xy(10) {{ s = circle(d: 11) }}
  bowl = cut(c, depth: 5.2)
  sketch e on xy(3.8) {{ s = rect(4, 9, center: [9.5, 0]) + rect(9, 4, center: [0, 9.5]) }}
  sensors = extrude(e, 5)
  frame foot = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}""")
SEAT="frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])"
for L in "ABXY":
    w(f"button_{L.lower()}.part",f"""part "Button {L}" {{
  material "ABS"
  {KEY}
  {MADE}
  sketch a on xy(12.2) {{ s = circle(d: 12.2) }}
  flange = extrude(a, 1.4)
  // A gently domed cap.
  sketch b on xz {{ s = path([0, 13], line([5.15, 13]), line([5.15, 20.2]), arc([4.4, 20.95], radius: 0.75, way: ccw), arc([0, 21.3], radius: 28, way: ccw)) }}
  cap = revolve(b, axis: y)
  sketch t on xy(24) {{ s = text("{L}", height: 4.2, at: [0, -2.1], align: center) }}
  letter = cut(t, depth: 3.1)
  color letter.floor "{INK[L]}"
  {SEAT}
}}""")
w("dpad.part",f"""part "Directional pad" {{
  material "ABS"
  {KEY}
  {MADE}
  let plus = formula(a, b, r, is: rect(a, b, corner: r) + rect(b, a, corner: r))
  sketch a on xy(12.2) {{ s = plus(25, 10.4, 3) }}
  flange = extrude(a, 1.4)
  sketch b on xy(13) {{ s = plus(23.3, 8.3, 3) }}
  cap = extrude(b, 8)
  soft = fillet(edges(cap.end, cap.sides), 1)
  sketch d on xz {{ s = path([0, 24], line([14, 24]), line([11, 21.2]), arc([0, 19.6], radius: 38, way: cw)) }}
  dish = cut(d, axis: y)
  {SEAT}
}}""")
MARKS={"menu":"repeat(rect(2.7, 0.42), at: [[0, 0.9], [0, 0], [0, -0.9]])",
 "view":"rect(1.7, 1.7, center: [-0.4, 0.4]) - rect(1, 1, center: [-0.4, 0.4]) + rect(0.36, 1.5, center: [1.15, -0.4]) + rect(1.6, 0.36, center: [0.53, -1.15])",
 "share":"rect(2.7, 2, corner: 0.4) - circle(d: 1.1)",
 "home":"polygon([[-2.6, 0], [0, 2.4], [2.6, 0], [1.9, 0], [1.9, -2.2], [0.6, -2.2], [0.6, -0.6], [-0.6, -0.6], [-0.6, -2.2], [-1.9, -2.2], [-1.9, 0]])"}
def small(name,title,d,mark,flange=None):
    w(name+".part",f"""part "{title}" {{
  material "ABS"
  {KEY}
  {MADE}
  sketch a on xy(11.6) {{ s = {flange or f"circle(d: {d+2})"} }}
  flange = extrude(a, 1.4)
  sketch b on xy(12.6) {{ s = circle(d: {d}) }}
  cap = extrude(b, 6.7)
  soft = fillet(edges(cap.end, cap.sides), 0.5)
  sketch m on xy(24) {{ s = {MARKS[mark]} }}
  icon = cut(m, depth: 5)
  color icon.floor "{MARK}"
  {SEAT}
}}""")
small("small_menu","Menu button",5.4,"menu"); small("small_view","View button",5.4,"view"); small("small_share","Share button",5.4,"share")
small("button_home","Home button",9.2,"home","rect(11.2, 9.2, center: [0, 1], corner: 4.6)")   # flatter below, where the shell curves in
w("bumper.part",f"""part "Bumper" {{
  material "ABS"
  {PULL}
  {MADE}
{OUT_S}
  // why: this is the shell's own skin, so the bumper is flush with it all round.
  skin = loft({OUT_L})
{IN_S}
  inside_cut = cut(loft: {IN_L})
  sketch plan on xy(4.4) {{ s = {seam_line(0)} }}
  sketch plan_top on xy(30) {{ s = {seam_line(0)} }}
  keep_top = cut(loft: [plan, plan_top], outside: true)
  // Tongue that presses its switch on the board.
  sketch b on xz({-(TOP-2)}) {{ s = rect(6, 2.6, center: [14.5, 5.9]) }}
  tongue = extrude(b, 10.8)
  frame seat = place(origin: [0, 0, 0], z: [0, 1, 0], x: [1, 0, 0])
}}""")
T=trigger_rows()
T_S="\n".join(f"  sketch t{i} on xy({z}) {{ s = spline([{', '.join(f'[{a:.2f}, {c:.2f}]' for a,c in p)}]) }}" for i,(z,p) in enumerate(T))
SKIRT=", ".join(arc(9.7,range(4,49,4))+arc(8.5,range(48,3,-4)))
w("trigger.part",f"""part "Trigger" {{
  material "ABS"
  {PULL}
  {MADE}
{T_S}
  // Starts level with the bumper, swells, dips where the finger rests, then flares at the tip.
  pad = loft([{", ".join(f"t{i}" for i in range(len(T)))}])
  // Lightens it from inside the shell, so the wall stays thin enough to mould without sink marks.
  sketch core on xz({-(42+DY)}) {{ s = rect({2*TRIGGER_HALF-6.2:.2f}, 7.4, center: [{TRIGGER_X}, -1.6], corner: 1.5) }}
  hollow = cut(core, depth: 7)
  // A curved skirt behind the finger. It turns with the trigger, so the opening never shows the inside.
  sketch skirt_plan on yz({TRIGGER_X-TRIGGER_HALF+1.6:.2f}) {{ s = polygon([{SKIRT}]) }}
  skirt = extrude(skirt_plan, {2*TRIGGER_HALF-5.2:.2f})
  frame hinge = place(origin: [0, {HINGE[0]}, {HINGE[1]}], z: [1, 0, 0], x: [0, 1, 0])
}}""")
P_S,P_L=loft("p","out",REAR_PROUD)
w("rear_button.part",f"""part "Rear button" {{
  material "ABS"
  {PULL}
  {MADE}
{P_S}
  // why: the shell's own skin moved out a little, so the button stands proud and still follows the curve of the grip.
  skin = loft({P_L})
{IN_S}
  inside_cut = cut(loft: {IN_L})
  sketch a on xy(-8) {{ s = {PADDLE_IN} }}
  sketch b on xy(-40) {{ s = {PADDLE_IN} }}
  outline = cut(loft: [a, b], outside: true)
  soft = fillet(edges(skin.sides, outline.walls), 1.3)
  // Stem that presses its switch on the back of the board.
  sketch st on xy(-13.5) {{ s = circle(d: 4, center: [{REAR_AT[0]}, {REAR_AT[1]}]) }}
  stem = extrude(st, 13.5)
  {SEAT}
}}""")
w("board.part",f"""part "Circuit board" {{
  material "FR4" (density: 1850 kg/m3)
  color "#2f7d5b"
  made by laser
  sketch a on xy(2) {{ s = polygon([{", ".join(f"[{x}, {y}]" for x,y in BOARD)}]) }}
  board = extrude(a, 1.6)
  {SEAT}
}}""")
w("port_board.part",f"""part "Charging board" {{
  material "FR4" (density: 1850 kg/m3)
  color "#2f7d5b"
  made by laser
  sketch a on xy({BOARD_TOP}) {{ s = polygon([{", ".join(uv(u,v) for u,v in PORT_OUTLINE)}]) }}
  board = extrude(a, 1.2, down: true)
  {SEAT}
}}""")
w("usb_port.part",f"""part "USB-C charging port" {{
  bought
  mass 1 g
  color "#c9ccd2"
  sketch a on xy({BOARD_TOP}) {{ s = {patch(USB_U-2.85,USB_U+2.85,1.65,8.95)} }}
  middle = extrude(a, 3.2)
  end_a = tube(along: [{uv(USB_U-2.85,1.65,USB_Z)}, {uv(USB_U-2.85,8.95,USB_Z)}], d: 3.2)
  end_b = tube(along: [{uv(USB_U+2.85,1.65,USB_Z)}, {uv(USB_U+2.85,8.95,USB_Z)}], d: 3.2)
  sketch m on xy({USB_Z+1.25}) {{ s = {patch(USB_U-3.6,USB_U+3.6,0,7.45)} }}
  mouth = cut(m, depth: 2.5)
  sketch t on xy({USB_Z-0.35}) {{ s = {patch(USB_U-3.3,USB_U+3.3,2.85,7.65)} }}
  tongue = extrude(t, 0.7)
  {SEAT}
}}""")
w("screw_cap.part",f"""part "Screw cap" {{
  material "ABS"
  {SHELL}
  {MADE}
  param x: length = 5
  param y: length = 35.2
{OUT_S}
  // why: cut from the shell's own skin, so the plug disappears into the back.
  skin = loft({OUT_L})
  sketch a on xy(-10) {{ s = circle(d: 4.92, center: [x, y]) }}
  sketch b on xy(-40) {{ s = circle(d: 4.92, center: [x, y]) }}
  outline = cut(loft: [a, b], outside: true)
  {SEAT}
}}""")
w("usb_plug.part",f'''part "USB-C plug" {{
  bought
  mass 3 g
  color "#c9ccd2"
  sketch a on yz(-8.2) {{ s = rect(8.34, 2.56, corner: 1.27) }}
  shell_out = extrude(a, 11)
  sketch m on yz(-4.2) {{ s = rect(6.7, 0.9, corner: 0.4) }}
  mouth = cut(m, depth: 10)
  sketch b on yz(-0.2) {{ s = rect(11.6, 5.4, corner: 1.6) }}
  overmold = extrude(b, 4)
  sketch c on yz(3.6) {{ s = rect(14, 5, corner: 1.4) }}
  carrier = extrude(c, 4)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
w("liner.part",f'''part "Phone grip rubber" {{
  material "TPU"
  {GRAPH}
  made by injection_mold
  or made by print
  param tip: length = 10.4 in 10.4..15 "Height of the fin's tip. 10.4 at rest, higher when a phone bends it"
  // One soft lining that wraps the end of the phone: end pad, back pad and front pad with a fin. Open for the plug.
  sketch a on yz {{ s = rect(66, 11.8, center: [2, 8.9], corner: 1.8) - rect(14, 8.6, center: [0, 7.4], corner: 2) }}
  pad = extrude(a, 1.4, down: true)
  sketch b on yz(-0.7) {{ s = rect(65, 0.8, center: [2, 2.6]) }}
  back_pad = extrude(b, 4.7, down: true)
  sketch c on yz(-0.7) {{ s = rect(66, 0.8, center: [0, 14.7]) }}
  front_pad = extrude(c, 2.2, down: true)
  // At rest a long fin reaches down to 7.4 above the back pad. It bends out of the way, so thin and thick phones are both held.
  sketch f on xz(-33) {{ s = polygon([[-2.7, 15], [-1.8, 15], [-2.1, tip + 0.2], [-2.5, tip]]) }}
  fin = extrude(f, 50)
  // Fine ribs on the back pad for grip.
  sketch h on xz(-34) {{ s = repeat(circle(d: 0.7), at: [[-5, 2.75], [-3.8, 2.75], [-2.6, 2.75]]) }}
  ribs = extrude(h, 65)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
cavity=lambda g:f"rect({POD[1]-POD[0]-2*g:.2f}, {22.5+1.5-g:.2f}, center: [{sum(POD)/2:.2f}, {-37.6+(22.5+1.5-g)/2+g:.2f}], corner: {max(5-g,1):.2f})"
w("bridge_base.part",f'''part "Bridge sleeve" {{
  material "PA12" (density: 1300 kg/m3)
  {GRAPH}
  made by injection_mold
  or made by print(process: "SLS")
  param reach: length = 124 in 116..125 "Length outside the grip"
  sketch a on yz(2.4) {{ s = {bar(SLEEVE,0,", corner: 3.6")} }}
  sleeve = extrude(a, reach + 2.4, down: true)
  // The port cover sits in this recess, so the bridge's back stays one plain surface around it.
  sketch recess_plan on xy(-10.1) {{ s = rect({POD[1]-POD[0]+.4}, 26.4, center: [{sum(POD)/2}, -24.6], corner: 9.2) }}
  recess = cut(recess_plan, depth: 5)
  // The port housing hangs below the sleeve, hidden under the phone. It moves with the right grip, so no charging wire bends.
  sketch pod_plan on xy(-2.3) {{ s = rect({POD[1]-POD[0]}, 26, center: [{sum(POD)/2}, -24.6], corner: 9) }}
  pod = extrude(pod_plan, 7.8, down: true)
  soft = fillet(edges(pod.start, pod.sides), 1.2)
  sketch room_plan on xy(-3.6) {{ s = {cavity(1.5)} }}
  room = cut(room_plan, depth: 20)
  // Channel for the slide, open at the far end.
  sketch b on yz(-8) {{ s = {bar(CHANNEL)} }}
  channel = cut(b, depth: reach)
  // Slot that lets the flex cable out of the channel into the right grip.
  sketch flex_plan on yz(4) {{ s = {bar((FLEX_Y[0]-.25,FLEX_Y[1]+.25,-5,CHANNEL[3]+.4))} }}
  flex_slot = cut(flex_plan, depth: 14)
  // Duct for the wires from the charging board to the right grip.
  sketch duct_plan on yz(5) {{ s = rect(9.2, 5.6, center: [-19.8, -6.7], corner: 1) }}
  duct = cut(duct_plan, depth: {-POD[1]+8})
  usb_end_a = cut(along: [{uv(USB_U-2.95,-5,USB_Z)}, {uv(USB_U-2.95,2.4,USB_Z)}], d: 3.7)
  usb_end_b = cut(along: [{uv(USB_U+2.95,-5,USB_Z)}, {uv(USB_U+2.95,2.4,USB_Z)}], d: 3.7)
  sketch usb_plan on xy({USB_Z+1.85:.2f}) {{ s = {patch(USB_U-2.95,USB_U+2.95,-5,2.4)} }}
  usb_hole = cut(usb_plan, depth: 3.7)
  // Ribs that the board rests on.
  sketch rib_plan on xy({BOARD_TOP}) {{ s = {patch(-B-1,-B+0.7,9,21)} + {patch(B-0.7,B+1,10,21)} }}
  ribs = extrude(rib_plan, {-3.25-BOARD_TOP:.2f})
  // why: the screws clamp these posts against the cover's, so tightening them can't bend the thin wall above the board.
  sketch post_plan on xy(-3) {{ s = repeat(circle(d: 5), at: [{", ".join(f"[{a}, {b}]" for a,b in COVER_SCREWS)}]) }}
  posts = extrude(post_plan, 7.1, down: true)
  // Two screws hold the cover. Their heads are on the phone side, so none shows in use.
  sketch screw_plan on xy(5) {{ s = repeat(circle(d: 2.4), at: [{", ".join(f"[{a}, {b}]" for a,b in COVER_SCREWS)}]) }}
  screw_holes = cut(screw_plan, depth: 20)
  frame foot = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
w("port_cover.part",f'''part "Port cover" {{
  material "PA12" (density: 1300 kg/m3)
  {GRAPH}
  made by injection_mold
  or made by print(process: "SLS")
  sketch a on xy(-10.1) {{ s = rect({POD[1]-POD[0]}, 26, center: [{sum(POD)/2}, -24.6], corner: 9) }}
  shell_out = extrude(a, 4.3, down: true)
  soft = fillet(edges(shell_out.end, shell_out.sides), 3.9)
  sketch b on xy(-5) {{ s = {cavity(1.5)} }}
  room = cut(b, depth: 7.9)
  sketch c on xy(-13.5) {{ s = repeat(circle(d: 5), at: [{", ".join(f"[{a}, {b}]" for a,b in COVER_SCREWS)}]) }}
  posts = extrude(c, 3.4)
  sketch d on xy(-5) {{ s = repeat(circle(d: 1.6), at: [{", ".join(f"[{a}, {b}]" for a,b in COVER_SCREWS)}]) }}
  pilots = cut(d, depth: 8)
  // Ribs that press the board against the sleeve.
  sketch rib_plan on xy(-13.5) {{ s = {patch(-B-1,-B+0.7,10,20)} + {patch(B-0.7,B+1,3.6,7)} }}
  ribs = extrude(rib_plan, {BOARD_TOP-1.2+13.5:.2f})
  {SEAT}
}}''')
w("bridge_slide.part",f"""part "Bridge slide" {{
  // why: a nylon slide this thin sagged several mm in the first load run. Folded steel is stiffer, and cheaper than aluminium.
  // It sits above the middle, which leaves room in the sleeve for the charging port. The flex cable folds up between its sides.
  material "1018 steel"
  {GRAPH}
  param reach: length = 122 in 115..124 "Length outside the grip"
  sketch a on yz(-2.4) {{ s = {bar(SLIDE)} - {bar((SLIDE[0]+STEEL,SLIDE[1]-STEEL,SLIDE[2]+STEEL,SLIDE[3]+1))} }}
  slide = extrude(a, reach + 2.4)
  frame foot = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}""")
# The flex cable. x runs from the left grip to the right one. It lies on the slide as far as FLEX_TIP and turns back there. At "fold" it turns
# again, and then it runs under the sleeve's roof to the right grip. Only that second fold rolls when the bridge moves.
LOW,ROOF,TURN,RISE=SLIDE[2]+STEEL+.08,CHANNEL[3]-.1,2.2,2.4     # height of both runs, and the radius of the folds and of the bends at the sockets
SOCKET=ROOF+2*RISE; LEAD=2*np.pi*RISE+(SOCKET-LOW-2*RISE)+2*1.9+2*np.pi*TURN+1
def ring(name,x,z,rad,keep):
    """Part of a round bend about (x, z). keep names the quarters that stay: l or r, then t or b."""
    k=rad+1; Q={"lt":(-1,1),"lb":(-1,-1),"rt":(1,1),"rb":(1,-1)}; gone=[f"rect({k}, {k}, center: [{x} + {a*k/2:.3f}, {z+b*k/2:.3f}])" for q,(a,b) in Q.items() if q not in keep]
    s=f"circle(d: {2*rad+FLEX_T}, center: [{x}, {z:.3f}]) - circle(d: {2*rad-FLEX_T}, center: [{x}, {z:.3f}])"+"".join(" - "+q for q in gone)
    return f"  sketch {name}_plan on xz({-FLEX_Y[1]}) {{ s = {s} }}\n  {name} = extrude({name}_plan, {FLEX_Y[1]-FLEX_Y[0]})\n"
def leg(name,a,b):
    """A straight run between two points."""
    h=FLEX_T/2; return f"  sketch {name}_plan on xz({-FLEX_Y[1]}) {{ s = polygon([[{a[0]}, {a[1]-h:.3f}], [{b[0]}, {b[1]-h:.3f}], [{b[0]}, {b[1]+h:.3f}], [{a[0]}, {a[1]+h:.3f}]]) }}\n  {name} = extrude({name}_plan, {FLEX_Y[1]-FLEX_Y[0]})\n"
w("flex_cable.part",'part "Flex cable" {\n  bought\n  mass 1 g\n  color "#b9772c"\n  designation "16-way 0.5 mm flexible circuit, thin rolled copper"\n  param apart: length = 163 in 133..227 "Distance between the grips"\n'
 +f"  // The free length is fixed, so the fold moves half as far as the bridge does.\n  let fold = (apart + {LEAD+2*FLEX_TIP-FLEX_LONG:.3f}) / 2\n"
 +leg("on_slide",("-1.95",LOW),(f"{FLEX_TIP} + 0.05",LOW))
 +ring("up_left_a","-1.9",LOW+RISE,RISE,("lb",))
 +f"  sketch up_left_plan on xz({-FLEX_Y[1]}) {{ s = rect({FLEX_T}, {SOCKET-LOW-2*RISE+.1:.3f}, center: [{-1.9-RISE:.2f}, {(SOCKET+LOW)/2:.3f}]) }}\n  up_left = extrude(up_left_plan, {FLEX_Y[1]-FLEX_Y[0]})\n"
 +ring("up_left_b",f"{-1.9-2*RISE:.2f}",SOCKET-RISE,RISE,("rt",))+leg("plug_left",(f"{-2.4-2*RISE:.2f}",SOCKET),(f"{-1.85-2*RISE:.2f}",SOCKET))
 +ring("turn",f"{FLEX_TIP}",LOW+TURN,TURN,("rt","rb"))+leg("back",("fold - 0.05",ROOF-2*TURN),(f"{FLEX_TIP} + 0.05",LOW+2*TURN))
 +ring("rolling",'fold',ROOF-TURN,TURN,("lt","lb"))+leg("on_roof",("fold - 0.05",ROOF),("apart + 1.95",ROOF))
 +ring("up_right_a","apart + 1.9",ROOF+RISE,RISE,("rb",))+ring("up_right_b",f"apart + {1.9+2*RISE:.2f}",SOCKET-RISE,RISE,("lt",))+leg("plug_right",(f"apart + {1.85+2*RISE:.2f}",SOCKET),(f"apart + {2.4+2*RISE:.2f}",SOCKET))
 +"  "+SEAT.replace("seat","foot")+"\n}")
w("phone.part",f'''part "Phone (example)" {{
  bought
  mass 200 g
  color "#1b1e26"
  // rough: a 160 x 76 x 8.5 mm phone or a small tablet, for scale only.
  param length: length = 160 in 130..215 "Length"
  param width: length = 76 in 65..140 "Width"
  param thick: length = 8.5 in 6..11.5 "Thickness"
  sketch a on xy(3.1) {{ s = rect(length, width, corner: 10) }}
  body = extrude(a, thick)
  soft = fillet(edges(body, horizontal), 1.2)
  sketch s1 on xy(3.1 + thick) {{ s = rect(length - 6, width - 6, corner: 7) }}
  screen = cut(s1, depth: 0.15)
  color screen.floor "#4a6fb5"
  sketch c on xy(3.1) {{ s = rect(26, 26, center: [-length / 2 + 22, width / 2 - 18], corner: 7) }}
  camera = extrude(c, 3, down: true)
  sketch p on yz(length / 2) {{ s = rect(9.4, 3.4, center: [0, 7.4], corner: 1.6) }}
  port = cut(p, depth: 10)
  frame middle = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
w("screw.part",f'''part "Shell screw" {{
  bought
  material "304 stainless"
  designation "PT 2.2 x 12 pan head"
  sketch a on xy(-7) {{ s = circle(d: 2.1) }}
  shank = extrude(a, 12)
  sketch b on xy(-7) {{ s = circle(d: 4) }}
  head = extrude(b, 1.5, down: true)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
# assembly
parts=[]; joints=[]
def lift(x,y):
    """How far a button moves in or out, so that it stands equally proud of a curved face."""
    return round(face_z(x,y)-19-(.7 if (x,y)==SECOND else 0),2)
def side(sfx,mir,root,layout):
    m=", mirror: yz" if mir else ""
    g="grip_left" if mir else "grip_right"
    def use(n,f,extra=""): parts.append(f'  use {n} = part("{f}.part"{extra}{m})')
    def fx(n,x=0,y=0,z=0,fr="seat"):
        y2=-y if mir else y; o=f", offset_a: place(origin: [{x}, {y2}, {z}], z: [0, 0, 1])" if (x,y,z)!=(0,0,0) else ""
        kind,lim=("prismatic",", limit: -1..0") if n.startswith(("key_","menu","home","dpad","share","view")) else ("fixed","")
        joints.append(f'  joint {n}_j = {kind}(front_{sfx}.base, {n}.{fr}, same_way: true{lim}{o})')
    use(f"front_{sfx}",g,", half: 1"); joints.append(root)
    use(f"back_{sfx}",g,", half: 0"); fx(f"back_{sfx}",fr="base")
    use(f"board_{sfx}","board"); fx(f"board_{sfx}")
    use(f"pad_{sfx}","liner",", tip: 11.65"); fx(f"pad_{sfx}")
    use(f"bumper_{sfx}","bumper"); joints.append(f'  joint bump_{sfx} = prismatic(front_{sfx}.push, bumper_{sfx}.seat, same_way: true, limit: -0.6..0)')
    use(f"trigger_{sfx}","trigger"); joints.append(f'  joint pull_{sfx} = revolute(front_{sfx}.hinge, trigger_{sfx}.hinge, same_way: true, limit: {f"0..{SWING}" if mir else f"-{SWING}..0"} deg)')   # the mirrored side turns the other way
    use(f"rear_{sfx}","rear_button"); fx(f"rear_{sfx}")
    # Icons must not read backwards, so each side places its own unmirrored caps.
    if mir: use("view","small_view"); fx("view",*SMALLS["menu"],lift(*SMALLS["menu"])); use("share","small_share"); fx("share",*SMALLS["home"],lift(*SMALLS["home"]))
    else: use("menu","small_menu"); fx("menu",*SMALLS["menu"],lift(*SMALLS["menu"])); use("home","button_home"); fx("home",*SMALLS["home"],lift(*SMALLS["home"])); use("ports","port_board"); fx("ports"); use("usb_port","usb_port"); fx("usb_port"); use("port_cover","port_cover"); fx("port_cover")
    sx,sy=MAIN if mir else SECOND
    use(f"module_{sfx}","stick_module"); fx(f"module_{sfx}",sx,sy,fr="foot")
    use(f"stick_{sfx}","stick"); joints.append(f'  joint tilt_{sfx} = ball(front_{sfx}.stick_pivot, stick_{sfx}.pivot, same_way: true, limit: 18 deg, twist: false)')
    if mir: use("dpad","dpad"); fx("dpad",*SECOND,lift(*SECOND))
    else:
        for L,(x,y) in dict(a=(0,-1),b=(1,0),x=(-1,0),y=(0,1)).items():
            use(f"key_{L}",f"button_{L}"); fx(f"key_{L}",MAIN[0]+9.5*x,MAIN[1]+9.5*y,lift(MAIN[0]+9.5*x,MAIN[1]+9.5*y))
        use("plug","usb_plug"); fx("plug",0,0,7.4)
    for i,(x,y) in enumerate(SCREWS):
        use(f"screw_{sfx}{i}","screw"); fx(f"screw_{sfx}{i}",x,y)
        use(f"cap_{sfx}{i}","screw_cap",f", x: {x}, y: {y}"); fx(f"cap_{sfx}{i}")
side("l",True,'  joint root = fixed(left_end, front_l.base, same_way: true)',0)
side("r",False,'  joint stretch = prismatic(left_end_rail, front_r.rail, same_way: true, limit: 133..227, at: phone_length + 3)',1)
fits="\n".join(f"  fit hold_{s}{i} = threaded(screw_{s}{i}, front_{s}, pitch: 1)" for s in "lr" for i in range(3))
w("main.asm",'assembly "Mobile gaming controller" {\n  param phone_length: length = 160 in 130..215 "Phone or tablet length"\n  param phone_width: length = 76 in 65..140 "Phone or tablet width"\n  param phone_thick: length = 8.5 in 6..11.5 "Phone or tablet thickness"\n  // Phones and tablets from 130 to 215 mm long fit. The slots are open at the top and bottom, so the width is free.\n  frame left_end = place(origin: [-(phone_length + 3) / 2, 0, 0], z: [0, 0, 1], x: [-1, 0, 0])\n  frame sleeve_end = place(origin: [-(phone_length + 3) / 2, 0, 0], z: [0, 0, 1], x: [1, 0, 0])\n  frame left_end_rail = place(origin: [-(phone_length + 3) / 2, 0, 0], z: [1, 0, 0], x: [0, 1, 0])\n'+"\n".join(p for p in parts if p)+'\n  use sleeve = part("bridge_base.part")\n  use slide = part("bridge_slide.part")\n  use flex = part("flex_cable.part", apart: phone_length + 3)\n  use phone = part("phone.part", length: phone_length, width: phone_width, thick: phone_thick)\n'+"\n".join(joints)+'\n  joint sleeve_j = fixed(front_r.base, sleeve.foot, same_way: true)\n  joint slide_j = fixed(sleeve_end, slide.foot, same_way: true)\n  joint flex_j = fixed(sleeve_end, flex.foot, same_way: true)\n  joint phone_j = fixed(world, phone.middle, same_way: true)\n'+fits+'\n}')
import json,datetime
json.dump({"v":1,"createdOnFiles":{"v":1,"at":"2026-12-24T17:35:00Z"},"title":"Mobile gaming controller","units":"engineering","couldInjure":False,"hideNote":True,"risks":[],"suggest":[{"title":"Try it","about":"Stretch it over a phone or tablet"},{"title":"Build it","about":"Print a fit sample and assemble it"},{"title":"Simulate drop","about":"Estimate: a 1 m fall onto a grip corner"}]},open(P+"design.json","w"))

G=[{"box":[45,84,14],"at":[24.5,0,11]},{"box":[7,84,1.8],"at":[-3.5,0,2]}]
sp=lambda k,d,r: {"spring":k,"damping":d,"rest":r}
keys=[f"key_{c}_j" for c in "abxy"]+["dpad_j","menu_j","home_j","view_j","share_j"]
J={k:{"spring":"1.2 N/mm","damping":"0.004 N·s/mm","rest":0} for k in keys+["bump_l","bump_r"]}
J.update({k:{"spring":"6 N·mm/deg","damping":"0.15 N·mm·s/deg","rest":0} for k in ("pull_l","pull_r")})
J["stretch"]={"friction":"6 N"}
T={"title":"Try it","about":"Load a phone and work the controls","show":"world","format":"3.156","physics":8,"result":"simulated","place":"desk",
"design":{"fixed":True,"loose":["phone"],"hollow":["front_l","front_r","back_l","back_r"],"flexible":["flex"],"standIns":{"plug":[],"flex":[],"pad_l":[],"pad_r":[],"front_l":[{**g,"at":[-g["at"][0],0,g["at"][2]]} for g in G],"front_r":G,"bumper_l":[{"box":[28,6,10],"at":[-10,47.4,10]}],"bumper_r":[{"box":[28,6,10],"at":[10,47.4,10]}],"trigger_l":[{"box":[20,6,4],"at":[-TRIGGER_X,54,-4]}],"trigger_r":[{"box":[20,6,4],"at":[TRIGGER_X,54,-4]}]}},"joints":J,
"camera":{"from":[12,42],"at":[0,0,20],"span":340},
"scenes":[
 {"title":"Work the controls","seconds":5,"expect":["design stays upright"],"inputs":["130 mm <= main.phone_length <= 200 mm"],"steps":[
  {"t":0.3,"for":0.8,"push":["stick_l",0,0,22],"force":["0.4 N","0.4 N",0],"hand":False,"button":"Push the left stick"},
  {"t":1.4,"for":0.5,"drive":"key_a_j","to":-1,"hand":False,"button":"Press A"},
  {"t":2.2,"for":0.6,"drive":"pull_r","to":-SWING,"hand":False,"button":"Pull the trigger","camera":{"from":[150,30]}}]},
 {"title":"Take the phone out","seconds":6,"expect":["design stays upright"],"inputs":["130 mm <= main.phone_length <= 200 mm"],"steps":[
  {"t":0.3,"for":1.2,"drive":"stretch","to":"phone_open","hold":999,"hand":False,"button":"Pull the grips apart"},
  {"t":1.8,"for":0.7,"carry":"phone","to":[9,0,0.4],"lift":0,"hand":False,"hold":0.3,"button":"Lift the phone out"},
  {"t":2.8,"for":1.4,"carry":"phone","to":[9,0,70],"lift":0,"hold":1.2,"hand":False}]}],
"let":{"phone_open":"main.phone_length + 24"}}
json.dump(T,open(P+"try_it.tab.txt","w"),indent=1,ensure_ascii=False)
