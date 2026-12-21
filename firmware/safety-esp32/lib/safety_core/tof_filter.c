#include "tof_filter.h"

void tof_filter_init(tof_filter_t *f, uint16_t margin_mm, uint16_t max_range_mm) {
    for (int i = 0; i < TOF_ZONES; i++) f->base_mm[i] = TOF_NONE;
    f->margin_mm = margin_mm;
    f->max_range_mm = max_range_mm;
    f->calibrated = false;
}

bool tof_zone_valid(int16_t d, uint8_t st, uint8_t nt) {
    return nt > 0 && d > 0 && (st == 5 || st == 6 || st == 9);
}

int tof_calibrate(tof_filter_t *f, const int16_t *d, const uint8_t *st, const uint8_t *nt, int n) {
    int seen = 0;
    if (n > TOF_ZONES) n = TOF_ZONES;
    for (int i = 0; i < TOF_ZONES; i++) f->base_mm[i] = TOF_NONE;
    for (int i = 0; i < n; i++) {
        if (tof_zone_valid(d[i], st[i], nt[i]) && (uint16_t)d[i] <= f->max_range_mm) {
            f->base_mm[i] = (uint16_t)d[i];
            seen++;
        }
    }
    f->calibrated = true;
    return seen;
}

bool tof_floor_ok(const tof_filter_t *f, const int16_t *d, const uint8_t *st, const uint8_t *nt, int n, uint8_t min_pct) {
    uint32_t base = 0, seen = 0;
    if (!f->calibrated) return true;
    if (n > TOF_ZONES) n = TOF_ZONES;
    for (int i = 0; i < TOF_ZONES; i++) {
        if (f->base_mm[i] == TOF_NONE) continue;
        base++;
        if (i < n && tof_zone_valid(d[i], st[i], nt[i])) seen++;
    }
    return base == 0 || seen * 100u >= base * (uint32_t)min_pct;
}

uint16_t tof_obstacle_min(const tof_filter_t *f, const int16_t *d, const uint8_t *st, const uint8_t *nt, int n) {
    uint16_t best = TOF_NONE;
    if (n > TOF_ZONES) n = TOF_ZONES;
    for (int i = 0; i < n; i++) {
        if (!tof_zone_valid(d[i], st[i], nt[i])) continue;
        uint16_t v = (uint16_t)d[i];
        if (v > f->max_range_mm) continue;
        uint16_t b = f->base_mm[i];
        if (b != TOF_NONE && (uint32_t)v + f->margin_mm >= b) continue; /* floor */
        if (v < best) best = v;
    }
    return best;
}
