/*
 * struct tms for dhry_1.c's times() timing (dhry_port.c), in the include path before the C library's.
 */
#ifndef STD_BENCH_DHRY_SYS_TIMES_H
#define STD_BENCH_DHRY_SYS_TIMES_H
struct tms {
    long tms_utime, tms_stime, tms_cutime, tms_cstime;
};
int times(struct tms *t);
#endif
