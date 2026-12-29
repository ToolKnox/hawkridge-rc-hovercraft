"""Bought parts as simple stand-ins from datasheet dimensions (docs/sources.md). Values marked ASSUMED in params.py.

Motor local frame: base (mounting face) at z = 0, shaft on the z axis, bell up.
Servo local frame (MG90S, same as the O9 tic-tac-toe-robot stand-in): case bottom at z = 0, output shaft on the z axis,
the case runs from the shaft towards -x (shaft centre SERVO_SHAFT_END from the case's +x end), ears along x.
Horn local frame: same axis, the single arm points along +x.
ESP32 local frame: PCB bottom at z = 0, x 0..ESP_L, USB-C receptacles at the +x end.
"""
import cadquery as cq
from params import *
from geom import box, zcyl

CASE_X0 = SERVO_SHAFT_END - SERVO_B          # -17.0
CASE_X1 = SERVO_SHAFT_END                    # 5.8
CASE_XC = (CASE_X0 + CASE_X1) / 2            # -5.6
EAR_X = (CASE_XC - SERVO_EAR_HOLES / 2, CASE_XC + SERVO_EAR_HOLES / 2)   # -19.35, 8.15
EAR_OVER = (SERVO_E - SERVO_B) / 2           # 4.65


def motor():
    """EMAX MT2204 2300KV (S1): bell 27.9 x 29.7, bottom boss/shaft end 8 x 2.5 below the base, M5 shaft 12 above."""
    s = zcyl(0, 0, 0, MOTOR_H, MOTOR_D)
    s = s.union(zcyl(0, 0, -MOTOR_BOSS[1], 0.01, MOTOR_BOSS[0]))
    s = s.union(zcyl(0, 0, MOTOR_H - 0.01, MOTOR_H + MOTOR_SHAFT[1], MOTOR_SHAFT[0]))
    return s


def prop_envelope(d=None):
    """Turning prop as a shape-invariant envelope: disc of the prop diameter over the hub height, plus the nut."""
    d = PROP_D if d is None else d
    z0 = MOTOR_H
    s = zcyl(0, 0, z0, z0 + PROP_HUB_H, d)
    s = s.union(zcyl(0, 0, z0 + PROP_HUB_H - 0.01, z0 + PROP_HUB_H + PROP_NUT_H, PROP_NUT_D))
    return s


def servo_body():
    d = SERVO_D / 2
    s = box(CASE_X0, CASE_X1, -d, d, 0, SERVO_CASE_H)
    s = s.union(box(CASE_X0, CASE_X1, -d, d, SERVO_CASE_H - 0.01, SERVO_C))
    ears = box(CASE_X0 - EAR_OVER, CASE_X1 + EAR_OVER, -d, d, SERVO_F, SERVO_F + SERVO_EAR_T)
    for x in EAR_X:
        ears = ears.cut(zcyl(x, 0, SERVO_F - 1, SERVO_F + SERVO_EAR_T + 1, SERVO_EAR_HOLE_D))
    s = s.union(ears)
    s = s.union(zcyl(0, 0, SERVO_C - 0.01, SERVO_A, SERVO_SPLINE_D))
    return s


def horn():
    z1 = SERVO_HORN_TOP
    z0 = z1 - HORN_T
    hub = zcyl(0, 0, HORN_HUB_Z0, z1, HORN_HUB_D)
    tip_r = HORN_TIP_W / 2
    arm = (cq.Workplane("XY").polyline([(0, -HORN_HUB_D / 2), (HORN_L - tip_r, -tip_r), (HORN_L - tip_r, tip_r),
                                        (0, HORN_HUB_D / 2)]).close().extrude(HORN_T).translate((0, 0, z0)))
    arm = arm.union(zcyl(HORN_L - tip_r, 0, z0, z1, HORN_TIP_W))
    s = hub.union(arm)
    for r in HORN_SCREW_R:
        s = s.cut(zcyl(r, 0, z0 - 1, z1 + 1, HORN_HOLE_D))
    s = s.cut(zcyl(0, 0, HORN_HUB_Z0 - 1, z1 + 1, SERVO_SPLINE_D))
    return s


