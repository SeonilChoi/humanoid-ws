/* ARTI-H1 safety logic for the ESP32-S3 board: host heartbeat watch, coil latch,
 * coil-chain sense, motor-voltage readback and ToF stop requests. Pure C, no libc, no hardware calls,
 * so it runs unchanged on the PC tests.
 *
 * The coil output is only a second line of defence. The wired and wireless e-stops
 * cut the coil in hardware, in series with the MOSFET this logic drives.
 */
#ifndef SAFETY_CORE_H
#define SAFETY_CORE_H

#include "frame.h"
#include "safety_codes.h"

#ifdef __cplusplus
extern "C" {
#endif

/* safety_state_t, trip_reason_t, FAULT_*, STOP_*: humanoid-interfaces safety_frame/safety_codes.h */

typedef struct {
    uint32_t hb_timeout_ms;  /* host counter must change within this */
    uint16_t v_on_min_mv;    /* motor voltage that proves the contactor closed */
    uint16_t v_off_max_mv;   /* motor voltage that proves it opened */
    uint32_t t_on_ms;        /* time allowed for the voltage to come up after coil on */
    uint32_t t_drop_ms;      /* voltage must stay low this long to count as chain open */
    uint32_t t_off_ms;       /* time allowed for the voltage to decay after coil off */
    uint16_t v_low_mv;       /* battery-low warning */
    uint16_t tof_stop_mm;    /* protective-stop distance */
    uint32_t tof_timeout_ms; /* ToF frame age that counts as a fault */
    uint32_t t_chain_ms;     /* coil chain must read open this long to latch (filters ADC noise) */
} safety_cfg_t;

typedef struct {
    safety_cfg_t cfg;
    uint8_t state, trip_reason;
    uint16_t faults;
    bool coil;
    uint32_t state_since_ms, coil_off_ms;

    bool hello_ok, have_cmd;
    uint32_t last_counter, counter_change_ms;
    uint8_t mode, flags;
    bool rearm_base_valid, rearm_pending;
    uint8_t rearm_base;
    bool tof_cal_req;

    bool low_active;
    uint32_t low_since_ms;
    bool chain_low_active;
    uint32_t chain_low_since_ms;

    uint16_t motor_mv;
    bool tof_seen, tof_cal, tof_floor_ok;
    uint16_t tof_min_mm;
    uint32_t tof_last_ms;
} safety_t;

void safety_default_cfg(safety_cfg_t *c);
void safety_init(safety_t *s, const safety_cfg_t *cfg, uint32_t now_ms);

/* Returns true if the host's major protocol version matches. */
bool safety_on_hello(safety_t *s, uint32_t now_ms, uint8_t major, uint8_t minor);
void safety_on_cmd(safety_t *s, uint32_t now_ms, const host_cmd_t *cmd);
/* min_mm: nearest obstacle (0xFFFF = none). calibrated: floor baseline present.
 * floor_ok: the calibrated floor is still in view (false = the sensor is blind, reported as a ToF fault). */
void safety_on_tof(safety_t *s, uint32_t now_ms, uint16_t min_mm, bool calibrated, bool floor_ok);

/* Call every 1-5 ms. Returns the coil output.
 * chain_ok: the coil supply after the e-stops and the wireless relay is present. While the coil is on, losing it
 * latches TRIP_CHAIN_OPEN at once, without waiting for the motor voltage to decay, so a chain that opens and
 * closes again (a short wireless dropout, a tapped button) cannot bring the power back by itself. */
bool safety_tick(safety_t *s, uint32_t now_ms, uint16_t motor_mv, bool adc_ok, bool chain_ok);

/* Rising edge of CMD_TOF_CAL from the host; returns true once per edge. */
bool safety_take_tof_cal(safety_t *s);

void safety_status(const safety_t *s, uint32_t now_ms, esp_status_t *out);

#ifdef __cplusplus
}
#endif

#endif
