#include "safety_core.h"

void safety_default_cfg(safety_cfg_t *c) {
    /* Starting values; the real ones are set from B2 bench measurements. */
    c->hb_timeout_ms = 100;   /* 5 missed frames at 50 Hz */
    c->v_on_min_mv = 15000;   /* below the lowest loaded pack voltage */
    c->v_off_max_mv = 5000;
    c->t_on_ms = 300;
    c->t_drop_ms = 20;
    c->t_off_ms = 3000;       /* driver capacitors decay; measure in B2 */
    c->v_low_mv = 19800;      /* 6S: 3.3 V per cell */
    c->tof_stop_mm = 400;
    c->tof_timeout_ms = 300;
    c->t_chain_ms = 2;
}

static void drop_link(safety_t *s) {
    s->hello_ok = false;
    s->have_cmd = false;
    s->rearm_base_valid = false;
    s->rearm_pending = false;
    s->flags = 0;
}

void safety_init(safety_t *s, const safety_cfg_t *cfg, uint32_t now) {
    uint8_t *p = (uint8_t *)s;
    for (size_t i = 0; i < sizeof(*s); i++) p[i] = 0;
    s->cfg = *cfg;
    s->state = ST_TRIPPED;
    s->trip_reason = TRIP_RESET;
    s->coil = false;
    s->state_since_ms = s->coil_off_ms = now;
    s->tof_min_mm = 0xFFFF;
    drop_link(s);
}

bool safety_on_hello(safety_t *s, uint32_t now, uint8_t major, uint8_t minor) {
    (void)now;
    (void)minor;
    if (major != PROTO_MAJOR) {
        drop_link(s);
        return false;
    }
    if (!s->hello_ok) {
        s->hello_ok = true;
        s->have_cmd = false;
        s->rearm_base_valid = false;
    }
    return true;
}

void safety_on_cmd(safety_t *s, uint32_t now, const host_cmd_t *c) {
    if (!s->hello_ok) return; /* commands before a matching hello are ignored */
    if (!s->have_cmd || c->counter != s->last_counter) {
        s->last_counter = c->counter;
        s->counter_change_ms = now;
    }
    s->have_cmd = true;
    if ((c->flags & CMD_TOF_CAL) && !(s->flags & CMD_TOF_CAL)) s->tof_cal_req = true;
    s->mode = c->mode;
    s->flags = c->flags;
    /* The first rearm_seq after (re)connecting is a baseline, never an edge:
     * a reset ESP32 or a restarted host must not re-arm by itself. */
    if (!s->rearm_base_valid) {
        s->rearm_base = c->rearm_seq;
        s->rearm_base_valid = true;
    } else if (c->rearm_seq != s->rearm_base) {
        s->rearm_base = c->rearm_seq;
        s->rearm_pending = true;
    }
}

void safety_on_tof(safety_t *s, uint32_t now, uint16_t min_mm, bool calibrated, bool floor_ok) {
    s->tof_seen = true;
    s->tof_cal = calibrated;
    s->tof_floor_ok = floor_ok;
    s->tof_min_mm = min_mm;
    s->tof_last_ms = now;
}

bool safety_take_tof_cal(safety_t *s) {
    bool r = s->tof_cal_req;
    s->tof_cal_req = false;
    return r;
}

static void trip(safety_t *s, uint32_t now, uint8_t reason) {
    if (s->coil) s->coil_off_ms = now;
    s->coil = false;
    s->state = ST_TRIPPED;
    s->trip_reason = reason;
    s->state_since_ms = now;
    s->low_active = false;
    s->chain_low_active = false;
}

/* true once the coil chain has read open for t_chain_ms */
static bool chain_lost(safety_t *s, uint32_t now, bool chain_ok) {
    if (chain_ok) {
        s->chain_low_active = false;
        return false;
    }
    if (!s->chain_low_active) {
        s->chain_low_active = true;
        s->chain_low_since_ms = now;
    }
    return (uint32_t)(now - s->chain_low_since_ms) >= s->cfg.t_chain_ms;
}

static bool host_fresh(const safety_t *s, uint32_t now) {
    return s->hello_ok && s->have_cmd && (uint32_t)(now - s->counter_change_ms) <= s->cfg.hb_timeout_ms;
}