def m2_self_tapper(length):
    """Pan-head M2 self-tapping screw, axis +z, under-head face at z = 0, shank towards -z."""
    return zcyl(0, 0, 0, M2_HEAD_H, M2_HEAD_D).union(zcyl(0, 0, -length, 0.01, M2_SCREW_D))


def m3_shcs(length):
    """ISO 4762 M3, under-head face at z = 0, head up (+z), shank down."""
    return zcyl(0, 0, 0, M3_HEAD_H, M3_HEAD_D).union(zcyl(0, 0, -length, 0.01, 3.0))


def m3_button(length):
    """ISO 7380 M3 button head, under-head face at z = 0, head up (+z), shank down."""
    return zcyl(0, 0, 0, M3_BH_H, M3_BH_D).union(zcyl(0, 0, -length, 0.01, 3.0))


def insert_m3():
    """Heat-set insert stand-in, axis z, from z = 0 up to INSERT_L (entry face at z = 0)."""
    return zcyl(0, 0, 0, INSERT_L, INSERT_OD).cut(zcyl(0, 0, -1, INSERT_L + 1, 3.0))


def nut_m3():
    """ISO 4032 M3 hex nut, axis z, z 0..M3_NUT_H."""
    return (cq.Workplane("XY").polygon(6, M3_NUT_AF / 0.8660254).extrude(M3_NUT_H)
            .cut(zcyl(0, 0, -1, M3_NUT_H + 1, 3.0)))


def esp32():
    """ESP32-S3-DevKitC-1 v1.1 stand-in (S17; O9/O10 stand-in): PCB, module (ASSUMED 18 x 25.5 x 3.1 at the antenna
    end), headers pins up, pin tails below, USB-C receptacles at the +x end (ASSUMED 9 x 7.4 x 3.2)."""
    w = ESP_W / 2
    s = box(0, ESP_L, -w, w, 0, ESP_PCB_T)
    s = s.union(box(0.5, 18.5, -12.75, 12.75, ESP_PCB_T, ESP_PCB_T + 3.1))
    for sy in (1, -1):
        yc = sy * (w - ESP_PIN_IN)
        x0 = ESP_L - 8.0 - 21 * 2.54 - 1.27
        s = s.union(box(x0, ESP_L - 8.0 + 1.27, yc - 1.27, yc + 1.27, ESP_PCB_T, ESP_PCB_T + 2.5))
        s = s.union(box(x0, ESP_L - 8.0 + 1.27, yc - 0.32, yc + 0.32, ESP_PCB_T + 2.5, ESP_PCB_T + 8.5))
        s = s.union(box(x0, ESP_L - 8.0 + 1.27, yc - 0.32, yc + 0.32, -ESP_TAIL, 0.01))
    for yc in USB_YS:
        s = s.union(box(ESP_L - 7.4, ESP_L + 1.0, yc - 4.5, yc + 4.5, ESP_PCB_T, ESP_PCB_T + 3.2))
    return s


USB_YS = (-6.0, 6.0)      # the two USB-C receptacles (ASSUMED positions)


def usb_plug_path(yc):
    """USB-C plug body from the receptacle face outwards along +x (local esp32 frame)."""
    w, h, L = USB_PLUG
    zc = ESP_PCB_T + 1.6
    return box(ESP_L + 1.0, ESP_L + 1.0 + L, yc - w / 2, yc + w / 2, zc - h / 2, zc + h / 2)


def block(dims):
    """Generic bought module envelope centred in x/y, bottom at z = 0."""
    x, y, z = dims
    return box(-x / 2, x / 2, -y / 2, y / 2, 0, z)
