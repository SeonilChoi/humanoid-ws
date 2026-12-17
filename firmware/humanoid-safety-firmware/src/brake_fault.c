#include "brake_fault.h"

#include <stddef.h>

static void trip(brake_fault_t *bf, bf_reason_t reason)
{
    bf->state = BF_FAULT;
    bf->reason = reason;
    bf->high_timing = false;
}

bool bf_bus_up(uint32_t motor_v_mv, uint32_t vbat_mv)
{
    /* 64-bit to avoid overflow; VBAT 0 (sense lost) counts as bus up,
     * which only makes supervision stricter. */
    return (uint64_t)motor_v_mv * 100u >= (uint64_t)vbat_mv * BF_BUS_UP_PERCENT;
}

void bf_init(brake_fault_t *bf)
{
    bf->state = BF_IDLE;
    bf->reason = BF_REASON_NONE;
    bf->t_mark_ms = 0;
    bf->high_since_ms = 0;
    bf->high_timing = false;
}

void bf_update(brake_fault_t *bf, const bf_input_t *in)
{
    switch (bf->state) {
    case BF_IDLE:
        /* Rule 2: contactor open, chopper may be unpowered. Ignore. */
        bf->high_timing = false;
        break;

    case BF_CHECKING:
        if (!in->line_high) {
            bf->state = BF_ARMED;
            bf->high_timing = false;
        } else if ((uint32_t)(in->now_ms - bf->t_mark_ms) > BF_CHECK_WINDOW_MS) {
            trip(bf, BF_REASON_NO_LOW_AFTER_PRECHG);
        }
        break;

    case BF_ARMED:
        if (in->line_high && bf_bus_up(in->motor_v_mv, in->vbat_mv)) {
            if (!bf->high_timing) {
                bf->high_timing = true;
                bf->high_since_ms = in->now_ms;
            } else if ((uint32_t)(in->now_ms - bf->high_since_ms) > BF_HIGH_TRIP_MS) {
                trip(bf, BF_REASON_HIGH_WHILE_BUS_UP);
            }
        } else {
            bf->high_timing = false;
        }
        break;

    case BF_FAULT:
    default:
        bf->state = BF_FAULT; /* unknown state: fail safe */
        break;
    }
}

void bf_precharge_reached(brake_fault_t *bf, uint32_t now_ms)
{
    if (bf->state == BF_IDLE) {
        bf->state = BF_CHECKING;
        bf->t_mark_ms = now_ms;
        bf->high_timing = false;
    }
}

void bf_contactor_opened(brake_fault_t *bf)
{
    if (bf->state != BF_FAULT) {
        bf->state = BF_IDLE;
        bf->high_timing = false;
    }
}

void bf_user_reset(brake_fault_t *bf)
{
    /* Back to IDLE: the next close needs a fresh precharge check. */
    bf_init(bf);
}

bool bf_pstop_requested(const brake_fault_t *bf)
{
    return bf->state == BF_FAULT || bf->state > BF_FAULT;
}

bool bf_contactor_close_allowed(const brake_fault_t *bf)
{
    return bf->state == BF_ARMED;
}

bool bf_precharge_allowed(const brake_fault_t *bf)
{
    return bf->state == BF_IDLE;
}
