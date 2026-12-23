// Report-only inputs of the safety carrier board (battery-side voltage, two battery NTCs) and
// the status light. None of this takes part in the stop decisions.
#pragma once

#include "frame.h"

// Sets up the pins and probes once which inputs are fitted. Takes about 50 ms; call before the watchdog starts.
void aux_hw_begin();

// Reads the fitted inputs into an ESP_AUX payload. Inputs that are not fitted stay "not valid".
void aux_hw_read(esp_aux_t *out);

void aux_hw_led(bool on);
