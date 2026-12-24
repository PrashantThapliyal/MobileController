"""The electronics of both boards as data: parts, pin-to-net connections and placement.

gen_schematic.py and gen_pcb.py both read this file, so the drawing and the board
cannot disagree. Placement is in the grip's own frame from the 3D model (mm, x away
from the phone, y up, seen from the front). gen_pcb.py mirrors x for the left grip.
"""
from dataclasses import dataclass, field

GND, V33, V11 = "GND", "+3V3", "+1V1"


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


# RP2040, QFN-56. The names are the ones in the chip's datasheet.
MCU_PINS = {
    1: "IOVDD", 2: "GPIO0", 3: "GPIO1", 4: "GPIO2", 5: "GPIO3", 6: "GPIO4", 7: "GPIO5", 8: "GPIO6",
    9: "GPIO7", 10: "IOVDD", 11: "GPIO8", 12: "GPIO9", 13: "GPIO10", 14: "GPIO11", 15: "GPIO12", 16: "GPIO13",
    17: "GPIO14", 18: "GPIO15", 19: "TESTEN", 20: "XIN", 21: "XOUT", 22: "IOVDD", 23: "DVDD", 24: "SWCLK",
    25: "SWD", 26: "RUN", 27: "GPIO16", 28: "GPIO17", 29: "GPIO18", 30: "GPIO19", 31: "GPIO20", 32: "GPIO21",
    33: "IOVDD", 34: "GPIO22", 35: "GPIO23", 36: "GPIO24", 37: "GPIO25", 38: "GPIO26", 39: "GPIO27", 40: "GPIO28",
    41: "GPIO29", 42: "IOVDD", 43: "ADC_AVDD", 44: "VREG_IN", 45: "VREG_VOUT", 46: "USB_DM", 47: "USB_DP", 48: "USB_VDD",
    49: "IOVDD", 50: "DVDD", 51: "QSPI_SD3", 52: "QSPI_SCLK", 53: "QSPI_SD0", 54: "QSPI_SD2", 55: "QSPI_SD1", 56: "QSPI_SS",
    57: "GND",
}

# MCU pin name -> net. pinout.csv is written from this table.
MCU_NETS = {
    "GPIO0": "BTN_B", "GPIO1": "BTN_A", "GPIO2": "BTN_Y", "GPIO3": "BTN_X", "GPIO4": "BTN_R1", "GPIO6": "CHG_SENSE",
    "GPIO11": "BTN_R4", "GPIO12": "BTN_R3", "GPIO13": "LED_DRV", "GPIO14": "BTN_MENU", "GPIO15": "BTN_HOME",
    "GPIO16": "BTN_VIEW", "GPIO17": "BTN_SHARE", "GPIO18": "BTN_RIGHT", "GPIO19": "BTN_LEFT", "GPIO20": "BTN_DOWN",
    "GPIO21": "BTN_UP", "GPIO22": "BTN_L4", "GPIO23": "BTN_L3", "GPIO24": "BTN_L1", "GPIO25": "MUX",
    "GPIO26": "ADC_A", "GPIO27": "ADC_B", "GPIO28": "ADC_C", "GPIO29": "ADC_D",
    "USB_DM": "MCU_DM", "USB_DP": "MCU_DP", "XIN": "XIN", "XOUT": "XOUT", "SWD": "SWDIO", "SWCLK": "SWCLK", "RUN": "RUN",
    "QSPI_SS": "FLASH_CS", "QSPI_SD0": "FLASH_D0", "QSPI_SD1": "FLASH_D1", "QSPI_SD2": "FLASH_D2", "QSPI_SD3": "FLASH_D3",
    "QSPI_SCLK": "FLASH_CK", "IOVDD": V33, "ADC_AVDD": V33, "VREG_IN": V33, "USB_VDD": V33,
    "VREG_VOUT": V11, "DVDD": V11, "TESTEN": GND, "GND": GND,
}

