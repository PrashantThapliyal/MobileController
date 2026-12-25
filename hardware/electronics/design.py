"""The electronics of the three boards as data: parts, pin-to-net connections and placement.

gen_schematic.py and gen_pcb.py both read this file, so the drawing and the board
cannot disagree. The grip boards are placed in the grip's own frame from the 3D model (mm, x
away from the phone, y up, seen from the front). gen_pcb.py mirrors x for the left grip.
The port board sits in the bridge, so it has its own frame: x runs along the bridge towards the
right grip, and y runs from the bridge's lower edge inwards.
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
    "GPIO0": "BTN_B", "GPIO1": "BTN_A", "GPIO2": "BTN_Y", "GPIO3": "BTN_X", "GPIO4": "BTN_R1",
    "GPIO11": "BTN_R4", "GPIO12": "BTN_R3", "GPIO13": "LED_DRV", "GPIO14": "BTN_MENU", "GPIO15": "BTN_HOME",
    "GPIO24": "TO_LEFT_R", "GPIO25": "FROM_LEFT",
    "GPIO26": "ADC_RX", "GPIO27": "ADC_RY", "GPIO28": "ADC_RT",
    "USB_DM": "MCU_DM", "USB_DP": "MCU_DP", "XIN": "XIN", "XOUT": "XOUT", "SWD": "SWDIO", "SWCLK": "SWCLK", "RUN": "RUN",
    "QSPI_SS": "FLASH_CS", "QSPI_SD0": "FLASH_D0", "QSPI_SD1": "FLASH_D1", "QSPI_SD2": "FLASH_D2", "QSPI_SD3": "FLASH_D3",
    "QSPI_SCLK": "FLASH_CK", "IOVDD": V33, "ADC_AVDD": V33, "VREG_IN": V33, "USB_VDD": V33,
    "VREG_VOUT": V11, "DVDD": V11, "TESTEN": GND, "GND": GND,
}

# PY32F003F16U6, QFN-20, on the left board. It reads that grip and sends the readings over one wire.
LEFT_PINS = {
    1: "PA5", 2: "PA6", 3: "PA7", 4: "VSS", 5: "PA12", 6: "VCC", 7: "PA13", 8: "PA14", 9: "PB5", 10: "PB6",
    11: "PB7", 12: "PF4", 13: "PF0", 14: "PF1", 15: "PF2", 16: "PA0", 17: "PA1", 18: "PA2", 19: "PA3", 20: "PA4", 21: "EP",
}
# Pin name -> net. PF4 is BOOT0 and stays low. left-pinout.csv is written from this table.
LEFT_NETS = {
    "PA0": "ADC_LX", "PA1": "ADC_LY", "PA4": "ADC_LT", "PA2": "FROM_LEFT_R", "PA3": "TO_LEFT",
    "PF1": "BTN_L1", "PA5": "BTN_L3", "PF0": "BTN_L4", "PA7": "BTN_UP", "PB6": "BTN_DOWN", "PB5": "BTN_LEFT",
    "PA12": "BTN_RIGHT", "PA6": "BTN_VIEW", "PB7": "BTN_SHARE",
    "PA13": "SWDIO", "PA14": "SWCLK", "PF2": "NRST", "PF4": GND, "VCC": V33, "VSS": GND, "EP": GND,
}

# The four wires through the bridge, pin 1 to pin 1.
WIRES = {1: V33, 2: "FROM_LEFT", 3: "TO_LEFT", 4: GND}

# The 5-way cable between the right board and the port board, pin 1 to pin 1.
CABLE = {1: "+5V", 2: GND, 3: "USB_DM", 4: "USB_DP", 5: GND}

R = ("Device:R", "Resistor_SMD:R_0402_1005Metric")
C = ("Device:C", "Capacitor_SMD:C_0402_1005Metric")
C8 = ("Device:C", "Capacitor_SMD:C_0805_2012Metric")
PAD = ("Switch:SW_Push", "Controller:MembraneContact_7mm")
SMALL_PAD = ("Switch:SW_Push", "Controller:MembraneContact_5mm")
JST = "Connector_JST:JST_SH_SM%02dB-SRSS-TB_1x%02d-1MP_P1.00mm_Horizontal"
TACT = ("Switch:SW_Push", "Button_Switch_SMD:SW_SPST_TL3342")
TACT_SIDE = ("Switch:SW_Push", "Button_Switch_THT:SW_Tactile_SPST_Angled_PTS645Vx39-2LFS")


def two(ref, value, kind, a, b, at, block, **k):
    return Part(ref, value, kind[0], kind[1], {1: a, 2: b}, at, block, **k)


def contact(ref, name, net, x, y, kind=PAD):
    return two(ref, name, kind, net, GND, (x, y, 0, "F"), "Buttons",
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
    return two(ref, "Bumper switch", TACT_SIDE, net, GND, (x, 30.2, 0, "F"), "Buttons",
               mpn="6x6 mm side-push tact switch")


def rear(ref, net, turn=0):
    return two(ref, "Rear paddle switch", TACT, net, GND, (*REAR_AT, turn, "B"), "Buttons", mpn="5.1x5.1x1.5 mm tact switch")


def bridge(ref, to):
    return Part(ref, f"Wires to {to} board", "Controller:Conn_4", JST % (4, 4), {**WIRES, "MP": GND},
                (9.5, 19, 270, "B"), "Connectors", mpn="SM04B-SRSS-TB")


def filters(first_r, first_c, names, top=17.2):
    """One resistor and capacitor per analog line."""
    out = []
    for i, name in enumerate(names):
        y = top + 1.7 * i
        out += [two(f"R{first_r + i}", "1k", R, name, f"ADC_{name}", (18.4, y, 0, "B"), "Analog filters"),
                two(f"C{first_c + i}", "10n", C, f"ADC_{name}", GND, (22, y, 180, "B"), "Analog filters")]
    return out


# Where the enclosure puts the controls, copied from form.py.
MAIN, SECOND, RING = (27.4, 11.8), (18, -19), 9.5
HOME_AT, MENU_AT, REAR_AT = (29, -38), (7.6, -1), (30.5, 15)
TRIGGER_AT = (21.2, 33)          # the sensor, behind the trigger's hinge
MCU_AT = (39, -10.4)
right = [
    Part("U1", "RP2040", "Controller:RP2040", "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP3.2x3.2mm",
         {n: MCU_NETS.get(p) for n, p in MCU_PINS.items()}, (*MCU_AT, 180, "B"), "Microcontroller",
         mpn="RP2040", lcsc="C2040"),
    Part("U5", "BY25Q80", "Controller:Flash", "Package_SO:SOP-8_3.9x4.9mm_P1.27mm",
         {1: "FLASH_CS", 2: "FLASH_D1", 3: "FLASH_D2", 4: GND, 5: "FLASH_D0", 6: "FLASH_CK", 7: "FLASH_D3", 8: V33},
         (40.4, -0.8, 180, "B"), "Microcontroller", mpn="BY25Q80BSTIG", lcsc="C918200"),
    Part("Y1", "12 MHz", "Controller:Crystal", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
         {1: "XIN", 2: GND, 3: "XTAL", 4: GND}, (39.4, -18.8, 0, "B"), "Microcontroller", mpn="3225 12 MHz 10 pF"),
    two("R9", "1k", R, "XOUT", "XTAL", (42.6, -16.8, 180, "B"), "Microcontroller"),
    two("C7", "15p", C, "XIN", GND, (36, -19.4, 180, "B"), "Microcontroller"),
    two("C8", "15p", C, "XTAL", GND, (43, -19.6, 0, "B"), "Microcontroller"),
    two("R10", "27", R, "MCU_DM", "USB_DM", (34, -3.9, 180, "B"), "USB and power"),
    two("R11", "27", R, "MCU_DP", "USB_DP", (34, -2.8, 180, "B"), "USB and power"),
    two("C1", "1u", C, V33, GND, (34.2, -5, 180, "B"), "Microcontroller"),
    two("C2", "1u", C, V11, GND, (34.2, -6.05, 180, "B"), "Microcontroller"),
    two("C3", "100n", C, V11, GND, (36.6, -15.6, 180, "B"), "Microcontroller"),
    two("C9", "100n", C, V33, GND, (44.8, -9, 90, "B"), "Microcontroller"),
    two("C10", "100n", C, V33, GND, (44.8, -13.4, 90, "B"), "Microcontroller"),
    two("C17", "100n", C, V33, GND, (33.4, -13.4, 90, "B"), "Microcontroller"),
    two("C18", "100n", C, V33, GND, (35.6, 1.6, 180, "B"), "Microcontroller"),
    Part("J5", "Test pads", "Controller:Conn_6P", "Controller:TestPads_1x06_P2.54mm",
         {1: V33, 2: "SWDIO", 3: "SWCLK", 4: "RUN", 5: GND, 6: "BOOT"}, (22, -31, 0, "B"), "Microcontroller",
         mpn="PCB pads, no part"),
    two("R12", "1k", R, "FLASH_CS", "BOOT", (36, -22, 0, "B"), "Microcontroller"),
    two("R7", "1k", R, "LED_DRV", "LED_A", (33, -34, 0, "B"), "Microcontroller"),
    Part("D2", "white LED", "Device:LED", "LED_SMD:LED_0603_1608Metric", {2: "LED_A", 1: GND},
         (37, -38, 90, "F"), "Microcontroller"),
    Part("J1", "To port board", "Controller:Conn_5", JST % (5, 5), {**CABLE, "MP": GND},
         (8.2, 4.6, 270, "B"), "USB and power", mpn="SM05B-SRSS-TB"),
    Part("U2", "USBLC6-2SC6", "Controller:USBLC6", "Package_TO_SOT_SMD:SOT-23-6",
         {1: "USB_DM", 2: GND, 3: "USB_DP", 4: "USB_DP", 5: V33, 6: "USB_DM"}, (15, 2.5, 0, "B"),
         "USB and power", mpn="USBLC6-2SC6"),
    Part("U3", "HT7533-1", "Controller:HT7533", "Package_TO_SOT_SMD:SOT-89-3",
         {1: GND, 2: "+5V", 3: V33}, (22.6, 7.2, 0, "B"), "USB and power", mpn="HT7533-1"),
    two("C4", "1u 50V", C8, "+5V", GND, (22, 11.6, 180, "B"), "USB and power"),
    two("C5", "10u 10V", C8, V33, GND, (22.6, 1.6, 180, "B"), "USB and power"),
    bridge("J2", "left"),
    two("R4", "100", R, "TO_LEFT_R", "TO_LEFT", (18.4, 22.3, 0, "B"), "Connectors"),
    two("R5", "10k", R, "FROM_LEFT", V33, (18.4, 24, 0, "B"), "Connectors"),
    stick("ST1", "RX", "RY", "BTN_R3", *SECOND),
    hall("U4", "RT", *TRIGGER_AT),
    two("C6", "100n", C, V33, GND, (24.6, 33, 90, "B"), "Stick and trigger"),
    *filters(1, 11, ("RX", "RY", "RT")),
    contact("SW1", "A", "BTN_A", MAIN[0], MAIN[1] - RING), contact("SW2", "B", "BTN_B", MAIN[0] + RING, MAIN[1]),
    contact("SW3", "X", "BTN_X", MAIN[0] - RING, MAIN[1]), contact("SW4", "Y", "BTN_Y", MAIN[0], MAIN[1] + RING),
    contact("SW5", "Home", "BTN_HOME", *HOME_AT), contact("SW6", "Menu", "BTN_MENU", *MENU_AT, SMALL_PAD),
    bumper("SW7", "BTN_R1", 12.25), rear("SW8", "BTN_R4", 90),
]
left = [
    bridge("J1", "right"),
    Part("U2", "PY32F003", "Controller:PY32F003", "Package_DFN_QFN:QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm",
         {n: LEFT_NETS[p] for n, p in LEFT_PINS.items()}, (37, -8, 180, "B"), "Microcontroller",
         mpn="PY32F003F16U6TR", lcsc="C3018714"),
    two("C3", "100n", C, V33, GND, (37, -11.4, 0, "B"), "Microcontroller"),
    two("C4", "1u", C, V33, GND, (37, -12.6, 0, "B"), "Microcontroller"),
    two("C5", "100n", C, "NRST", GND, (41, -6.8, 90, "B"), "Microcontroller"),
    Part("J2", "Test pads", "Controller:Conn_6P", "Controller:TestPads_1x06_P2.54mm",
         {1: V33, 2: "SWDIO", 3: "SWCLK", 4: "NRST", 5: GND, 6: None}, (22, -31, 0, "B"), "Microcontroller",
         mpn="PCB pads, no part"),
    two("R4", "100", R, "FROM_LEFT_R", "FROM_LEFT", (18.4, 22.3, 0, "B"), "Connectors"),
    two("R5", "10k", R, "TO_LEFT", V33, (18.4, 24, 0, "B"), "Connectors"),
    *filters(1, 11, ("LX", "LY", "LT")),
    stick("ST1", "LX", "LY", "BTN_L3", *MAIN),
    hall("U1", "LT", *TRIGGER_AT),
    two("C1", "100n", C, V33, GND, (24.6, 33, 90, "B"), "Stick and trigger"),
    two("C2", "4u7 10V", C8, V33, GND, (12, 6, 0, "B"), "Connectors"),
    # On the left grip x runs towards the outside, so the player's right is the smaller x.
    contact("SW1", "Up", "BTN_UP", SECOND[0], SECOND[1] + 7.8), contact("SW2", "Down", "BTN_DOWN", SECOND[0], SECOND[1] - 7.8),
    contact("SW3", "Left", "BTN_LEFT", SECOND[0] + 7.8, SECOND[1]), contact("SW4", "Right", "BTN_RIGHT", SECOND[0] - 7.8, SECOND[1]),
    contact("SW5", "Share", "BTN_SHARE", *HOME_AT), contact("SW6", "View", "BTN_VIEW", *MENU_AT, SMALL_PAD),
    bumper("SW7", "BTN_L1", 16.75), rear("SW8", "BTN_L4"),
]

# ---- port board: charging port and phone plug ----
VPH, VCHG, VIN, V5, VPD = "VBUS_PHONE", "VBUS_CHARGER", "VBUS_IN", "+5V", "PD_VDD"
CHARGE, SMALL, PLUGS = "Charging", "Charging, small parts", "Connectors"


def pfet(ref, gate, drain):
    return Part(ref, "AO4435", "Controller:PFET_SO8", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
                {1: VIN, 2: VIN, 3: VIN, 4: gate, 5: drain, 6: drain, 7: drain, 8: drain}, None,
                CHARGE, mpn="AO4435", lcsc="C5224296")


def nfet(ref, gate, drain):
    return Part(ref, "AO3400A", "Controller:NFET", "Package_TO_SOT_SMD:SOT-23", {1: gate, 2: GND, 3: drain},
                None, CHARGE, mpn="AO3400A", lcsc="C20917")


def tvs(ref, net):
    return Part(ref, "SMF22A", "Controller:TVS", "Diode_SMD:D_SOD-123F", {1: net, 2: GND}, None,
                CHARGE, mpn="SMF22A", lcsc="C2943862")


def small(ref, value, kind, a, b, block):
    return two(ref, value, kind, a, b, None, block)


port = [
    Part("J1", "Charging port", "Controller:USB_C", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
         {**{p: GND for p in ("A1", "A12", "B1", "B12", "S1")}, **{p: VCHG for p in ("A4", "A9", "B4", "B9")},
          "A5": "CHG_CC1", "B5": "CHG_CC2", "A6": "CHG_DP", "B6": "CHG_DP", "A7": "CHG_DM", "B7": "CHG_DM",
          "A8": None, "B8": None}, None, PLUGS, mpn="TYPE-C-31-M-12", lcsc="C165948"),
    Part("J3", "Phone plug wires", "Controller:Conn_8P", "Controller:WirePads_2x04",
         {1: VPH, 2: VPH, 3: GND, 4: GND, 5: "PH_CC1", 6: "PH_CC2", 7: "USB_DM", 8: "USB_DP"},
         None, PLUGS, mpn="PCB pads, no part"),
    Part("J4", "To right board", "Controller:Conn_5", JST % (5, 5), {**CABLE, "MP": GND},
         None, PLUGS, mpn="SM05B-SRSS-TB"),
    # Two P-channel switches back to back. Charger to phone runs through both, and VBUS_IN between them
    # also feeds the controller, so the controller runs from the charger whenever one is connected.
    pfet("Q1", "PH_GATE", VPH), pfet("Q2", "CHG_GATE", VCHG),
    nfet("Q3", "PH_ON", "PH_PULL"), nfet("Q4", "CHG_ON", "CHG_PULL"),
    tvs("D1", VPH), tvs("D2", VCHG),
    Part("U1", "LDR6023C", "Controller:LDR6023C", "Package_SO:TSSOP-16_4.4x5mm_P0.65mm",
         {1: GND, 2: "PH_ON", 3: None, 4: "LIMIT", 5: "CHG_ON", 6: None, 7: None, 8: "PD_PH1", 9: "QC_DM", 10: "QC_DP",
          11: "CHG_SENSE", 12: "PD_CHG2", 13: "PD_CHG1", 14: None, 15: "PD_LDO", 16: VPD}, None,
         CHARGE, mpn="LDR6023C", lcsc="C2919628"),
    Part("U2", "HT7550-1", "Controller:HT7533", "Package_TO_SOT_SMD:SOT-89-3", {1: GND, 2: VIN, 3: V5},
         None, CHARGE, mpn="HT7550-1", lcsc="C347189"),
]
# The charging parts follow the typical circuit in the LDR6023C data sheet. R18 caps charging at 9 V and 2 A.
port += [small(ref, value, R, a, b, SMALL) for ref, value, a, b in [
    ("R1", "100k", "PH_GATE", VIN), ("R2", "10k", "PH_GATE", "PH_PULL"),
    ("R3", "100k", "PH_ON", GND), ("R4", "100k", "CHG_GATE", VIN),
    ("R5", "10k", "CHG_GATE", "CHG_PULL"), ("R6", "100k", "CHG_ON", GND),
    ("R7", "36k", VCHG, "CHG_SENSE"), ("R8", "12k", "CHG_SENSE", GND),
    ("R9", "100", "PH_CC1", "PD_PH1"), ("R10", "1k", "PH_CC2", GND),
    ("R11", "100", "CHG_CC1", "PD_CHG1"), ("R12", "100", "CHG_CC2", "PD_CHG2"),
    ("R13", "1k", "CHG_DP", "QC_DP"), ("R14", "7k5", V5, "CHG_DP"),
    ("R15", "2k", "CHG_DP", GND), ("R16", "13k", "CHG_DM", "QC_DM"),
    ("R17", "2k", "CHG_DM", GND), ("R18", "10k", "LIMIT", GND)]]
port += [small(ref, value, C, a, b, SMALL) for ref, value, a, b in [
    ("C4", "100n", VPD, GND), ("C5", "1n", "PD_LDO", GND),
    ("C6", "220p", "PD_PH1", GND), ("C7", "220p", "PD_CHG1", GND),
    ("C8", "220p", "PD_CHG2", GND)]]
port += [
    small("C1", "2u2 50V", C8, VIN, GND, SMALL), small("C2", "10u 10V", C8, V5, GND, SMALL),
    small("C3", "10u 10V", C8, VPD, GND, SMALL),
    Part("D3", "RB521S-30", "Controller:Schottky", "Diode_SMD:D_SOD-523", {1: VPD, 2: V5}, None,
         CHARGE, mpn="RB521S-30", lcsc="C8523"),
]
# Found with a small search that shortens the connections, then checked by the router.
PLACE = {
    "J1": (-4.4, 5.3, 0, "F"), "J3": (5.9, 9, 270, "F"), "J4": (5.1, 12.5, 270, "B"), "Q1": (1.5, 19, 0, "F"),
    "Q2": (-6, 14.1, 270, "F"), "Q3": (-13.3, 15.2, 90, "B"), "Q4": (-5.4, 19, 90, "B"), "D1": (5.5, 20.5, 180, "B"),
    "D2": (-10.9, 11.1, 180, "B"), "U1": (-3.9, 12.8, 270, "B"), "U2": (-11.7, 19.4, 90, "F"), "R1": (-8.6, 17.1, 0, "B"),
    "R2": (-10.6, 16.6, 270, "B"), "R3": (-12.6, 14.7, 180, "F"), "R4": (-8.6, 19.1, 180, "B"), "R5": (-7.3, 19.3, 0, "F"),
    "R6": (-2.7, 18.2, 90, "B"), "R7": (0.4, 10.6, 0, "B"), "R8": (1.9, 11.1, 90, "F"), "R9": (2.4, 15.2, 180, "F"),
    "R10": (4.1, 7.4, 180, "B"), "R11": (-5.6, 7.4, 270, "B"), "R12": (-3.4, 8, 180, "B"), "R13": (-0.7, 11.9, 270, "F"),
    "R14": (-0.3, 14, 180, "F"), "R15": (-9.7, 13.4, 180, "B"), "R16": (-1.8, 6, 90, "B"), "R17": (0.2, 6.4, 0, "B"),
    "R18": (-7.7, 15, 270, "B"), "C4": (-7.7, 12.4, 90, "B"), "C5": (-2.3, 13.8, 90, "F"), "C6": (-0.1, 14.7, 270, "B"),
    "C7": (-5.8, 5.4, 180, "B"), "C8": (-3.7, 6, 270, "B"), "C1": (-11.1, 19.9, 270, "B"), "C2": (-13.5, 19.5, 90, "B"),
    "C3": (-11.6, 10, 180, "F"), "D3": (-10.2, 13.1, 90, "F"),
}
for part in port:
    part.at = PLACE[part.ref]
BOARDS = {"right": right, "left": left, "port": port}
GRIP = [(8.8, 35), (31, 35), (40, 27), (45.5, 12), (48, -4), (49.5, -20), (49, -33), (44, -40), (37.5, -42.6), (24, -42.6),
        (19, -37.8), (8.8, -37.5), (8.8, -28.6), (4, -28.6), (4, 31), (8.8, 31)]
OUTLINE = {"right": GRIP, "left": GRIP, "port": [(-17.4, 3), (8.6, 3), (8.6, 22), (-17.4, 22)]}
# Copper areas on the front of the port board for the charging current (net, corners).
POURS = {"port": [
    (VCHG, [(-8.2, 12.6), (-1.6, 12.6), (-1.6, 8.8), (-2.25, 8.8), (-2.25, 10.35), (-6.55, 10.35), (-6.55, 8.8),
            (-7.15, 8.8), (-7.15, 10.35), (-8.2, 10.35)]),
    (VIN, [(-7.1, 15.5), (-2.4, 15.5), (-2.4, 17.9), (0.2, 17.9), (0.2, 21.6), (-5.6, 21.6), (-5.6, 17.6), (-7.1, 17.6)]),
    (VPH, [(2.8, 16.7), (6.2, 16.7), (6.2, 9.3), (8.2, 9.3), (8.2, 21.4), (2.8, 21.4)]),
]}
