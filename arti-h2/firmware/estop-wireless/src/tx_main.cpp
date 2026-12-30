// Wireless e-stop transmitter (handheld XIAO ESP32-C3).
//
// Wiring: e-stop NC contact (terminals 1 and 3) between D1 (GPIO3) and GND, plus an
// external 100k pull-up from D1 to 3V3 so the input is defined in deep sleep.
// Released: NC closed, D1 = LOW -> send heartbeats. Pressed or wire broken: D1 = HIGH ->
// stop sending at once; after 0.5 s pressed, deep sleep until D1 goes LOW again.
// There is no power switch: pressing the button is how the transmitter is turned off.

#include <esp_random.h>
#include <esp_sleep.h>

#include "estop_espnow.h"
#include "estop_link.h"

static const gpio_num_t kButtonGpio = GPIO_NUM_3;  // XIAO D1

static estop_tx_t g_tx;
static estop_hb_t g_hb;
static bool g_link_ok = false;
static uint32_t g_next_send = 0;

static void go_to_sleep() {
    esp_now_deinit();
    WiFi.mode(WIFI_OFF);
    esp_deep_sleep_enable_gpio_wakeup(1ULL << kButtonGpio, ESP_GPIO_WAKEUP_GPIO_LOW);
    esp_deep_sleep_start();
}

void setup() {
    pinMode(kButtonGpio, INPUT_PULLUP);
    Serial.begin(115200);
    g_link_ok = estop_espnow_begin(kRxMac);
    g_hb.pair_id = ESTOP_PAIR_ID;
    g_hb.boot_id = esp_random();
    g_hb.seq = 0;
    estop_tx_init(&g_tx, millis());
    Serial.printf("estop tx: mac %s, pair %d, link %s\n", WiFi.macAddress().c_str(), ESTOP_PAIR_ID,
                  g_link_ok ? "ok" : "FAILED");
}

void loop() {
    uint32_t now = millis();
    bool released = digitalRead(kButtonGpio) == LOW;
    estop_tx_action_t a = estop_tx_tick(&g_tx, now, released);
    if (a == TX_SLEEP) go_to_sleep();
    if (a == TX_SEND && g_link_ok && (int32_t)(now - g_next_send) >= 0) {
        g_next_send = now + ESTOP_PERIOD_MS;
        g_hb.seq++;
        uint8_t buf[ESTOP_PKT_LEN];
        estop_encode(&g_hb, buf);
        esp_now_send(kRxMac, buf, sizeof buf);
    }
    delay(1);
}
