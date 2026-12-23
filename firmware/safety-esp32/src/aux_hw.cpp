#include "aux_hw.h"

#include <Arduino.h>
#include <driver/gpio.h>

#include "aux_core.h"
#include "config.h"
#include "safety_codes.h"

static const uint8_t kTempPin[2] = {PIN_BATT_TEMP1, PIN_BATT_TEMP2};
static const uint8_t kTempValid[2] = {AUX_TEMP1_VALID, AUX_TEMP2_VALID};
static const uint8_t kTempFault[2] = {AUX_TEMP1_FAULT, AUX_TEMP2_FAULT};
static bool g_batt_fitted = false;
static bool g_temp_fitted[2] = {false, false};

static uint16_t read_mv(uint8_t pin) {
    return (uint16_t)((analogReadMilliVolts(pin) + analogReadMilliVolts(pin)) / 2);
}

// A pin with nothing on it follows the internal pulls; a fitted input does not. The pulls are
// only on during this probe: they would shift the readings.
static bool probe_fitted(uint8_t pin) {
    analogSetPinAttenuation(pin, ADC_11db);
    analogReadMilliVolts(pin);  // the first read hands the pin to the ADC
    gpio_set_pull_mode((gpio_num_t)pin, GPIO_PULLDOWN_ONLY);
    delay(5);
    uint16_t pd = read_mv(pin);
    gpio_set_pull_mode((gpio_num_t)pin, GPIO_PULLUP_ONLY);
    delay(5);
    uint16_t pu = read_mv(pin);
    gpio_set_pull_mode((gpio_num_t)pin, GPIO_FLOATING);
    delay(5);
    return aux_input_fitted(pd, pu);
}

void aux_hw_begin() {
    digitalWrite(PIN_STATUS_LED, LOW);
    pinMode(PIN_STATUS_LED, OUTPUT);
    g_batt_fitted = probe_fitted(PIN_VBATT);
    for (int i = 0; i < 2; i++) g_temp_fitted[i] = probe_fitted(kTempPin[i]);
}

void aux_hw_read(esp_aux_t *out) {
    out->batt_mv = 0;
    out->temp_dc[0] = out->temp_dc[1] = AUX_TEMP_NONE_DC;
    out->flags = 0;
    if (g_batt_fitted) {
        uint16_t pin_mv = read_mv(PIN_VBATT);
        if (pin_mv >= VPIN_MAX_MV) {
            out->flags |= AUX_BATT_FAULT;
        } else {
            float v = pin_mv * VBATT_RATIO * VBATT_GAIN;
            out->batt_mv = v > 65535.0f ? 65535 : (uint16_t)v;
            out->flags |= AUX_BATT_VALID;
        }
    }
    for (int i = 0; i < 2; i++) {
        if (!g_temp_fitted[i]) continue;
        int16_t dc;
        if (aux_ntc_dc(read_mv(kTempPin[i]), &dc)) {
            out->temp_dc[i] = dc;
            out->flags |= kTempValid[i];
        } else {
            out->flags |= kTempFault[i];
        }
    }
}

void aux_hw_led(bool on) { digitalWrite(PIN_STATUS_LED, on ? HIGH : LOW); }
