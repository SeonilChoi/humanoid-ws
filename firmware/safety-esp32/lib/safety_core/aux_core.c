#include "aux_core.h"

#include "safety_codes.h"

bool aux_input_fitted(uint16_t pd_mv, uint16_t pu_mv) {
    return !(pd_mv < AUX_FLOAT_PD_MAX_MV && pu_mv > AUX_FLOAT_PU_MIN_MV);
}

/* Pin voltage (mV) at -20, -10, ... 120 C: 3300 * R / (R + 10k), R = 10k * exp(3950 * (1/T - 1/298.15)). */
#define NTC_T0_C (-20)
#define NTC_STEP_C 10
static const uint16_t kNtcMv[] = {3014, 2816, 2543, 2206, 1836, 1470, 1143, 871, 657, 494, 372, 282, 215, 166, 129};
#define NTC_N ((int)(sizeof kNtcMv / sizeof kNtcMv[0]))

bool aux_ntc_dc(uint16_t pin_mv, int16_t *dc) {
    if (pin_mv >= AUX_NTC_OPEN_MV || pin_mv <= AUX_NTC_SHORT_MV) return false;
    if (pin_mv >= kNtcMv[0]) {
        *dc = NTC_T0_C * 10;
        return true;
    }
    for (int i = 1; i < NTC_N; i++) {
        if (pin_mv >= kNtcMv[i]) {
            int32_t span = kNtcMv[i - 1] - kNtcMv[i];
            int32_t base = (NTC_T0_C + NTC_STEP_C * (i - 1)) * 10;
            *dc = (int16_t)(base + (int32_t)(kNtcMv[i - 1] - pin_mv) * NTC_STEP_C * 10 / span);
            return true;
        }
    }
    *dc = (NTC_T0_C + NTC_STEP_C * (NTC_N - 1)) * 10;
    return true;
}

bool aux_led(uint8_t state, bool host_ok, uint32_t now_ms) {
    if (state == ST_ARMED) return true;
    uint32_t half = (state == ST_FAULT || !host_ok) ? AUX_LED_FAST_MS : AUX_LED_SLOW_MS;
    return ((now_ms / half) & 1u) == 0;
}
