"""The electronics of both boards as data: parts, pin-to-net connections and placement.

gen_schematic.py and gen_pcb.py both read this file, so the drawing and the board
cannot disagree. Placement is in the grip's own frame from the 3D model (mm, x away
from the phone, y up, seen from the front). gen_pcb.py mirrors x for the left grip.
"""
from dataclasses import dataclass, field

GND, V33 = "GND", "+3V3"


@dataclass
class Part:
    ref: str
    value: str
    symbol: str
    footprint: str
    nets: dict            # pin number -> net name, or None for "not connected"
    at: tuple             # x, y, rotation, "F" or "B"
    block: str            # which box of the schematic it is drawn in
    mpn: str = ""
    lcsc: str = ""
    fit: bool = True


MCU_PINS = {
    1: "PC13", 2: "PC14", 3: "PC15", 4: "PF3", 5: "VREF+", 6: "VDD", 7: "VSS", 8: "PF0", 9: "PF1",
    10: "NRST", 11: "PA0", 12: "PA1", 13: "PA2", 14: "PA3", 15: "PA4", 16: "PA5", 17: "PA6",
    18: "PA7", 19: "PB0", 20: "PB1", 21: "PB2", 22: "PB10", 23: "PB11", 24: "PB12", 25: "PB13",
    26: "PB14", 27: "PB15", 28: "PA8", 29: "PA9", 30: "PC6", 31: "PC7", 32: "PA10", 33: "PA11",
    34: "PA12", 35: "PA13", 36: "PA14", 37: "PA15", 38: "PD0", 39: "PD1", 40: "PD2", 41: "PD3",
    42: "PB3", 43: "PB4", 44: "PB5", 45: "PB6", 46: "PB7", 47: "PB8", 48: "PB9",
}

# MCU port -> net. pinout.csv is written from this table.
MCU_NETS = {
    "PA0": "LX_ADC", "PA1": "LY_ADC", "PA2": "LT_ADC", "PA3": "RX_ADC", "PA4": "RY_ADC", "PA5": "RT_ADC",
    "PB0": "BTN_A", "PB1": "BTN_B", "PB2": "BTN_X", "PB10": "BTN_Y", "PB11": "BTN_R1", "PB12": "BTN_R3",
    "PB13": "BTN_MENU", "PB14": "BTN_HOME", "PB15": "BTN_R4", "PA8": "BTN_L1", "PC6": "BTN_L3",
    "PC7": "BTN_VIEW", "PD0": "BTN_L4", "PD1": "BTN_UP", "PD2": "BTN_DOWN", "PD3": "BTN_LEFT",
    "PB3": "BTN_RIGHT", "PB4": "BTN_SHARE", "PB5": "LED_DRV", "PA11": "USB_DM", "PA12": "USB_DP",
    "PA13": "SWDIO", "PA14": "SWCLK", "NRST": "NRST", "VREF+": V33, "VDD": V33, "VSS": GND,
}

# The 16-way flex cable through the bridge. Grounds separate the analog lines from the switches.
FLEX = {1: GND, 2: "LX", 3: "LY", 4: "LT", 5: GND, 6: V33, 7: "BTN_L1", 8: "BTN_L3", 9: "BTN_VIEW",
        10: "BTN_L4", 11: "BTN_UP", 12: "BTN_DOWN", 13: "BTN_LEFT", 14: "BTN_RIGHT", 15: "BTN_SHARE", 16: GND}

R = ("Device:R", "Resistor_SMD:R_0402_1005Metric")
C = ("Device:C", "Capacitor_SMD:C_0402_1005Metric")
C8 = ("Device:C", "Capacitor_SMD:C_0805_2012Metric")
PAD = ("Switch:SW_Push", "Controller:MembraneContact_7mm")
FFC16 = ("Controller:Conn_16", "Connector_FFC-FPC:Hirose_FH12-16S-0.5SH_1x16-1MP_P0.50mm_Horizontal")
JST = "Connector_JST:JST_SH_SM%02dB-SRSS-TB_1x%02d-1MP_P1.00mm_Horizontal"


