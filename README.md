# RC Hovercraft - Indoor Air-Cushion Craft with Phone Control

![CAD render of the hovercraft: lift duct amidships, thrust duct and rudder at the stern, pack bay in the bow](renders/cover.png)

A small indoor hovercraft you drive from your phone. A ducted lift fan blows into the hull and inflates a ripstop
skirt, so the craft rides on a cushion of air; a ducted thrust fan at the stern pushes it, and a servo rudder in the
thrust wash steers it. The ESP32-S3 serves its own Wi-Fi access point and control page: arm, lift on/off, a thrust
slider and a steering slider. No app, no transmitter.

Designed by Hawkridge. The printed parts and firmware are new and have not yet been printed or built; the firmware is compile- and unit-tested and simulated. A Hawkridge original design.

## Install and build guide

The firmware is in `firmware/rc_hovercraft/` (written by Hawkridge, MIT licence; `firmware/README.md` lists the files and every console command). It compiles for the ESP32-S3-DevKitC-1 and passes its host unit tests in `firmware/host-tests/` (GitHub Actions runs both on every change), but it has not been run on a physical build yet. The print files (STL, already in print orientation) are in `print-files/`; the CadQuery source of every part is in `cad/` with all dimensions in `cad/params.py`, and STEP files of every part and of the whole craft are in `cad/out/step/`. Paths in the guide below are relative to this repository.

**Safety.** Spinning props: both sit inside closed ducts with grilles on both ends, and the props go on last (step 12).
Never power the craft with a grille off. LiPo: use the bought pack with the BMS row, charge it outside the craft on the
balance charger (it plugs into the wall and charges through the balance plug), in a LiPo bag. Smooth indoor floors only; never over water.

### What to check on your first build

- The craft rises and slides at full lift on a charged pack (risk R1); weigh it (R2, limit 600 g) and balance it at the cushion centre (R3).
- Each prop turns by hand without touching the duct (R9); the rudder moves freely over its whole range (R7).
- The 15 A fuse holds in normal use and the motors stop within half a second when the phone link drops (R6, R10).

### Print list

Settings: 0.4 mm nozzle, 0.2 mm layers, 3 perimeters, 30 % infill, no supports. Times and weights are estimated
from the CAD volume (no slicer here); a slicer will differ.

| File | Qty | g (est.) | min (est.) | Print pose |
|---|---|---|---|---|
| `hull-front.stl` | 1 | 80.1 | 135 | floor on the bed (rim, pedestals, ribs and boss up) |
| `hull-rear.stl` | 1 | 50.6 | 85 | floor on the bed (rim, rail pads and servo posts up) |
| `lift-duct.stl` | 1 | 58.3 | 98 | outlet grille and ears on the bed (inlet rim up) |
| `thrust-duct.stl` | 1 | 67.2 | 113 | outlet grille on the bed, rails standing (inlet rim up) |
| `intake-grille.stl` | 2 | 9.0 | 15 | flat on the bed |
| `rudder.stl` | 1 | 7.7 | 13 | foot on the bed (blade up) |
| `skirt-disc.stl` | 1 | 3.1 | 5 | flat on the bed |

Total about 285 g and 8.0 h.

### Assembly (renders in `renders/`)

![Exploded view: hull halves, lift and thrust ducts with grilles, rudder and skirt disc.](renders/exploded.png)

1. Press the heat-set inserts: 3 into the lift-duct ears (from below), 4 into the thrust-duct rails (from below),
   3 into each duct's lugs (from the top), 1 into the skirt boss of the front hull, just aft of the lift-duct hole (from the top).
2. Join the hull halves: four M3 x 10 from the rear flange, nuts on the front side. Do this first: the key needs the
   empty hull (tool-access check). Tape the floor seam from below.
3. Motors onto the ducts: four M3 x 5 per motor from the grille side into the motor base; leads through the notch.
4. Ducts onto the hull: lift duct with three M3 x 8 button heads from under the floor, thrust duct with four.
5. Servo into its posts with its own two screws, shaft centred (send 1500 us first, step 11).
6. Electronics on foam tape: ESP32 on its two pedestals, pins up, USB-C towards the stern. First solder the two loose
   22-pin header strips into the board with the long pins up, on the side with the module and buttons. A board
   sold with its headers already soldered does not fit this build: its long pins point down, are longer than the
   about 7 mm gap under the board (6 mm pedestal plus 1 mm tape), and leave nothing on top for the Dupont
   plugs. BMS in the left side bay, lift ESC, buck and fuse holder in the right side bay, thrust ESC beside the
   thrust duct. Pack on its ribs in the bow bay with the strap under it.
7. Wiring: see `docs/wiring.svg` and the table below. Set the buck to 5.0 V before the ESP32 is connected.
8. Rudder: screw the single-arm horn under the rudder foot (two self-tappers), push it on the spline, then fit the
   spline screw through the access hole.
