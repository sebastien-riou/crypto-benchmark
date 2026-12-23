/*
 * CoreMark port of std_bench.py, for every target: seeds, timing and start-up, as Cerise's port (its
 * sw/coremark/core_portme.c), with the target's cycle counter (bench.h; its low 32 bits: the difference stays right
 * across one wrap, 77 s at 55.944 MHz) and the clock of the bitstream, BENCH_HZ.
 * Based on barebones/core_portme.c of github.com/eembc/coremark (Apache-2.0).
 */
#include "coremark.h"
#include "core_portme.h"
#include "bench.h"

#if VALIDATION_RUN
volatile ee_s32 seed1_volatile = 0x3415;
volatile ee_s32 seed2_volatile = 0x3415;
volatile ee_s32 seed3_volatile = 0x66;
#endif
#if PERFORMANCE_RUN
volatile ee_s32 seed1_volatile = 0x0;
volatile ee_s32 seed2_volatile = 0x0;
volatile ee_s32 seed3_volatile = 0x66;
#endif
#if PROFILE_RUN
volatile ee_s32 seed1_volatile = 0x8;
volatile ee_s32 seed2_volatile = 0x8;
volatile ee_s32 seed3_volatile = 0x8;
#endif
volatile ee_s32 seed4_volatile = ITERATIONS;
volatile ee_s32 seed5_volatile = 0;

static CORETIMETYPE start_time_val, stop_time_val;
void start_time(void) { start_time_val = bench_cycle(); }
void stop_time(void) { stop_time_val = bench_cycle(); }
CORE_TICKS get_time(void)
{
    return (CORE_TICKS)(stop_time_val - start_time_val);
}
secs_ret time_in_secs(CORE_TICKS ticks)
{
    return ((secs_ret)ticks) / (secs_ret)BENCH_HZ;
}

ee_u32 default_num_contexts = 1;

void portable_init(core_portable *p, int *argc, char *argv[])
{
    (void)argc;
    (void)argv;
    if (sizeof(ee_ptr_int) != sizeof(ee_u8 *))
        ee_printf("ERROR! Please define ee_ptr_int to a type that holds a pointer!\n");
    if (sizeof(ee_u32) != 4)
        ee_printf("ERROR! Please define ee_u32 to a 32b unsigned type!\n");
    init(0, 0);
    ee_printf("%s: %u Hz, the cycle counter as the timer\n", BENCH_TARGET, (unsigned)BENCH_HZ);
    p->portable_id = 1;
}
void portable_fini(core_portable *p)
{
    p->portable_id = 0;
}
