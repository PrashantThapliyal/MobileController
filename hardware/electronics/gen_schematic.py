"""Writes the symbol and footprint libraries, the schematics, pinout.csv and bom.csv from design.py."""
import csv
import os
import uuid
from collections import OrderedDict

import design

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = os.environ.get("KICAD_SYMBOL_DIR", "/usr/share/kicad/symbols")
NS = uuid.UUID("6f1ad5a4-2f0e-4a55-9a39-0b0f7f0c0a10")
P = 2.54


def uid(*key):
    return str(uuid.uuid5(NS, "/".join(map(str, key))))


# ---- symbols: name -> (left pins, right pins), each pin (number, name) ----
def conn(n, mount=True):
    return ([(str(i), str(i)) for i in range(1, n + 1)] + ([("MP", "MP")] if mount else []), [])


mcu = [(str(n), p) for n, p in design.MCU_PINS.items()]
used = [(n, p) for n, p in mcu if p in design.MCU_NETS]
free = [(n, p) for n, p in mcu if p not in design.MCU_NETS]
half = len(used) // 2 + 1
SYMBOLS = {
    "RP2040": (used[:half], used[half:] + free),
    "Conn_6P": conn(6, False), "Conn_8P": conn(8, False), "Conn_10": conn(10), "Conn_16": conn(16),
    "Stick": ([("1", "VX"), ("2", "X"), ("3", "GX"), ("4", "VY"), ("5", "Y"), ("6", "GY")], [("7", "SW"), ("8", "SWG")]),
    "Hall": ([("1", "VCC"), ("3", "GND")], [("2", "OUT")]),
    "USBLC6": ([("1", "IO1"), ("2", "GND"), ("3", "IO2")], [("6", "IO1"), ("5", "VBUS"), ("4", "IO2")]),
    "HT7533": ([("2", "VIN"), ("1", "GND")], [("3", "VOUT")]),
    "Flash": ([("1", "CS"), ("6", "CLK"), ("5", "D0"), ("2", "D1")], [("3", "D2"), ("7", "D3"), ("8", "VCC"), ("4", "GND")]),
    "Crystal": ([("1", "X1"), ("2", "GND")], [("3", "X2"), ("4", "GND")]),
    "SPDT": ([("3", "B1"), ("1", "B2"), ("6", "S")], [("4", "A"), ("5", "VCC"), ("2", "GND")]),
    "TVS": ([("1", "K")], [("2", "A")]),
    "Schottky": ([("2", "A")], [("1", "K")]),
    "NFET": ([("1", "G")], [("3", "D"), ("2", "S")]),
    "PFET_SO8": ([("1", "S"), ("2", "S"), ("3", "S"), ("4", "G")], [("5", "D"), ("6", "D"), ("7", "D"), ("8", "D")]),
    "USB_C": ([("A4", "VBUS"), ("A9", "VBUS"), ("B4", "VBUS"), ("B9", "VBUS"), ("A5", "CC1"), ("B5", "CC2"), ("A6", "D+"), ("B6", "D+"), ("A7", "D-"), ("B7", "D-")],
              [("A1", "GND"), ("A12", "GND"), ("B1", "GND"), ("B12", "GND"), ("S1", "SHIELD"), ("A8", "SBU1"), ("B8", "SBU2")]),
    "Jack": ([("3", "TIP"), ("4", "TIP_SW"), ("6", "RING1"), ("7", "RING1_SW")], [("2", "RING2"), ("5", "SLEEVE")]),
    "LDR6023C": ([("8", "C0CC1"), ("7", "C0CC2"), ("13", "C1CC1"), ("12", "C1CC2"), ("10", "EN_D+"), ("9", "ADC_D-"), ("11", "VDET0"), ("3", "ANADET")],
                 [("16", "VDD"), ("15", "PDLDO"), ("2", "VBEN"), ("5", "VADPEN"), ("4", "VLIMITED"), ("14", "POL"), ("6", "RESETOUT"), ("1", "VSS")]),
    "ES8156": ([("4", "DVDD"), ("5", "PVDD"), ("16", "AVDD"), ("3", "MCLK"), ("7", "SCLK"), ("9", "LRCK"), ("8", "SDIN"), ("20", "SDOUT"), ("1", "CDATA"), ("2", "CCLK"), ("19", "CE")],
               [("15", "LOUTP"), ("14", "LOUTN"), ("11", "ROUTP"), ("12", "ROUTN"), ("10", "HPCOM"), ("17", "VRP"), ("18", "VMID"), ("6", "DGND"), ("13", "AGND"), ("21", "PAD")]),
}


