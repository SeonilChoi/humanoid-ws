#include "aux_hw.h"

#include <Arduino.h>

#include "aux_core.h"
#include "config.h"
#include "safety_codes.h"

static const uint8_t kPin[3] = {PIN_VBATT, PIN_BATT_TEMP1, PIN_BATT_TEMP2};
static const uint8_t kValid[3] = {AUX_BATT_VALID, AUX_TEMP1_VALID, AUX_TEMP2_VALID};
static const uint8_t kFault[3] = {AUX_BATT_FAULT, AUX_TEMP1_FAULT, AUX_TEMP2_FAULT};
static uint8_t g_next = 0;

void aux_hw_begin(esp_aux_t *aux) {
    digitalWrite(PIN_STATUS_LED, LOW);
    pinMode(PIN_STATUS_LED, OUTPUT);
    for (int i = 0; i < 3; i++) analogSetPinAttenuation(kPin[i], ADC_11db);
    aux->batt_mv = 0;
    aux->temp_dc[0] = aux->temp_dc[1] = AUX_TEMP_NONE_DC;
    aux->flags = 0;
    aux->tick_gap_max_us = 0;
    aux->diff_max_mv[0] = aux->diff_max_mv[1] = aux->diff_max_mv[2] = 0;
}

void aux_hw_step(esp_aux_t *aux) {
    uint8_t i = g_next;
    g_next = (uint8_t)((g_next + 1) % 3);
    uint16_t a = (uint16_t)analogReadMilliVolts(kPin[i]);
    uint16_t b = (uint16_t)analogReadMilliVolts(kPin[i]);
    uint16_t diff = a > b ? (uint16_t)(a - b) : (uint16_t)(b - a);
    if (diff > aux->diff_max_mv[i]) aux->diff_max_mv[i] = diff;

    bool ok;
    if (i == 0) {
        uint16_t pin_mv = 0;
        ok = aux_batt_pin_mv(a, b, &pin_mv);
        float v = pin_mv * VBATT_RATIO * VBATT_GAIN;
        aux->batt_mv = !ok ? 0 : (v > 65535.0f ? 65535 : (uint16_t)v);
    } else {
        int16_t dc = AUX_TEMP_NONE_DC;
        ok = aux_ntc_dc(a, b, &dc);
        aux->temp_dc[i - 1] = ok ? dc : (int16_t)AUX_TEMP_NONE_DC;
    }
    aux->flags = (uint8_t)((aux->flags & ~(kValid[i] | kFault[i])) | (ok ? kValid[i] : kFault[i]));
}

void aux_hw_led(bool on) { digitalWrite(PIN_STATUS_LED, on ? HIGH : LOW); }