9. Skirt: cut the ripstop pattern (hull outline plus 30 mm, vent holes round the centre pin), tape its edge round the
   hull rim.
10. Skirt centre pin: disc under the sheet, M3 x 10 up into the boss insert.
11. Firmware and first power without props: flash, set the Wi-Fi password over USB, calibrate the pack voltage,
    servo test, ESC test and rotation directions (swap two motor leads to reverse), page check; see "Flashing the
    firmware" and "First start" below.
12. Props and grilles: props on (lift prop blowing down, thrust prop blowing backwards), then both intake grilles with
    three M3 x 6 button heads each.

### Wiring table (from `cad/wiring.py`)

![Wiring diagram (docs/wiring.svg). Circled numbers are the conductors at that terminal.](docs/wiring.png)

| Id | From | To | Wire | Join at From | Join at To |
|---|---|---|---|---|---|
| W1 | pack XT60 + | BMS B+ | 16 AWG | mating XT60 plug | soldered to pad |
| W2 | pack XT60 - | BMS B- | 16 AWG | mating XT60 plug | soldered to pad |
| W3 | pack balance B- | BMS B- | 26 AWG | mating JST-XH 3-pin plug | soldered to pad |
| W4 | pack balance BM | BMS BM | 26 AWG | mating JST-XH 3-pin plug | soldered to pad |
| W5 | pack balance B+ | BMS B+ | 26 AWG | mating JST-XH 3-pin plug | soldered to pad |
| W6 | BMS B+ | fuse holder in | 16 AWG | soldered to pad | soldered splice, heat-shrink |
| W7 | fuse holder out | + splice | 16 AWG | holder lead | soldered splice, heat-shrink |
| W8 | BMS P- | - splice | 16 AWG | soldered to pad | soldered splice, heat-shrink |
| W9 | lift ESC + | + splice | ESC lead | ESC lead | soldered splice, heat-shrink |
| W10 | lift ESC - | - splice | ESC lead | ESC lead | soldered splice, heat-shrink |
| W11 | thrust ESC + | + splice | ESC lead | ESC lead | soldered splice, heat-shrink |
| W12 | thrust ESC - | - splice | ESC lead | ESC lead | soldered splice, heat-shrink |
| W13 | buck IN+ | + splice | 18 AWG | soldered to pad | soldered splice, heat-shrink |
| W14 | buck IN- | - splice | 18 AWG | soldered to pad | soldered splice, heat-shrink |
| W15 | divider 100k top | + splice | resistor lead | resistor lead | soldered splice, heat-shrink |
| W16 | divider 33k bottom | - splice | resistor lead | resistor lead | soldered splice, heat-shrink |
| W17 | divider mid | ESP32 GPIO1 | jumper | soldered (100k, 33k, 100 nF) | Dupont female |
| W18 | buck OUT+ | 1N5819 anode | diode lead | soldered to pad | diode lead |
| W19 | 1N5819 cathode | ESP32 5V | jumper | soldered, heat-shrink | Dupont female |
| W20 | buck OUT+ | servo + (red) | jumper | soldered to pad | male pin in the servo plug |
| W21 | buck OUT- | ESP32 GND J1-22 | jumper | soldered to pad | Dupont female |
| W22 | servo signal (orange) | ESP32 GPIO6 | jumper | male pin in the servo plug | Dupont female |
| W23 | servo GND (brown) | ESP32 GND J3-1 | jumper | male pin in the servo plug | Dupont female |
| W24 | lift ESC signal | ESP32 GPIO4 | jumper | male pin in the ESC plug | Dupont female |
| W25 | lift ESC signal GND | ESP32 GND J3-21 | jumper | male pin in the ESC plug | Dupont female |
| W26 | thrust ESC signal | ESP32 GPIO5 | jumper | male pin in the ESC plug | Dupont female |
| W27 | thrust ESC signal GND | ESP32 GND J3-22 | jumper | male pin in the ESC plug | Dupont female |
| W28 | lift ESC A/B/C | lift motor leads | motor leads | soldered or bullets | heat-shrink (3 wires) |
| W29 | thrust ESC A/B/C | thrust motor leads | motor leads | soldered or bullets | heat-shrink (3 wires) |

Conductors per terminal: BMS B+ 3, BMS B- 2, BMS BM 1, BMS P- 1, + splice 5, - splice 5, buck OUT+ 2, buck OUT- 1. Not connected: ESC BEC red wire (both ESCs): left empty in the plug, plug end taped; ESP32 3V3 pins; ESP32 USB-C: only for programming and the serial console.

### Flashing the firmware

The firmware is in `firmware/rc_hovercraft/` (details and tests in `firmware/README.md`). Props stay off for this
section and the next. Use a USB-C data cable (BOM) in the ESP32's USB port marked **USB** (the port reached in place, USB-C towards the
stern);
the pack may stay unplugged while flashing.

