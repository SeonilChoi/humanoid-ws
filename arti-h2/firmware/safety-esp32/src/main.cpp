// ARTI-H1 safety board main loop (core 1). All decisions are in lib/safety_core;
// this file only moves bytes and pins. Wi-Fi and Bluetooth are never started.

#include <Arduino.h>
#include <esp_idf_version.h>
#include <esp_system.h>
#include <esp_task_wdt.h>

#include "aux_core.h"
#include "aux_hw.h"
#include "config.h"
#include "frame.h"
#include "safety_core.h"
#include "tof_hw.h"

static safety_t g_s;
static frame_parser_t g_parser;
static uint32_t g_last_tof_frame = 0;
static esp_aux_t g_aux;            // report only
static uint32_t g_tick_gap_max_us = 0;  // report only: longest time between two safety_tick() calls

static void send_frame(uint8_t type, const uint8_t *payload, uint8_t len) {
    uint8_t buf[FRAME_MAX_PAYLOAD + FRAME_OVERHEAD];
    size_t n = frame_encode(type, payload, len, buf, sizeof buf);
    if (n) Serial.write(buf, n);
}

static void send_hello() {
    esp_hello_t h = {};
    h.proto_major = PROTO_MAJOR;
    h.proto_minor = PROTO_MINOR;
    h.fw_major = FW_MAJOR;
    h.fw_minor = FW_MINOR;
    h.fw_patch = FW_PATCH;
    const char *g = FW_GIT_HASH;
    bool end = false;
    for (int i = 0; i < 8; i++) {
        if (!end && !g[i]) end = true;
        h.git_hash[i] = end ? ' ' : g[i];
    }
    h.reset_reason = (uint8_t)esp_reset_reason();
    uint8_t p[ESP_HELLO_LEN];
    send_frame(MSG_ESP_HELLO, p, esp_hello_pack(&h, p));
}

static bool read_vmotor(uint16_t *mv) {
    uint32_t sum = 0;
    for (int i = 0; i < 4; i++) sum += analogReadMilliVolts(PIN_VMOTOR);
    uint32_t pin_mv = sum / 4;
    float v = pin_mv * VMOTOR_RATIO * VMOTOR_GAIN;
    *mv = v > 65535.0f ? 65535 : (uint16_t)v;
    return pin_mv < VPIN_MAX_MV;
}

// Coil supply after the e-stops and the wireless relay. It does not depend on the MOSFET (low side).
static bool read_chain(bool *chain_ok) {
    uint32_t pin_mv = (analogReadMilliVolts(PIN_CHAIN) + analogReadMilliVolts(PIN_CHAIN)) / 2;
    *chain_ok = pin_mv * CHAIN_RATIO >= CHAIN_ON_MIN_MV;
    return pin_mv < VPIN_MAX_MV;
}

static void handle_frame(uint32_t now) {
    if (g_parser.type == MSG_HOST_HELLO && g_parser.len == HOST_HELLO_LEN) {
        safety_on_hello(&g_s, now, g_parser.payload[0], g_parser.payload[1]);
        send_hello();
    } else if (g_parser.type == MSG_HOST_CMD) {
        host_cmd_t c;
        if (host_cmd_unpack(g_parser.payload, g_parser.len, &c)) safety_on_cmd(&g_s, now, &c);
    }
}

static void watchdog_begin() {
#if ESP_IDF_VERSION_MAJOR >= 5
    esp_task_wdt_config_t cfg = {};
    cfg.timeout_ms = WDT_MS;
    cfg.idle_core_mask = 0;
    cfg.trigger_panic = true;  // hang -> reset -> PIN_COIL floats -> gate pull-down -> coil off
    if (esp_task_wdt_reconfigure(&cfg) != ESP_OK) esp_task_wdt_init(&cfg);
#else
    esp_task_wdt_init(1, true);
#endif
    esp_task_wdt_add(NULL);
}

void setup() {
    digitalWrite(PIN_COIL, LOW);
    pinMode(PIN_COIL, OUTPUT);
    digitalWrite(PIN_COIL, LOW);
    analogSetPinAttenuation(PIN_VMOTOR, ADC_11db);
    analogSetPinAttenuation(PIN_CHAIN, ADC_11db);

    Serial.setRxBufferSize(1024);
    Serial.begin(SERIAL_BAUD);
    frame_parser_init(&g_parser);

    safety_cfg_t cfg;
    safety_default_cfg(&cfg);
    safety_init(&g_s, &cfg, millis());

    tof_hw_begin();
    aux_hw_begin(&g_aux);
    watchdog_begin();
    send_hello();
}

void loop() {
    uint32_t now = millis();

    while (Serial.available() > 0) {
        if (frame_parser_feed(&g_parser, (uint8_t)Serial.read())) handle_frame(now);
    }

    uint16_t tof_mm;
    uint32_t tof_ms;
    bool tof_cal, tof_floor;
    if (tof_hw_latest(&tof_mm, &tof_ms, &tof_cal, &tof_floor) && tof_ms != g_last_tof_frame) {
        g_last_tof_frame = tof_ms;
        safety_on_tof(&g_s, tof_ms, tof_mm, tof_cal, tof_floor);
    }
    if (safety_take_tof_cal(&g_s)) tof_hw_request_calibration();

    uint16_t mv = 0;
    bool chain_ok = false;
    bool adc_ok = read_vmotor(&mv);
    adc_ok = read_chain(&chain_ok) && adc_ok;
    static uint32_t last_tick_us = 0;
    static bool have_tick = false;
    uint32_t tick_us = micros();
    if (have_tick && tick_us - last_tick_us > g_tick_gap_max_us) g_tick_gap_max_us = tick_us - last_tick_us;
    last_tick_us = tick_us;
    have_tick = true;
    bool coil = safety_tick(&g_s, now, mv, adc_ok, chain_ok);
    digitalWrite(PIN_COIL, coil ? HIGH : LOW);

    static uint32_t next_status = 0;
    if ((int32_t)(now - next_status) >= 0) {
        next_status = now + STATUS_PERIOD_MS;
        esp_status_t st;
        safety_status(&g_s, now, &st);
        uint8_t p[ESP_STATUS_LEN];
        send_frame(MSG_ESP_STATUS, p, esp_status_pack(&st, p));
    }

    // Report and display only, after the coil output and the status frame of this pass.
    // One input per pass, and the frame goes out only if it fits the UART buffer without waiting.
    aux_hw_led(aux_led(coil, g_s.state, g_s.hello_ok && g_s.have_cmd, now));
#if AUX_ENABLE
    aux_hw_step(&g_aux);
#endif
    static uint32_t next_aux = 0;
    if ((int32_t)(now - next_aux) >= 0) {
        next_aux = now + AUX_PERIOD_MS;
        if (Serial.availableForWrite() >= ESP_AUX_LEN + FRAME_OVERHEAD) {
            g_aux.tick_gap_max_us = g_tick_gap_max_us > 65535u ? 65535 : (uint16_t)g_tick_gap_max_us;
            uint8_t p[ESP_AUX_LEN];
            send_frame(MSG_ESP_AUX, p, esp_aux_pack(&g_aux, p));
            g_tick_gap_max_us = 0;
            g_aux.diff_max_mv[0] = g_aux.diff_max_mv[1] = g_aux.diff_max_mv[2] = 0;
        }
    }

    esp_task_wdt_reset();
    delay(1);
}
