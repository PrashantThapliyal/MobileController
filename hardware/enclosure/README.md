# Enclosure

A two-grip shell with a spring-loaded sliding bridge, for phones and small tablets 130 to 215 mm long and 6 to 11.5 mm thick.

| File | What it is |
| --- | --- |
| `controller-assembly.step` | The whole controller with an example 160 mm phone, for any CAD program |
| `stl/` | Printable parts, laid flat |
| `form.py` | The outside shape as numbers. Change the look here |
| `ergonomics.py` | The ergonomic rules, and a check of the shape against each one. Run it after every change |
| `gen3d.py` | Writes the source files of the 3D model |
| `render.py`, `screen.py` | Make studio pictures of the model with Blender, and the made-up game on its screen |

`form.py` needs `pip install shapely`, and `render.py` needs `pip install bpy pillow`.

## The shape

One smooth skin makes the whole grip. The bumpers, back buttons and screw covers follow that same skin. The body is black, and so are
the controls, a shade darker. Only the letters on A, B, X and Y have colour.

- **Grips:** short, full handles, 112.5 mm tall, in the proportions of a console controller. They lean out 19 degrees and back 11, so
  the wrist stays straight. The outline is our own and not traced from any controller.
- **Reach:** the left stick, ABXY, right stick and D-pad all lie within 50 to 85% of the thumb's length, for a small and a large
  hand. Where the thumb's base rests is an estimate until people have held a print.
- **Bumper:** the grip's own top edge, wrapping round the outer corner.
- **Trigger:** one long hollow for the fingertip, ending in a soft lip that moves about 7.8 mm. A curved skirt behind it closes the
  opening, so the inside never shows.
- **Back button:** a small pad, about 20 by 15 mm, 2.2 mm proud of the back. The middle finger rests above it and curls down to press it.
- **Small buttons:** Share and View on the left grip, Home and Menu on the right. View and Menu sit beside the phone, Share and
  Home low on the grip.
- **Slots:** each slot runs out at the top and the bottom of the grip, so a tablet taller than the grip slides in. The opening is
  12 mm. The USB-C plug and the rubber lining hold the device in place, because the slot no longer stops it from sliding up or down.
- **Bridge:** the sleeve belongs to the right grip and the steel slide to the left one. The charging port sits
  in a housing on the sleeve's lower edge, away from both hands. Nothing that carries charging current bends when the bridge slides.
- **Flex cable:** it lies in the slide, turns back once near the slide's tip, and turns again under the sleeve's roof. That last fold
  has a radius of 2.2 mm and rolls as the bridge moves, half as far as the bridge does. The free length between the sockets is 280 mm. Stick the
  cable to the slide on one side of the folds and to the sleeve's roof on the other. The rest of the channel is free for the spring.
- **Phone grips:** a soft lining wraps each end of the phone: the end, the back and the front. A long fin presses on thinner
  phones and bends flat for thick ones. The front lip hides about 2 mm of each end of the screen.
- **Texture:** the pictures show raised dots on the handles and a fine line round them. The CAD files are smooth.
- **Screws:** three per grip, each under a cover cut from the back's own skin.

## Print

Print one of each, except six of `cap_r1` (trim the covers to fit). Add mirrored copies of `stick_r`,
`trigger_r`, `bumper_r`, `rear_r` and `pad_r` for the left side. `share` and `view` are the left grip's small buttons, `home` and `menu` the right's. Print the shells and controls in PETG or resin and the pads in TPU. The slide is
folded from 0.8 mm steel sheet.

## Checked, and not checked

On the computer: no parts touch with devices 130, 160, 211 and 215 mm long, all 18 ergonomic rules pass, and the front shell is 1.2 mm thick or more
apart from the edges of its openings and the thin lips beside the rubber seats.

**Not checked:** real hands, drop strength, mould draft, screw bosses, the stick module's real outline, and how much the bridge bends when it
is stretched over a 335 g tablet. The bridge is longer than the first one, and its spring for the longer travel has not been chosen.
A mechanical engineer should check all of these before tooling.

**Do not use an ordinary FFC cable.** One [common type](https://www.we-online.com/components/products/datasheet/687716050002.pdf) is rated for only
20 full folds. Order a flexible circuit with thin rolled copper, about 12 microns, and test it on the real bridge. Even that bends tighter than the
[usual rule for moving circuits](https://jlcpcb.com/blog/flex-pcb-bend-radius), 100 times the thickness, so its life is not proven.

The boards in the model have the same outline as `GRIP` in `../electronics/design.py`. Change both together.
