# Firmware specification: RC hovercraft

Hawkridge wrote the firmware from this file only. Our own design; no code from any comparable build.

## Board and toolchain

- Board: ESP32-S3-DevKitC-1 (v1.1 or a 44-pin clone), FQBN `esp32:esp32:esp32s3`, Arduino-ESP32 core (pin the
  version the firmware compiles with), USB CDC on boot, console 115200 baud.
- Libraries: core only (`WiFi`, `WebServer`, `Preferences`, LEDC). Licence MIT.
- Project: `firmware/rc_hovercraft/` (`.ino` + hardware-free `hover_logic.h` shared with `host-tests/`),
  `.github/workflows/firmware.yml` compiles it; Wokwi `diagram.json` + `wokwi.toml` with the ESP32-S3 and a servo
  (Wokwi has no brushless ESC or motor: the two ESC outputs are shown on a logic analyser / two servos as stand-ins).

## Pin map (single source: `cad/wiring.py`, checked against this table)

| Pin | Signal | Header | Use |
|---|---|---|---|
| GPIO4 | `ESC_LIFT` | J1-4 | output, 50 Hz servo pulse (LEDC) |
| GPIO5 | `ESC_THRUST` | J1-5 | output, 50 Hz servo pulse (LEDC) |
| GPIO6 | `RUDDER` | J1-6 | output, 50 Hz servo pulse (LEDC) |
| GPIO1 | `VBAT_SENSE` | J3-4 | analog in (ADC1_CH0), 100k / 33k divider |
| GPIO38 | `STATUS_LED` | on board | on-board RGB LED (no wire) |
| 5V | `5V_IN` | J1-21 | power in through the 1N5819 from the buck |
| GND_A | `GND` | J1-22 | ground from buck OUT- |
| GND_B | `GND` | J3-1 | rudder servo ground |
| GND_C | `GND` | J3-21 | lift ESC signal ground |
| GND_D | `GND` | J3-22 | thrust ESC signal ground |

Avoided: GPIO0/3/45/46 (strapping), 19/20 (USB), 43/44 (UART0), 26-37 (flash/PSRAM), 48 (not used).

## Outputs

- ESC_LIFT, ESC_THRUST: LEDC, 50 Hz, 1000-2000 us pulse (1000 = stop). RUDDER: LEDC, 50 Hz, centre
  1500 us, limit 1306-1694 us (+-35 degrees at 5.56 us per degree, S27a); trim stored in
  `Preferences`, clamped to +-100 us.
- Throttle caps: lift <= 100 %, thrust <= 80 % of the 1000-2000 us span (from `cad/params.py`).
- Soft start: each motor ramps at most 25 % of span per second upwards; downwards is immediate.

## States (host-tested state machine)

1. `BOOT`: before Wi-Fi, drive both ESC pins with 1000 us and the rudder with centre; hold 3 s so the ESCs arm
   on a zero throttle. No other pulse is ever sent before this.
2. `DISARMED`: motors at 1000 us. Arming needs an arm command while both commanded throttles are 0 and the pack is
   above the cut-off. The phone page shows the state.
3. `ARMED`: lift on/off and thrust slider act (with caps and soft start); steering sets the rudder.
4. `LINK_LOST`: no valid command for 500 ms -> both motors 1000 us, rudder centre, back to `DISARMED` (re-arm needed).
5. `LOW_BATT`: pack below 6.6 V (3.3 V per cell) for 2 s -> thrust 0 at once, lift ramps down over 2 s, `DISARMED`,
   arming refused until the pack reads >= 7.0 V. Warning on the page below 7.0 V.

## Battery sense

GPIO1, ADC 11 dB, pack = pin voltage x (100k + 33k) / 33k; median of 5 samples every 50 ms; a calibration factor in
`Preferences` (set from a multimeter reading over the console). The BMS cut-off (hardware) stays the last line;
the firmware cut-off acts first.

## Phone page and commands

- Wi-Fi access point served by the board itself (no cloud, no app). SSID `hover-XXXX` (last MAC bytes); the
  password is set by the builder over the USB console at first start (8-63 characters, stored in `Preferences`);
  there is no default password in the repo and the AP stays off until one is set.
- Page: arm/disarm button, lift on/off, thrust slider 0-100 %, steering slider -100..100 %, pack voltage, state.
- Transport: WebSocket or HTTP `GET /cmd?l=0|1&t=0..100&s=-100..100&a=0|1&seq=n` at >= 10 Hz; the page sends
  even without changes (heartbeat). Out-of-range or stale (`seq` not increasing) commands are rejected.
- Console commands: `wifi <password>`, `trim <us>`, `vcal <mV>`, `status`, `test servo` (sweeps +-35 deg),
  `test esc` (refused while props may be fitted: needs the typed answer `noprops`).

## Host tests (native, no board)

State machine (boot hold, arm only at zero throttle, 500 ms link loss, low-voltage landing and re-arm threshold),
caps and soft-start ramp, pulse mapping and clamps, command parsing and rejection, battery divider maths.

## Implementation decisions (2026-12-28)

- Core pinned at `esp32:esp32` 3.3.13 (arduino-cli 1.5.1); LEDC 50 Hz at 14 bits (1.22 us per step). The ESC
  outputs use the standard 50 Hz servo-pulse frame; the ESC listing states no input-rate range, so the firmware
  stays on the standard 50 Hz frame.
- Thrust slider 0-100 % maps onto 0-80 % of the span (slider 100 % = 1800 us), so the whole slider is usable; lift
  on = 100 % (2000 us).
- Arming needs a 0 -> 1 edge of `a` inside one link session (the first command after a link loss never arms), plus
  lift off, thrust 0 and the pack above 6.6 V (7.0 V after a low-battery landing).
- `seq` must increase while the link is up; after a link loss (500 ms) a new session may start from any `seq`, so a
  reloaded page works. A stale arming command can therefore at most start a session that still needs the edge.
- `LINK_LOST` lasts one 10 ms step (motors stop), then `DISARMED` with reason "link lost".
- During `LOW_BATT` the rudder still follows steering; a page disarm or a link loss stops the lift at once.
- Extra console settings: `rudder normal|reverse` (servo mounting), `led 38|48` (DevKitC-1 v1.0 moves the RGB LED
  to GPIO48, rule 10), `wifi off`. `test esc` runs lift then thrust at 1100 us (10 %) for 2 s each with the soft start,
  needs `DISARMED`, the pack above 6.6 V and `noprops` within 15 s; any console line stops it, and the page cannot arm
  while it runs. `test servo` sweeps 1 s per segment.
- The access point starts after the 3 s boot hold; the task watchdog (2 s) resets a stuck loop.
