"""Every dimension of the RC hovercraft (mm, degrees, grams). A builder may change any value here and re-run
export.py and checks/geometry_check.py. Bought-part values cite docs/sources.md (S-ids); values marked ASSUMED are not
from a maker drawing and are listed in docs/risks.md.

Assembly frame: z = 0 is the underside of the hull floor (the bed face of both hull halves, the skirt hangs below it),
+x is forward (bow), +y is to the left seen from behind, z up. The two hull halves meet at x = SEAM_X.
Layout: lift duct amidships (front half), thrust duct + rudder at the stern (rear half), the pack and BMS
in the bow bay, the ESP32, lift ESC, buck and fuse in the two side bays beside the lift duct (centre of mass).
"""

# ---------------------------------------------------------------- shared clearances (docs/design-rules.md)
M3_CLEAR = 3.4            # ISO 273 medium (S10)
M3_INSERT_HOLE = 4.0      # heat-set insert pilot (S11)
M3_INSERT_DEPTH = 7.0     # insert length 5.7 + 1.3
INSERT_OD = 4.4           # stand-in OD (knurl 4.4-4.6), overlaps the 4.0 pilot by design ("melt-in")
INSERT_L = 5.7
M3_HEAD_D = 5.5           # ISO 4762 dk max (S28)
M3_HEAD_H = 3.0           # ISO 4762 k max (S28)
M3_BH_D = 5.7             # ISO 7380 button head dk (S28a)
M3_BH_H = 1.65            # ISO 7380 button head k (S28a)
M3_CBORE_D = 6.5          # counterbore for an M3 socket head (5.5 + 0.5 per side)
M3_CBORE_DEPTH = 3.3      # head 3.0 + 0.3
M3_NUT_AF = 5.5           # ISO 4032 M3 nut (S32)
M3_NUT_H = 2.4
M2_PILOT = 1.7            # pilot for the M2 self-tapping screws that come with the servo (design rules O5/O9)
M2_SCREW_D = 2.0
M2_HEAD_D = 3.8           # ASSUMED pan head of the servo screws (O9 value)
M2_HEAD_H = 1.4
SLIDE_CLR = 0.2           # sliding fit per side
LOOSE_CLR = 0.3           # loose locating fit per side
MOVE_CLR = 1.0            # moving clearance (rudder), checked by sampling
TIP_CLR_MIN = 1.0         # prop tip -> duct bore, radial, for the largest prop the guide allows (PROP_D_MAX)
KEEP_CLR = 0.5

# ---------------------------------------------------------------- printing estimate (docs/design-rules.md)
SKIN_MM = 1.2
INFILL = 0.30
PLA_DENSITY = 1.24        # g/cm3
FLOW_MM3_S = 8.0
BED = 220.0

# ---------------------------------------------------------------- hull (two halves, joined at x = SEAM_X)
HULL_X0, HULL_X1 = -155.0, 155.0
HULL_W = 208.0            # y -104 .. 104 (footprint 218 with the inflated skirt; wider = lower cushion pressure)
HULL_CH = 18.0            # 45 degree corner chamfer
SEAM_X = -60.0            # front half x -60..155 (215 <= bed), rear half -155..-60
FLOOR_T = 1.6
WALL_T = 1.6
WALL_H = 9.0              # rim height above z = 0 (stiffens the floor, carries the skirt tape band)
PAD_T = 0.8               # local floor pads under duct feet: floor + pad = 2.4 (floors carrying screws)
FLANGE_T = 2.4            # seam flange of each half (SEAM_X..+2.4 on the front half, -2.4..SEAM_X on the rear)
JOINT_Y = (-92.0, -50.0, 50.0, 92.0)   # clear of the thrust rails, the lift duct and the USB plug path
JOINT_Z = 5.4             # seam bolt axis height
NOTCH_Y = (-70.0, 70.0)   # wire notches in the seam flanges (centre y)
NOTCH_W = 14.0
NOTCH_D = 5.0             # from the flange top down