def two(ref, value, kind, a, b, at, block, **k):
    return Part(ref, value, kind[0], kind[1], {1: a, 2: b}, at, block, **k)


def contact(ref, name, net, x, y):
    return two(ref, name, PAD, net, GND, (x, y, 0, "F"), "Buttons (silicone membrane contacts)",
               mpn="PCB contact, no part")


def stick(ref, vx, vy, sw, x, y):
    return Part(ref, "Hall/TMR stick module", "Controller:Stick", "Controller:Stick_Module_PROVISIONAL",
                {1: V33, 2: vx, 3: GND, 4: V33, 5: vy, 6: GND, 7: sw, 8: GND}, (x, y, 0, "F"),
                "Stick and trigger", mpn="K-Silver JH16 or JS16")


def hall(ref, net, x, y):
    return Part(ref, "DRV5055A2", "Controller:DRV5055", "Package_TO_SOT_SMD:SOT-23",
                {1: V33, 2: net, 3: GND}, (x, y, 180, "B"), "Stick and trigger",
                mpn="DRV5055A2QDBZR", lcsc="C266131")


right = [
    Part("U1", "STM32C071CBT6", "Controller:STM32C071CBTx", "Package_QFP:LQFP-48_7x7mm_P0.5mm",
         {n: MCU_NETS.get(p) for n, p in MCU_PINS.items()}, (36, -13, 0, "B"), "Microcontroller",
         mpn="STM32C071CBT6", lcsc="C42293214"),
    two("C1", "100n", C, V33, GND, (29.7, -14.1, 270, "B"), "Microcontroller"),
    two("C2", "4u7 10V", C8, V33, GND, (29.5, -19.2, 0, "B"), "Microcontroller"),
    two("C3", "100n", C, "NRST", GND, (29.7, -10.6, 90, "B"), "Microcontroller"),
    Part("J5", "SWD test pads", "Controller:Conn_5", "Controller:TestPads_1x05_P2.54mm",
         {1: V33, 2: "SWDIO", 3: "SWCLK", 4: "NRST", 5: GND}, (22, -30.8, 0, "B"), "Microcontroller",
         mpn="PCB pads, no part"),
    two("R7", "1k", R, "LED_DRV", "LED_A", (31, -3, 0, "B"), "Microcontroller"),
    Part("D2", "white LED", "Device:LED", "LED_SMD:LED_0603_1608Metric", {2: "LED_A", 1: GND},
         (37, 6, 0, "F"), "Microcontroller"),
    Part("J1", "To power board", "Controller:Conn_6", JST % (6, 6),
         {1: "VBUS", 2: GND, 3: "USB_DM", 4: "USB_DP", 5: GND, 6: "CHG_SENSE", "MP": GND},
         (8.2, 3.2, 270, "B"), "USB and power", mpn="SM06B-SRSS-TB"),
    Part("U2", "USBLC6-2SC6", "Controller:USBLC6", "Package_TO_SOT_SMD:SOT-23-6",
         {1: "USB_DM", 2: GND, 3: "USB_DP", 4: "USB_DP", 5: V33, 6: "USB_DM"}, (15, 2.5, 0, "B"),
         "USB and power", mpn="USBLC6-2SC6"),
    Part("D1", "SMF20A", "Controller:TVS", "Diode_SMD:D_SOD-123F", {1: "VBUS", 2: GND},
         (16.5, 8.5, 0, "B"), "USB and power", mpn="SMF20A"),
    Part("U3", "HT7533-1", "Controller:HT7533", "Package_TO_SOT_SMD:SOT-89-3",
         {1: GND, 2: "VBUS", 3: V33}, (24, 7.5, 0, "B"), "USB and power", mpn="HT7533-1"),
    two("C4", "1u 50V", C8, "VBUS", GND, (24, 12.5, 180, "B"), "USB and power"),
    two("C5", "10u 10V", C8, V33, GND, (30.5, 7.5, 90, "B"), "USB and power"),
    two("R8", "100k", R, "CHG_SENSE", GND, (15, 5.7, 0, "B"), "USB and power"),
    Part("J2", "Flex to left board", *FFC16, {**FLEX, "MP": GND}, (9.5, 27, 270, "B"), "Connectors",
         mpn="FH12-16S-0.5SH"),
    Part("J3", "Shoulder flex", "Controller:Conn_4", JST % (4, 4),
         {1: GND, 2: "BTN_R1", 3: "BTN_MENU", 4: GND, "MP": GND}, (31, 33.5, 180, "B"), "Connectors", mpn="SM04B-SRSS-TB"),
    Part("J4", "Rear button", "Controller:Conn_2", JST % (2, 2), {1: "BTN_R4", 2: GND, "MP": GND},
         (27, -25.6, 0, "B"), "Connectors", mpn="SM02B-SRSS-TB"),
    stick("ST1", "RX", "RY", "BTN_R3", 18.5, -11),
    hall("U4", "RT", 21, 35.5),
    two("C6", "100n", C, V33, GND, (17.2, 35.5, 90, "B"), "Stick and trigger"),
    contact("SW1", "A", "BTN_A", 25, 14.5), contact("SW2", "B", "BTN_B", 34.5, 24),
    contact("SW3", "X", "BTN_X", 15.5, 24), contact("SW4", "Y", "BTN_Y", 25, 33.5),
    contact("SW5", "Home", "BTN_HOME", 37, 0),
]
# One resistor and capacitor per analog line, next to the microcontroller.
for i, (src, dst) in enumerate([("LX", "LX_ADC"), ("LY", "LY_ADC"), ("LT", "LT_ADC"),
                                ("RX", "RX_ADC"), ("RY", "RY_ADC"), ("RT", "RT_ADC")]):
    y = 18.2 + 1.7 * i
    right += [two(f"R{i+1}", "1k", R, src, dst, (26, y, 0, "B"), "Analog filters"),
              two(f"C{i+11}", "10n", C, dst, GND, (30, y, 180, "B"), "Analog filters")]

