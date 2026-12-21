// VL53L7CX glue (stm32duino library 1.0.3, pinned in platformio.ini).

#include "tof_hw.h"

#include <Arduino.h>
#include <Preferences.h>
#include <Wire.h>
#include <vl53l7cx_class.h>

#include "config.h"
#include "tof_filter.h"

static VL53L7CX g_sensor(&Wire, PIN_TOF_LPN);
static tof_filter_t g_filter;
static portMUX_TYPE g_mux = portMUX_INITIALIZER_UNLOCKED;
static volatile bool g_have = false, g_cal_req = false;
static uint16_t g_min = TOF_NONE;
static uint32_t g_frame_ms = 0;
static bool g_ok = false;
static bool g_floor_ok = true;

static void load_baseline() {
    Preferences p;
    if (!p.begin("tof", true)) return;
    if (p.getBytesLength("base") == sizeof g_filter.base_mm) {
        p.getBytes("base", g_filter.base_mm, sizeof g_filter.base_mm);
        g_filter.calibrated = true;
    }
    p.end();
}

static void save_baseline() {
    Preferences p;
    if (!p.begin("tof", false)) return;
    p.putBytes("base", g_filter.base_mm, sizeof g_filter.base_mm);
    p.end();
}

static bool sensor_start() {
    Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL, 1000000);
    g_sensor.begin();
    if (g_sensor.vl53l7cx_init() != 0) return false;
    if (g_sensor.vl53l7cx_set_resolution(VL53L7CX_RESOLUTION_8X8) != 0) return false;
    if (g_sensor.vl53l7cx_set_ranging_frequency_hz(TOF_FREQ_HZ) != 0) return false;
    return g_sensor.vl53l7cx_start_ranging() == 0;
}

static void tof_task(void *) {
    static VL53L7CX_ResultsData r;
    static int16_t dist[TOF_ZONES];
    static uint8_t status[TOF_ZONES], ntgt[TOF_ZONES];
    for (;;) {
        if (!g_ok) {
            g_ok = sensor_start();  // retry until the sensor answers; no frames = TOF_FAULT
            if (!g_ok) { vTaskDelay(pdMS_TO_TICKS(500)); continue; }
        }
        uint8_t ready = 0;
        if (g_sensor.vl53l7cx_check_data_ready(&ready) != 0) { g_ok = false; continue; }
        if (!ready) { vTaskDelay(pdMS_TO_TICKS(5)); continue; }
        if (g_sensor.vl53l7cx_get_ranging_data(&r) != 0) { g_ok = false; continue; }
        for (int i = 0; i < TOF_ZONES; i++) {
            // one target per zone (VL53L7CX_NB_TARGET_PER_ZONE == 1)
            dist[i] = r.distance_mm[i];
            status[i] = r.target_status[i];
            ntgt[i] = r.nb_target_detected[i];
        }
        if (g_cal_req) {
            tof_calibrate(&g_filter, dist, status, ntgt, TOF_ZONES);
            save_baseline();
            g_cal_req = false;
        }
        uint16_t m = tof_obstacle_min(&g_filter, dist, status, ntgt, TOF_ZONES);
        bool floor_ok = tof_floor_ok(&g_filter, dist, status, ntgt, TOF_ZONES, TOF_MIN_FLOOR_PCT);
        portENTER_CRITICAL(&g_mux);
        g_min = m;
        g_floor_ok = floor_ok;
        g_frame_ms = millis();
        g_have = true;
        portEXIT_CRITICAL(&g_mux);
    }
}

void tof_hw_begin() {
    tof_filter_init(&g_filter, TOF_MARGIN_MM, TOF_MAX_RANGE_MM);
    load_baseline();
    xTaskCreatePinnedToCore(tof_task, "tof", 8192, nullptr, 1, nullptr, 0);
}

bool tof_hw_latest(uint16_t *min_mm, uint32_t *frame_ms, bool *calibrated, bool *floor_ok) {
    portENTER_CRITICAL(&g_mux);
    bool have = g_have;
    *min_mm = g_min;
    *frame_ms = g_frame_ms;
    *floor_ok = g_floor_ok;
    portEXIT_CRITICAL(&g_mux);
    *calibrated = g_filter.calibrated;
    return have;
}

void tof_hw_request_calibration() { g_cal_req = true; }
