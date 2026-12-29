// RC hovercraft - ESP32-S3-DevKitC-1 pin map. Same as docs/firmware-spec.md and docs/wiring.svg (cad/wiring.py).
// Copyright (c) 2026 Hawkridge. MIT licence, see firmware/LICENSE.
#pragma once

#define PIN_ESC_LIFT 4     // J1-4, 50 Hz servo pulse (LEDC)
#define PIN_ESC_THRUST 5   // J1-5, 50 Hz servo pulse (LEDC)
#define PIN_RUDDER 6       // J1-6, 50 Hz servo pulse (LEDC)
#define PIN_VBAT_SENSE 1   // J3-4, ADC1_CH0, 100k / 33k divider
#define PIN_STATUS_LED 38  // on-board RGB LED (v1.1); `led 48` for v1.0 boards
