/* Host tests for brake_fault.c: cc -std=c99 -Wall -Wextra -I../src ../src/brake_fault.c test_brake_fault.c */
#include "brake_fault.h"

/* BF_TEST_FREESTANDING: no C library (e.g. clang on Windows without a
 * runtime). The exit code is then the line of the first failed check,
 * or 0 when every check passed. */
#ifndef BF_TEST_FREESTANDING
#include <stdio.h>
#include <stdlib.h>
#endif

static int failures;
static int first_fail_line;
#ifdef BF_TEST_FREESTANDING
#define REPORT(c) ((void)0)
#else
#define REPORT(c) printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c)
#endif
#define CHECK(c) do { if (!(c)) { REPORT(c); if (!failures) first_fail_line = __LINE__; failures++; } } while (0)

#define VBAT 28700u
#define MV_UP 28600u
#define MV_DOWN 2000u

static brake_fault_t bf;
static uint32_t now;

static void step(bool high, uint32_t mv)
{
    bf_input_t in = { now, high, mv, VBAT };
    bf_update(&bf, &in);
}

static void run(uint32_t ms, bool high, uint32_t mv)
{
    for (uint32_t i = 0; i < ms; i++) { now++; step(high, mv); }
}

/* Bring the module to ARMED: precharge reached, line goes Low at once. */
static void arm(void)
{
    bf_init(&bf);
    bf_precharge_reached(&bf, now);
    run(1, false, MV_UP);
}

static void test_idle_ignores_high(void)
{
    bf_init(&bf);
    run(1000, true, MV_DOWN);
    run(1000, true, MV_UP);   /* even with the bus up: contactor not closed by us */
    CHECK(bf.state == BF_IDLE);
    CHECK(!bf_pstop_requested(&bf));
    CHECK(!bf_contactor_close_allowed(&bf));
    CHECK(bf_precharge_allowed(&bf));
}

static void test_check_passes(void)
{
    bf_init(&bf);
    bf_precharge_reached(&bf, now);
    CHECK(!bf_contactor_close_allowed(&bf));
    run(30, true, MV_UP);     /* chopper supply still starting */
    CHECK(bf.state == BF_CHECKING);
    run(1, false, MV_UP);
    CHECK(bf.state == BF_ARMED);
    CHECK(bf_contactor_close_allowed(&bf));
    CHECK(!bf_precharge_allowed(&bf));
}

static void test_check_window_boundary(void)
{
    bf_init(&bf);
    bf_precharge_reached(&bf, now);
    run(BF_CHECK_WINDOW_MS, true, MV_UP);
    CHECK(bf.state == BF_CHECKING);  /* exactly 50 ms: still allowed */
    run(1, true, MV_UP);
    CHECK(bf.state == BF_FAULT);
    CHECK(bf.reason == BF_REASON_NO_LOW_AFTER_PRECHG);
    CHECK(bf_pstop_requested(&bf));
    CHECK(!bf_contactor_close_allowed(&bf));
    CHECK(!bf_precharge_allowed(&bf));
}

static void test_armed_trip_boundary(void)
{
    arm();
    run(BF_HIGH_TRIP_MS + 1, true, MV_UP); /* first High sample starts the timer */
    CHECK(bf.state == BF_ARMED);           /* 20 ms after start: not yet */
    run(1, true, MV_UP);
    CHECK(bf.state == BF_FAULT);
    CHECK(bf.reason == BF_REASON_HIGH_WHILE_BUS_UP);
}

static void test_armed_glitch_ignored(void)
{
    arm();
    for (int k = 0; k < 100; k++) {
        run(15, true, MV_UP);
        run(1, false, MV_UP);
    }
    CHECK(bf.state == BF_ARMED);
}

static void test_armed_bus_down_ignored(void)
{
    arm();
    run(1000, true, MV_DOWN);  /* bus collapsed: chopper unpowered */
    CHECK(bf.state == BF_ARMED);
    run(10, true, MV_UP);      /* timer restarts when the bus returns */
    CHECK(bf.state == BF_ARMED);
    run(20, true, MV_UP);
    CHECK(bf.state == BF_FAULT);
}

static void test_latch_and_reset(void)
{
    arm();
    run(50, true, MV_UP);
    CHECK(bf.state == BF_FAULT);
    bf_contactor_opened(&bf);      /* opening does not clear */
    run(1000, false, MV_DOWN);     /* line healthy again: still latched */
    bf_precharge_reached(&bf, now);/* ignored while latched */
    CHECK(bf.state == BF_FAULT);
    bf_user_reset(&bf);
    CHECK(bf.state == BF_IDLE);
    CHECK(!bf_contactor_close_allowed(&bf)); /* needs a fresh check */
    CHECK(bf_precharge_allowed(&bf));
}

static void test_contactor_opened_returns_idle(void)
{
    arm();
    bf_contactor_opened(&bf);
    CHECK(bf.state == BF_IDLE);
    CHECK(!bf_contactor_close_allowed(&bf));
}

static void test_timer_wrap(void)
{
    now = 0xFFFFFFF0u;
    arm();
    run(40, true, MV_UP);  /* crosses the 32-bit wrap */
    CHECK(bf.state == BF_FAULT);
    now = 0;
}

static void test_bus_up_threshold(void)
{
    CHECK(bf_bus_up(25830u, 28700u));   /* exactly 90 % */
    CHECK(!bf_bus_up(25829u, 28700u));
    CHECK(bf_bus_up(0u, 0u));           /* VBAT sense lost: supervise */
    CHECK(bf_bus_up(4000000000u, 4000000000u));
}

static void test_corrupt_state_fails_safe(void)
{
    arm();
    bf.state = (bf_state_t)7;
    CHECK(bf_pstop_requested(&bf));
    CHECK(!bf_contactor_close_allowed(&bf));
    step(false, MV_UP);
    CHECK(bf.state == BF_FAULT);
}

int main(void)
{
    test_idle_ignores_high();
    test_check_passes();
    test_check_window_boundary();
    test_armed_trip_boundary();
    test_armed_glitch_ignored();
    test_armed_bus_down_ignored();
    test_latch_and_reset();
    test_contactor_opened_returns_idle();
    test_timer_wrap();
    test_bus_up_threshold();
    test_corrupt_state_fails_safe();
#ifdef BF_TEST_FREESTANDING
    return failures ? first_fail_line : 0;
#else
    if (failures) { printf("%d failure(s), first at line %d\n", failures, first_fail_line); return EXIT_FAILURE; }
    printf("all brake_fault tests passed\n");
    return EXIT_SUCCESS;
#endif
}
