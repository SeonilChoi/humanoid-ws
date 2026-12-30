#include "estop_link.h"

static void put32(uint8_t *o, uint32_t v) {
    o[0] = (uint8_t)v;
    o[1] = (uint8_t)(v >> 8);
    o[2] = (uint8_t)(v >> 16);
    o[3] = (uint8_t)(v >> 24);
}

static uint32_t get32(const uint8_t *i) {
    return (uint32_t)i[0] | ((uint32_t)i[1] << 8) | ((uint32_t)i[2] << 16) | ((uint32_t)i[3] << 24);
}

size_t estop_encode(const estop_hb_t *hb, uint8_t *o) {
    o[0] = ESTOP_MAGIC;
    o[1] = ESTOP_VERSION;
    o[2] = hb->pair_id;
    o[3] = 0;
    put32(o + 4, hb->boot_id);
    put32(o + 8, hb->seq);
    return ESTOP_PKT_LEN;
}

bool estop_decode(const uint8_t *b, size_t len, uint8_t pair_id, estop_hb_t *out) {
    if (len != ESTOP_PKT_LEN || b[0] != ESTOP_MAGIC || b[1] != ESTOP_VERSION || b[2] != pair_id) return false;
    out->pair_id = b[2];
    out->boot_id = get32(b + 4);
    out->seq = get32(b + 8);
    return true;
}

void estop_rx_init(estop_rx_t *r) {
    r->relay = false;
    r->have_link = false;
    r->good = 0;
    r->boot_id = r->last_seq = r->last_ok_ms = 0;
}

void estop_rx_on_packet(estop_rx_t *r, uint32_t now, const estop_hb_t *hb) {
    if (!r->have_link || hb->boot_id != r->boot_id) {
        /* first packet, or the transmitter rebooted: start counting again */
        r->have_link = true;
        r->boot_id = hb->boot_id;
        r->last_seq = hb->seq;
        r->good = 1;
        r->relay = false;
        r->last_ok_ms = now;
        return;
    }
    if (hb->seq <= r->last_seq) return; /* duplicate or replay */
    r->last_seq = hb->seq;
    r->last_ok_ms = now;
    if (r->good < 255) r->good++;
}

bool estop_rx_tick(estop_rx_t *r, uint32_t now) {
    if (!r->have_link || (uint32_t)(now - r->last_ok_ms) > ESTOP_TIMEOUT_MS) {
        r->good = 0;
        r->relay = false;
        r->have_link = false;
        return false;
    }
    r->relay = r->good >= ESTOP_CLOSE_COUNT;
    return r->relay;
}

void estop_tx_init(estop_tx_t *t, uint32_t now) {
    t->released = false;
    t->raw_released = false;
    t->raw_since_ms = now;
}

estop_tx_action_t estop_tx_tick(estop_tx_t *t, uint32_t now, bool raw) {
    if (raw != t->raw_released) {
        t->raw_released = raw;
        t->raw_since_ms = now;
    }
    uint32_t held = (uint32_t)(now - t->raw_since_ms);
    if (!raw) {
        t->released = false; /* pressed or wire broken: stop at once */
        return held >= ESTOP_SLEEP_AFTER_MS ? TX_SLEEP : TX_HOLD;
    }
    if (!t->released && held >= ESTOP_RELEASE_DEBOUNCE_MS) t->released = true;
    return t->released ? TX_SEND : TX_HOLD;
}