def geometry(name):
    """Half width, half height and pin -> (x, y, side)."""
    left, right = SYMBOLS[name]
    rows = max(len(left), len(right))
    w = 15.24 if name == "RP2040" else 7.62
    top = (rows - 1) // 2 * P
    pins = {}
    for side, items in ((-1, left), (1, right)):
        for i, (number, _) in enumerate(items):
            pins[number] = (side * (w + P), top - i * P, side)
    return w, top, rows, pins


def symbol_text(name, prefix=""):
    w, top, rows, pins = geometry(name)
    names = {n: t for side in SYMBOLS[name] for n, t in side}
    ref = "U" if name in ("RP2040", "Hall", "Flash", "SPDT", "USBLC6", "HT7533", "LDR6023C", "ES8156") else {"Stick": "ST", "TVS": "D", "Schottky": "D", "NFET": "Q", "PFET_SO8": "Q", "Crystal": "Y"}.get(name, "J")
    out = [f'(symbol "{prefix}{name}" (in_bom yes) (on_board yes)',
           f'(property "Reference" "{ref}" (at 0 {top + 5.08:.2f} 0) (effects (font (size 1.27 1.27))))',
           f'(property "Value" "{name}" (at 0 {top + 3.2:.2f} 0) (effects (font (size 1.27 1.27))))',
           '(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           '(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
           f'(symbol "{name}_0_1" (rectangle (start {-w:.2f} {top + 1.9:.2f}) (end {w:.2f} {top - (rows - 1) * P - 1.9:.2f})'
           ' (stroke (width 0.254) (type default)) (fill (type background))))',
           f'(symbol "{name}_1_1"']
    for number, (x, y, side) in pins.items():
        out.append(f'(pin passive line (at {x:.2f} {y:.2f} {0 if side < 0 else 180}) (length 2.54)'
                   f' (name "{names[number]}" (effects (font (size 1.27 1.27))))'
                   f' (number "{number}" (effects (font (size 1.27 1.27)))))')
    return "\n".join(out) + "))"


def stock_symbol(lib_id):
    lib, name = lib_id.split(":")
    text = open(f"{KICAD}/{lib}.kicad_sym").read()
    start = text.index(f'  (symbol "{name}"')
    body = text[start:text.index("\n  )\n", start) + 4]
    return body.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)


STOCK_PINS = {"Device:R": 3.81, "Device:C": 3.81, "Device:LED": 3.81, "Switch:SW_Push": 5.08}


def label(net, x, y, side, *key):
    angle, justify = (180, "right") if side < 0 else (0, "left")
    return (f'(global_label "{net}" (shape passive) (at {x:.2f} {y:.2f} {angle}) (fields_autoplaced)'
            f' (effects (font (size 1.1 1.1)) (justify {justify})) (uuid {uid("label", *key)}))')


def snap(v):
    return round(v / 1.27) * 1.27


COLUMNS = {
    "right": [["Microcontroller"], ["Analog filters", "USB and power"], ["Stick and trigger", "Connectors"],
              ["Buttons"]],
    "left": [["Connectors"], ["Stick and trigger"], ["Buttons"]],
    "port": [["Connectors"], ["Charging"], ["Charging, small parts"], ["Headphones"]],
}