# The chip has four analog inputs for six signals. Two of them are switched between two signals each.
MUX = {"ADC_C": ("LT_F", "RX_F"), "ADC_D": ("RT_F", "RY_F")}   # input: (MUX low, MUX high)

# The 16-way flex cable through the bridge. Grounds separate the analog lines from the switches.
FLEX = {1: GND, 2: "LX", 3: "LY", 4: "LT", 5: GND, 6: V33, 7: "BTN_L1", 8: "BTN_L3", 9: "BTN_VIEW",
        10: "BTN_L4", 11: "BTN_UP", 12: "BTN_DOWN", 13: "BTN_LEFT", 14: "BTN_RIGHT", 15: "BTN_SHARE", 16: GND}

R = ("Device:R", "Resistor_SMD:R_0402_1005Metric")
C = ("Device:C", "Capacitor_SMD:C_0402_1005Metric")
C8 = ("Device:C", "Capacitor_SMD:C_0805_2012Metric")
PAD = ("Switch:SW_Push", "Controller:MembraneContact_7mm")
FFC16 = ("Controller:Conn_16", "Connector_FFC-FPC:Hirose_FH12-16S-0.5SH_1x16-1MP_P0.50mm_Horizontal")
JST = "Connector_JST:JST_SH_SM%02dB-SRSS-TB_1x%02d-1MP_P1.00mm_Horizontal"
TACT = ("Switch:SW_Push", "Button_Switch_SMD:SW_SPST_TL3342")
TACT_SIDE = ("Switch:SW_Push", "Button_Switch_THT:SW_Tactile_SPST_Angled_PTS645Vx39-2LFS")


def two(ref, value, kind, a, b, at, block, **k):
    return Part(ref, value, kind[0], kind[1], {1: a, 2: b}, at, block, **k)


def contact(ref, name, net, x, y):
    return two(ref, name, PAD, net, GND, (x, y, 0, "F"), "Buttons",
               mpn="PCB contact, no part")


def stick(ref, vx, vy, sw, x, y):
    return Part(ref, "Hall stick module", "Controller:Stick", "Controller:Stick_Module_PROVISIONAL",
                {1: V33, 2: vx, 3: GND, 4: V33, 5: vy, 6: GND, 7: sw, 8: GND}, (x, y, 0, "F"),
                "Stick and trigger", mpn="16 mm Hall stick module")


def hall(ref, net, x, y):
    return Part(ref, "HAL49E", "Controller:Hall", "Package_TO_SOT_SMD:SOT-23",
                {1: V33, 2: net, 3: GND}, (x, y, 180, "B"), "Stick and trigger",
                mpn="HAL49ESO", lcsc="C7420984")


def bumper(ref, net, x):
    """Side-push switch behind the bumper, centred at x = 14.5. The footprint's origin is its first pin."""
    return two(ref, "Bumper switch", TACT_SIDE, net, GND, (x, 33.2, 0, "F"), "Buttons",
               mpn="6x6 mm side-push tact switch")


def rear(ref, net, turn=0):
    return two(ref, "Rear paddle switch", TACT, net, GND, (32, -6, turn, "B"), "Buttons", mpn="5.1x5.1x1.5 mm tact switch")


def mux(ref, common, low, high, x, y):
    return Part(ref, "SGM3157", "Controller:SPDT", "Package_TO_SOT_SMD:SOT-363_SC-70-6",
                {1: high, 2: GND, 3: low, 4: common, 5: V33, 6: "MUX"}, (x, y, 0, "B"), "Analog filters",
                mpn="SGM3157", lcsc="C394901")


