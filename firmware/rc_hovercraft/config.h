// RC hovercraft firmware - every constant (docs/firmware-spec.md). Copyright (c) 2026 Hawkridge. MIT licence,
// see firmware/LICENSE.
#pragma once
#include <stdint.h>

#define FW_VERSION "1.0.0"

namespace hov {

// Loop step
static const uint32_t TICK_MS = 10;  // 100 Hz control step

// Servo pulses (spec "Outputs"): 50 Hz frame, 1000-2000 us, 1000 = stop
static const uint32_t PWM_HZ = 50;         // ESC and servo frame (standard servo-pulse input)
static const uint32_t PWM_BITS = 14;       // LEDC resolution at 50 Hz: 20000 us / 16384 = 1.22 us per step
static const uint32_t FRAME_US = 1000000u / PWM_HZ;
static const uint16_t ESC_MIN_US = 1000;   // stop
static const uint16_t ESC_MAX_US = 2000;
static const uint16_t RUD_CENTRE_US = 1500;
static const uint16_t RUD_MIN_US = 1306;   // -35 deg at 5.56 us per degree (MG90S datasheet S27a)
static const uint16_t RUD_MAX_US = 1694;   // +35 deg
static const uint16_t RUD_THROW_US = 194;  // steering 100 % = 194 us from centre
static const int16_t TRIM_MAX_US = 100;    // trim clamped to +-100 us

// Throttle caps in percent of the 1000-2000 us span (cad/params.py): the thrust slider's 100 % is the cap
static const uint16_t LIFT_CAP_PCT = 100;
static const uint16_t THRUST_CAP_PCT = 80;

// Soft start: up at most 25 % of the span per second (250 us/s); down at once. Pulses kept in centi-us.
static const uint32_t RAMP_CUS_PER_MS = 25;  // 0.25 us per ms

// States and timeouts
static const uint32_t BOOT_HOLD_MS = 3000;    // ESCs arm on zero throttle
static const uint32_t LINK_TIMEOUT_MS = 500;  // no valid command for 500 ms -> stop, disarm
static const uint32_t LOWBATT_HOLD_MS = 2000; // below the cut-off for 2 s -> landing
static const uint32_t LANDING_MS = 2000;      // lift ramps down over 2 s

// Battery (spec "Battery sense"): 100k / 33k divider, median of 5 samples every 50 ms
static const uint32_t VBAT_SAMPLE_MS = 50;
static const uint32_t DIV_TOP_OHM = 100000;
static const uint32_t DIV_BOT_OHM = 33000;
static const uint16_t CUTOFF_MV = 6600;    // 3.3 V per cell
static const uint16_t REARM_MV = 7000;     // arming after a low-battery landing; page warning below this
static const uint16_t CAL_MIN = 800;       // calibration factor in permille
static const uint16_t CAL_MAX = 1200;
static const uint16_t VCAL_MIN_MV = 5000;  // multimeter reading accepted by `vcal`
static const uint16_t VCAL_MAX_MV = 9000;

// Console tests
static const uint32_t TEST_SERVO_SEG_MS = 1000;  // centre -> +35 -> -35 -> centre, 1 s per segment
static const uint32_t TEST_ESC_CONFIRM_MS = 15000;
static const uint16_t TEST_ESC_US = 1100;        // 10 % of the span
static const uint32_t TEST_ESC_RUN_MS = 2000;
static const uint32_t TEST_ESC_GAP_MS = 1000;

// Console and Wi-Fi
static const int LINE_MAX_CHARS = 80;
static const int PW_MIN = 8;
static const int PW_MAX = 63;

// Status LED (on-board RGB): GPIO38 on DevKitC-1 v1.1, GPIO48 on v1.0 boards (setting `led 38|48`)
static const uint8_t LED_PIN_DEF = 38;
static const uint8_t LED_PIN_ALT = 48;
static const uint8_t LED_LEVEL = 24;  // 0-255, dim

}  // namespace hov
