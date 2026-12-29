/* Report-only inputs of the safety carrier board: battery-side voltage, two battery NTCs and the
 * status light. Pure C, no libc, no hardware calls.
 *
 * Nothing here feeds the stop decisions. safety_core does not include this file and the coil
 * output never depends on it.
 */
#ifndef AUX_CORE_H
#define AUX_CORE_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AUX_PAIR_MAX_DIFF_MV 100 /* two samples of one input further apart than this: no reading */
#define AUX_BATT_OPEN_MV 100     /* at or below: sense wire off or no battery (the divider pulls the pin to 0 V) */
#define AUX_BATT_MAX_MV 3100     /* at or above: bottom resistor open */
#define AUX_NTC_OPEN_MV 3100     /* at or above: NTC open or unplugged (the pull-up takes the pin to 3.3 V) */
#define AUX_NTC_SHORT_MV 100     /* at or below: NTC shorted */
#define AUX_LED_FAST_MS 100      /* half period of the fast blink */
#define AUX_LED_SLOW_MS 500      /* half period of the slow blink */

/* Two samples of one pin. Each sample must be inside (lo, hi) and the two must agree within
 * AUX_PAIR_MAX_DIFF_MV; then writes their mean and returns true. Otherwise returns false. */
bool aux_pair_mv(uint16_t a_mv, uint16_t b_mv, uint16_t lo_mv, uint16_t hi_mv, uint16_t *mv);

/* Battery divider pin. Returns false (fault) if a sample is out of range or the samples disagree. */
bool aux_batt_pin_mv(uint16_t a_mv, uint16_t b_mv, uint16_t *pin_mv);

/* NTC 10k B3950 to GND with a 10k pull-up to 3.3 V, two samples. Writes the temperature in 0.1 C
 * (clamped to -20.0 .. 120.0 C) and returns true; returns false (fault) if a sample says open or
 * shorted, or the samples disagree. */
bool aux_ntc_dc(uint16_t a_mv, uint16_t b_mv, int16_t *dc);

/* Status light. It follows the coil output of this pass, not the state name.
 * state: safety_state_t. host_ok: a matching hello and a command have arrived.
 *   coil on                     on          motor power is on or being turned on
 *   FAULT, or no host link      fast blink  motor power is off and cannot be turned on
 *   otherwise                   slow blink  motor power is off, ready */
bool aux_led(bool coil_on, uint8_t state, bool host_ok, uint32_t now_ms);

#ifdef __cplusplus
}
#endif

#endif
