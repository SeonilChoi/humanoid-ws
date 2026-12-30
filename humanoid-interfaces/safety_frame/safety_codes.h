/* Values the ARTI-H1 ESP32-S3 safety board reports in ESP_STATUS (state, trip_reason, faults, stop_flags,
 * tof_min_mm). Pure C. The one copy, used by the ESP32 firmware (safety_core) and the controller
 * (safety/safety_proto.hpp); bump PROTO_MAJOR in frame.h on any incompatible change.
 */
#ifndef SAFETY_CODES_H
#define SAFETY_CODES_H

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
    /* 6: not used */
    TRIP_FAULT = 7       /* a latched fault */
} trip_reason_t;

/* faults (u16): latched until the ESP32 is reset */
enum {
    FAULT_WELD = 0x0001, /* motor voltage stayed up with the coil off */
    FAULT_ADC = 0x0002   /* voltage readback failed */
};

/* stop_flags (u8): requests to the host */
enum {
    STOP_TOF_NEAR = 0x01,  /* obstacle closer than tof_stop_mm: protective stop */
    STOP_TOF_FAULT = 0x02, /* no recent ToF frame */
    STOP_TOF_UNCAL = 0x04, /* no floor baseline: every return counts as an obstacle */
    STOP_BATT_LOW = 0x08,  /* motor voltage under v_low_mv while armed */
    STOP_POWER_OFF = 0x10  /* coil is off: treat as emergency stop */
};

/* tof_min_mm: nothing valid in range */
enum { TOF_NONE_MM = 0xFFFF };

/* ESP_AUX flags (u8). Each input is VALID or FAULT; neither is set only until its first read after boot.
 * FAULT means no usable reading: wire off, open, shorted, or the two samples disagree. */
enum {
    AUX_BATT_VALID = 0x01,
    AUX_TEMP1_VALID = 0x02,
    AUX_TEMP2_VALID = 0x04,
    AUX_BATT_FAULT = 0x08,
    AUX_TEMP1_FAULT = 0x10,
    AUX_TEMP2_FAULT = 0x20
};

/* ESP_AUX temp_dc: no valid reading */
enum { AUX_TEMP_NONE_DC = -32768 };

#ifdef __cplusplus
}
#endif

#endif