bool safety_tick(safety_t *s, uint32_t now, uint16_t mv, bool adc_ok, bool chain_ok) {
    const safety_cfg_t *c = &s->cfg;
    s->motor_mv = mv;
    if (!adc_ok) s->faults |= FAULT_ADC;

    bool fresh = host_fresh(s, now);
    if (!fresh && s->have_cmd) drop_link(s); /* stale host: require a new hello */
    bool power_req = fresh && (s->flags & CMD_POWER_REQ);

    if (s->faults) {
        if (s->state != ST_FAULT) {
            trip(s, now, TRIP_FAULT);
            s->state = ST_FAULT;
        }
    }

    switch (s->state) {
    case ST_FAULT:
        s->coil = false;
        break;

    case ST_TRIPPED:
        s->coil = false;
        if (mv > c->v_off_max_mv && (uint32_t)(now - s->coil_off_ms) > c->t_off_ms) {
            s->faults |= FAULT_WELD;
            s->state = ST_FAULT;
            s->trip_reason = TRIP_FAULT;
            break;
        }
        if (s->rearm_pending && power_req && mv <= c->v_off_max_mv) {
            if (!chain_ok) { /* an e-stop is still pressed: refuse and say why */
                s->trip_reason = TRIP_CHAIN_OPEN;
                break;
            }
            s->chain_low_active = false;
            s->coil = true;
            s->state = ST_ARMING;
            s->trip_reason = TRIP_NONE;
            s->state_since_ms = now;
        }
        break;

    case ST_ARMING:
        if (!fresh) { trip(s, now, TRIP_HB_TIMEOUT); break; }
        if (!power_req) { trip(s, now, TRIP_HOST_OFF); break; }
        if (chain_lost(s, now, chain_ok)) { trip(s, now, TRIP_CHAIN_OPEN); break; }
        if (mv >= c->v_on_min_mv) {
            s->state = ST_ARMED;
            s->state_since_ms = now;
            s->low_active = false;
        } else if ((uint32_t)(now - s->state_since_ms) > c->t_on_ms) {
            trip(s, now, TRIP_ARM_FAIL);
        }
        break;

    case ST_ARMED:
        if (!fresh) { trip(s, now, TRIP_HB_TIMEOUT); break; }
        if (!power_req) { trip(s, now, TRIP_HOST_OFF); break; }
        if (chain_lost(s, now, chain_ok)) { trip(s, now, TRIP_CHAIN_OPEN); break; }
        if (mv < c->v_on_min_mv) {
            if (!s->low_active) { s->low_active = true; s->low_since_ms = now; }
            else if ((uint32_t)(now - s->low_since_ms) >= c->t_drop_ms) { trip(s, now, TRIP_CHAIN_OPEN); break; }
        } else {
            s->low_active = false;
        }
        break;

    default:
        trip(s, now, TRIP_FAULT);
        s->state = ST_FAULT;
        break;
    }

    s->rearm_pending = false; /* an edge counts only in the tick it arrives */
    return s->coil;
}

void safety_status(const safety_t *s, uint32_t now, esp_status_t *o) {
    const safety_cfg_t *c = &s->cfg;
    uint32_t age = s->tof_seen ? (uint32_t)(now - s->tof_last_ms) : 0xFFFFu;
    uint8_t f = 0;
    if (!s->tof_seen || age > c->tof_timeout_ms || !s->tof_floor_ok) f |= STOP_TOF_FAULT;
    else if (s->tof_min_mm < c->tof_stop_mm) f |= STOP_TOF_NEAR;
    if (s->tof_seen && !s->tof_cal) f |= STOP_TOF_UNCAL;
    if (s->state == ST_ARMED && s->motor_mv < c->v_low_mv) f |= STOP_BATT_LOW;
    if (!s->coil) f |= STOP_POWER_OFF;

    o->state = s->state;
    o->trip_reason = s->trip_reason;
    o->faults = s->faults;
    o->stop_flags = f;
    o->coil = s->coil ? 1 : 0;
    o->motor_mv = s->motor_mv;
    o->tof_min_mm = s->tof_seen ? s->tof_min_mm : 0xFFFF;
    o->tof_age_ms = (uint16_t)(age > 0xFFFF ? 0xFFFF : age);
    o->uptime_ms = now;
}
