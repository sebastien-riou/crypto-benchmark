#pragma once

/* Helper cores, for a library benchmarked on a core set of several cores ("Core sets" in BENCHMARKING.md): the library is
 * called on the first core of the set, the caller, where time is measured, and may run code of its own on the other
 * cores, its helpers, numbered from 1. The board glue starts them: lean-bsp/crypto_benchmark_lean_bsp.c, on lean-bsp's
 * helper cores (contract 1.6), on a board that offers them.
 *
 * CB_helper_start(helper, entry, arg, stack, stack_bytes) makes helper `helper` run entry(arg) on the stack given. The
 * library owns that stack: static, so that it counts in the footprint, 16-byte aligned and a multiple of 16 bytes, with
 * room for the BSP's set-up too (the Pico 2 refuses less than 512 bytes). It returns true at once, without waiting for
 * the helper to get there, or false when the helper does not exist or still runs an earlier entry. When entry returns,
 * the helper parks and may be started again.
 *
 * On a helper, interrupts are off and the library runs its own code on its own data only: no allocation, no output,
 * none of lean-benchmark's functions. All RAM is shared and coherent, the caller's stack included, and C11 atomics on
 * 32-bit objects work across the cores; a core may wait for an event (WFE) and the other wake it (SEV), events
 * possibly spurious. A fault on a helper stops the benchmark with the board's fault report.
 *
 * Only a board firmware for a set of several cores defines CB_helper_start; firmwares of one core, the generic ELF of
 * the footprint and Renode's do not. A library that must link there too declares it weak after including this header
 * (#pragma weak CB_helper_start) and reports an error when it is NULL. */

#include <stdbool.h>
#include <stddef.h>

bool CB_helper_start(unsigned helper, void (*entry)(void *arg), void *arg, void *stack, size_t stack_bytes);
