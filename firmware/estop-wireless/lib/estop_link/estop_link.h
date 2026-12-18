/* Wireless e-stop link logic (XIAO ESP32-C3 pair over ESP-NOW). Pure C, no libc.
 *
 * Transmitter: sends a heartbeat every 20 ms while the e-stop button is released
 * (NC contact closed). It stops at once when the button opens, and deep-sleeps if it
 * stays pressed.
 * Receiver: closes the relay only after ESTOP_CLOSE_COUNT good heartbeats in a row and
 * opens it when none arrived for ESTOP_TIMEOUT_MS. A transmitter reboot (new boot_id)
 * opens it as well.
 */
#ifndef ESTOP_LINK_H
#define ESTOP_LINK_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define ESTOP_MAGIC 0xE5
#define ESTOP_VERSION 1
#define ESTOP_PKT_LEN 12

#define ESTOP_PERIOD_MS 20
#define ESTOP_TIMEOUT_MS 200
#define ESTOP_CLOSE_COUNT 5
#define ESTOP_RELEASE_DEBOUNCE_MS 50
#define ESTOP_SLEEP_AFTER_MS 500

typedef struct {
    uint8_t pair_id;  /* tells robots apart; must match on both ends */
    uint32_t boot_id; /* random per transmitter boot */
    uint32_t seq;     /* increments every heartbeat */
} estop_hb_t;

/* magic u8, version u8, pair_id u8, rsv u8, boot_id u32, seq u32 ... crc16 is not needed:
 * ESP-NOW frames carry their own FCS and the link is encrypted (CCMP). The layout is
 * 12 bytes: magic, version, pair_id, 0, boot_id LE, seq LE. */
size_t estop_encode(const estop_hb_t *hb, uint8_t *out);
bool estop_decode(const uint8_t *buf, size_t len, uint8_t pair_id, estop_hb_t *out);

typedef struct {
    bool relay;
    bool have_link;
    uint8_t good;
    uint32_t boot_id, last_seq, last_ok_ms;
} estop_rx_t;

void estop_rx_init(estop_rx_t *r);
void estop_rx_on_packet(estop_rx_t *r, uint32_t now_ms, const estop_hb_t *hb);
bool estop_rx_tick(estop_rx_t *r, uint32_t now_ms); /* returns the relay output */

typedef enum { TX_HOLD = 0, TX_SEND = 1, TX_SLEEP = 2 } estop_tx_action_t;

typedef struct {
    bool released;      /* debounced */
    bool raw_released;
    uint32_t raw_since_ms;
} estop_tx_t;

void estop_tx_init(estop_tx_t *t, uint32_t now_ms);
/* released_raw: the NC contact reads closed this instant. */
estop_tx_action_t estop_tx_tick(estop_tx_t *t, uint32_t now_ms, bool released_raw);

#ifdef __cplusplus
}
#endif

#endif