MCU_AT = (33, 9.6)
right = [
    Part("U1", "RP2040", "Controller:RP2040", "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm",
         {n: MCU_NETS.get(p) for n, p in MCU_PINS.items()}, (*MCU_AT, 180, "B"), "Microcontroller",
         mpn="RP2040", lcsc="C2040"),
    Part("U5", "BY25Q80", "Controller:Flash", "Package_SO:SOP-8_3.9x4.9mm_P1.27mm",
         {1: "FLASH_CS", 2: "FLASH_D1", 3: "FLASH_D2", 4: GND, 5: "FLASH_D0", 6: "FLASH_CK", 7: "FLASH_D3", 8: V33},
         (34.4, 19.6, 180, "B"), "Microcontroller", mpn="BY25Q80BSTIG", lcsc="C918200"),
    Part("Y1", "12 MHz", "Controller:Crystal", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
         {1: "XIN", 2: GND, 3: "XTAL", 4: GND}, (33.4, 1.2, 0, "B"), "Microcontroller", mpn="3225 12 MHz 10 pF"),
    two("R9", "1k", R, "XOUT", "XTAL", (36.6, 3.2, 180, "B"), "Microcontroller"),
    two("C7", "15p", C, "XIN", GND, (30, 0.6, 180, "B"), "Microcontroller"),
    two("C8", "15p", C, "XTAL", GND, (37, 0.4, 0, "B"), "Microcontroller"),
    two("R10", "27", R, "MCU_DM", "USB_DM", (28, 15.8, 180, "B"), "USB and power"),
    two("R11", "27", R, "MCU_DP", "USB_DP", (28, 16.9, 180, "B"), "USB and power"),
    two("C1", "1u", C, V33, GND, (28.2, 14.6, 180, "B"), "Microcontroller"),
    two("C2", "1u", C, V11, GND, (28.2, 13.6, 180, "B"), "Microcontroller"),
    two("C3", "100n", C, V11, GND, (30.6, 4.4, 180, "B"), "Microcontroller"),
    two("C9", "100n", C, V33, GND, (38.8, 11, 90, "B"), "Microcontroller"),
    two("C10", "100n", C, V33, GND, (38.8, 6.6, 90, "B"), "Microcontroller"),
    two("C17", "100n", C, V33, GND, (27.4, 6.6, 90, "B"), "Microcontroller"),
    two("C18", "100n", C, V33, GND, (29.6, 21.6, 180, "B"), "Microcontroller"),
    Part("J5", "Test pads", "Controller:Conn_6P", "Controller:TestPads_1x06_P2.54mm",
         {1: V33, 2: "SWDIO", 3: "SWCLK", 4: "RUN", 5: GND, 6: "BOOT"}, (22, -31, 0, "B"), "Microcontroller",
         mpn="PCB pads, no part"),
    two("R12", "1k", R, "FLASH_CS", "BOOT", (36.6, 23.6, 0, "B"), "Microcontroller"),
    two("R7", "1k", R, "LED_DRV", "LED_A", (22, -27, 0, "B"), "Microcontroller"),
    Part("D2", "white LED", "Device:LED", "LED_SMD:LED_0603_1608Metric", {2: "LED_A", 1: GND},
         (18.5, -33, 90, "F"), "Microcontroller"),
    Part("J1", "To power board", "Controller:Conn_6", JST % (6, 6),
         {1: "VBUS", 2: GND, 3: "USB_DM", 4: "USB_DP", 5: GND, 6: "CHG_SENSE", "MP": GND},
         (8.2, 3.2, 270, "B"), "USB and power", mpn="SM06B-SRSS-TB"),
    Part("U2", "USBLC6-2SC6", "Controller:USBLC6", "Package_TO_SOT_SMD:SOT-23-6",
         {1: "USB_DM", 2: GND, 3: "USB_DP", 4: "USB_DP", 5: V33, 6: "USB_DM"}, (15, 2.5, 0, "B"),
         "USB and power", mpn="USBLC6-2SC6"),
    Part("D1", "SMF20A", "Controller:TVS", "Diode_SMD:D_SOD-123F", {1: "VBUS", 2: GND},
         (16.5, 7.4, 0, "B"), "USB and power", mpn="SMF20A"),
    Part("U3", "HT7533-1", "Controller:HT7533", "Package_TO_SOT_SMD:SOT-89-3",
         {1: GND, 2: "VBUS", 3: V33}, (22.6, 7.2, 0, "B"), "USB and power", mpn="HT7533-1"),
    two("C4", "1u 50V", C8, "VBUS", GND, (22, 11.6, 180, "B"), "USB and power"),
    two("C5", "10u 10V", C8, V33, GND, (22.6, 1.6, 180, "B"), "USB and power"),
    two("R8", "100k", R, "CHG_SENSE", GND, (15, 5, 0, "B"), "USB and power"),
    Part("J2", "Flex to left board", *FFC16, {**FLEX, "MP": GND}, (9.5, 19, 270, "B"), "Connectors",
         mpn="16-way 0.5 mm FFC socket"),
    stick("ST1", "RX", "RY", "BTN_R3", 18.5, -11),
    hall("U4", "RT", 25, 36),
    two("C6", "100n", C, V33, GND, (28.6, 36, 90, "B"), "Stick and trigger"),
    mux("U6", "ADC_C", *MUX["ADC_C"], 26.4, 21), mux("U7", "ADC_D", *MUX["ADC_D"], 26.4, 24.6),
    contact("SW1", "A", "BTN_A", 25, 14.5), contact("SW2", "B", "BTN_B", 34.5, 24),
    contact("SW3", "X", "BTN_X", 15.5, 24), contact("SW4", "Y", "BTN_Y", 25, 33.5),
    contact("SW5", "Home", "BTN_HOME", 13.5, -33), contact("SW6", "Menu", "BTN_MENU", 23.5, -33),
    bumper("SW7", "BTN_R1", 12.25), rear("SW8", "BTN_R4", 90),
]
# One resistor and capacitor per analog line, before the switches.
for i, (src, dst) in enumerate([("LX", "ADC_A"), ("LY", "ADC_B"), ("LT", "LT_F"),
                                ("RX", "RX_F"), ("RY", "RY_F"), ("RT", "RT_F")]):
    y = 18.4 + 1.7 * i
    right += [two(f"R{i+1}", "1k", R, src, dst, (18.4, y, 0, "B"), "Analog filters"),
              two(f"C{i+11}", "10n", C, dst, GND, (22, y, 180, "B"), "Analog filters")]