left = [
    Part("J1", "Flex to right board", *FFC16, {**FLEX, "MP": GND}, (9.5, 27, 270, "B"), "Connectors",
         mpn="FH12-16S-0.5SH"),
    Part("J2", "Shoulder flex", "Controller:Conn_4", JST % (4, 4),
         {1: GND, 2: "BTN_L1", 3: "BTN_VIEW", 4: GND, "MP": GND}, (32, 10.5, 180, "B"), "Connectors", mpn="SM04B-SRSS-TB"),
    Part("J3", "Rear button", "Controller:Conn_2", JST % (2, 2), {1: "BTN_L4", 2: GND, "MP": GND},
         (27, -25.6, 0, "B"), "Connectors", mpn="SM02B-SRSS-TB"),
    stick("ST1", "LX", "LY", "BTN_L3", 25, 24),
    hall("U1", "LT", 17, 36.3),
    two("C1", "100n", C, V33, GND, (12.8, 36.6, 0, "B"), "Stick and trigger"),
    two("C2", "4u7 10V", C8, V33, GND, (17, 9, 0, "B"), "Connectors"),
    contact("SW1", "Up", "BTN_UP", 18.5, -3.2), contact("SW2", "Down", "BTN_DOWN", 18.5, -18.8),
    # On the left grip x runs towards the outside, so the player's right is the smaller x.
    contact("SW3", "Left", "BTN_LEFT", 26.3, -11), contact("SW4", "Right", "BTN_RIGHT", 10.7, -11),
    contact("SW5", "Share", "BTN_SHARE", 37, 0),
]

BOARDS = {"right": right, "left": left}
OUTLINE = [(4, 38), (33, 38), (42, 26), (44, 0), (45, -20), (42, -23.6), (32.6, -23.6), (31.8, -25), (31.8, -33),
           (14, -33), (4, -24), (4, 10.4), (11, 10.4), (11, 17.6), (4, 17.6)]
HOLES = []        # (x, y, diameter); the screw posts sit in the outline's two notches
