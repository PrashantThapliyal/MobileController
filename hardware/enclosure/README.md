# Enclosure

An original two-grip shell with a spring-loaded sliding bridge, for phones 110 to 185 mm long.

| File | What it is |
| --- | --- |
| `controller-assembly.step` | The whole controller with an example 160 mm phone, for any CAD program |
| `stl/` | Printable parts, laid flat |
| `form.py` | The outside shape as numbers. Change the look here |
| `gen3d.py` | Writes the source files of the 3D model |
| `render.py` | Makes studio pictures of the model with Blender |

## The shape

One smooth skin makes the whole grip. The bumpers, rear paddles and screw covers are cut from that same skin, so they
sit flush and follow its curve. Two colours only: white for the shell and keys, graphite for the sticks and bridge.

- **Bumper:** the grip's own top edge, wrapping round the outer corner, with a 0.7 mm gap and 0.6 mm of travel.
- **Trigger:** swells out of the shell, dips where the finger rests, flares at a rounded tip. It turns 9 degrees.
- **Rear paddle:** a long petal, 1.7 mm proud of the back, lying where the ring finger closes.
- **Screws:** three per grip, each under a cover cut from the back's own skin.

## Print

Print one of each, except four of `menu_r` and six of `cap_r1` (trim the covers to fit). Add mirrored copies of `stick_r`,
`trigger_r`, `bumper_r`, `rear_r` and `pad_r` for the left side. Print the shells and controls in PETG or resin and the pads in TPU. The slide is
folded from 1 mm steel sheet: a plastic one bent several millimetres in a simulated load of the first design, and
the steel one has not been load-tested.

Before tooling, a mechanical engineer should check wall thickness, mould draft, bosses, drop strength and the
stick module's real outline. None of those were checked here.
