/*
 * Dhrystone 2.1 port of std_bench.py, for every target, as Cerise's (its sw/dhrystone/dhry_port.c): times() from
 * the target's cycle counter (bench.h). dhry_1.c and dhry_2.c (netlib.org/benchmark/dhry-c) are used unmodified,
 * with their default times() timing and -DHZ=<clock frequency>. dhry_1.c asks for the number of runs on stdin:
 * _read answers DHRY_RUNS. The count starts at 0 on the first call, so a run of up to 2^31 cycles fits in
 * tms_utime. At the second call, the end of the timed loop, the port prints the cycle count itself
 * ("Cycles: <n> for <runs> runs"), which dhry_1.c gives only in microseconds.
 */
#include <stdint.h>
#include <stdio.h>
#include "sys/times.h"
#include "bench.h"

#ifndef DHRY_RUNS
#define DHRY_RUNS 1000000
#endif
#define STR2(x) #x
#define STR(x) STR2(x)

int times(struct tms *t)
{
    static uint32_t t0;
    static int calls;
    if (!calls) {
        init(0, 0);
        t0 = bench_cycle();
    }
    t->tms_utime = (long)(bench_cycle() - t0);
    t->tms_stime = t->tms_cutime = t->tms_cstime = 0;
    if (++calls == 2) printf("Cycles: %lu for %u runs\n", (unsigned long)t->tms_utime, (unsigned)DHRY_RUNS);
    return 0;
}

int _read(int fd, char *buf, int len)
{
    static const char runs[] = STR(DHRY_RUNS) "\n";
    static unsigned pos;
    (void)fd;
    int n = 0;
    while (n < len && pos < sizeof runs - 1) buf[n++] = runs[pos++];
    if (n) printf("%.*s", n, buf);     /* echo it, as a terminal would */
    return n;
}
