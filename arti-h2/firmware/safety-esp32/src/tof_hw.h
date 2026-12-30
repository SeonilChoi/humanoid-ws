// Front ToF task: runs on core 0 so the slow I2C frame reads never delay the coil logic.
#pragma once

#include <stdint.h>

// Starts the ToF task. Loads the floor baseline from flash if one was saved.
void tof_hw_begin();

// Latest result. Returns false until the first frame arrives.
// floor_ok is false when the calibrated floor is no longer in view (blind sensor).
bool tof_hw_latest(uint16_t *min_mm, uint32_t *frame_ms, bool *calibrated, bool *floor_ok);

// Asks the task to take the next frame as the floor baseline and save it to flash.
void tof_hw_request_calibration();
