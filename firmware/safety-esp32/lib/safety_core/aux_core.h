/* Report-only inputs of the safety carrier board: battery-side voltage, two battery NTCs and the
 * status light. Pure C, no libc, no hardware calls.
 *
 * Nothing here feeds the stop decisions. safety_core does not include this file and the coil
 * output never depends on it. A board without these inputs reports them as not fitted.
 */
#ifndef AUX_CORE_H
#define AUX_CORE_H

#include <stdbool.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#define AUX_FLOAT_PD_MAX_MV 150  /* a floating pin reads below this with the internal pull-down */
#define AUX_FLOAT_PU_MIN_MV 2900 /* and above this with the internal pull-up */
#define AUX_NTC_OPEN_MV 3100     /* at or above: NTC open or unplugged */
#define AUX_NTC_SHORT_MV 100     /* at or below: NTC shorted */
#define AUX_LED_FAST_MS 100      /* half period of the fast blink */
#define AUX_LED_SLOW_MS 500      /* half period of the slow blink */

/* Boot probe: the pin was read once with the internal pull-down and once with the pull-up.
 * A pin that follows both pulls is not connected to anything (a board without this input). */
bool aux_input_fitted(uint16_t pd_mv, uint16_t pu_mv);

/* NTC 10k B3950 to GND with a 10k pull-up to 3.3 V. Writes the temperature in 0.1 C
 * (clamped to -20.0 .. 120.0 C) and returns true; returns false if the NTC is open or shorted. */
bool aux_ntc_dc(uint16_t pin_mv, int16_t *dc);

/* Status light. state: safety_state_t. host_ok: a matching hello and a command have arrived.
 *   ARMED                       on          motor power is on
 *   FAULT, or no host link      fast blink  motor power is off and cannot be turned on
 *   otherwise                   slow blink  motor power is off, ready */
bool aux_led(uint8_t state, bool host_ok, uint32_t now_ms);

#ifdef __cplusplus
}
#endif

#endif
