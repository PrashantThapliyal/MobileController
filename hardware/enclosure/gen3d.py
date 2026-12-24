"""Writes the 3D model source. Set CAD_PROJECT to choose the output folder."""
import os
P=os.environ.get("CAD_PROJECT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "source"))+"/"
os.makedirs(P,exist_ok=True)
def w(n,s): open(P+n+".txt","w").write("partdown 2\n"+s.strip()+"\n")
SAND='color "#e8e1d3"'; IND='color "#26365c"'; MAR='color "#f0a03c"'; INK='color "#3b4152"'
SEC='''  // A rounded-square section, k = 1 is boxiest.
  let ring_pts = formula(x0, x1, z0, z1, is: plot(t, from: 0, to: 15 / 16, count: 16, at: [(x0 + x1) / 2 + (x1 - x0) / 2 * (0.75 * cos(360 deg * t) / sqrt(abs(cos(360 deg * t)) + 0.0004) + 0.25 * cos(360 deg * t)), (z0 + z1) / 2 + (z1 - z0) / 2 * (0.75 * sin(360 deg * t) / sqrt(abs(sin(360 deg * t)) + 0.0004) + 0.25 * sin(360 deg * t))]))'''
outer=[(50,-8,35,-7.6,14.8),(48.6,-9.4,37.2,-9.4,16.6),(44,-10,39.6,-11,18),(28,-10,46,-14,20),(4,-10,48,-16,20.5),(-22,-10,50,-17,19),(-42,-3,52,-20,14),(-53,11,52,-23.5,4.5),(-61,20,48.6,-24.5,-3.5),(-65,25,44.4,-22.6,-8),(-66.6,30,39.4,-19.4,-11.8)]
inner=[(47,2.4,35.2,-7.2,14.4),(28,2.4,43.6,-11.6,17.6),(4,2.4,45.6,-13.6,18),(-22,2.4,47.6,-14.6,16.6),(-42,4,49.6,-17.6,11.4),(-53,15,49.4,-21.4,1.4),(-59.5,23,45.4,-21.8,-7)]
def secs(pfx,l):
    return "\n".join(f"  sketch {pfx}{i} on xz({-y}) {{ s = spline(ring_pts({a}, {b}, {c}, {d})) }}" for i,(y,a,b,c,d) in enumerate(l))
GRIP=f'''part "Grip shell" {{
  material "ABS"
  {SAND}
  made by injection_mold
  or made by print, material "PETG"
  param half: count = 1 in 0..1 "0 back, 1 front"
  param floor_gap: length = 13 in 10..15 "Phone slot opening"
  param seam_z: length = 1 "Height of the seam"
  let up = [25, 24]
  let low = [18.5, -11]
{SEC}
{secs("o",outer)}
  // The hand-filling outside shape, from shoulder to palm.
  body = loft([{", ".join("o%d"%i for i in range(len(outer)))}])
{secs("i",inner)}
  // Hollows the shell to a wall of about 2.4.
  hollow = cut(loft: [{", ".join("i%d"%i for i in range(len(inner)))}])
  // Room for the lower control and the plug carrier next to the slot wall.
  sketch relief_plan on xy(16.4) {{ s = rect(29, 29, center: [18, -10.5], corner: 3) }}
  relief = cut(relief_plan, depth: 11)
  // Flat inner side that faces the phone.
  inner_side = cut(below: yz(-7))
  // Slot that holds the end of the phone.
  sketch slot_plan on yz {{ s = rect(82, floor_gap, center: [0, 3 + floor_gap / 2], corner: 2) }}
  phone_slot = cut(slot_plan, depth: 20)
  // Posts that take the screws.
  sketch post_a on xy(-14) {{ s = circle(d: 6, center: [7.5, 14]) }}
  post_1 = extrude(post_a, 31.4)
  sketch post_b on xy(-14.5) {{ s = circle(d: 6, center: [36, -28]) }}
  post_2 = extrude(post_b, 30)
  sketch post_c on xy(-22) {{ s = circle(d: 6, center: [34, -49]) }}
  post_3 = extrude(post_c, 26)
  sketch post_d on xy(-9.4) {{ s = circle(d: 6, center: [7.5, 42]) }}
  post_4 = extrude(post_d, 25)
  let screws = [[7.5, 14], [36, -28], [34, -49], [7.5, 42]]
  sketch pilot_plan on xy(5.5) {{ s = repeat(circle(d: 1.8), at: screws) }}
  pilots = cut(pilot_plan, depth: 14)
  sketch clear_plan on xy(1) {{ s = repeat(circle(d: 2.5), at: screws) }}
  clears = cut(clear_plan, depth: 10)
  sketch head_plan on xy(-7) {{ s = repeat(circle(d: 4.6), at: screws) }}
  heads = cut(head_plan, depth: 30)
  // Pocket where the bridge plugs into the grip.
  sketch bridge_plan on yz(3) {{ s = rect(53, 8.4, center: [0, -8], corner: 1.5) }}
  bridge_pocket = cut(bridge_plan, depth: 25)
  // Openings for the thumb controls.
  sketch stick_plan on xy(40) {{ s = circle(d: 22.4, center: STICK) }}
  stick_hole = cut(stick_plan, depth: 29)
CONTROLS
  sketch pill_plan on xy(40) {{ s = slot(from: [19, 43.2], to: [26, 43.2], width: 4.4) }}
  pill_hole = cut(pill_plan, depth: 29)
  sketch home_plan on xy(40) {{ s = circle(d: 6.4, center: [37, 0]) }}
  home_hole = cut(home_plan, depth: 29)
  // Openings for bumper and trigger.
  sketch bumper_plan on xz(-45) {{ s = rect(20, 4.4, center: [22, 10.6], corner: 1) }}
  bumper_hole = cut(bumper_plan, depth: 10)
  sketch trig_plan on xz(-45) {{ s = rect(24, 11.8, center: [21, -0.2], corner: 1) }}
  trigger_hole = cut(trig_plan, depth: 10)
  // Rear button opening.
  sketch rear_plan on xy(-9) {{ s = slot(from: [23, -14], to: [34, -19.5], width: 9.4) }}
  rear_hole = cut(rear_plan, depth: 20)
  seam = split(by: xy(seam_z), half: half)
  frame base = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
  frame rail = place(origin: [0, 0, 0], z: [1, 0, 0], x: [0, 1, 0])
  frame push = place(origin: [0, 0, 0], z: [0, 1, 0], x: [1, 0, 0])
  frame hinge = place(origin: [0, 42.5, 0.4], z: [1, 0, 0], x: [0, 1, 0])
  frame stick_pivot = place(origin: [STICKX, 8], z: [0, 0, 1], x: [1, 0, 0])
}}'''

def grip(name,title,stick,ctrl):
    w(name,GRIP.replace("Grip shell",title).replace("STICKX",{"up":"25, 24","low":"18.5, -11"}[stick]).replace("STICK",stick).replace("CONTROLS",ctrl))
grip("grip_right.part","Right grip shell","low",'''  sketch face_plan on xy(40) { s = repeat(circle(d: 10.6), at: ring(center: up, d: 19, count: 4)) }
  face_holes = cut(face_plan, depth: 29)
  sketch port_plan on yz(6) { s = rect(15, 7.6, center: [0, 7.4], corner: 2) }
  port_hole = cut(port_plan, depth: 13)''')
grip("grip_left.part","Left grip shell","up",'''  sketch pad_plan on xy(40) { s = rect(24, 9, center: low, corner: 1.5) + rect(9, 24, center: low, corner: 1.5) }
  pad_hole = cut(pad_plan, depth: 29)''')
w("stick.part",f'''part "Thumbstick" {{
  material "ABS"
  {IND}
  made by injection_mold
  or made by print, material "PETG"
  // The profile turns about the pivot, which is at the origin.
  sketch prof on xz {{ s = path([0, 12.1], line([3, 12.1]), line([9.6, 8]), line([11.5, 8]), arc([4.4, sqrt(14 * 14 - 4.4 * 4.4)], radius: 14, way: ccw), line([4, 20]), line([9, 21.4]), line([9.3, 24]), line([7.4, 24.2]), line([0, 22.8])) }}
  cap = revolve(prof, axis: y)
  soft = fillet(edges(near: [9.3, 0, 24]), 0.6)
  sketch grip_plan on xy(30) {{ s = spin(circle(d: 1, center: [9.5, 0]), count: 30) }}
  grip_teeth = cut(grip_plan, depth: 9.5)
  sketch post_plan on xy(5.2) {{ s = circle(d: 5) }}
  post = extrude(post_plan, 10)
  frame pivot = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
w("stick_module.part",f'''part "Hall stick module" {{
  bought
  mass 9 g
  color "#c9ccd2"
  designation "JS16-type Hall/TMR module"
  // rough: outline only, to be replaced with the supplier's model.
  sketch b on xy(3.8) {{ s = rect(16, 16, corner: 1) }}
  can = extrude(b, 6.2)
  sketch c on xy(10) {{ s = circle(d: 11) }}
  bowl = cut(c, depth: 5.2)
  sketch e on xy(3.8) {{ s = rect(4, 9, center: [9.5, 0]) + rect(9, 4, center: [0, 9.5]) }}
  sensors = extrude(e, 5)
  frame foot = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
for L,col in (("A",MAR),("B",IND),("X",IND),("Y",IND)):
    w(f"button_{L.lower()}.part",f'''part "Button {L}" {{
  material "ABS"
  {col}
  made by injection_mold
  or made by print, material "PETG"
  sketch a on xy(12.8) {{ s = circle(d: 12.4) }}
  flange = extrude(a, 1.8)
  sketch b on xy(14) {{ s = circle(d: 10) }}
  cap = extrude(b, 8.4)
  soft = fillet(edges(cap.end, cap.sides), 1)
  sketch t on cap.end {{ s = text("{L}", height: 4.6, font: bold, at: [0, -2.3], align: center) }}
  letter = cut(t, depth: 0.4)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
w("dpad.part",f'''part "Directional pad" {{
  material "ABS"
  {IND}
  made by injection_mold
  or made by print, material "PETG"
  let plus = formula(a, b, is: rect(a, b, corner: 1.3) + rect(b, a, corner: 1.3))
  sketch a on xy(12.6) {{ s = plus(25, 10.4) }}
  flange = extrude(a, 1.8)
  sketch b on xy(14) {{ s = plus(23.2, 8.2) }}
  cap = extrude(b, 8)
  soft = fillet(edges(cap.end, cap.sides), 0.8)
  sketch d on xz {{ s = polygon([[0, 24], [11, 24], [4.5, 21.2], [0, 20.8]]) }}
  dish = cut(d, axis: y)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
w("menu_pill.part",f'''part "Menu button" {{
  material "ABS"
  {INK}
  made by injection_mold
  or made by print, material "PETG"
  sketch a on xy(11.6) {{ s = slot(from: [-3.5, 0], to: [3.5, 0], width: 5.6) }}
  flange = extrude(a, 1.4)
  sketch b on xy(12.5) {{ s = slot(from: [-3.5, 0], to: [3.5, 0], width: 3.9) }}
  cap = extrude(b, 6.8)
  soft = fillet(edges(cap.end, cap.sides), 0.6)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
w("home_button.part",f'''part "Home button" {{
  material "ABS"
  {MAR}
  made by injection_mold
  or made by print, material "PETG"
  sketch a on xy(13.4) {{ s = circle(d: 7.8) }}
  flange = extrude(a, 1.6)
  sketch b on xy(14.5) {{ s = circle(d: 5.9) }}
  cap = extrude(b, 7) 
  soft = fillet(edges(cap.end, cap.sides), 0.6)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
w("bumper.part",f'''part "Bumper" {{
  material "ABS"
  {INK}
  made by injection_mold
  or made by print, material "PETG"
  // The bar that the fingertip presses.
  sketch a on xz(-51.4) {{ s = rect(40, 8.8, center: [15.4, 11], corner: 4) }}
  bar = extrude(a, 6, down: true)
  soft = fillet(edges(bar.end, bar.sides), 3)
  // Tongue that reaches its switch inside.
  sketch b on xz(-47.8) {{ s = rect(19, 3.4, center: [22, 10.6]) }}
  tongue = extrude(b, 5, down: true)
  frame seat = place(origin: [0, 0, 0], z: [0, 1, 0], x: [1, 0, 0])
}}''')
w("trigger.part",f'''part "Trigger" {{
  material "ABS"
  {MAR}
  made by injection_mold
  or made by print, material "PETG"
  // Side view: a lever from its hinge out to the fingertip.
  sketch a on yz(12) {{ s = path([41.4, 3.2], line([52, 3.6]), spline([[58, 2.4], [62, -2], [64, -9], [65.4, -14.4]]), line([62.6, -15]), spline([[60, -8.5], [57, -4.6], [52, -3.2]]), line([41.4, -2.4])) }}
  lever = extrude(a, 20)
  sketch p on yz(11) {{ s = circle(d: 7, center: [42.5, 0.4]) }}
  hub = extrude(p, 22)
  pin_hole = hole(hub.end, at: [42.5, 0.4], d: 2.1)
  frame hinge = place(origin: [0, 42.5, 0.4], z: [1, 0, 0], x: [0, 1, 0])
}}''')
w("rear_button.part",f'''part "Rear button" {{
  material "ABS"
  {MAR}
  made by injection_mold
  or made by print, material "PETG"
  sketch a on xy(-13) {{ s = slot(from: [23, -14], to: [34, -19.5], width: 10.6) }}
  flange = extrude(a, 1.4)
  sketch b on xy(-12) {{ s = slot(from: [23, -14], to: [34, -19.5], width: 8.8) }}
  cap = extrude(b, 7, down: true)
  soft = fillet(edges(cap.end, cap.sides), 1.4)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
w("board.part",f'''part "Circuit board" {{
  material "FR4" (density: 1850 kg/m3)
  color "#2f7d5b"
  made by laser
  sketch a on xy(2) {{ s = polygon([[4, 38], [33, 38], [42, 26], [44, 0], [45, -20], [42, -23.6], [32.6, -23.6], [31.8, -25], [31.8, -33], [14, -33], [4, -24], [4, 10.4], [11, 10.4], [11, 17.6], [4, 17.6]]) }}
  board = extrude(a, 1.6)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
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
w("liner.part",f'''part "Phone pad" {{
  material "TPU"
  {INK}
  made by injection_mold
  or made by print
  // Soft pad between the phone's end and the slot, open for the plug.
  sketch a on yz {{ s = rect(78, 12, center: [0, 9.5], corner: 2) - rect(14, 8.6, center: [0, 7.4], corner: 2) }}
  pad = extrude(a, 1.4, down: true)
  sketch g on yz(-0.9) {{ s = repeat(rect(3, 9, center: [0, 9.5]), at: [[-32, 0], [-26, 0], [-20, 0], [20, 0], [26, 0], [32, 0]]) }}
  grooves = cut(g, depth: 2)
  frame seat = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
w("bridge_base.part",f'''part "Bridge sleeve" {{
  material "PA12" (density: 1300 kg/m3)
  {IND}
  made by injection_mold
  or made by print(process: "SLS")
  param reach: length = 107 in 100..108 "Length outside the grip"
  sketch a on yz(-2.4) {{ s = rect(52.4, 7.8, center: [0, -8], corner: 1.4) }}
  sleeve = extrude(a, reach + 2.4)
  // Channel for the slide, open at the far end.
  sketch b on yz(reach + 5) {{ s = rect(46.4, 3.8, center: [0, -8]) }}
  channel = cut(b, depth: reach - 3)
  sketch d on xy(-4.1) {{ s = slot(from: [30, 0], to: [reach - 14, 0], width: 14) }}
  relief = cut(d, depth: 0.5)
  frame foot = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])
}}''')
w("bridge_slide.part",f'''part "Bridge slide" {{
  // why: a nylon slide this thin sagged several mm in the first load run.
  material "6061-T6"
  color "#8f97a6"
  made by "extruding" then machine as "Aluminium extrusion"
  or made by machine
  param reach: length = 103 in 95..104 "Length outside the grip"
  sketch a on yz(-2.4) {{ s = rect(46, 3.4, center: [0, -8], corner: 0.8) }}
  slide = extrude(a, reach + 2.4)
  // Two spring channels and one for the ribbon cable.
  sketch b on xy(-6.3) {{ s = rect(reach - 12, 6, center: [reach / 2, 16]) + rect(reach - 12, 6, center: [reach / 2, -16]) + rect(reach - 12, 15, center: [reach / 2, 0]) }}
  channels = cut(b, depth: 1.8)
  frame foot = place(origin: [0, 0, 0], z: [0, 0, 1], x: [-1, 0, 0])
}}''')
w("phone.part",f'''part "Phone (example)" {{
  bought
  mass 200 g
  color "#1b1e26"
  // rough: a 160 x 76 x 8.5 mm phone, for scale only.
  param length: length = 160 in 110..185 "Phone length"
  sketch a on xy(3.1) {{ s = rect(length, 76, corner: 10) }}
  body = extrude(a, 8.5)
  soft = fillet(edges(body, horizontal), 1.2)
  sketch s1 on xy(11.6) {{ s = rect(length - 6, 70, corner: 7) }}
  screen = cut(s1, depth: 0.15)
  color screen.floor "#4a6fb5"
  sketch c on xy(3.1) {{ s = rect(26, 26, center: [-length / 2 + 22, 20], corner: 7) }}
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
def side(sfx,mir,root,layout):
    m=", mirror: yz" if mir else ""
    g="grip_left" if mir else "grip_right"
    def use(n,f,extra=""): parts.append(f'  use {n} = part("{f}.part"{extra}{m})')
    def fx(n,x=0,y=0,z=0,fr="seat"):
        y2=-y if mir else y; o=f", offset_a: place(origin: [{x}, {y2}, {z}], z: [0, 0, 1])" if (x,y,z)!=(0,0,0) else ""
        kind,lim=("prismatic",", limit: -1..0") if n.startswith(("key_","menu","home","dpad")) else ("fixed","")
        joints.append(f'  joint {n}_j = {kind}(front_{sfx}.base, {n}.{fr}, same_way: true{lim}{o})')
    use(f"front_{sfx}",g,", half: 1"); joints.append(root)
    use(f"back_{sfx}",g,", half: 0"); fx(f"back_{sfx}",fr="base")
    use(f"board_{sfx}","board"); fx(f"board_{sfx}")
    use(f"pad_{sfx}","liner"); fx(f"pad_{sfx}")
    use(f"bumper_{sfx}","bumper"); joints.append(f'  joint bump_{sfx} = prismatic(front_{sfx}.push, bumper_{sfx}.seat, same_way: true, limit: -1.2..0)')
    use(f"trigger_{sfx}","trigger"); joints.append(f'  joint pull_{sfx} = revolute(front_{sfx}.hinge, trigger_{sfx}.hinge, same_way: true, limit: -12..0 deg)')
    use(f"rear_{sfx}","rear_button"); fx(f"rear_{sfx}")
    use(f"menu_{sfx}","menu_pill"); fx(f"menu_{sfx}",22.5,43.2)
    use(f"home_{sfx}","home_button"); fx(f"home_{sfx}",37,0)
    sx,sy=(25,24) if mir else (18.5,-11)
    use(f"module_{sfx}","stick_module"); fx(f"module_{sfx}",sx,sy,fr="foot")
    use(f"stick_{sfx}","stick"); joints.append(f'  joint tilt_{sfx} = ball(front_{sfx}.stick_pivot, stick_{sfx}.pivot, same_way: true, limit: 18 deg, twist: false)')
    if mir: use("dpad","dpad"); fx("dpad",18.5,-11)
    else:
        for L,(x,y) in dict(a=(25,14.5),b=(34.5,24),x=(15.5,24),y=(25,33.5)).items():
            use(f"key_{L}",f"button_{L}"); fx(f"key_{L}",x,y)
        use("plug","usb_plug"); fx("plug",0,0,7.4)
    for i,(x,y) in enumerate([(7.5,14),(36,-28),(34,-49),(7.5,42)]):
        use(f"screw_{sfx}{i}","screw"); fx(f"screw_{sfx}{i}",x,y)
        parts.append(f'')
side("l",True,'  joint root = fixed(left_end, front_l.base, same_way: true)',0)
side("r",False,'  joint stretch = prismatic(left_end_rail, front_r.rail, same_way: true, limit: 113..188, at: phone_length + 3)',1)
fits="\n".join(f"  fit hold_{s}{i} = threaded(screw_{s}{i}, front_{s}, pitch: 1)" for s in "lr" for i in range(4))
w("main.asm",'assembly "Mobile gaming controller" {\n  param phone_length: length = 160 in 110..185 "Phone length"\n  // Change the phone length to fit phones from 110 to 185 mm.\n  frame left_end = place(origin: [-(phone_length + 3) / 2, 0, 0], z: [0, 0, 1], x: [-1, 0, 0])\n  frame sleeve_end = place(origin: [-(phone_length + 3) / 2, 0, 0], z: [0, 0, 1], x: [1, 0, 0])\n  frame left_end_rail = place(origin: [-(phone_length + 3) / 2, 0, 0], z: [1, 0, 0], x: [0, 1, 0])\n'+"\n".join(p for p in parts if p)+'\n  use sleeve = part("bridge_base.part")\n  use slide = part("bridge_slide.part")\n  use phone = part("phone.part", length: phone_length)\n'+"\n".join(joints)+'\n  joint sleeve_j = fixed(sleeve_end, sleeve.foot, same_way: true)\n  joint slide_j = fixed(front_r.base, slide.foot, same_way: true)\n  joint phone_j = fixed(world, phone.middle, same_way: true)\n'+fits+'\n}')
import json,datetime
json.dump({"v":1,"createdOnFiles":{"v":1,"at":"2026-12-24T17:35:00Z"},"title":"Mobile gaming controller","units":"engineering","couldInjure":False,"hideNote":True,"risks":[],"suggest":[{"title":"Try it","about":"Stretch it over a phone and press keys"},{"title":"Build it","about":"Print a fit sample and assemble it"},{"title":"Simulate drop","about":"Estimate: a 1 m fall onto a grip corner"}]},open(P+"design.json","w"))

G=[{"box":[45,100,17],"at":[24.5,0,10]},{"box":[7,84,1.8],"at":[-3.5,0,2]}]
sp=lambda k,d,r: {"spring":k,"damping":d,"rest":r}
keys=[f"key_{c}_j" for c in "abxy"]+["dpad_j","menu_l_j","menu_r_j","home_l_j","home_r_j"]
J={k:{"spring":"1.2 N/mm","damping":"0.004 N·s/mm","rest":0} for k in keys+["bump_l","bump_r"]}
J.update({k:{"spring":"6 N·mm/deg","damping":"0.15 N·mm·s/deg","rest":0} for k in ("pull_l","pull_r")})
J["stretch"]={"friction":"6 N"}
T={"title":"Try it","about":"Load a phone and work the controls","show":"world","format":"3.156","physics":8,"result":"simulated","place":"desk",
"design":{"fixed":True,"loose":["phone"],"hollow":["front_l","front_r","back_l","back_r"],"standIns":{"plug":[],"front_l":[{**g,"at":[-g["at"][0],0,g["at"][2]]} for g in G],"front_r":G}},"joints":J,
"camera":{"from":[12,42],"at":[0,0,20],"span":340},
"scenes":[
 {"title":"Work the controls","seconds":5,"expect":["design stays upright"],"inputs":["110 mm <= main.phone_length <= 185 mm"],"steps":[
  {"t":0.3,"for":0.8,"push":["stick_l",0,0,22],"force":["0.4 N","0.4 N",0],"hand":False,"button":"Push the left stick"},
  {"t":1.4,"for":0.5,"drive":"key_a_j","to":-1,"hand":False,"button":"Press A"},
  {"t":2.2,"for":0.6,"drive":"pull_r","to":-12,"hand":False,"button":"Pull the trigger","camera":{"from":[150,30]}}]},
 {"title":"Take the phone out","seconds":6,"expect":["design stays upright"],"inputs":["110 mm <= main.phone_length <= 185 mm"],"steps":[
  {"t":0.3,"for":1.2,"drive":"stretch","to":"phone_open","hold":999,"hand":False,"button":"Pull the grips apart"},
  {"t":1.8,"for":0.7,"carry":"phone","to":[9,0,0.4],"lift":0,"hand":False,"hold":0.3,"button":"Lift the phone out"},
  {"t":2.8,"for":1.4,"carry":"phone","to":[9,0,70],"lift":0,"hold":1.2,"hand":False}]}],
"let":{"phone_open":"main.phone_length + 24"}}
json.dump(T,open(P+"try_it.tab.txt","w"),indent=1,ensure_ascii=False)
