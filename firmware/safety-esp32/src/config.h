// ARTI-H1 safety board pins and calibration. Thresholds live in safety_default_cfg()
// (lib/safety_core/safety_core.c) and are set from B2 bench measurements.
#pragma once

#define FW_MAJOR 0
#define FW_MINOR 6
#define FW_PATCH 0
#ifndef FW_GIT_HASH
#define FW_GIT_HASH "unknown"
#endif

// Not strapping pins (0, 3, 45, 46), not USB (19, 20), not octal flash/PSRAM (26-37).
#define PIN_COIL 5      // MOSFET module signal. The module's gate pull-down keeps it off in reset.
#define PIN_VMOTOR 1    // ADC1_CH0, motor-side voltage through 100k / 10k
#define PIN_CHAIN 2     // ADC1_CH1, coil + (after the e-stops and the wireless relay) through 100k / 22k
#define PIN_I2C_SDA 8   // front ToF (STEMMA QT)
#define PIN_I2C_SCL 9
#define PIN_TOF_LPN -1  // not wired
// Safety carrier board, report and display only. An input with its wire off is reported as a
// fault of that input (never a latched fault). GPIO6 stays unused (next to PIN_COIL).
#define PIN_VBATT 10       // ADC1_CH9, battery-side voltage through 100k / 10k
#define PIN_BATT_TEMP1 7   // ADC1_CH6, NTC 10k B3950 with a 10k pull-up to 3V3
#define PIN_BATT_TEMP2 11  // ADC2_CH0: readable only because Wi-Fi is never started
#define PIN_STATUS_LED 21  // external LED, 330R on the board

#define SERIAL_BAUD 460800

// Divider 100k (top) / 10k (bottom): V_motor = V_pin * 11. VMOTOR_GAIN corrects resistor
// tolerance; set it from a multimeter reading during B2.
#define VMOTOR_RATIO 11.0f
#define VMOTOR_GAIN 1.000f
#define VPIN_MAX_MV 3100  // above this the bottom resistor is open: ADC fault

// Battery-side voltage: same divider as the motor side. Set VBATT_GAIN from a multimeter reading.
#define VBATT_RATIO 11.0f
#define VBATT_GAIN 1.000f

// Coil chain sense. Divider 100k (top) / 22k (bottom): V_chain = V_pin * 5.545 (12 V -> 2.16 V at the pin).
// The chain counts as closed above CHAIN_ON_MIN_MV; a broken sense wire reads 0 V = open (coil stays off).
#define CHAIN_RATIO 5.545f
#define CHAIN_ON_MIN_MV 8000

#define WDT_MS 200
#define STATUS_PERIOD_MS 20
#define AUX_PERIOD_MS 200
// 0 = do not read the report-only inputs (for comparing the tick gap with and without them on
// one board). The status light and the tick gap report stay. Build with -DAUX_ENABLE=0.
#ifndef AUX_ENABLE
#define AUX_ENABLE 1
#endif

#define TOF_MARGIN_MM 80      // closer than the floor baseline by this much = obstacle
#define TOF_MAX_RANGE_MM 2000
#define TOF_FREQ_HZ 15
#define TOF_MIN_FLOOR_PCT 25   // fewer baseline floor zones in view than this = blind = TOF_FAULT
