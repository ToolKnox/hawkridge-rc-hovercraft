# RC hovercraft firmware

Firmware for the Hawkridge RC hovercraft: an ESP32-S3-DevKitC-1 drives the lift ESC, the thrust ESC (both 30 A,
servo-pulse input) and the MG90S rudder servo with 50 Hz pulses, reads the 2S pack through a 100k / 33k divider and
serves its own phone page over a Wi-Fi access point (no internet, cloud or app). Written by Hawkridge from
`docs/firmware-spec.md`. Only the Espressif Arduino core is needed (no extra libraries). MIT licence (`LICENSE`).

The firmware is compile- and unit-tested and simulated; it has not yet run on a built hovercraft.

## Files

| Path | What it is |
|---|---|
| `rc_hovercraft/rc_hovercraft.ino` | pins, LEDC pulses, ADC, on-board RGB LED, Wi-Fi access point, web server, Preferences; maps inputs and outputs only |
| `rc_hovercraft/hover_logic.h` | all behaviour: safe boot, state machine, caps and soft start, low-battery landing, battery maths, page commands, console |
| `rc_hovercraft/web_page.h` | the page served at http://192.168.4.1/ (one HTML file) |
| `rc_hovercraft/config.h` | every constant (pulses, caps, timings, voltages) |
| `rc_hovercraft/pins.h` | ESP32-S3 pin map (same as `docs/wiring.svg`) |
| `host-tests/` | native unit tests (`make -C firmware/host-tests`, `make ... rtl`), `mutate.sh`, and `serve_page.py` + `api_server.cpp` to try the page on a computer |
| `wokwi/` | Wokwi simulation (`diagram.json`, `wokwi.toml`) |
| `.github/workflows/firmware.yml` | CI: host tests, forced-order run, sanitizers, mutation check, compile for the ESP32-S3 |

## Pins

| GPIO | Signal | Header |
|---|---|---|
| 4 | lift ESC signal | J1-4 |
| 5 | thrust ESC signal | J1-5 |
| 6 | rudder servo signal | J1-6 |
| 1 | pack voltage (divider middle) | J3-4 |
| 38 | on-board RGB LED (GPIO48 on v1.0 boards: `led 48`) | on board |

## Build and flash

