# Electronics, revision B

Two two-layer boards, one in each grip, joined by a 16-way flex cable that runs through the bridge.

| File | What it is |
| --- | --- |
| `design.py` | The whole design as data: parts, connections and placement. Edit this. |
| `gen_schematic.py` | Writes both schematics, the symbol and footprint libraries, `pinout.csv` and `bom.csv` |
| `gen_pcb.py` | Places and routes both boards, then runs KiCad's design rule check |
| `test_electronics.py` | Checks that the drawing, the data, the pin table and the firmware agree |
| `right-board.*`, `left-board.*` | KiCad 7 files and the rule check reports |

## How it works

The phone powers everything over USB-C. The right board holds the RP2040 microcontroller, its flash chip, a
3.3 V regulator rated for 30 V input, the USB protection and the signal filters. The left board holds
only its own controls. The sticks and triggers are magnetic (Hall or TMR), so nothing rubs and wears.
The face buttons, D-pad and four small buttons are silicone membranes pressing on contacts printed on the board.
The bumpers and rear paddles press ordinary switches soldered to the board, so revision B has no shoulder flex and
no loose wires.

The RP2040 has four analog inputs for six signals. The left stick has two to itself. Two SGM3157 switches share the
other two between the triggers and the right stick, a thousand times a second.

The phone plug, the charging port and the charging chip live on a separate **power board** that is
specified here but not drawn. The high charging current then never crosses the main board.

| Power board part | Choice | Why |
| --- | --- | --- |
| Charging and data role chip | LDR6023C | Made for phone accessories that charge while passing data |
| Charging port | 16-pin USB-C receptacle | Common part |
| Phone plug | USB-C plug on a floating carrier | Lets phones with different port heights fit |
| Link to the right board | 6-way JST SH | 5 V, ground, USB data and a charger-present signal |

For the first prototype, use a USB-C plug breakout with a 5.1 kΩ resistor from CC to ground in place of
the power board. It works as a controller but does not charge the phone.

## What is checked

- The netlist that KiCad reads back from each schematic equals the design data.
- KiCad's rule check on both boards finds no unconnected pads, shorts or clearance errors. The reports
  still list notices that the stock footprint libraries were not configured on the build machine, one 0.1 mm track
  stub, and one capacitor (C2) that stands slightly inside the main chip's keep-out outline. Check that spacing with the assembler.
- The pin table matches the firmware's pin assignment.

## What must happen before ordering boards

1. **Redraw the stick footprint.** `Stick_Module_PROVISIONAL` is a placeholder. Take pin positions and pin
   order from the drawing of the module that you buy.
2. **Draw the power board.** The LDR6023C datasheet could not be opened, so its pinout is not in this design.
3. **Have an electronics engineer review both boards.** The tracks were placed by a small automatic router.
   The USB pair is not length-matched or impedance-controlled, and the 3.3 V tracks are thin.
4. Order the membrane contacts with a carbon or gold finish.
5. Check the pin order of the SGM3157, HAL49E, crystal and flash chip against their datasheets. The usual pin orders
   were used, because the datasheets could not be opened from the design machine.
   The BY25Q80 flash had only a few left at the distributor checked. W25Q16JV is a common substitute with more stock, so pick its version in the same narrow package.
   Check too that the bumper switch's button height meets the bumper's tongue.
6. Check with a meter that VBUS during charging stays below the regulator's and TVS diode's limits.

## Rebuild

```
python3 gen_schematic.py
/usr/bin/python3 gen_pcb.py          # needs KiCad 7's python module, numba and matplotlib
python3 -m pytest
```

`gen_pcb.py` overwrites the board files, so stop using it once an engineer has edited them by hand.
