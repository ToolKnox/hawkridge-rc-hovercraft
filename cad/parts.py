"""Printed parts of the RC hovercraft (our own design). Each function returns a Workplane.

Hull halves are built in the assembly frame (their print pose is the same: floor down, z = 0 on the bed).
Ducts and grilles are built in the duct local frame (z = duct axis, bed end = outlet at z = 0), which is also their
print pose. The rudder is built in its own frame (shaft axis = z axis, absolute z, chord towards -x) and prints foot
down. The skirt disc prints flat.
"""
import math
import cadquery as cq
from params import *
from geom import box, zcyl, ycyl, plate_outline


# ---------------------------------------------------------------- helpers
def annulus(r0, r1, z0, z1, x=0.0, y=0.0):
    return zcyl(x, y, z0, z1, 2 * r1).cut(zcyl(x, y, z0 - 1, z1 + 1, 2 * r0))


def radial_bar(a_deg, r0, r1, w, z0, z1):
    """Bar from radius r0 to r1 at angle a (deg), width w, about the local z axis."""
    b = box(r0, r1, -w / 2, w / 2, z0, z1)
    return b.rotate((0, 0, 0), (0, 0, 1), a_deg)


def polar(r, a_deg):
    a = math.radians(a_deg)
    return r * math.cos(a), r * math.sin(a)


def hull_outline(z0, z1, inset=0.0):
    c = HULL_CH - inset * (2 - math.sqrt(2))
    return plate_outline(HULL_X0 + inset, HULL_X1 - inset, -HULL_W / 2 + inset, HULL_W / 2 - inset, c, z0, z1)


# ---------------------------------------------------------------- hull halves
def ear_xy(a):
    x, y = polar(EAR_R, a)
    return LIFT_X + x, y


def rail_screw_xy():
    return [(THRUST_X0 + z, s * (RAIL_Y[0] + RAIL_Y[1]) / 2) for z in RAIL_INSERT_Z for s in (1, -1)]


def servo_ear_y():
    """Assembly y of the two servo ear holes (servo local -x -> assembly +y)."""
    import bought
    return tuple(-x for x in bought.EAR_X)


def esp_x0():
    return ESP_USB_X + ESP_L      # antenna end of the PCB


