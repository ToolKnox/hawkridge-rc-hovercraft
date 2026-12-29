"""RC hovercraft assembly: every printed and bought part placed in the assembly frame (params.py docstring), the
screw list for the hole-alignment check, declared overlaps, keep-outs and the tool-access list per guide step.

parts(rud=0.0, step=None) -> list of dict(name, shape (Workplane), colour, kind 'printed'|'bought', mass_key)
"""
import fnmatch
import math
import cadquery as cq
from params import *
import params as P
import bought as B
import parts as PT
from geom import box, zcyl

GREY = (0.55, 0.57, 0.60)
HULL_C = (0.93, 0.47, 0.12)
DUCT_C = (0.20, 0.22, 0.25)
GRILLE_C = (0.85, 0.86, 0.88)
RUDDER_C = (0.93, 0.47, 0.12)
METAL = (0.70, 0.71, 0.73)
DARK = (0.12, 0.12, 0.13)
PCB = (0.10, 0.35, 0.20)
BATT_C = (0.20, 0.30, 0.65)
ESC_C = (0.15, 0.40, 0.75)
PROP_C = (0.95, 0.95, 0.95)
SKIRT_C = (0.18, 0.18, 0.20)

DUCT_Z0 = FLOOR_T + PAD_T


# ---------------------------------------------------------------- frames
def lift_tf(s):
    return s.translate((LIFT_X, 0, DUCT_Z0))


def thrust_tf(s):
    return s.rotate((0, 0, 0), (1, 1, 1), 120).translate((THRUST_X0, 0, THRUST_ZC))


def lift_pt(p):
    return (LIFT_X + p[0], p[1], DUCT_Z0 + p[2])


def thrust_pt(p):
    return (THRUST_X0 + p[2], p[0], THRUST_ZC + p[1])


def thrust_d(d):
    return (d[2], d[0], d[1])


def flip(s):
    """Rotate 180 deg about x (head down, shank up)."""
    return s.rotate((0, 0, 0), (1, 0, 0), 180)


def rud_rot(s, deg):
    return s.rotate((0, 0, 0), (0, 0, 1), deg).translate((RUD_X, 0, 0))


def rud_pt(r_aft, deg, z):
    a = math.radians(180.0 + deg)
    return (RUD_X + r_aft * math.cos(a), r_aft * math.sin(a), z)


def esp_tf(s):
    return s.rotate((0, 0, 0), (0, 0, 1), 180).translate((PT.esp_x0(), ESP_Y, esp_z()))


def esp_z():
    return FLOOR_T + ESP_RIB[1] + 1.0          # 1 mm double-sided foam tape on the rib


def servo_ear_y():
    return PT.servo_ear_y()