Props off for everything in this section. Flash and use the console through the board's USB port marked **USB**
(the ESP32-S3's own USB; 115200 baud, newline). The sketch needs **USB CDC On Boot: Enabled**, otherwise the console
is silent. The pack may stay unplugged while flashing (the board then runs from USB; the 1N5819 keeps USB power out of
the buck).

```
arduino-cli config add board_manager.additional_urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli core update-index
arduino-cli core install esp32:esp32@3.3.13
arduino-cli compile --fqbn esp32:esp32:esp32s3:CDCOnBoot=cdc firmware/rc_hovercraft
arduino-cli upload -p <port> --fqbn esp32:esp32:esp32s3:CDCOnBoot=cdc firmware/rc_hovercraft
```

Arduino IDE: add the URL above under Preferences > Additional boards manager URLs, install "esp32 by Espressif
Systems" 3.3.13, open `rc_hovercraft/rc_hovercraft.ino`, choose Tools > Board > esp32 > "ESP32S3 Dev Module", set
Tools > USB CDC On Boot > **Enabled**, keep the other defaults and upload. If the upload does not start, hold BOOT,
tap RESET, release BOOT, upload again, then tap RESET.

## First start (props off)

1. After a reset both ESC pins get 1000 us and the rudder its centre for 3 s (the ESCs arm on zero throttle and
   beep); the LED is yellow, then green (DISARMED). Type `help` in the serial monitor.
2. `wifi <password>` (8-63 characters, no spaces) stores the password and starts the access point `hover-XXXX`.
   There is no default password; without one the access point stays off. `wifi off` removes it.
3. Plug the pack in. `status` shows the pack voltage. Measure the pack with a multimeter and type `vcal <mV>`
   (for example `vcal 7920`); the factor must lie between 0.8 and 1.2, otherwise check the divider.
4. `test servo` sweeps the rudder centre, +35, -35 degrees, centre. If the rudder is not straight at the centre,
   `trim <us>` (-100..100). If the page's steering turns the wrong way, `rudder reverse`.
5. `test esc` asks for `noprops`: then the lift motor runs at 10 % for 2 s, a pause, the thrust motor at 10 % for
   2 s. Check the directions (lift air down through the floor, thrust air backwards); swap two motor leads to
   reverse one. Any line stops the test.
6. Join `hover-XXXX` on the phone and open http://192.168.4.1/. Arm, switch lift on (it ramps up over 4 s), give a
   little thrust, disarm. Then switch the phone's Wi-Fi off while lift runs: both motors stop within half a second.
7. Board variant: if the on-board LED stays dark, the board is a v1.0 (LED on GPIO48): type `led 48`.

## Using it

Page: **ARM / DISARM**, **LIFT ON / OFF**, thrust slider 0-100 % (100 % = the 80 % thrust cap), steering slider
(springs back to centre when released), pack voltage, state and link. The page sends its controls every 100 ms
(`GET /cmd?l=0|1&t=0..100&s=-100..100&a=0|1&seq=n`); out-of-range or stale (`seq` not increasing) commands are
rejected. `GET /state` returns the same JSON without acting.

- Arming needs lift off, thrust 0, the pack above 6.6 V and a fresh press of ARM (a page that just reconnected never
  arms by itself).
- Lift goes to full and thrust to the slider, each ramping up by at most 25 % per second; down is immediate.
- No valid command for 500 ms (phone out of range, page closed, Wi-Fi off): both motors stop, rudder centre,
  DISARMED. Arm again on the page.
- Pack below 6.6 V for 2 s: thrust stops at once, lift ramps down over 2 s, DISARMED; arming is refused until the
  pack reads 7.0 V again. The page warns below 7.0 V. The BMS cut-off stays the last line of protection.

LED: yellow boot, green disarmed, red/yellow blinking pack low, red armed, magenta blinking low-battery landing, blue
console test.

## Console

`help`, `status`, `wifi <password>|off`, `trim <us>`, `vcal <mV>`, `rudder normal|reverse`, `led 38|48`,
`test servo`, `test esc` (then `noprops`). Lines longer than 80 characters are refused. Settings are stored in
Preferences (NVS) and survive a reset. The Wi-Fi password is never printed.

## Safe defaults

- First lines of `setup()`: all three signal pins LOW, LEDC attached (duty 0), then 1000 us on both ESCs and the
  trimmed centre on the rudder. No other pulse is sent before the 3 s boot hold ends; Wi-Fi starts after it.
- Every pulse is clamped: ESCs 1000-2000 us with the lift cap 100 % and the thrust cap 80 %, rudder 1306-1694 us.
- Task watchdog 2 s: a stuck loop resets the board; the pins go LOW at reset and the safe boot runs again.

## Tests and simulation

```
make -C firmware/host-tests                 # native unit tests
make -C firmware/host-tests rtl             # same tests, right side of every comparison evaluated first
bash firmware/host-tests/mutate.sh          # every seeded bug must fail the tests
python3 firmware/host-tests/serve_page.py   # the page on http://127.0.0.1:8080/ with a host build of the API
```

`serve_page.py` also offers `GET /host/pack?mv=6500` (simulated pack voltage) and `GET /host/out` (the three pulse
widths).

Wokwi: compile with `--output-dir firmware/build`, then open `firmware/wokwi/` in Wokwi for VS Code. The diagram has
the board, three servos and a potentiometer standing in for the pack divider (569 = 7.4 V; turn it down to see the
low-battery behaviour). Wokwi has no brushless ESC or motor (the two ESC outputs drive servos as stand-ins: 1000 us =
one end, 2000 us = the other), no BMS, buck or fuse, and Wokwi documents only Wi-Fi station mode, so the access
point and the page cannot be reached there (the page is tested with `serve_page.py`). Use the serial console in the
simulation.