1. Install the Arduino IDE or `arduino-cli`, add the board URL
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json` and install "esp32 by Espressif Systems"
   version 3.3.13.
2. Board "ESP32S3 Dev Module" (`esp32:esp32:esp32s3`), **USB CDC On Boot: Enabled**, other settings default.
   With `arduino-cli`: `arduino-cli compile --fqbn esp32:esp32:esp32s3:CDCOnBoot=cdc firmware/rc_hovercraft`, then
   `arduino-cli upload -p <port> --fqbn esp32:esp32:esp32s3:CDCOnBoot=cdc firmware/rc_hovercraft`.
3. If the upload does not start: hold BOOT, tap RESET, release BOOT, upload again, then tap RESET.
4. Open a serial monitor at 115200 baud with newline. After every reset the board holds both ESCs at 1000 us and
   the rudder at its centre for 3 s (the on-board LED is yellow), then shows DISARMED (green).

### First start

Props off, grilles on, craft on a table.

1. `wifi <password>` (8-63 characters, no spaces): the access point `hover-XXXX` starts. There is no default
   password; until you set one the access point stays off.
2. Pack in, XT60 plugged: both ESCs beep once armed at zero. `status` shows the pack voltage. Measure the pack with a
   multimeter and type `vcal <mV>`, for example `vcal 7920`.
3. `test servo`: the rudder goes centre, +35, -35 degrees, centre. If it is not straight at the centre, `trim <us>`
   (-100..100 us).
4. `test esc`, then `noprops` when asked: the lift motor runs at 10 % for 2 s, then the thrust motor. The lift air
   must go down through the floor and the thrust air backwards; swap two motor leads to reverse one. Any line you
   type stops the test.
5. Phone: join `hover-XXXX`, open http://192.168.4.1/. ARM, LIFT ON (ramps up over about 4 s), a little thrust, move
   the steering slider: if the rudder turns the wrong way, `rudder reverse` on the console. DISARM.
6. Link-loss check (risk R10): ARM, LIFT ON, then switch the phone's Wi-Fi off. Both motors must stop within half a
   second and the page must show DISARMED when you reconnect.
7. If the on-board LED stays dark, the board is a v1.0 DevKitC-1 (LED on GPIO48): type `led 48`.
8. Disarm, unplug the pack, fit the props and grilles (step 12).

Flying: arming needs lift off and thrust 0. Below 6.6 V for 2 s the craft lands by itself (thrust off, lift down
over 2 s) and will not arm again until the pack reads 7.0 V; charge it. The page warns below 7.0 V. The thrust
slider's 100 % is the thrust cap (80 % of full throttle).

## Bill of Material and build guide (PDF)

- **Bill of Material (web page):** [open in the browser](https://toolknox.github.io/hawkridge-rc-hovercraft/bill-of-material.html) - click straight through to each part.
- More Hawkridge builds: [browse every project with its parts list](https://toolknox.github.io/?utm_source=github&utm_medium=readme&utm_campaign=rc-hovercraft)
- [Bill of Material (PDF)](docs/RC%20Hovercraft%20-%20Indoor%20Air-Cushion%20Craft%20with%20Phone%20Control%20-%20Bill%20of%20Material.pdf) - every part to buy, with shop links.
- [Build Guide (PDF)](docs/RC%20Hovercraft%20-%20Indoor%20Air-Cushion%20Craft%20with%20Phone%20Control%20-%20Build%20Guide.pdf)

## Repository contents

- `firmware/` - Hawkridge's own ESP32-S3 firmware (MIT, `firmware/LICENSE`): the sketch `rc_hovercraft/` (`rc_hovercraft.ino`, `config.h` with every constant, `pins.h` with the pin map, `hover_logic.h` with the safe boot, arming rules, link-loss stop, thrust cap, soft start, low-battery landing, battery maths, page commands and console, `web_page.h` with the phone page), host unit tests, a mutation check and a host build of the web API in `host-tests/`, a Wokwi diagram in `wokwi/` and a README with every command.
- `print-files/` - the 7 print files (STL, 8 prints): front and rear hull halves, lift duct, thrust duct, intake grille (two), rudder and skirt disc.
- `cad/` - CadQuery source of every part and the assembly (`params.py` holds every dimension, `export.py` writes the STL and STEP files, `wiring.py` the wiring diagram), the geometry check in `checks/`, and the exported STL and STEP files in `out/`.
- `renders/` - CAD renders of the craft, the exploded view, the lift duct, the bow and side bays and the rudder.
- `docs/` - this build guide as Markdown and PDF, the Bill of Material PDF, the wiring diagram (SVG and PNG), the firmware specification, the design rules, the sources for bought-part dimensions and the list of risks only a real build can show.
- `.github/workflows/firmware.yml` - the firmware check (host tests, a right-operand-first run, a sanitizer run, the mutation check, a host build of the web API and the ESP32-S3 compile).

## Licence

Designed by Hawkridge. Printed parts, CAD, STL/STEP files, renders and documents: Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0), see `LICENSE.md`. Firmware in `firmware/`: MIT licence (`firmware/LICENSE`).
