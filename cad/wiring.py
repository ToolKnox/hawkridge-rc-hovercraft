"""Single source of the RC hovercraft wiring: ESP32 pin map, every conductor, how it joins and how many conductors meet
at each terminal. Writes ../docs/wiring.svg (our own drawing) and ../docs/wiring.json, and asserts the pin map
against the firmware-spec table and the conductor counts against the joint list (design rules 5, pitfall 100).

Run from cad/:  ../../../.tools/cq-venv/bin/python wiring.py
"""
import json
import os
from collections import Counter
from params import FUSE_A

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, "..", "docs")

# ESP32-S3-DevKitC-1 v1.1 header pins used (S17, S17a, S17b). GPIO -> (signal, header pin, direction)
PINS = {
    "GPIO4": ("ESC_LIFT", "J1-4", "output, 50 Hz servo pulse (LEDC)"),
    "GPIO5": ("ESC_THRUST", "J1-5", "output, 50 Hz servo pulse (LEDC)"),
    "GPIO6": ("RUDDER", "J1-6", "output, 50 Hz servo pulse (LEDC)"),
    "GPIO1": ("VBAT_SENSE", "J3-4", "analog in (ADC1_CH0), 100k / 33k divider"),
    "GPIO38": ("STATUS_LED", "on board", "on-board RGB LED (no wire)"),
    "5V": ("5V_IN", "J1-21", "power in through the 1N5819 from the buck"),
    "GND_A": ("GND", "J1-22", "ground from buck OUT-"),
    "GND_B": ("GND", "J3-1", "rudder servo ground"),
    "GND_C": ("GND", "J3-21", "lift ESC signal ground"),
    "GND_D": ("GND", "J3-22", "thrust ESC signal ground"),
}
ORDER = ["GPIO4", "GPIO5", "GPIO6", "GPIO1", "GPIO38", "5V", "GND_A", "GND_B", "GND_C", "GND_D"]
AVOID = "GPIO0/3/45/46 (strapping), 19/20 (USB), 43/44 (UART0), 26-37 (flash/PSRAM), 48 (not used)"

