/*
 * pqcmark's porting layer for std_bench (std_bench.py ... pqcmark): settings.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef PQC_PORTME_H
#define PQC_PORTME_H
#include "bench.h"

/* std_bench.py defines PQC_COMPILER, PQC_FLAGS and PQC_MEMORY, and PQC_SCRUB_BYTES for a core with branch
 * predictor state (no core of these Arty systems has a cache). */
#ifndef PQC_MEMORY
#define PQC_MEMORY "?"
#endif

#endif
