# Enclosure

An original two-grip shell with a spring-loaded sliding bridge, for phones 110 to 185 mm long.

| File | What it is |
| --- | --- |
| `controller-assembly.step` | The whole controller with an example 160 mm phone, for any CAD program |
| `stl/` | Printable parts, laid flat |
| `form.py` | The outside shape as numbers. Change the look here |
| `ergonomics.py` | The ergonomic rules, and a check of the shape against each one. Run it after every change |
| `gen3d.py` | Writes the source files of the 3D model |
| `render.py` | Makes studio pictures of the model with Blender |

## The shape

One smooth skin makes the whole grip. The bumpers, rear levers and screw covers follow that same skin.
Two colours only: white for the shell and keys, graphite for the sticks, rear levers and bridge.

- **Grips:** handles that lean out 24 degrees and back 11, so the wrist stays straight. The back is a slim shelf behind the
  trigger for the middle finger, then swells into the curl of the ring and little fingers. The outline is our own, not copied from any controller.
- **Reach:** the left stick, ABXY, right stick and D-pad all lie within 50 to 85% of the thumb's length, for a small and a large
  hand. Where the thumb's base rests is an estimate until people have held a print.
- **Bumper:** the grip's own top edge, wrapping round the outer corner, with a 0.7 mm gap and 0.6 mm of travel.
- **Trigger:** one long hollow for the fingertip, ending in a soft lip. It turns 16 degrees, about 7.5 mm at the tip. A curved skirt
  behind it closes the opening, so the inside never shows.
- **Rear lever:** a slim curved blade, 2.6 mm proud of the back. It runs the way the middle finger points, so short and long
  fingers both land on it, and leaves room above it for that finger to rest.
- **Small buttons:** Share and View on the left grip, Home and Menu on the right. Home is the largest, 9.2 mm across.
  They sit low, clear of the controls in use.
- **Bridge:** the sleeve belongs to the right grip and the steel slide to the left one. The charging port sits
  in a housing on the sleeve's lower edge, away from both hands. It is in the middle with a 160 mm phone. Nothing that
  carries charging current bends when the bridge slides. The housing keeps 2.5 mm from the left grip at the shortest phone (110 mm).
- **Phone grips:** a soft lining wraps each end of the phone: the end, the back and the front. A long fin presses on thinner
  phones and bends flat for thick ones. The front lip hides 2.5 mm of each end of the screen, and the back lip reaches 7 mm. The phone's USB-C plug stands in the middle of the right one.
- **Texture:** the pictures show a fine grain on the lower back. It belongs to the mould's finish, so the CAD files are smooth.
- **Screws:** three per grip, each under a cover cut from the back's own skin.

## Print

Print one of each, except six of `cap_r1` (trim the covers to fit). Add mirrored copies of `stick_r`,
`trigger_r`, `bumper_r`, `rear_r` and `pad_r` for the left side. `share` and `view` are the left grip's small buttons, `home` and `menu` the right's. Print the shells and controls in PETG or resin and the pads in TPU. The slide is
folded from 1 mm steel sheet: a plastic one bent several millimetres in a simulated load of the first design, and
the steel one, now 36 mm wide instead of 46, has not been load-tested.

Before tooling, a mechanical engineer should check wall thickness, mould draft, bosses, drop strength and the
stick module's real outline. None of those were checked here.

**The left and right circuit boards still have the earlier control positions.** The sticks, face buttons, D-pad, small buttons, rear
switches and trigger sensors moved in the ergonomic redesign, so both boards must be laid out again before anyone orders them.
