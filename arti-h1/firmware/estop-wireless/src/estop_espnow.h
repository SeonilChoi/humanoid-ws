// ESP-NOW setup shared by the transmitter and the receiver.
#pragma once

#include <Arduino.h>
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>

#include "estop_secrets.h"

static const uint8_t kTxMac[6] = ESTOP_TX_MAC;
static const uint8_t kRxMac[6] = ESTOP_RX_MAC;
static const uint8_t kPmk[16] = ESTOP_PMK;
static const uint8_t kLmk[16] = ESTOP_LMK;

// Starts Wi-Fi in station mode on the fixed channel and adds the other board as an
// encrypted peer. Returns false on any error; the caller then stays in the safe state.
static bool estop_espnow_begin(const uint8_t *peer_mac) {
    WiFi.mode(WIFI_STA);
    WiFi.disconnect();
    if (esp_wifi_set_channel(ESTOP_CHANNEL, WIFI_SECOND_CHAN_NONE) != ESP_OK) return false;
    if (esp_now_init() != ESP_OK) return false;
    if (esp_now_set_pmk(kPmk) != ESP_OK) return false;
    esp_now_peer_info_t p = {};
    memcpy(p.peer_addr, peer_mac, 6);
    p.channel = ESTOP_CHANNEL;
    p.ifidx = WIFI_IF_STA;
    p.encrypt = true;
    memcpy(p.lmk, kLmk, 16);
    return esp_now_add_peer(&p) == ESP_OK;
}
