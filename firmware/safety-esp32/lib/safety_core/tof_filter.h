/* Front ToF (VL53L7CX, 8x8) obstacle filter. The sensor looks 45 degrees down, so the
 * floor is in view: a zone counts as an obstacle only when it is closer than its floor
 * baseline minus a margin. The baseline is one frame taken while the robot stands on an
 * empty, flat floor. Pure C, no libc. */
#ifndef TOF_FILTER_H
#define TOF_FILTER_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define TOF_ZONES 64
#define TOF_NONE 0xFFFF

typedef struct {
    uint16_t base_mm[TOF_ZONES]; /* TOF_NONE: no floor seen, any return is an obstacle */
    uint16_t margin_mm;
    uint16_t max_range_mm;       /* returns beyond this are ignored */
    bool calibrated;
} tof_filter_t;

void tof_filter_init(tof_filter_t *f, uint16_t margin_mm, uint16_t max_range_mm);

/* A zone is valid when it has a target and its status is 5, 6 or 9 (ST ULD). */
bool tof_zone_valid(int16_t dist_mm, uint8_t status, uint8_t n_targets);

/* Takes the frame as the floor baseline. Returns the number of zones with a floor return. */
int tof_calibrate(tof_filter_t *f, const int16_t *dist, const uint8_t *status, const uint8_t *ntgt, int n);

/* false when the sensor is blind: fewer than min_pct percent of the baseline floor zones have a valid return
 * (covered lens, dirt, sensor looking into nothing). An obstacle is a valid return, so it does not count as blind.
 * Always true before calibration and when the baseline has no floor zone. */
bool tof_floor_ok(const tof_filter_t *f, const int16_t *dist, const uint8_t *status, const uint8_t *ntgt, int n,
                  uint8_t min_pct);

/* Nearest obstacle in mm, or TOF_NONE. */
uint16_t tof_obstacle_min(const tof_filter_t *f, const int16_t *dist, const uint8_t *status, const uint8_t *ntgt, int n);

#ifdef __cplusplus
}
#endif

#endif
