"""Checks that the drawing, the netlist, the pin table and the firmware agree. Run: python3 -m pytest"""
import collections
import csv
import os
import re
import subprocess

import pytest

import design

HERE = os.path.dirname(os.path.abspath(__file__))


def netlist(side, tmp_path):
    out = tmp_path / "net.xml"
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadxml", "-o", str(out),
                    f"{HERE}/{side}-board.kicad_sch"], check=True, capture_output=True)
    import xml.etree.ElementTree as ET
    return {n.get("name"): {(x.get("ref"), x.get("pin")) for x in n.iter("node")} for n in ET.parse(out).iter("net")}


@pytest.mark.parametrize("side", design.BOARDS)
def test_schematic_matches_the_design_data(side, tmp_path):
    want = collections.defaultdict(set)
    for part in design.BOARDS[side]:
        for pin, net in part.nets.items():
            if net:
                want[net].add((part.ref, str(pin)))
    got = {n.lstrip("/"): pins for n, pins in netlist(side, tmp_path).items() if not n.startswith("unconnected-")}
    assert got == dict(want)


@pytest.mark.parametrize("side", design.BOARDS)
def test_every_net_joins_at_least_two_pins(side):
    count = collections.Counter(n for p in design.BOARDS[side] for n in p.nets.values() if n)
    assert not [n for n, c in count.items() if c < 2]


@pytest.mark.parametrize("side", design.BOARDS)
def test_references_are_unique(side):
    refs = [p.ref for p in design.BOARDS[side]]
    assert len(refs) == len(set(refs))


def test_bridge_wires_are_the_same_on_both_ends():
    ends = [p.nets for b in design.BOARDS.values() for p in b if "Wires to" in p.value]
    assert len(ends) == 2 and ends[0] == ends[1]


def test_port_cable_is_the_same_on_both_ends():
    ends = [next(p for p in b if p.value == f"To {to} board").nets for b, to in ((design.right, "port"), (design.port, "right"))]
    assert ends[0] == ends[1]


def test_charging_current_passes_both_switches():
    """Charger, Q2, the shared supply, Q1, phone. The sources meet in the middle, so neither body diode can bypass both."""
    part = {p.ref: p for p in design.port}
    q1, q2 = part["Q1"].nets, part["Q2"].nets
    assert q1[1] == q2[1] == "VBUS_IN" and (q1[5], q2[5]) == ("VBUS_PHONE", "VBUS_CHARGER")


def pin_table(name):
    return {r["net"]: r["port"] for r in csv.DictReader(open(f"{HERE}/{name}.csv")) if r["net"]}


def test_right_pin_table_matches_the_firmware():
    folder = f"{HERE}/../../firmware/app/src"
    firmware = dict(re.findall(r"pub (\w+): Peri<'static, (PIN_\w+)>", open(f"{folder}/board.rs").read()))
    table = pin_table("pinout")
    for name, port in firmware.items():
        net = "LED_DRV" if name == "led" else name.upper() if name.startswith("adc_") else f"BTN_{name.upper()}"
        assert table[net] == port.replace("PIN_", "GPIO"), name
    assert len(firmware) == 13
    wire = re.search(r"BufferedUartRx::new\(p\.UART1, Irqs, p\.PIN_(\d+)", open(f"{folder}/main.rs").read())
    assert table["FROM_LEFT"] == f"GPIO{wire[1]}"


def test_left_pin_table_matches_the_firmware():
    source = open(f"{HERE}/../../firmware/left/src/main.rs").read()
    names = dict(x="ADC_LX", y="ADC_LY", trigger="ADC_LT")
    pins = re.findall(r"let (?:mut )?(\w+) = gpio\w\.(p\w+)\.into_(?:analog|pull_up_input)", source)
    table = pin_table("left-pinout")
    for name, pin in pins:
        assert table[names.get(name, f"BTN_{name.upper()}")] == pin.upper(), name
    assert len(pins) == 12
    assert table["FROM_LEFT_R"] == re.search(r"\.tx\(gpioa\.(pa\d+)", source)[1].upper()


@pytest.mark.parametrize("side", design.BOARDS)
def test_boards_match_the_design_data(side):
    """Every pad on a routed board has the net that the design gives it. Run with KiCad's python."""
    pcbnew = pytest.importorskip("pcbnew")
    board = pcbnew.LoadBoard(f"{HERE}/{side}-board.kicad_pcb")
    got = {(f.GetReference(), p.GetNumber()): p.GetNetname() for f in board.GetFootprints() for p in f.Pads() if p.GetNumber()}
    assert got == {(p.ref, str(n)): net or "" for p in design.BOARDS[side] for n, net in p.nets.items()}
