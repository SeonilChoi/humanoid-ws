/*
 * PC7 (pin 39, EXP_INT6) on the safety board: BRAKE_FAULT input.
 * The board has no pull-up on this pin, so the internal pull-up
 * (about 40 kOhm) must be on; otherwise an unplugged cable floats
 * and the fault can be missed.
 */
#include "brake_fault_stm32.h"

#include "stm32g4xx.h"

#define BF_PIN 7u

void bf_hw_init(void)
{
    RCC->AHB2ENR |= RCC_AHB2ENR_GPIOCEN;
    (void)RCC->AHB2ENR; /* wait for the clock to start */

    GPIOC->MODER &= ~(3u << (BF_PIN * 2u));                 /* 00 = input */
    GPIOC->PUPDR = (GPIOC->PUPDR & ~(3u << (BF_PIN * 2u)))
                 | (1u << (BF_PIN * 2u));                    /* 01 = pull-up */
}

bool bf_hw_line_high(void)
{
    return (GPIOC->IDR & (1u << BF_PIN)) != 0u;
}