# ---------------------------------------------------------------- parts
def parts(rud=0.0, prop_d=None):
    out = []

    def add(name, shape, colour, kind="bought", mass=None):
        out.append(dict(name=name, shape=shape, colour=colour, kind=kind, mass=mass))

    add("hull_front", PT.hull_half(True), HULL_C, "printed")
    add("hull_rear", PT.hull_half(False), HULL_C, "printed")
    add("lift_duct", lift_tf(PT.duct("lift")), DUCT_C, "printed")
    add("thrust_duct", thrust_tf(PT.duct("thrust")), DUCT_C, "printed")
    g = PT.grille().translate((0, 0, DUCT_L))
    add("grille_lift", lift_tf(g), GRILLE_C, "printed")
    add("grille_thrust", thrust_tf(g), GRILLE_C, "printed")
    add("rudder", rud_rot(PT.rudder(), rud), RUDDER_C, "printed")
    sd = SKIRT_DISC[1]
    add("skirt_disc", PT.skirt_disc().translate((SKIRT_PIN[0], SKIRT_PIN[1], -0.2 - sd)), DUCT_C, "printed")

    # motors, props, motor screws
    for tag, tf in (("lift", lift_tf), ("thrust", thrust_tf)):
        add(f"motor_{tag}", tf(B.motor().translate((0, 0, HUB_T))), DARK, mass="motor")
        add(f"prop_{tag}", tf(B.prop_envelope(prop_d).translate((0, 0, HUB_T))), PROP_C, mass="prop")
        for k, (x, y) in enumerate(MOTOR_HOLES):
            s = flip(B.m3_shcs(MOTOR_SCREW_L)).translate((x, y, M3_CBORE_DEPTH))
            add(f"scr_motor_{tag}_{k}", tf(s), METAL, mass="m3_screw")
        for k, a in enumerate(LUG_ANGLES):
            x, y = PT.polar(LUG_R, a)
            add(f"ins_grille_{tag}_{k}", tf(flip(B.insert_m3()).translate((x, y, DUCT_L))), METAL, mass="insert")
            add(f"scr_grille_{tag}_{k}", tf(B.m3_button(6.0).translate((x, y, DUCT_L + GRILLE_T))), METAL,
                mass="m3_screw")
    # duct feet
    for k, a in enumerate(EAR_ANGLES):
        x, y = PT.ear_xy(a)
        add(f"ins_ear_{k}", B.insert_m3().translate((x + DUCT_EAR_DX, y, DUCT_Z0 + EAR_Z0)), METAL, mass="insert")
        add(f"scr_ear_{k}", flip(B.m3_button(8.0)).translate((x, y, 0)), METAL, mass="m3_screw")
    for k, (x, y) in enumerate(PT.rail_screw_xy()):
        add(f"ins_rail_{k}", B.insert_m3().translate((x, y, DUCT_Z0)), METAL, mass="insert")
        add(f"scr_rail_{k}", flip(B.m3_button(8.0)).translate((x, y, 0)), METAL, mass="m3_screw")
    # seam bolts and nuts
    for k, y in enumerate(JOINT_Y):
        bolt = B.m3_shcs(10.0).rotate((0, 0, 0), (0, 1, 0), -90).translate((SEAM_X - FLANGE_T, y, JOINT_Z))
        nut = B.nut_m3().rotate((0, 0, 0), (0, 1, 0), 90).translate((SEAM_X + FLANGE_T, y, JOINT_Z))
        add(f"bolt_joint_{k}", bolt, METAL, mass="m3_screw")
        add(f"nut_joint_{k}", nut, METAL, mass="m3_nut")
    # servo, horn, rudder screws
    add("servo", B.servo_body().rotate((0, 0, 0), (0, 0, 1), -90).translate((RUD_X, 0, SERVO_Z0)), DARK,
        mass="servo")
    add("horn", rud_rot(B.horn().rotate((0, 0, 0), (0, 0, 1), 180).translate((0, 0, SERVO_Z0)), rud), (0.95, 0.95, 0.95))
    for k, y in enumerate(servo_ear_y()):
        add(f"scr_servo_{k}", B.m2_self_tapper(8.0).translate((RUD_X, y, SERVO_Z0 + SERVO_F + SERVO_EAR_T)), METAL,
            mass="m2_screw")
    zh = SERVO_Z0 + SERVO_HORN_TOP - HORN_T
    for k, r in enumerate(HORN_SCREW_R):
        s = flip(B.m2_self_tapper(6.0)).translate((-r, 0, zh))
        add(f"scr_horn_{k}", rud_rot(s, rud), METAL, mass="m2_screw")
    add("scr_spline", rud_rot(B.m2_self_tapper(4.0).translate((0, 0, SERVO_Z0 + SERVO_HORN_TOP)), rud), METAL,
        mass="m2_screw")
    # skirt pin
    px, py = SKIRT_PIN
    add("scr_skirt", flip(B.m3_shcs(10.0)).translate((px, py, -0.2 - sd)), METAL, mass="m3_screw")
    add("ins_skirt", flip(B.insert_m3()).translate((px, py, SKIRT_BOSS[1])), METAL, mass="insert")
    # electronics
    add("esp32", esp_tf(B.esp32()), PCB, mass="esp32")
    add("battery", B.block(BATT).translate((BATT_X, 0, FLOOR_T + BATT_RIB_H - BATT_DROP)), BATT_C, mass="battery")
    add("bms", B.block(BMS).translate((BMS_XY[0], BMS_XY[1], FLOOR_T)), PCB, mass="bms")
    add("buck", B.block(BUCK).translate((BUCK_XY[0], BUCK_XY[1], FLOOR_T)), PCB, mass="buck")
    add("fuse", B.block(FUSE).translate((FUSE_XY[0], FUSE_XY[1], FLOOR_T)), (0.85, 0.15, 0.12), mass="fuse")
    add("esc_lift", B.block(ESC).translate((ESC_L_XY[0], ESC_L_XY[1], FLOOR_T)), ESC_C,
        mass="esc")
    add("esc_thrust", B.block(ESC).translate((ESC_T_XY[0], ESC_T_XY[1], FLOOR_T)), ESC_C, mass="esc")
    return out