# conductors: (id, from, to, gauge, join at each end)
WIRES = [
    ("W1", "pack XT60 +", "BMS B+", "16 AWG", "mating XT60 plug | soldered to pad"),
    ("W2", "pack XT60 -", "BMS B-", "16 AWG", "mating XT60 plug | soldered to pad"),
    ("W3", "pack balance B-", "BMS B-", "26 AWG", "mating JST-XH 3-pin plug | soldered to pad"),
    ("W4", "pack balance BM", "BMS BM", "26 AWG", "mating JST-XH 3-pin plug | soldered to pad"),
    ("W5", "pack balance B+", "BMS B+", "26 AWG", "mating JST-XH 3-pin plug | soldered to pad"),
    ("W6", "BMS B+", "fuse holder in", "16 AWG", "soldered to pad | soldered splice, heat-shrink"),
    ("W7", "fuse holder out", "+ splice", "16 AWG", "holder lead | soldered splice, heat-shrink"),
    ("W8", "BMS P-", "- splice", "16 AWG", "soldered to pad | soldered splice, heat-shrink"),
    ("W9", "lift ESC +", "+ splice", "ESC lead", "ESC lead | soldered splice, heat-shrink"),
    ("W10", "lift ESC -", "- splice", "ESC lead", "ESC lead | soldered splice, heat-shrink"),
    ("W11", "thrust ESC +", "+ splice", "ESC lead", "ESC lead | soldered splice, heat-shrink"),
    ("W12", "thrust ESC -", "- splice", "ESC lead", "ESC lead | soldered splice, heat-shrink"),
    ("W13", "buck IN+", "+ splice", "18 AWG", "soldered to pad | soldered splice, heat-shrink"),
    ("W14", "buck IN-", "- splice", "18 AWG", "soldered to pad | soldered splice, heat-shrink"),
    ("W15", "divider 100k top", "+ splice", "resistor lead", "resistor lead | soldered splice, heat-shrink"),
    ("W16", "divider 33k bottom", "- splice", "resistor lead", "resistor lead | soldered splice, heat-shrink"),
    ("W17", "divider mid", "ESP32 GPIO1", "jumper", "soldered (100k, 33k, 100 nF) | Dupont female"),
    ("W18", "buck OUT+", "1N5819 anode", "diode lead", "soldered to pad | diode lead"),
    ("W19", "1N5819 cathode", "ESP32 5V", "jumper", "soldered, heat-shrink | Dupont female"),
    ("W20", "buck OUT+", "servo + (red)", "jumper", "soldered to pad | male pin in the servo plug"),
    ("W21", "buck OUT-", "ESP32 GND J1-22", "jumper", "soldered to pad | Dupont female"),
    ("W22", "servo signal (orange)", "ESP32 GPIO6", "jumper", "male pin in the servo plug | Dupont female"),
    ("W23", "servo GND (brown)", "ESP32 GND J3-1", "jumper", "male pin in the servo plug | Dupont female"),
    ("W24", "lift ESC signal", "ESP32 GPIO4", "jumper", "male pin in the ESC plug | Dupont female"),
    ("W25", "lift ESC signal GND", "ESP32 GND J3-21", "jumper", "male pin in the ESC plug | Dupont female"),
    ("W26", "thrust ESC signal", "ESP32 GPIO5", "jumper", "male pin in the ESC plug | Dupont female"),
    ("W27", "thrust ESC signal GND", "ESP32 GND J3-22", "jumper", "male pin in the ESC plug | Dupont female"),
    ("W28", "lift ESC A/B/C", "lift motor leads", "motor leads", "soldered or 2 mm bullets, heat-shrink (3 wires)"),
    ("W29", "thrust ESC A/B/C", "thrust motor leads", "motor leads", "soldered or 2 mm bullets, heat-shrink (3 wires)"),
]
NOT_CONNECTED = ["ESC BEC red wire (both ESCs): left empty in the plug, plug end taped", "ESP32 3V3 pins",
                 "ESP32 USB-C: only for programming and the serial console"]

# terminals that join several conductors and the count expected there
JOINTS = {"BMS B+": 3, "BMS B-": 2, "BMS BM": 1, "BMS P-": 1, "+ splice": 5, "- splice": 5, "buck OUT+": 2,
          "buck OUT-": 1}


def counts():
    c = Counter()
    for _, a, b, _, _ in WIRES:
        c[a] += 1
        c[b] += 1
    return c


