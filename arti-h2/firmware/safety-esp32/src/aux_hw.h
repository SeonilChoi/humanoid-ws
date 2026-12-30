// Report-only inputs of the safety carrier board (battery-side voltage, two battery NTCs) and
// the status light. None of this takes part in the stop decisions.
#pragma once

#include "frame.h"

// Sets up the pins and clears *aux (nothing read yet). No delays.
void aux_hw_begin(esp_aux_t *aux);

// Reads one input (two ADC samples) and updates its fields in *aux. The inputs take turns, so
// every pass of the main loop adds the same small amount of work.
void aux_hw_step(esp_aux_t *aux);

void aux_hw_led(bool on);