# ---------------------------------------------------------------- ducts (lift and thrust use one duct body)
PROP_D = 127.0            # 5 x 4.5 x 3 (5045 tri-blade) (S3)
PROP_D_MAX = 130.0        # 5.1 in tri-blades (e.g. 51433) also fit; the tip check uses this
PROP_HUB_H = 9.5          # 5045 tri-blade hub thickness (S3)
PROP_NUT_H = 5.0          # ASSUMED M5 prop nut height
PROP_NUT_D = 10.0         # ASSUMED
DUCT_ID = 133.0
DUCT_T = 1.6
DUCT_L = 51.0             # bed end (outlet) -> inlet rim
GRID_T = 2.4              # outlet grille / spider bars (printed on the bed)
GRID_RINGS = (21.0, 33.0, 45.0, 57.0)   # ring centre radii
GRID_BAR = 1.6            # ring and spoke width
SPOKES = (30.0, 150.0, 270.0)           # thin spokes (deg, duct local)
ARMS = (90.0, 210.0, 330.0)             # motor arms (deg, duct local)
ARM_W = 6.0
HUB_D = 28.0
HUB_T = 5.0
HUB_HOLE_D = 10.0         # clears the motor's 8 mm bottom boss and the 2.4 mm shaft end (S1)
WIRE_NOTCH = (6.0, 5.0)   # motor-lead notch in the duct wall at the bed end (width, height)
WIRE_NOTCH_ANGLE = 200.0  # duct local; lift: towards the lift ESC, thrust: towards the thrust ESC (assembly -y)
GRILLE_RINGS = (12.0, 22.0, 32.0, 42.0, 52.0, 60.0)
FINGER_GAP_MAX = 11.0     # widest grille opening between bars (finger-probe 12 mm stays out)
LUG_ANGLES = (90.0, 210.0, 330.0)       # grille lugs at the inlet rim (duct local)
LUG_R = 72.0              # insert axis radius
LUG_W = 9.0
LUG_RO = 76.0             # lug outer radius
LUG_H = 8.0               # vertical part of the lug below the rim, then a 45 degree wedge
GRILLE_T = 1.6
GRILLE_RIM_OD = 137.2     # disc over the duct rim; tabs reach the lugs

# lift duct (front half, amidships): duct local frame = assembly shifted to (LIFT_X, 0, FLOOR_T + PAD_T)
LIFT_X = 20.0
EAR_ANGLES = (0.0, 120.0, 240.0)   # 180 would sit on the seam
EAR_R = 72.5
EAR_D = 10.0
EAR_H = 9.0
EAR_Z0 = 0.0              # ears start on the bed (print pose); the "pose" self-test lifts them
DUCT_EAR_DX = 0.0         # moves the ear inserts in x (the "hole" self-test)
LIFT_PAD_R = (66.5, 68.6)  # pad ring under the duct wall; plus a 12 mm pad disc under each ear
EAR_PAD_D = 12.0

# thrust duct (rear half, stern): local z -> assembly +x, local x -> +y, local y -> +z
THRUST_X0 = -122.0        # outlet (bed end) x
THRUST_ZC = 72.0          # axis height
RAIL_Y = (35.0, 45.0)     # rails at +-y
RAIL_INSERT_Z = (6.0, 20.0)   # insert positions along the duct (local z), both inside the rail boss
RAIL_BOSS_L = 26.0        # full-width rail boss from the bed end; a RAIL_WEB thick web runs on to the inlet
RAIL_WEB = 2.4

# ---------------------------------------------------------------- motor (S1, EMAX MT2204 2300KV drawing)
MOTOR_D = 27.9
MOTOR_H = 29.7            # base to bell top
MOTOR_BOSS = (8.0, 2.5)   # bottom boss dia, depth below the base (shaft end 2.4 mm included, envelope)
MOTOR_SHAFT = (5.0, 12.0) # M5 prop shaft above the bell
MOTOR_HOLES = ((8.0, 0.0), (-8.0, 0.0), (0.0, 9.5), (0.0, -9.5))   # 16 / 19 mm cross pattern, 4 x M3
MOTOR_SCREW_L = 5.0       # M3 x 5 socket head through the 5 mm hub with a 3.3 counterbore: 3.3 mm into the motor

# ---------------------------------------------------------------- rudder and servo (MG90S: S27, S27a, S27b)
SERVO_B = 22.8
SERVO_D = 12.4
SERVO_CASE_H = 22.7       # ASSUMED main case top
SERVO_C = 28.4
SERVO_A = 32.5
SERVO_E = 32.1
SERVO_F = 18.5
SERVO_EAR_T = 2.5
SERVO_SHAFT_END = 5.8
SERVO_EAR_HOLES = 27.5    # ASSUMED (scaled from S27a)
SERVO_EAR_HOLE_D = 2.0    # ASSUMED
SERVO_SPLINE_D = 4.8
SERVO_HORN_TOP = 35.5
HORN_HUB_D = 7.0          # ASSUMED single-arm horn
HORN_HUB_Z0 = 30.5        # ASSUMED
HORN_T = 1.6              # ASSUMED
HORN_L = 16.0             # ASSUMED
HORN_TIP_W = 4.0          # ASSUMED
HORN_SCREW_R = (9.0, 13.0)    # ASSUMED
HORN_HOLE_D = 1.0         # ASSUMED
HORN_RECESS_CLR = 0.3     # per side, 0.2 above the horn
ACCESS_D = 5.0            # spline-screw access hole through the rudder foot
RUD_X = -134.0            # rudder (servo shaft) axis
SERVO_Z0 = FLOOR_T + 0.5  # servo case bottom (ears carry it)
POST_W = 6.0              # servo posts (x)
RUD_RANGE = 35.0          # +-deg, firmware limit = sampled range
FOOT_X = (6.0, -22.0)     # rudder foot extent along the chord, from the axis
FOOT_W = 10.0
FOOT_H = 8.0
BLADE_X = (-5.0, -22.0)   # blade chord, from the axis (behind the access hole)
BLADE_T = 3.0
BLADE_H = 92.0

