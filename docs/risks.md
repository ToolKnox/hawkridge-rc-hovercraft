# Risks: what only a real build can show

Designed by Hawkridge; nothing here has been printed, flown or measured. Numbers come from `cad/checks/results.json`.

| Id | Risk | Why it matters | First-build check |
|---|---|---|---|
| R1 | Lift margin | The margin 1.57 is from the maker's 6x3 / 8 V row moved to a 5 in disc at equal power; the 5x3 row scaled to 7.4 V gives only 1.018. Skirt leakage is not modelled. | Hover test on a smooth floor with lift only: the craft must rise and slide freely at full lift with a charged pack. If not: lighter print settings, a 5.1 in tri-blade (fits), or trim the skirt vents. |
| R2 | All-up mass | Estimated 583.6 g (printed 285.0 g from volume, no slicer; bought 298.6 g, several masses ASSUMED). | Weigh the finished craft; the limit is 600 g. |
| R3 | Centre of mass | Checked within 10 mm of the cushion centre with ASSUMED masses. | Balance on two fingers under the middle of the hull (cushion centre, x = 0); if it tips, move BATT_X in params.py and reprint the front half, or add tape-on trim weight. |
| R4 | Skirt | Pattern, vent holes and inflated shape are a first guess (depth 22 mm ASSUMED). | Check for a steady cushion with no flutter; add or tape vent holes. |
| R5 | Pack and BMS | The BMS boards listed are 18650 boards (4.2 V per cell, same as LiPo); the continuous rating must cover the 15 A fuse. Envelope 35 x 72 x 18 ASSUMED. | Read the BMS label; measure the pack; never charge in the hull. |
| R6 | Current | 11.42 A estimated at the caps from the maker table (ESC input ~ throttle^3); a stall or a tri-blade may draw more. | Clamp meter or watt meter on the first full-lift run; the 15 A fuse must not blow in normal use. |
| R7 | Rudder | One micro servo carries the 92 mm blade on its spline; thrust wash load is not modelled. Servo ear posts leave 1.3 mm of plastic beside each M2 pilot. | Wiggle test; if the servo hunts, shorten the blade (BLADE_H). Drive the ear screws gently. |
| R8 | Motor screws | M3 x 5 gives 3.3 mm of thread in the motor base; the maker gives no thread depth. | Use the screws from the motor's accessory pack if they are not longer; turn the bell by hand after fitting (no rubbing). |
| R9 | Duct print | 1.6 mm duct walls and a 51 mm tall ring; tip gap 1.5 mm at a 130 mm prop. | Spin each prop by hand before power; check the duct is round. |
| R10 | Wi-Fi range and link loss | Range indoors not measured; the 500 ms stop is firmware only. | Walk away with the craft disarmed and watch the page; then test the stop by switching the phone's Wi-Fi off with lift only. |
| R11 | Seam leaks | The floor seam and the motor-lead notches leak cushion air. | Tape the floor seam from below and the notches after wiring. |
| R12 | Bought envelopes | ESC, BMS, buck, fuse holder, prop nut, servo horn and ESP32 parts are ASSUMED envelopes. | Dry-fit every part before soldering. |
