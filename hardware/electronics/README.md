# Electronics, revision E

Three two-layer boards. There is one in each grip, and a small **port board** in a housing on
the lower edge of the bridge, behind the charging port.

| File | What it is |
| --- | --- |
| `design.py` | The whole design as data: parts, connections and placement. Edit this. |
| `gen_schematic.py` | Writes the schematics, the symbol and footprint libraries, `pinout.csv` and `bom.csv` |
| `gen_pcb.py` | Places and routes the boards, then runs KiCad's design rule check |
| `test_electronics.py` | Checks that the drawing, the data, the pin table and the firmware agree |
| `right-board.*`, `left-board.*`, `port-board.*` | KiCad 7 files and the rule check reports |

## How it works

**Controls.** The right board holds the RP2040 microcontroller, its flash chip, a 3.3 V regulator and the signal
filters. The left board holds only its own controls, and a 16-way flex cable through the bridge joins the two.
The sticks and triggers are magnetic (Hall effect), so nothing rubs and wears. The face buttons, D-pad and the
four small buttons (Home, Menu, View and Share) are silicone membranes on printed contacts. The bumpers and rear
buttons press ordinary switches. The chip has four analog inputs for six signals, so two SGM3157 switches share
two of them between the triggers and the right stick.

**Flex cable.** The bridge now stretches from 130 to 215 mm, so the two flex sockets move from about 150 to 240 mm apart.
The cable's free length is 280 mm. It folds up inside the steel slide, and the 3D model shows the fold. Its radius is only 2.2 mm and it
rolls each time the bridge moves, so an ordinary FFC would break early. Order a flexible circuit with thin rolled copper instead, and test its life.

**Places.** The controls sit where `form.py` in the enclosure puts them. `design.py` holds a copy of those numbers, so change both.
The 3D model draws both grip boards with the same outline as `GRIP` here.

**Charging.** The charger plugs into the port board, not the phone. Its current goes through two P-channel
switches, Q2 and Q1, straight to the phone plug, and never crosses the other boards. An LDR6023C talks to the charger
and the phone and turns the switches on. The controller takes its own power from the point between the two switches,
so it runs from the charger when one is connected and from the phone when none is.
R18 caps charging at 9 V and 2 A (18 W), which keeps the HT7550 regulator cool.

Whether the battery is really left out while playing (bypass charging) is a setting in the phone. The controller's
part is to pass the charger's power and keep the USB data link alive. Some phones also want a charger that offers PPS,
and it is not confirmed that the LDR6023C passes PPS on.

**Port cable.** Five wires join the port board to the right board, pin 1 to pin 1: 5 V, USB data and two grounds.
It runs through a duct in the bridge sleeve, beside the eight wires to the phone's plug. The sleeve is fixed to the
right grip, so neither bends in use.

## What is checked

- The netlist that KiCad reads back from each schematic equals the design data.
- KiCad's rule check finds no unconnected pads, shorts or clearance errors on any of the three boards. It still
  lists the following. The stock footprint libraries were not configured on the build machine. On the right board, C2
  stands slightly inside the main chip's keep-out outline and one 0.1 mm piece of track leads nowhere. On the port board, J1
  stands slightly inside Q2's keep-out outline, and two silkscreen lines reach the board edge. Check these spacings
  with the assembler.
- The pads and nets on all three boards equal the design data.
- The pin table matches the firmware's pin assignment, and the firmware builds.

No board has been made, and nothing here has carried current.

## What must happen before ordering boards

1. **Have an electronics engineer review all three boards**, the charging path first: heat in Q1, Q2 and the
   copper areas, behaviour when a charger is pulled out, and faults such as a shorted plug. A small automatic
   router placed the tracks. The USB pair is not length-matched or impedance-controlled.
2. **Redraw the stick footprint.** `Stick_Module_PROVISIONAL` is a placeholder. Take the pin positions from the drawing of
   the module that you buy.
3. **Find a source for the LDR6023C.** The distributor checked had none. Ask the maker for its firmware options too, PPS among them.
4. Check the load on the HT7550. Its data sheet allows 100 mA at most, and the controller is estimated to need less
   than that. Measure it on the first board.
5. Order the membrane contacts with a carbon or gold finish.
6. Check the pin order of the SGM3157, HAL49E, crystal and flash chip against their data sheets. The usual pin orders
   were used. The BY25Q80 flash was nearly out of stock. W25Q16JV is a common substitute in the same narrow package.
7. Check that USB data still works well over the longer path: phone plug to port board and back, about 160 mm of cable.
   Check the temperature inside the port housing while charging at 18 W.
8. Measure the charger voltage on the first board and check that it stays below the limits of the regulators and the SMF22A diodes.

## Rebuild

```
python3 gen_schematic.py
/usr/bin/python3 gen_pcb.py          # needs KiCad 7's python module, numba and matplotlib
/usr/bin/python3 -m pytest
```

`gen_pcb.py` overwrites the board files, so stop using it once an engineer has edited them by hand.
