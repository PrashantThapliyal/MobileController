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


def test_flex_cable_is_the_same_on_both_ends():
    ends = [next(p for p in b if "Flex to" in p.value).nets for b in design.BOARDS.values()]
    assert ends[0] == ends[1]


def test_pin_table_matches_the_firmware():
    source = open(f"{HERE}/../../firmware/app/src/board.rs").read()
    firmware = dict(re.findall(r"pub (\w+): Peri<'static, (P\w+)>", source))
    table = {r["net"]: r["port"] for r in csv.DictReader(open(f"{HERE}/pinout.csv")) if r["net"]}
    analog = dict(left_x="LX", left_y="LY", left_trigger="LT", right_x="RX", right_y="RY", right_trigger="RT")
    for name, port in firmware.items():
        net = f"{analog[name]}_ADC" if name in analog else "LED_DRV" if name == "led" else f"BTN_{name.upper()}"
        assert table[net] == port, name
    assert len(firmware) == 25
