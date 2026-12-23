/*
 * What the CoreMark and Dhrystone ports take from a target (std_bench.py): the transmit side of its UART and its
 * cycle counter, through the hal.c of crypto-benchmark's target/<target>/ (or std_bench/cerise-gcc/hal.c), and the
 * clock that counter counts, -DBENCH_HZ=<Hz> (the bitstream's).
 */
#ifndef STD_BENCH_H
#define STD_BENCH_H
#include <stdint.h>

#ifndef BENCH_HZ
#error "BENCH_HZ: the clock the cycle counter counts, in Hz"
#endif
#ifndef BENCH_TARGET
#define BENCH_TARGET "?"
#endif

void init(int argc, const char *argv[]);                /* the target's set-up, e.g. the M3's DWT */
void com_tx(const void *const buf, unsigned int size);  /* the UART, waits for room */
uint64_t LBMK_get_cpu_timestamp(void);                  /* the cycle counter */

/* the low 32 bits of the cycle counter: a difference stays right across one wrap */
static inline uint32_t bench_cycle(void)
{
    return (uint32_t)LBMK_get_cpu_timestamp();
}
#endif
