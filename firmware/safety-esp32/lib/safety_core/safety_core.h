/* ARTI-H1 safety logic for the ESP32-S3 board: host heartbeat watch, coil latch,
 * motor-voltage readback and ToF stop requests. Pure C, no libc, no hardware calls,
 * so it runs unchanged on the PC tests.
 *
 * The coil output is only a second line of defence. The wired and wireless e-stops
 * cut the coil in hardware, in series with the MOSFET this logic drives.
 */
#ifndef SAFETY_CORE_H
#define SAFETY_CORE_H

#include "frame.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef enum {
    ST_TRIPPED = 0, /* coil off, waiting for a re-arm edge */
    ST_ARMING = 1,  /* coil on, waiting for motor voltage */
    ST_ARMED = 2,   /* coil on, motor voltage confirmed */
    ST_FAULT = 3    /* coil off until the ESP32 is reset */
} safety_state_t;

typedef enum {
    TRIP_NONE = 0,
    TRIP_RESET = 1,      /* ESP32 booted */
    TRIP_HB_TIMEOUT = 2, /* host heartbeat lost or counter stuck */
    TRIP_HOST_OFF = 3,   /* host cleared the power request */
    TRIP_CHAIN_OPEN = 4, /* motor voltage dropped: an e-stop or the wireless relay opened */
    TRIP_ARM_FAIL = 5,   /* coil on but motor voltage never came up */
    TRIP_SOFT_ESTOP = 6, /* software e-stop: robot did not stand in time */
    TRIP_FAULT = 7       /* a latched fault */
} trip_reason_t;

#define FAULT_WELD 0x0001 /* motor voltage stayed up with the coil off */
#define FAULT_ADC 0x0002  /* voltage readback failed */

#define STOP_TOF_NEAR 0x01  /* obstacle closer than tof_stop_mm: protective stop */
#define STOP_TOF_FAULT 0x02 /* no recent ToF frame */
#define STOP_TOF_UNCAL 0x04 /* no floor baseline: every return counts as an obstacle */
#define STOP_BATT_LOW 0x08  /* motor voltage under v_low_mv while armed */
#define STOP_POWER_OFF 0x10 /* coil is off: treat as emergency stop */

typedef struct {
    uint32_t hb_timeout_ms;  /* host counter must change within this */
    uint16_t v_on_min_mv;    /* motor voltage that proves the contactor closed */
    uint16_t v_off_max_mv;   /* motor voltage that proves it opened */
    uint32_t t_on_ms;        /* time allowed for the voltage to come up after coil on */
    uint32_t t_drop_ms;      /* voltage must stay low this long to count as chain open */
    uint32_t t_off_ms;       /* time allowed for the voltage to decay after coil off */
    uint32_t t_soft_ms;      /* software e-stop: time allowed to reach stand */
    uint16_t v_low_mv;       /* battery-low warning */
    uint16_t tof_stop_mm;    /* protective-stop distance */
    uint32_t tof_timeout_ms; /* ToF frame age that counts as a fault */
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

    bool low_active, soft_active;
    uint32_t low_since_ms, soft_since_ms;

    uint16_t motor_mv;
    bool tof_seen, tof_cal;
    uint16_t tof_min_mm;
    uint32_t tof_last_ms;
} safety_t;

void safety_default_cfg(safety_cfg_t *c);
void safety_init(safety_t *s, const safety_cfg_t *cfg, uint32_t now_ms);

/* Returns true if the host's major protocol version matches. */
bool safety_on_hello(safety_t *s, uint32_t now_ms, uint8_t major, uint8_t minor);
void safety_on_cmd(safety_t *s, uint32_t now_ms, const host_cmd_t *cmd);
/* min_mm: nearest obstacle (0xFFFF = none). calibrated: floor baseline present. */
void safety_on_tof(safety_t *s, uint32_t now_ms, uint16_t min_mm, bool calibrated);

/* Call every 1-5 ms. Returns the coil output. */
bool safety_tick(safety_t *s, uint32_t now_ms, uint16_t motor_mv, bool adc_ok);

/* Rising edge of CMD_TOF_CAL from the host; returns true once per edge. */
bool safety_take_tof_cal(safety_t *s);

void safety_status(const safety_t *s, uint32_t now_ms, esp_status_t *out);

#ifdef __cplusplus
}
#endif

#endif
