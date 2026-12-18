// ARTI-H1 safety board pins and calibration. Thresholds live in safety_default_cfg()
// (lib/safety_core/safety_core.c) and are set from B2 bench measurements.
#pragma once

#define FW_MAJOR 0
#define FW_MINOR 2
#define FW_PATCH 0
#ifndef FW_GIT_HASH
#define FW_GIT_HASH "unknown"
#endif

// Not strapping pins (0, 3, 45, 46), not USB (19, 20), not octal flash/PSRAM (26-37).
#define PIN_COIL 5      // MOSFET module signal. The module's gate pull-down keeps it off in reset.
#define PIN_VMOTOR 1    // ADC1_CH0, motor-side voltage through 100k / 10k
#define PIN_I2C_SDA 8   // front ToF (STEMMA QT)
#define PIN_I2C_SCL 9
#define PIN_TOF_LPN -1  // not wired

#define SERIAL_BAUD 460800

// Divider 100k (top) / 10k (bottom): V_motor = V_pin * 11. VMOTOR_GAIN corrects resistor
// tolerance; set it from a multimeter reading during B2.
#define VMOTOR_RATIO 11.0f
#define VMOTOR_GAIN 1.000f
#define VPIN_MAX_MV 3100  // above this the bottom resistor is open: ADC fault

#define WDT_MS 200
#define STATUS_PERIOD_MS 20

#define TOF_MARGIN_MM 80      // closer than the floor baseline by this much = obstacle
#define TOF_MAX_RANGE_MM 2000
#define TOF_FREQ_HZ 15
