/*
 * BRAKE_FAULT supervision for the safety MCU.
 *
 * Signal: brake chopper board (3-C) J12-2 -> safety board J21-8 -> PC7.
 * Open drain on the chopper side, no pull-up on the safety board:
 * PC7 runs with the internal pull-up. Low = chopper OK, High = fault
 * (duty too high, brake resistor too hot, chopper unpowered, wire off).
 *
 * Rules (hardware/humanoid-safety-board/DESIGN_NOTES.md, firmware list):
 *  1. While the bus is up (MOTOR_V >= 90 % of VBAT), High for more than
 *     BF_HIGH_TRIP_MS is a protective stop: open the contactor.
 *  2. While the bus is down the chopper has no supply and the line is
 *     High: ignore it.
 *  3. After precharge reaches 90 %, the line must go Low within
 *     BF_CHECK_WINDOW_MS, or the contactor is not closed.
 *  4. A fault is latched. Only bf_user_reset() clears it.
 *
 * This module only adds stop requests. It never enables the contactor
 * by itself: the caller must AND bf_contactor_close_allowed() and
 * bf_precharge_allowed() with every other condition (e-stop, watchdog,
 * precharge timeout, ...), and must open the contactor whenever
 * bf_pstop_requested() is true.
 *
 * Pure C99, no hardware access. Hardware binding: brake_fault_stm32.c.
 */
#ifndef BRAKE_FAULT_H
#define BRAKE_FAULT_H

#include <stdbool.h>
#include <stdint.h>

#define BF_HIGH_TRIP_MS     20u  /* rule 1: High longer than this trips */
#define BF_CHECK_WINDOW_MS  50u  /* rule 3: Low must appear within this */
#define BF_BUS_UP_PERCENT   90u  /* bus up: MOTOR_V >= 90 % of VBAT */

typedef enum {
    BF_IDLE = 0,   /* contactor open, no precharge check yet */
    BF_CHECKING,   /* precharge reached 90 %, waiting for Low */
    BF_ARMED,      /* check passed, line supervised */
    BF_FAULT       /* latched until bf_user_reset() */
} bf_state_t;

typedef enum {
    BF_REASON_NONE = 0,
    BF_REASON_HIGH_WHILE_BUS_UP,    /* rule 1 */
    BF_REASON_NO_LOW_AFTER_PRECHG   /* rule 3 */
} bf_reason_t;

typedef struct {
    uint32_t now_ms;      /* free-running millisecond counter (wraps) */
    bool     line_high;   /* PC7 level: true = High = fault/unpowered */
    uint32_t motor_v_mv;  /* MOTOR_SENSE (PA3), scaled to mV */
    uint32_t vbat_mv;     /* VBAT_SENSE (PA0), scaled to mV */
} bf_input_t;

typedef struct {
    bf_state_t  state;
    bf_reason_t reason;
    uint32_t    t_mark_ms;   /* CHECKING: start of window */
    uint32_t    high_since_ms;
    bool        high_timing;
} brake_fault_t;

void bf_init(brake_fault_t *bf);

/* Call every safety-loop tick (1 ms recommended, at most a few ms). */
void bf_update(brake_fault_t *bf, const bf_input_t *in);

/* Precharge sequence: MOTOR_V has just reached 90 % of VBAT. */
void bf_precharge_reached(brake_fault_t *bf, uint32_t now_ms);

/* The safety loop opened the contactor or aborted precharge
 * (normal stop, e-stop, any other reason). A latched fault stays. */
void bf_contactor_opened(brake_fault_t *bf);

/* User release action (same one that clears other protective stops). */
void bf_user_reset(brake_fault_t *bf);

bool bf_pstop_requested(const brake_fault_t *bf);
bool bf_contactor_close_allowed(const brake_fault_t *bf);
bool bf_precharge_allowed(const brake_fault_t *bf);

/* Exposed for tests and status reports. */
bool bf_bus_up(uint32_t motor_v_mv, uint32_t vbat_mv);

#endif /* BRAKE_FAULT_H */