def schematic(side):
    project, parts = f"{side}-board", design.BOARDS[side]
    root = uid(side, "root")
    libs, items = OrderedDict(), []
    for col, blocks in enumerate(COLUMNS[side]):
        y = 38.1
        cx = snap(62 + col * 97)
        for block in blocks:
            items.append(f'(text "{block}" (at {cx - 30:.2f} {y:.2f} 0) (effects (font (size 2.5 2.5) bold) (justify left bottom)) (uuid {uid(side, block)}))')
            y += 12.7
            for part in (p for p in parts if p.block == block):
                custom = part.symbol.startswith("Controller:")
                name = part.symbol.split(":")[1]
                if custom:
                    _, top, rows, pins = geometry(name)
                    y0, rot = snap(y + top + 3), 0
                    places = {n: (cx + px, y0 - py, s) for n, (px, py, s) in pins.items()}
                    text_y, height = y0 - top - 5.0, rows * P + 12.7
                    libs[part.symbol] = symbol_text(name, "Controller:")
                else:
                    reach = STOCK_PINS[part.symbol]
                    y0, rot = snap(y), 90 if part.symbol in ("Device:R", "Device:C") else 0
                    places = {"1": (cx - reach, y0, -1), "2": (cx + reach, y0, 1)}
                    text_y, height = y0 - 4.6, 11.43
                    libs[part.symbol] = stock_symbol(part.symbol)
                nets = {str(k): v for k, v in part.nets.items()}
                assert set(nets) == set(places), (part.ref, set(nets) ^ set(places))
                fields = [("Reference", part.ref, text_y, 0), ("Value", part.value, text_y + 1.9, 0),
                          ("Footprint", part.footprint, y0, 1), ("Datasheet", "", y0, 1),
                          ("MPN", part.mpn, y0, 1), ("LCSC", part.lcsc, y0, 1)]
                props = "\n".join(
                    f'(property "{k}" "{v}" (at {cx:.2f} {fy:.2f} {rot}) (effects (font (size 1.27 1.27)){" hide" if hide else ""}))'
                    for k, v, fy, hide in fields)
                items.append(
                    f'(symbol (lib_id "{part.symbol}") (at {cx:.2f} {y0:.2f} {rot}) (unit 1) (in_bom yes) (on_board yes) (dnp no)\n'
                    f'(uuid {uid(side, part.ref)})\n{props}\n'
                    + "\n".join(f'(pin "{n}" (uuid {uid(side, part.ref, n)}))' for n in nets)
                    + f'\n(instances (project "{project}" (path "/{root}" (reference "{part.ref}") (unit 1)))))')
                for number, (px, py, s) in places.items():
                    if nets[number] is None:
                        items.append(f'(no_connect (at {px:.2f} {py:.2f}) (uuid {uid(side, part.ref, number, "nc")}))')
                    else:
                        items.append(label(nets[number], px, py, s, side, part.ref, number))
                y += height
            y += 7.62
    title = f"Mobile controller, {side} board"
    text = (f'(kicad_sch (version 20230121) (generator eeschema)\n(uuid {root})\n(paper "{"A3" if side == "left" else "A2"}")\n'
            f'(title_block (title "{title}") (rev "A") (comment 1 "Unbuilt design. An electronics engineer should review it before ordering."))\n'
            f'(lib_symbols\n' + "\n".join(libs.values()) + ")\n" + "\n".join(items)
            + '\n(sheet_instances (path "/" (page "1"))))\n')
    with open(f"{HERE}/{project}.kicad_sch", "w") as f:
        f.write(text)
    pro = f"{HERE}/{project}.kicad_pro"
    if not os.path.exists(pro):
        with open(pro, "w") as f:
            f.write('{"meta": {"filename": "%s.kicad_pro", "version": 1}}\n' % project)


# ---- footprints ----
def footprint(name, descr, body):
    os.makedirs(f"{HERE}/Controller.pretty", exist_ok=True)
    with open(f"{HERE}/Controller.pretty/{name}.kicad_mod", "w") as f:
        f.write(f'(footprint "{name}" (version 20221018) (generator gen_schematic) (layer "F.Cu")\n(descr "{descr}")\n'
                f'(fp_text reference "REF**" (at 0 -5.2) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))\n'
                f'(fp_text value "{name}" (at 0 5.2) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))\n'
                + "\n".join(body) + "\n)\n")