ROTATING = ("rudder", "horn", "scr_horn_*", "scr_spline")


def rot_parts(rud):
    """Only the rudder group at angle rud (fast path for the travel sweep)."""
    out = {"rudder": rud_rot(PT.rudder(), rud),
           "horn": rud_rot(B.horn().rotate((0, 0, 0), (0, 0, 1), 180).translate((0, 0, SERVO_Z0)), rud),
           "scr_spline": rud_rot(B.m2_self_tapper(4.0).translate((0, 0, SERVO_Z0 + SERVO_HORN_TOP)), rud)}
    zh = SERVO_Z0 + SERVO_HORN_TOP - HORN_T
    for k, r in enumerate(HORN_SCREW_R):
        out[f"scr_horn_{k}"] = rud_rot(flip(B.m2_self_tapper(6.0)).translate((-r, 0, zh)), rud)
    return out


def skirt():
    """Inflated skirt, render only (fabric): hull outline grown by SKIRT_BULGE, SKIRT_DEPTH deep, rounded."""
    s = PT.hull_outline(-SKIRT_DEPTH, -0.3, inset=-SKIRT_BULGE)
    try:
        s = s.edges("|Z").fillet(20.0).faces("<Z").edges().fillet(SKIRT_DEPTH * 0.45)
    except Exception:
        pass
    return s


# ---------------------------------------------------------------- declared overlaps
DECLARED = [
    ("ins_*", "lift_duct", "heat-set insert melted into its pilot"),
    ("ins_*", "thrust_duct", "heat-set insert melted into its pilot"),
    ("ins_*", "hull_front", "heat-set insert melted into its pilot"),
    ("scr_*", "ins_*", "screw thread in the insert"),
    ("scr_motor_lift_*", "motor_lift", "screw thread in the motor base"),
    ("scr_motor_thrust_*", "motor_thrust", "screw thread in the motor base"),
    ("motor_lift", "prop_lift", "prop on the motor shaft (envelope)"),
    ("motor_thrust", "prop_thrust", "prop on the motor shaft (envelope)"),
    ("scr_servo_*", "hull_rear", "M2 self-tapper cuts its thread in the 1.7 pilot"),
    ("scr_servo_*", "servo", "screw through the servo ear hole"),
    ("scr_horn_*", "rudder", "M2 self-tapper cuts its thread in the 1.7 pilot"),
    ("scr_horn_*", "horn", "self-tapper through the 1 mm horn hole"),
    ("scr_spline", "servo", "spline screw in the servo output shaft"),
    ("scr_spline", "horn", "spline screw through the horn hub"),
    ("horn", "servo", "horn on the spline"),
    ("bolt_joint_*", "nut_joint_*", "bolt thread in the nut"),
]


def declared(a, b):
    for pa, pb, why in DECLARED:
        if (fnmatch.fnmatch(a, pa) and fnmatch.fnmatch(b, pb)) or (fnmatch.fnmatch(b, pa) and fnmatch.fnmatch(a, pb)):
            return why
    return None


