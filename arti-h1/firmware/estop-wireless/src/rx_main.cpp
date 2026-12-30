// Wireless e-stop receiver (XIAO ESP32-C3 on the robot).
//
// Wiring: D2 (GPIO4) -> relay module IN (jumper set to High trigger), with an external
// 10k pull-down from D2 to GND so the relay stays off while the C3 boots or resets.
// The relay NO contact is in series with the contactor coil chain.
// Relay closes after 5 good heartbeats in a row; opens when none arrived for 200 ms,
// when the transmitter reboots, or when this board resets or hangs (task watchdog).

#include <esp_idf_version.h>
#include <esp_task_wdt.h>

#include "estop_espnow.h"
#include "estop_link.h"

static const int kRelayPin = D2;  // GPIO4, not a strapping pin
static const uint32_t kWdtMs = 250;

static estop_rx_t g_rx;
static portMUX_TYPE g_mux = portMUX_INITIALIZER_UNLOCKED;
static volatile uint32_t g_rejected = 0;

static void on_packet(const uint8_t *mac, const uint8_t *data, int len) {
    if (len < 0 || memcmp(mac, kTxMac, 6) != 0) { g_rejected++; return; }
    estop_hb_t hb;
    if (!estop_decode(data, (size_t)len, ESTOP_PAIR_ID, &hb)) { g_rejected++; return; }
    uint32_t now = millis();
    portENTER_CRITICAL(&g_mux);
    estop_rx_on_packet(&g_rx, now, &hb);
    portEXIT_CRITICAL(&g_mux);
}

#if ESP_ARDUINO_VERSION_MAJOR >= 3
static void on_recv(const esp_now_recv_info_t *info, const uint8_t *data, int len) { on_packet(info->src_addr, data, len); }
#else
static void on_recv(const uint8_t *mac, const uint8_t *data, int len) { on_packet(mac, data, len); }
#endif

static void watchdog_begin() {
#if ESP_IDF_VERSION_MAJOR >= 5
    esp_task_wdt_config_t cfg = {};
    cfg.timeout_ms = kWdtMs;
    cfg.idle_core_mask = 0;
    cfg.trigger_panic = true;  // panic -> reset -> GPIO released -> relay off
    if (esp_task_wdt_reconfigure(&cfg) != ESP_OK) esp_task_wdt_init(&cfg);
#else
    esp_task_wdt_init(1, true);  // IDF 4 allows whole seconds only
#endif
    esp_task_wdt_add(NULL);
}

void setup() {
    digitalWrite(kRelayPin, LOW);
    pinMode(kRelayPin, OUTPUT);
    digitalWrite(kRelayPin, LOW);
    Serial.begin(115200);
    estop_rx_init(&g_rx);
    bool ok = estop_espnow_begin(kTxMac) && esp_now_register_recv_cb(on_recv) == ESP_OK;
    Serial.printf("estop rx: mac %s, pair %d, link %s\n", WiFi.macAddress().c_str(), ESTOP_PAIR_ID,
                  ok ? "ok" : "FAILED");
    watchdog_begin();
    // If ESP-NOW failed, no packet ever arrives and the relay stays off.
}

void loop() {
    uint32_t now = millis();
    portENTER_CRITICAL(&g_mux);
    bool relay = estop_rx_tick(&g_rx, now);
    portEXIT_CRITICAL(&g_mux);
    digitalWrite(kRelayPin, relay ? HIGH : LOW);
    esp_task_wdt_reset();

    static uint32_t next_log = 0;
    if ((int32_t)(now - next_log) >= 0) {
        next_log = now + 1000;
        Serial.printf("relay %d rejected %lu\n", relay ? 1 : 0, (unsigned long)g_rejected);
    }
    delay(1);
}