def footprints():
    pad = '(pad "{}" smd rect (at {:.2f} {:.2f}) (size {:.2f} {:.2f}) (layers "F.Cu" "F.Mask"))'
    body = [pad.format(1, 0, -3.3, 6.9, 0.4), pad.format(2, 0, 3.3, 6.9, 0.4)]
    for i in range(8):
        body.append(pad.format(1 + i % 2, -3.15 + 0.9 * i, -0.3 if i % 2 == 0 else 0.3, 0.45, 6.2))
    body.append('(fp_circle (center 0 0) (end 4.2 0) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))')
    footprint("MembraneContact_7mm", "Interleaved contact for a silicone button membrane. Order with a carbon or gold finish.", body)
    footprint("TestPads_1x06_P2.54mm", "Six round pads for a programming jig",
              [f'(pad "{i + 1}" smd circle (at {-6.35 + 2.54 * i:.2f} 0) (size 1.5 1.5) (layers "F.Cu" "F.Mask"))' for i in range(6)])
    hole = '(pad "{}" thru_hole circle (at {:.2f} {:.2f}) (size 1.6 1.6) (drill 1) (layers "*.Cu" "*.Mask"))'
    body = [hole.format(n, x, y) for n, x, y in [(1, -2.5, 9.2), (2, 0, 9.2), (3, 2.5, 9.2), (4, -9.2, -2.5),
                                                  (5, -9.2, 0), (6, -9.2, 2.5), (7, 9.2, -2), (8, 9.2, 2)]]
    body.append('(fp_rect (start -8 -8) (end 8 8) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))')
    footprint("WirePads_2x04", "Pads for the eight wires of the phone plug",
              [f'(pad "{i + 1}" smd roundrect (at {-3.9 + 2.6 * (i % 4):.2f} {-1.3 + 2.6 * (i // 4):.2f}) (size 2 1.8) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.2))' for i in range(8)])
    peg = '(pad "" np_thru_hole circle (at 0 {:.2f}) (size 1.5 1.5) (drill 1.5) (layers "*.Cu" "*.Mask"))'
    side = '(pad "{}" smd rect (at {:.2f} {:.2f}) (size {:.2f} 1.5) (layers "F.Cu" "F.Paste" "F.Mask"))'
    body = [peg.format(-2.4), peg.format(-9.4), side.format(2, -3.6, -2.2, 2), side.format(3, -3.6, -9.5, 2), side.format(4, -3.9, -11.5, 2.6),
            side.format(5, 3.6, -2.2, 2), side.format(6, 3.6, -5.5, 2), side.format(7, 3.6, -11, 2),
            '(fp_rect (start -3.2 -12) (end 3.2 0) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab"))']
    footprint("Jack_PJ-342", "PJ-342 3.5 mm jack, from the maker's drawing. The origin is the middle of the body's front edge.", body)
    footprint("Stick_Module_PROVISIONAL", "PROVISIONAL pin positions. Redraw from the chosen module's drawing before ordering.", body)


def tables():
    with open(f"{HERE}/pinout.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["package_pin", "port", "net"])
        for n, port in design.MCU_PINS.items():
            out.writerow([n, port, design.MCU_NETS.get(port, "")])
    rows = OrderedDict()
    for side, parts in design.BOARDS.items():
        for p in parts:
            if "no part" in p.mpn:
                continue
            key = (p.value, p.footprint.split(":")[1], p.mpn, p.lcsc)
            rows.setdefault(key, []).append(f"{side[0].upper()}:{p.ref}")
    with open(f"{HERE}/bom.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["quantity", "references (R: right board, L: left board, P: port board)", "value", "footprint", "manufacturer_part", "lcsc_part"])
        for (value, fp, mpn, lcsc), refs in rows.items():
            out.writerow([len(refs), " ".join(refs), value, fp, mpn, lcsc])


if __name__ == "__main__":
    with open(f"{HERE}/Controller.kicad_sym", "w") as f:
        f.write("(kicad_symbol_lib (version 20220914) (generator gen_schematic)\n"
                + "\n".join(symbol_text(n) for n in SYMBOLS) + ")\n")
    for kind, ext in (("sym", "kicad_sym"), ("fp", "pretty")):
        with open(f"{HERE}/{kind}-lib-table", "w") as f:
            f.write(f'({kind}_lib_table\n  (lib (name "Controller")(type "KiCad")(uri "${{KIPRJMOD}}/Controller.{ext}")(options "")(descr "Parts of this project"))\n)\n')
    footprints()
    tables()
    for side in design.BOARDS:
        schematic(side)