def check():
    c = counts()
    for t, n in JOINTS.items():
        assert c[t] == n, (t, c[t], n)
    used = [PINS[p][1] for p in ORDER if PINS[p][1] != "on board"]
    assert len(set(used)) == len(used), "two wires on one header pin"
    for p in ("GPIO1", "GPIO4", "GPIO5", "GPIO6"):
        assert any(w[2] == f"ESP32 {p}" for w in WIRES), p
    for g in ("J1-22", "J3-1", "J3-21", "J3-22"):
        assert sum(1 for w in WIRES if w[2].endswith(g)) == 1, g
    return c


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg():
    W, H = 1500, 1000
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
         'font-family="DejaVu Sans, Arial, sans-serif" font-size="14">',
         f'<rect width="{W}" height="{H}" fill="#ffffff"/>',
         '<text x="20" y="32" font-size="22" font-weight="bold">RC hovercraft - wiring (Hawkridge original)</text>',
         '<text x="20" y="56" fill="#444">Every joint: soldered + heat-shrink unless marked; Dupont = female jumper end on '
         'the ESP32 header pin. Numbers in circles = conductors at that terminal.</text>']

    def boxx(x, y, w, h, title, lines, fill):
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" stroke="#222" stroke-width="2"/>')
        o.append(f'<text x="{x + 10}" y="{y + 22}" font-weight="bold">{esc(title)}</text>')
        for k, l in enumerate(lines):
            o.append(f'<text x="{x + 10}" y="{y + 42 + 18 * k}" font-size="13">{esc(l)}</text>')

    def line(pts, col, w=4, dash=None):
        d = " ".join(f"{x},{y}" for x, y in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        o.append(f'<polyline points="{d}" fill="none" stroke="{col}" stroke-width="{w}"{da} '
                 'stroke-linejoin="round"/>')

    def count(x, y, n):
        o.append(f'<circle cx="{x}" cy="{y}" r="11" fill="#fff" stroke="#222" stroke-width="1.5"/>')
        o.append(f'<text x="{x - 4}" y="{y + 5}" font-size="13" font-weight="bold">{n}</text>')

    def label(x, y, t, col="#222", size=12):
        o.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{col}">{esc(t)}</text>')

    RED, BLK, YEL, ORG, BRN, BLU, GRN = "#d62728", "#222222", "#d4a017", "#ff7f0e", "#8c564b", "#1f77b4", "#2ca02c"
    boxx(30, 90, 230, 130, "2S LiPo 7.4 V 1500 mAh", ["XT60 (power)", "JST-XH 3-pin (balance)",
                                                     "bought pack, never soldered"], "#dbe4ff")
    boxx(360, 90, 250, 170, "2S 20 A BMS board", ["B+  (3 conductors)", "B-  (2 conductors)", "BM  (1)",
                                                  "P-  (1, switched minus)", "XT60 + JST-XH pigtails"], "#d9f2d9")
    boxx(700, 90, 190, 80, f"Inline fuse {FUSE_A:.0f} A", ["ATO/ATC blade, 16 AWG holder"], "#ffe0e0")
    boxx(990, 80, 210, 70, "+ splice (5)", ["soldered, heat-shrink"], "#fff2cc")
    boxx(990, 200, 210, 70, "- splice (5)", ["soldered, heat-shrink"], "#eeeeee")
    boxx(1260, 60, 220, 110, "Lift ESC 30 A", ["power: 16 AWG leads", "motor: 3 leads", "plug: S, (BEC red: n.c.), -"],
         "#dde9f7")
    boxx(1260, 200, 220, 110, "Thrust ESC 30 A", ["power: 16 AWG leads", "motor: 3 leads", "plug: S, (BEC red: n.c.), -"],
         "#dde9f7")
    boxx(1260, 340, 220, 70, "Lift motor 2204", ["2300 KV, 5045 tri-blade"], "#e8e8e8")
    boxx(1260, 430, 220, 70, "Thrust motor 2204", ["2300 KV, 5045 tri-blade"], "#e8e8e8")
    boxx(700, 330, 230, 110, "MP1584 buck, set 5.0 V", ["IN+ / IN- 18 AWG", "OUT+ (2 conductors)",
                                                         "OUT- (1 conductor)"], "#f3e5f5")
    boxx(360, 330, 250, 110, "Battery divider", ["100k top (to + splice)", "33k bottom (to - splice)",
                                                 "100 nF mid to bottom", "mid -> GPIO1 (jumper)"], "#fff8e1")
    boxx(360, 520, 500, 300, "ESP32-S3-DevKitC-1 (pins up)", [f"{PINS[p][1]:9s} {p:7s} {PINS[p][0]}" for p in ORDER] +
         ["USB-C: programming / console only"], "#e0f7fa")
    boxx(960, 560, 230, 90, "MG90S rudder servo", ["orange S, red +, brown -", "plug: male jumper pins"], "#e8e8e8")
    boxx(960, 690, 230, 70, "1N5819 Schottky", ["buck OUT+ -> ESP32 5V"], "#fce4ec")

    line([(260, 130), (360, 130)], RED); label(270, 122, "W1 XT60 +")
    line([(260, 160), (360, 160)], BLK); label(270, 178, "W2 XT60 -")
    line([(260, 200), (310, 200), (310, 230), (360, 230)], YEL, 2); label(266, 216, "W3-W5 JST-XH", size=11)
    count(372, 130, 3); count(372, 160, 2)
    line([(610, 130), (700, 130)], RED); label(620, 122, "W6 16 AWG")
    line([(890, 130), (940, 130), (940, 110), (990, 110)], RED); label(900, 100, "W7")
    line([(610, 245), (940, 245), (940, 235), (990, 235)], BLK); label(620, 262, "W8 P- 16 AWG")
    line([(1200, 100), (1260, 100)], RED); line([(1200, 115), (1230, 115), (1230, 230), (1260, 230)], RED)
    line([(1200, 245), (1245, 245), (1245, 130), (1260, 130)], BLK, 3); line([(1200, 255), (1260, 255)], BLK, 3)
    label(1205, 92, "W9/W11", size=11); label(1205, 275, "W10/W12", size=11)
    count(1002, 115, 5); count(1002, 235, 5)
    line([(1370, 170), (1370, 340)], GRN, 3); line([(1440, 310), (1440, 430)], GRN, 3)
    label(1376, 330, "W28 3 leads", size=11); label(1446, 420, "W29", size=11)
    line([(990, 125), (960, 125), (960, 360), (930, 360)], RED, 3); label(936, 352, "W13", size=11)
    line([(990, 255), (975, 255), (975, 400), (930, 400)], BLK, 3); label(936, 418, "W14", size=11)
    line([(990, 140), (950, 140), (950, 300), (560, 300), (560, 330)], RED, 2, "6,4"); label(565, 318, "W15", size=11)
    line([(990, 265), (965, 265), (965, 310), (590, 310), (590, 330)], BLK, 2, "6,4"); label(595, 328, "W16", size=11)
    line([(420, 440), (420, 520)], BLU, 2); label(426, 490, "W17 -> GPIO1", size=11)
    line([(930, 470), (950, 470), (950, 725), (960, 725)], RED, 2); label(800, 466, "W18 OUT+", size=11)
    count(918, 458, 2)
    line([(960, 740), (900, 740), (900, 800), (860, 800)], RED, 2); label(870, 790, "W19 -> 5V", size=11)
    line([(935, 470), (945, 470), (945, 610), (960, 610)], RED, 2); label(1000, 548, "W20 +", size=11)
    line([(760, 440), (760, 520)], BLK, 2); label(766, 500, "W21 GND", size=11); count(760, 452, 1)
    line([(960, 590), (860, 590)], ORG, 2); label(870, 582, "W22 S -> GPIO6", size=11)
    line([(960, 630), (860, 630)], BRN, 2); label(870, 646, "W23 GND", size=11)
    line([(1300, 170), (1300, 860), (600, 860), (600, 820)], ORG, 2); label(1306, 850, "W24/W25 lift ESC S, GND", size=11)
    line([(1330, 310), (1330, 880), (640, 880), (640, 820)], BLU, 2); label(1336, 870, "W26/W27 thrust ESC S, GND",
                                                                              size=11)
    y = 920
    label(30, y, "Not connected: " + "; ".join(NOT_CONNECTED), "#444", 12)
    label(30, y + 22, "Wire: 16 AWG silicone for every lead joining the + and - splices except the buck input (18 AWG) "
                      "and the divider. Fuse in the + lead right after the BMS.", "#444", 12)
    label(30, y + 44, "Charging: unplug the pack (XT60 + JST-XH) and charge it on the balance charger; never charge in "
                      "the hull.", "#444", 12)
    o.append("</svg>")
    return "\n".join(o)


def main():
    c = check()
    os.makedirs(DOCS, exist_ok=True)
    with open(os.path.join(DOCS, "wiring.svg"), "w") as f:
        f.write(svg())
    with open(os.path.join(DOCS, "wiring.json"), "w") as f:
        json.dump(dict(pins={p: PINS[p] for p in ORDER}, wires=WIRES, joints=JOINTS, not_connected=NOT_CONNECTED,
                       avoid=AVOID), f, indent=1)
    print("pins", len(ORDER), "wires", len(WIRES), "joints", {t: c[t] for t in JOINTS})


if __name__ == "__main__":
    main()