left = [
    Part("J1", "Flex to right board", *FFC16, {**FLEX, "MP": GND}, (9.5, 19, 270, "B"), "Connectors",
         mpn="16-way 0.5 mm FFC socket"),
    stick("ST1", "LX", "LY", "BTN_L3", 25, 24),
    hall("U1", "LT", 25, 36),
    two("C1", "100n", C, V33, GND, (28.6, 36, 90, "B"), "Stick and trigger"),
    two("C2", "4u7 10V", C8, V33, GND, (18, 9, 0, "B"), "Connectors"),
    contact("SW1", "Up", "BTN_UP", 18.5, -3.2), contact("SW2", "Down", "BTN_DOWN", 18.5, -18.8),
    # On the left grip x runs towards the outside, so the player's right is the smaller x.
    contact("SW3", "Left", "BTN_LEFT", 26.3, -11), contact("SW4", "Right", "BTN_RIGHT", 10.7, -11),
    contact("SW5", "Share", "BTN_SHARE", 13.5, -33), contact("SW6", "View", "BTN_VIEW", 23.5, -33),
    bumper("SW7", "BTN_L1", 16.75), rear("SW8", "BTN_L4"),
]

BOARDS = {"right": right, "left": left}
OUTLINE = [(8.8, 38), (33, 38), (42, 26), (44, 0), (45, -20), (42, -30), (34, -37), (8.8, -37), (8.8, -28.6), (4, -28.6),
           (4, 31), (8.8, 31)]
HOLES = []        # (x, y, diameter); two screw posts sit in the outline's notches, the third is below the board