# ---------------------------------------------------------------- screws for the hole-alignment check
def screws():
    out = []
    for k, y in enumerate(JOINT_Y):
        out.append(dict(name=f"bolt_joint_{k}", p=(SEAM_X, y, JOINT_Z), d=(1, 0, 0),
                        holes=[("hull_front", M3_CLEAR), ("hull_rear", M3_CLEAR)]))
    for k, a in enumerate(EAR_ANGLES):
        x, y = PT.ear_xy(a)
        out.append(dict(name=f"scr_ear_{k}", p=(x, y, 0.0), d=(0, 0, 1),
                        holes=[("hull_front", M3_CLEAR), ("lift_duct", M3_INSERT_HOLE)]))
    for k, (x, y) in enumerate(PT.rail_screw_xy()):
        out.append(dict(name=f"scr_rail_{k}", p=(x, y, 0.0), d=(0, 0, 1),
                        holes=[("hull_rear", M3_CLEAR), ("thrust_duct", M3_INSERT_HOLE)]))
    for tag, ptf, dtf in (("lift", lift_pt, lambda d: d), ("thrust", thrust_pt, thrust_d)):
        for k, (x, y) in enumerate(MOTOR_HOLES):
            out.append(dict(name=f"scr_motor_{tag}_{k}", p=ptf((x, y, 0.0)), d=dtf((0, 0, 1)),
                            holes=[(f"{tag}_duct", M3_CLEAR), (f"{tag}_duct", M3_CBORE_D)]))
        for k, a in enumerate(LUG_ANGLES):
            x, y = PT.polar(LUG_R, a)
            out.append(dict(name=f"scr_grille_{tag}_{k}", p=ptf((x, y, 0.0)), d=dtf((0, 0, 1)),
                            holes=[(f"grille_{tag}", M3_CLEAR), (f"{tag}_duct", M3_INSERT_HOLE)]))
    for k, y in enumerate(servo_ear_y()):
        out.append(dict(name=f"scr_servo_{k}", p=(RUD_X, y, 0.0), d=(0, 0, 1), holes=[("hull_rear", M2_PILOT)]))
    for k, r in enumerate(HORN_SCREW_R):
        out.append(dict(name=f"scr_horn_{k}", p=(RUD_X - r, 0.0, 0.0), d=(0, 0, 1), holes=[("rudder", M2_PILOT)]))
    out.append(dict(name="scr_spline", p=(RUD_X, 0.0, 0.0), d=(0, 0, 1), holes=[("rudder", ACCESS_D)]))
    out.append(dict(name="scr_skirt", p=(SKIRT_PIN[0], SKIRT_PIN[1], 0.0), d=(0, 0, 1),
                    holes=[("skirt_disc", M3_CLEAR), ("hull_front", M3_CLEAR), ("hull_front", M3_INSERT_HOLE)]))
    return out


# ---------------------------------------------------------------- keep-outs (port access and plug room)
def keepouts():
    out = []
    for k, yc in enumerate(B.USB_YS):
        out.append((f"usb_plug_{k}", esp_tf(B.usb_plug_path(yc)), ("esp32",)))
    w = ESP_W / 2
    for sy in (1, -1):
        yc = sy * (w - ESP_PIN_IN)
        x0 = ESP_L - 8.0 - 21 * 2.54 - 1.27
        d = box(x0, ESP_L - 8.0 + 1.27, yc - 1.4, yc + 1.4, ESP_PCB_T + 2.5, ESP_PCB_T + 2.5 + 16.0)
        out.append((f"dupont_{'a' if sy > 0 else 'b'}", esp_tf(d), ("esp32",)))
    return out