# ---------------------------------------------------------------- electronics (bow bay and side bays of the front half)
ESP_L = 62.74             # ESP32-S3-DevKitC-1 v1.1 (S17)
ESP_W = 25.40
ESP_PCB_T = 1.6
ESP_PIN_IN = 1.27
ESP_TAIL = 2.5            # ASSUMED pin tails below the PCB
ESP_USB_X = -20.0         # USB end of the PCB (USB-C ports face -x)
ESP_Y = 86.0
ESP_RIB = (8.0, 6.0)      # two pedestals (width, height above the floor) between the pin rows; foam tape on top
ESP_PED_L = 10.0          # length of each pedestal (one at each end of the PCB)
USB_PLUG = (12.0, 6.5, 30.0)   # USB-C plug body + strain relief (w, h, length) (design rules item 3)

BATT = (35.0, 72.0, 18.0)       # ASSUMED 2S 1500 mAh envelope (x, y, z); the Bill of Material note gives the limit
BATT_X = 126.0            # pack centre x (sets the centre of mass, checked)
BATT_RIB_H = 3.4          # two ribs under the pack: the strap runs under it between them
BATT_RIB_Y = (14.0, 24.0) # rib |y| range
BATT_DROP = 0.0           # "overlap" self-test
STOP_H = 8.0
STOP_Y = (14.0, 30.0)     # stop posts at both x ends, |y| range (14 mm gap in the middle for the strap)

BMS = (45.0, 22.0, 4.0)   # ASSUMED 2S 20 A board envelope (x, y, z)
BMS_XY = (75.0, 86.0)
BUCK = (22.0, 17.0, 4.0)  # ASSUMED MP1584EN module (S9)
BUCK_XY = (40.0, -86.0)
FUSE = (40.0, 15.0, 12.0) # ASSUMED inline ATO blade fuse holder envelope
FUSE_XY = (80.0, -86.0)
ESC = (45.0, 24.0, 8.0)   # ASSUMED 30 A 2-4S ESC envelope incl. shrink
ESC_L_XY = (0.0, -86.0)   # lift ESC (front side bay), long side along x
ESC_T_XY = (-90.0, -62.0) # thrust ESC (rear half, beside the duct)

SKIRT_PIN = (-54.0, 0.0)  # centre pin of the skirt, just aft of the lift-duct hole (boss joins the seam flange)
SKIRT_BOSS = (9.0, 9.0)   # d, height above z = 0
SKIRT_DISC = (40.0, 2.0)  # printed disc under the sheet (d, t)
SKIRT_BULGE = 5.0         # inflated skirt reaches this far beyond the hull outline (footprint check)
SKIRT_DEPTH = 22.0        # ASSUMED inflated depth (render only)

# ---------------------------------------------------------------- limits from the design brief and the lift calculation
FOOTPRINT_MAX = (320.0, 220.0)
MASS_MAX = 600.0
COG_TOL = 10.0            # centre of mass within this of the cushion centroid (x and y)
LIFT_MARGIN_MIN = 1.5     # against the power-matched thrust estimate (docs/firmware-spec.md, lift)
G = 9.81
RHO_AIR = 1.2

# maker thrust table rows (S1, EMAX MT2204 2300KV): (volts, prop, amps, grams, watts)
MT2204_ROWS = ((8.0, "6x3 2-blade", 6.4, 240.0, 51.2), (12.0, "5x3 2-blade", 7.5, 310.0, 90.0),
               (12.0, "6x3 2-blade", 11.5, 440.0, 138.0))
V_NOM = 7.4
V_FULL = 8.4

# bought masses in grams (S1, S3, S27; others ASSUMED and listed in docs/risks.md)
# listing masses: battery 77 (AE TERANTY spec photo), prop 4.9 (Amazon Gemfan 51499), servo 13.5 (Amazon
# Hosyond MG90S) are listing masses; esc, bms, fuse: no listing states one, still ASSUMED
MASS = dict(motor=25.0, prop=4.9, esc=26.0, servo=13.5, battery=77.0, bms=8.0, buck=4.0, esp32=10.0, fuse=10.0,
            wiring=25.0, skirt=12.0, strap=5.0, m3_screw=0.6, insert=0.3, m3_nut=0.25, m2_screw=0.3)

# firmware limits shared with docs/firmware-spec.md
LIFT_CAP = 1.00          # lift throttle cap (fraction of full): the lift fan needs full power (margin check)
THRUST_CAP = 0.80
SERVO_CENTRE_US = 1500
SERVO_US_PER_DEG = 500.0 / 90.0   # S27a: 1.5 ms middle, about 1 / 2 ms at -/+ 90
FUSE_A = 15.0
TOOL_ORDER = "guide"      # "late": seam bolts driven after the electronics are in (the "order" self-test)