def hull_half(front):
    shell = hull_outline(0, WALL_H).cut(hull_outline(FLOOR_T, WALL_H + 1, inset=WALL_T))
    sx = SEAM_X
    if front:
        keep = box(sx, HULL_X1 + 1, -HULL_W, HULL_W, -1, WALL_H + 1)
        flange = box(sx, sx + FLANGE_T, -HULL_W / 2, HULL_W / 2, 0, WALL_H)
    else:
        keep = box(HULL_X0 - 1, sx, -HULL_W, HULL_W, -1, WALL_H + 1)
        flange = box(sx - FLANGE_T, sx, -HULL_W / 2, HULL_W / 2, 0, WALL_H)
    s = shell.intersect(keep).union(flange.intersect(hull_outline(0, WALL_H)))
    fx0, fx1 = (sx - 1, sx + FLANGE_T + 1) if front else (sx - FLANGE_T - 1, sx + 1)
    for y in JOINT_Y:
        s = s.cut(cq.Workplane("YZ").circle(M3_CLEAR / 2).extrude(fx1 - fx0).translate((fx0, y, JOINT_Z)))
    for y in NOTCH_Y:
        s = s.cut(box(fx0, fx1, y - NOTCH_W / 2, y + NOTCH_W / 2, WALL_H - NOTCH_D, WALL_H + 1))
    if front:
        pad = annulus(LIFT_PAD_R[0], LIFT_PAD_R[1], FLOOR_T - 0.5, FLOOR_T + PAD_T, LIFT_X, 0)
        for a in EAR_ANGLES:
            x, y = ear_xy(a)
            pad = pad.union(zcyl(x, y, FLOOR_T - 0.5, FLOOR_T + PAD_T, EAR_PAD_D))
        s = s.union(pad)
        s = s.cut(zcyl(LIFT_X, 0, -1, FLOOR_T + PAD_T + 1, DUCT_ID))
        for a in EAR_ANGLES:
            x, y = ear_xy(a)
            s = s.cut(zcyl(x, y, -1, FLOOR_T + PAD_T + 1, M3_CLEAR))
        # battery ribs and stop posts (bow bay)
        bx0, bx1 = BATT_X - BATT[0] / 2, BATT_X + BATT[0] / 2
        for sgn in (1, -1):
            y0, y1 = sorted((sgn * BATT_RIB_Y[0], sgn * BATT_RIB_Y[1]))
            s = s.union(box(bx0 + 2, bx1 - 2, y0, y1, FLOOR_T - 0.5, FLOOR_T + BATT_RIB_H))
            y0, y1 = sorted((sgn * STOP_Y[0], sgn * STOP_Y[1]))
            s = s.union(box(bx0 - LOOSE_CLR - 2.0, bx0 - LOOSE_CLR, y0, y1, FLOOR_T - 0.5, FLOOR_T + STOP_H))
            s = s.union(box(bx1 + LOOSE_CLR, bx1 + LOOSE_CLR + 2.0, y0, y1, FLOOR_T - 0.5, FLOOR_T + STOP_H))
        # ESP32 pedestals at both PCB ends, between the pin rows (foam tape on top)
        ex0, ex1 = ESP_USB_X, esp_x0()
        for a, b in ((ex0 + 3.0, ex0 + 3.0 + ESP_PED_L), (ex1 - 3.0 - ESP_PED_L, ex1 - 3.0)):
            s = s.union(box(a, b, ESP_Y - ESP_RIB[0] / 2, ESP_Y + ESP_RIB[0] / 2, FLOOR_T - 0.5, FLOOR_T + ESP_RIB[1]))
        # skirt centre pin boss (aft edge of the lift-duct hole): insert from the top, screw from below
        px, py = SKIRT_PIN
        s = s.union(zcyl(px, py, FLOOR_T - 0.5, SKIRT_BOSS[1], SKIRT_BOSS[0]))
        s = s.cut(zcyl(px, py, SKIRT_BOSS[1] - M3_INSERT_DEPTH, SKIRT_BOSS[1] + 1, M3_INSERT_HOLE))
        s = s.cut(zcyl(px, py, -1, SKIRT_BOSS[1] - M3_INSERT_DEPTH + 0.5, M3_CLEAR))
    else:
        for sgn in (1, -1):
            y0, y1 = sorted((sgn * (RAIL_Y[0] - 1), sgn * (RAIL_Y[1] + 1)))
            s = s.union(box(THRUST_X0 - 1, THRUST_X0 + DUCT_L + 1, y0, y1, FLOOR_T - 0.5, FLOOR_T + PAD_T))
        for x, y in rail_screw_xy():
            s = s.cut(zcyl(x, y, -1, FLOOR_T + PAD_T + 1, M3_CLEAR))
        # servo posts under the ears
        zt = SERVO_Z0 + SERVO_F
        ys = servo_ear_y()
        case_y = sorted((-(SERVO_SHAFT_END - SERVO_B), -SERVO_SHAFT_END))      # case extent in y
        for y in ys:
            if y > 0:
                y0, y1 = case_y[1] + SLIDE_CLR, y + 3.15
            else:
                y0, y1 = y - 3.15, case_y[0] - SLIDE_CLR
            s = s.union(box(RUD_X - POST_W / 2, RUD_X + POST_W / 2, y0, y1, FLOOR_T - 0.5, zt))
            s = s.cut(zcyl(RUD_X, y, zt - 8.0, zt + 1, M2_PILOT))
    return s


# ---------------------------------------------------------------- ducts
def lug(a):
    ri = DUCT_ID / 2 + DUCT_T - 0.5
    zt = DUCT_L
    pts = [(ri, zt), (LUG_RO, zt), (LUG_RO, zt - LUG_H), (ri, zt - LUG_H - (LUG_RO - ri))]
    w = cq.Workplane("XZ").polyline(pts).close().extrude(LUG_W / 2, both=True)
    w = w.cut(zcyl(LUG_R, 0, zt - M3_INSERT_DEPTH, zt + 1, M3_INSERT_HOLE))
    return w.rotate((0, 0, 0), (0, 0, 1), a)