# ---------------------------------------------------------------- tool access per guide step
STEP_PARTS = {
    "2 join the hull halves": ("hull_front", "hull_rear", "bolt_joint_*", "nut_joint_*"),
    "3 motors onto the ducts": ("lift_duct", "thrust_duct", "motor_*", "scr_motor_*"),
    "4 ducts onto the hull": ("hull_*", "*_duct", "motor_*", "scr_motor_*", "bolt_joint_*", "nut_joint_*",
                              "ins_ear_*", "ins_rail_*", "scr_ear_*", "scr_rail_*", "ins_grille_*"),
    "5 servo into its posts": ("hull_*", "*_duct", "motor_*", "scr_motor_*", "bolt_joint_*", "nut_joint_*", "ins_*",
                               "scr_ear_*", "scr_rail_*", "servo", "scr_servo_*"),
    "6 electronics": ("hull_*", "*_duct", "motor_*", "scr_*", "bolt_*", "nut_*", "ins_*", "servo", "esp32",
                      "battery", "bms", "buck", "fuse", "esc_*"),
    "8a horn onto the rudder (in hand)": ("rudder", "horn", "scr_horn_*"),
    "8b rudder onto the servo": ("*",),
    "10 skirt centre pin": ("*",),
    "12 props and grilles": ("*",),
}


def tools():
    """(screw, step, tip point at the head, direction away from the work, shaft radius)."""
    out = []
    order_step = "6 electronics" if P.TOOL_ORDER == "late" else "2 join the hull halves"
    for k, y in enumerate(JOINT_Y):
        out.append((f"bolt_joint_{k}", order_step, (SEAM_X - FLANGE_T - M3_HEAD_H, y, JOINT_Z), (-1, 0, 0), 1.5))
    for k, a in enumerate(EAR_ANGLES):
        x, y = PT.ear_xy(a)
        out.append((f"scr_ear_{k}", "4 ducts onto the hull", (x, y, -M3_BH_H), (0, 0, -1), 1.5))
    for k, (x, y) in enumerate(PT.rail_screw_xy()):
        out.append((f"scr_rail_{k}", "4 ducts onto the hull", (x, y, -M3_BH_H), (0, 0, -1), 1.5))
    for tag, ptf, dtf in (("lift", lift_pt, lambda d: d), ("thrust", thrust_pt, thrust_d)):
        for k, (x, y) in enumerate(MOTOR_HOLES):
            out.append((f"scr_motor_{tag}_{k}", "3 motors onto the ducts", ptf((x, y, M3_CBORE_DEPTH - M3_HEAD_H)),
                        dtf((0, 0, -1)), 1.5))
        for k, a in enumerate(LUG_ANGLES):
            x, y = PT.polar(LUG_R, a)
            out.append((f"scr_grille_{tag}_{k}", "12 props and grilles", ptf((x, y, DUCT_L + GRILLE_T + M3_BH_H)),
                        dtf((0, 0, 1)), 1.5))
    for k, y in enumerate(servo_ear_y()):
        out.append((f"scr_servo_{k}", "5 servo into its posts", (RUD_X, y, SERVO_Z0 + SERVO_F + SERVO_EAR_T + M2_HEAD_H),
                    (0, 0, 1), 1.5))
    zh = SERVO_Z0 + SERVO_HORN_TOP - HORN_T
    for k, r in enumerate(HORN_SCREW_R):
        out.append((f"scr_horn_{k}", "8a horn onto the rudder (in hand)", (RUD_X - r, 0, zh - M2_HEAD_H), (0, 0, -1), 1.5))
    out.append(("scr_spline", "8b rudder onto the servo", (RUD_X, 0, SERVO_Z0 + SERVO_HORN_TOP + M2_HEAD_H), (0, 0, 1), 1.5))
    out.append(("scr_skirt", "10 skirt centre pin", (SKIRT_PIN[0], SKIRT_PIN[1], -0.2 - SKIRT_DISC[1] - M3_HEAD_H),
                (0, 0, -1), 1.5))
    return out


def present(step, names):
    pats = STEP_PARTS[step]
    return [n for n in names if any(fnmatch.fnmatch(n, p) for p in pats)]
