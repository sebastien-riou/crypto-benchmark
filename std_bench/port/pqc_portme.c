/*
 * pqcmark's porting layer for std_bench: the UART and the cycle counter of the target's hal.c (bench.h), the
 * clock of the bitstream (BENCH_HZ).
 *
 * Cold caches: none of these systems has a cache (their memories are zero-wait block RAM). A core with dynamic
 * branch prediction (VeeR EL2, VexiiRiscv, Hazard3) cannot reset it, so the port runs the harness's
 * pqc_scrub() with a PQC_SCRUB_BYTES buffer; the others need nothing.
 *
 * The stack profile paints the free data RAM between the end of the heap (newlib's `end` plus the linker
 * script's minimum heap) and the stack pointer.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include "pqcmark.h"

#ifdef PQC_SCRUB_BYTES
static uint8_t scrub_buf[PQC_SCRUB_BYTES];
#define STR2(x) #x
#define STR(x) STR2(x)
#endif

extern uint8_t end[];         /* the linker script: the start of the heap and stack */
#define MIN_HEAP_BYTES 0x200u /* the linker scripts' _Min_Heap_Size */

void pqc_portme_init(void) { init(0, 0); }

uint64_t pqc_portme_cycles(void) { return LBMK_get_cpu_timestamp(); }

uint64_t pqc_portme_hz(void) { return BENCH_HZ; }

void pqc_portme_cold(void) {
#ifdef PQC_SCRUB_BYTES
  pqc_scrub(scrub_buf, sizeof scrub_buf);
#endif
}

const char *pqc_portme_cold_method(void) {
#ifdef PQC_SCRUB_BYTES
  return "scrub " STR(PQC_SCRUB_BYTES);
#else
  return "none (no caches)";
#endif
}

void pqc_portme_putc(char c) { com_tx(&c, 1); }

int pqc_portme_stack(uint8_t **lo) {
  *lo = end + MIN_HEAP_BYTES;
  return 0;
}

void pqc_portme_done(int status) { (void)status; }
