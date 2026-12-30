/* STM32G474 binding for brake_fault: PC7 input with internal pull-up. */
#ifndef BRAKE_FAULT_STM32_H
#define BRAKE_FAULT_STM32_H

#include <stdbool.h>

void bf_hw_init(void);      /* call once at start, before the safety loop */
bool bf_hw_line_high(void); /* true = PC7 High = fault / unpowered / open */

#endif