def duct(kind):
    """kind 'lift' (three ears with inserts from below) or 'thrust' (two rails with inserts from below)."""
    ro, ri = DUCT_ID / 2 + DUCT_T, DUCT_ID / 2
    s = zcyl(0, 0, 0, DUCT_L, 2 * ro)
    if kind == "thrust":
        yb = FLOOR_T + PAD_T - THRUST_ZC
        yc = (RAIL_Y[0] + RAIL_Y[1]) / 2
        for sgn in (1, -1):
            x0, x1 = sorted((sgn * RAIL_Y[0], sgn * RAIL_Y[1]))
            s = s.union(box(x0, x1, yb, -50.0, 0, RAIL_BOSS_L))
            s = s.union(box(sgn * yc - RAIL_WEB / 2, sgn * yc + RAIL_WEB / 2, yb, -50.0, 0, DUCT_L))
    s = s.cut(zcyl(0, 0, -1, DUCT_L + 1, 2 * ri))
    # outlet grille / motor spider on the bed
    g = zcyl(0, 0, 0, HUB_T, HUB_D)
    for r in GRID_RINGS:
        g = g.union(annulus(r - GRID_BAR / 2, r + GRID_BAR / 2, 0, GRID_T))
    for a in SPOKES:
        g = g.union(radial_bar(a, HUB_D / 2 - 1.0, ri + 0.5, GRID_BAR, 0, GRID_T))
    for a in ARMS:
        g = g.union(radial_bar(a, HUB_D / 2 - 1.0, ri + 0.5, ARM_W, 0, GRID_T))
    s = s.union(g)
    s = s.cut(zcyl(0, 0, -1, HUB_T + 1, HUB_HOLE_D))
    for x, y in MOTOR_HOLES:
        s = s.cut(zcyl(x, y, -1, HUB_T + 1, M3_CLEAR))
        s = s.cut(zcyl(x, y, -1, M3_CBORE_DEPTH, M3_CBORE_D))
    for a in LUG_ANGLES:
        s = s.union(lug(a))
    # motor-lead notch in the wall at the bed end
    w, h = WIRE_NOTCH
    s = s.cut(box(ri - 2.0, ro + 2.0, -w / 2, w / 2, -1, h).rotate((0, 0, 0), (0, 0, 1), WIRE_NOTCH_ANGLE))
    if kind == "lift":
        for a in EAR_ANGLES:
            x, y = polar(EAR_R, a)
            x += DUCT_EAR_DX
            e = zcyl(x, y, EAR_Z0, EAR_Z0 + EAR_H, EAR_D).cut(zcyl(0, 0, -1, DUCT_L + 1, 2 * ri))
            s = s.union(e)
            s = s.cut(zcyl(x, y, EAR_Z0 - 1, EAR_Z0 + M3_INSERT_DEPTH, M3_INSERT_HOLE))
    else:
        yb = FLOOR_T + PAD_T - THRUST_ZC
        for z in RAIL_INSERT_Z:
            for sgn in (1, -1):
                s = s.cut(ycyl(sgn * (RAIL_Y[0] + RAIL_Y[1]) / 2, z, yb - 1, yb + M3_INSERT_DEPTH, M3_INSERT_HOLE))
    return s


def grille():
    """Intake grille: disc over the duct rim, rings and spokes, three tabs onto the lugs (duct local, z 0..GRILLE_T)."""
    ri = DUCT_ID / 2
    t = GRILLE_T
    s = annulus(ri - 1.6, GRILLE_RIM_OD / 2, 0, t)
    s = s.union(zcyl(0, 0, 0, t, 12.0))
    for r in GRILLE_RINGS:
        s = s.union(annulus(r - GRID_BAR / 2, r + GRID_BAR / 2, 0, t))
    for k in range(6):
        s = s.union(radial_bar(k * 60.0 + 30.0, 5.0, ri - 1.0, GRID_BAR, 0, t))
    for a in LUG_ANGLES:
        tab = box(ri - 1.0, LUG_RO, -LUG_W / 2, LUG_W / 2, 0, t).rotate((0, 0, 0), (0, 0, 1), a)
        x, y = polar(LUG_R, a)
        s = s.union(tab).cut(zcyl(x, y, -1, t + 1, M3_CLEAR))
    return s


# ---------------------------------------------------------------- rudder
def foot_z0():
    return SERVO_Z0 + SERVO_HORN_TOP - HORN_T


def rudder():
    """Rudder at 0 deg: shaft axis = z axis, chord towards -x, absolute z (foot underside on the horn arm)."""
    z0 = foot_z0()
    s = box(FOOT_X[1], FOOT_X[0], -FOOT_W / 2, FOOT_W / 2, z0, z0 + FOOT_H)
    s = s.union(box(BLADE_X[1], BLADE_X[0], -BLADE_T / 2, BLADE_T / 2, z0 + FOOT_H - 0.5, z0 + FOOT_H + BLADE_H))
    c = HORN_RECESS_CLR
    ztop = SERVO_Z0 + SERVO_HORN_TOP + 0.2
    tip_r = HORN_TIP_W / 2
    s = s.cut(zcyl(0, 0, z0 - 1, ztop, HORN_HUB_D + 2 * c))
    arm = (cq.Workplane("XY").polyline([(0.5, -(HORN_HUB_D / 2 + c)), (-(HORN_L - tip_r), -(tip_r + c)),
                                        (-(HORN_L - tip_r), tip_r + c), (0.5, HORN_HUB_D / 2 + c)]).close()
           .extrude(ztop - z0 + 1).translate((0, 0, z0 - 1)))
    s = s.cut(arm).cut(zcyl(-(HORN_L - tip_r), 0, z0 - 1, ztop, HORN_TIP_W + 2 * c))
    s = s.cut(zcyl(0, 0, z0 - 1, z0 + FOOT_H + 1, ACCESS_D))
    for r in HORN_SCREW_R:
        s = s.cut(zcyl(-r, 0, z0 - 1, ztop + 5.0, M2_PILOT))
    return s


def skirt_disc():
    return zcyl(0, 0, 0, SKIRT_DISC[1], SKIRT_DISC[0]).cut(zcyl(0, 0, -1, SKIRT_DISC[1] + 1, M3_CLEAR))
