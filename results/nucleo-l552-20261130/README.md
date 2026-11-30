# ML-DSA and ML-KEM on the STM32L552, November 2026

The libraries, goals and parameter sets of the [STM32U5A5 round of 25 November](../stm32u5a5-20261125/README.md),
measured on a smaller Cortex-M33: the NUCLEO-L552ZE-Q, whose STM32L552 has 256 KiB of RAM and runs at 110 MHz.

- **Everything fits.** All 54 configurations (5 libraries, every goal they have, every parameter set) run on this
  board with correct outputs. The tightest is wolfSSL's ML-DSA-87 `fast`, whose heap could grow by 8.4 KiB more
  before allocation fails. See [What fits in 256 KiB of RAM](#what-fits-in-256-kib-of-ram).
- **Fewer cycles than the STM32U5A5, more time.** The same code takes 1 to 16 % fewer cycles than on the STM32U5A5,
  but 22 to 44 % more time, at 110 MHz instead of 160. See [Compared with the STM32U5A5](#compared-with-the-stm32u5a5).

## Libraries

The same libraries, at the same commits and in the same configurations as in the
[STM32U5A5 round](../stm32u5a5-20261125/README.md#libraries), where the table of what each goal selects is.

| Library | Name in the results | Version | ML-DSA goals | ML-KEM goals |
|---|---|---|---|---|
| [wolfSSL](https://github.com/sebastien-riou/wolfssl) | wolfssl | 5.9.4, commit `a240b14dd` of the `crypto-benchmark` branch | `smallram`, `smallcode`, `balanced`, `fast` | `smallram`, `smallcode`, `balanced`, `fast` |
| STM32 Cryptographic library ([X-CUBE-CRYPTOLIB](https://www.st.com/en/embedded-software/x-cube-cryptolib.html)) | stm32pqc | V5.0.0 | `smallram`, `balanced` | `balanced` |
| [pqm4](https://github.com/mupq/pqm4) | pqm4 | commit `0dd10ee5` | `smallram`, `fast` | `smallram`, `fast` |
| [mldsa-native](https://github.com/pq-code-package/mldsa-native) | mldsa-native | commit `ea97cc79` | `smallram`, `fast` | |
| [mlkem-native](https://github.com/pq-code-package/mlkem-native) | mlkem-native | commit `def37022` | | `fast` |

## What fits in 256 KiB of RAM

How the board's memory is used, by its lean-bsp board package
([lean-bsp-nucleo-l552](https://github.com/sebastien-riou/lean-bsp-nucleo-l552)):

- **Flash:** the program gets flash bank 1, 256 KiB; bank 2 is kept for data. The largest firmware of this round
  takes 83 KiB.
- **RAM:** SRAM1, 192 KiB, holds the data, the heap and the stack. The heap grows up from the end of the data and
  stops 32 KiB below the top; the stack grows down from the top, with no limit register, so a stack that met the
  heap would overwrite it without a fault. SRAM2, the 64 KiB above SRAM1, is not used.

Of the 192 KiB, the firmware's own data leaves 105 to 186 KiB free, depending on the library's static RAM. The
configurations with the least RAM to spare, as measured on the board (KiB):

| Configuration | Free RAM | Stack | Heap | Left | Heap could grow by |
|---|---|---|---|---|---|
| wolfssl ML-DSA-87 `fast` | 158.4 | 2.7 | 118.0 | 37.7 | 8.4 |
| mldsa-native ML-DSA-87 `fast` | 160.9 | 109.4 | 0.0 | 51.5 | |
| pqm4 ML-DSA-87 `fast` | 160.9 | 106.2 | 0.0 | 54.7 | |
| wolfssl ML-DSA-87 `balanced` | 158.4 | 1.8 | 82.2 | 74.5 | 44.3 |
| wolfssl ML-DSA-65 `fast` | 161.2 | 2.7 | 76.0 | 82.5 | 53.2 |

"Left" is the free RAM that neither the stack nor the heap reached. For wolfSSL, the last column is what the heap
could still take before the 32 KiB kept for the stack.

Measuring the stack also needs room: before each operation, lean-benchmark fills a window below the stack pointer
with a pattern, and the stack figure is how much of it the operation overwrote. The window is 160 KiB for
mldsa-native `fast` and pqm4's ML-DSA (both goals), set for the signatures that keep the matrix on the stack, and
40 KiB for the others.
At ML-DSA-87, the 160 KiB window fits in 160.9 KiB free with about 0.5 KiB to spare. For wolfSSL's ML-DSA it is
16 KiB since this round: wolfSSL uses less than 3 KiB of stack, and with 40 KiB the heap of ML-DSA-65 and 87 `fast`
grew into the window, so their stack read as the whole window. That change does not move the cycle counts.

## Compared with the STM32U5A5

The STM32U5A5 was measured again on the same day, with the same version of crypto-benchmark and of the libraries,
to compare the two boards on the same code. Per library, the range of the ratio of the averages, over all its
goals, operations and parameter sets:

| Library | Cycles, STM32L552 / STM32U5A5 | Time, STM32L552 / STM32U5A5 |
|---|---|---|
| mldsa-native, mlkem-native | 0.84 to 0.86 | 1.22 to 1.25 |
| pqm4 | 0.91 to 0.96 | 1.32 to 1.40 |
| stm32pqc | 0.89 to 0.96 | 1.30 to 1.40 |
| wolfssl | 0.92 to 0.99 | 1.33 to 1.44 |

For example, at ML-DSA-87 an average signature takes 9.39 million cycles with pqm4 `fast` on the STM32L552, against
10.33 on the STM32U5A5: 85 ms against 65 ms. [vs-stm32u5a5.csv](vs-stm32u5a5.csv) has every row.

- Stack, heap and static RAM are the same on both boards, and flash differs by at most 0.02 KiB (the length of the
  harness's version string). Only time differs.
- The STM32L552 needs fewer cycles mostly for code that works on the stack: mldsa-native and mlkem-native, compiled
  C, gain 14 to 16 %; pqm4's assembly, which keeps more in registers, 4 to 9 %. The likely cause, not checked by an
  experiment here, is where the STM32U5A5 keeps its stack: SRAM5, slower to reach than its SRAM1 (moving it to
  SRAM1 made a library's ML-KEM 11 % faster there). On the STM32L552 the stack is in SRAM1.
- The STM32U5A5's figures of this day are within -0.3 to +1.1 % of those of the round of 25 November: the changes
  to the harness since then do not explain the difference between the boards. Its heap figures are smaller than
  that round's for wolfSSL only because the heap is now measured differently (see
  [How it was measured](#how-it-was-measured)).

## How it was measured

- **Board:** NUCLEO-L552ZE-Q. STM32L552ZE, one Arm Cortex-M33 at 110 MHz, TrustZone off, code in internal flash,
  instruction cache (ICACHE) enabled. Data and stack in SRAM1 (see [What fits](#what-fits-in-256-kib-of-ram)).
- **Software:** crypto-benchmark is a [lean-bsp](https://github.com/sebastien-riou/lean-bsp) application: its board
  glue, built with the board package, runs the harness and the library, built with `-Os` and link time
  optimization. Commits are in [Versions](#versions).
- **Time:** each operation runs 5 times on each test case, between two readings of the CPU's cycle counter, the
  instruction cache cleared before each. The outputs are checked against the test vectors, outside the timed code.
- **Memory:**
  - Stack: the deepest use over all the operations, found by filling the stack with a pattern beforehand.
  - Heap: the most heap in use at once over all the operations, in bytes the library asked for. The round of
    25 November instead added up how much the heap grew in each operation, which counts blocks that are not in use
    at the same time: its figures are larger for wolfSSL, the one library that allocates.
  - Static RAM and flash: what the library adds to a firmware built without it. Flash is code, constants and the
    initial values of data.
  - For ML-DSA, the static RAM includes the key pair, which the benchmark keeps for the library: 3.8, 5.8 and
    7.3 KiB for ML-DSA-44, -65 and -87.
- **Test vectors:**
  - ML-DSA: [BTVG-MLDSA](https://github.com/sebastien-riou/BTVG-MLDSA/tree/v0.0.6) v0.0.6. For each parameter set,
    one key pair and 100 messages of 69 bytes, signed deterministically with an empty context. A signature takes
    4.36, 5.14 and 3.91 attempts on average for ML-DSA-44, -65 and -87 (FIPS 204 expects 4.25, 5.1 and 3.85); the
    slowest message takes 96, 116 and 85 attempts.
  - ML-KEM: [BTVG-MLKEM](https://github.com/sebastien-riou/BTVG-MLKEM/tree/v0.0.2) 0.0.2: 32, 42 and 17 key pairs
    for ML-KEM-512, -768 and -1024. Each set has a best case, keys whose cost matches the long term average, and
    worst cases, whose matrix A needs 4, 5 and 6 extra SHAKE128 blocks (a probability of about 2^-28).
- **Runs:** 54 configurations (library, goal, parameter set), one run on the board for each, all completed with
  correct outputs, on 30 November 2026. The board's port was closed and the board power cycled before each run.
  wolfSSL's 12 ML-DSA runs were made twice, with lean-benchmark's 40 KiB stack window then with 16 KiB: the cycle
  counts are the same, the tables have the second runs.

## Reading the figures and the tables

- There is one figure and one table per parameter set. Their rows are grouped by goal, and sorted by what the goal
  optimizes: RAM for `smallram`, flash for `smallcode`, time otherwise.
- In the figures, times are in milliseconds, at the board's 110 MHz. In the tables, they are in millions of CPU
  cycles, as measured: one million cycles is 9.09 ms on this board.
- Memory is in KiB. In the figures, RAM is the sum of stack, heap and static RAM.
- The figures print rounded values, without decimal places from 10. The tables have them in full.
- In the figures, each column has its own scale from zero: compare bars inside a column of one figure, not across
  columns or figures.

## ML-DSA

In the figures, the signature has two columns: the average, and the slowest of the 100 messages. The slowest has
its own scale because it takes 11 to 22 times the average: on one scale, the averages could not be told apart.
In the tables, key generation and verification are averages. Signature gives the fastest, the average and the
slowest of the 100 messages.

### ML-DSA-44

![ML-DSA-44 on the STM32L552 (Cortex-M33, 110 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: pqm4 123 and 2514, 8.8, 33; mldsa-native 131 and 2789, 15, 12; stm32pqc 121 and 2539, 16, 17; wolfssl 128 and 2718, 26, 16. Goal smallcode: wolfssl 177 and 3800, 26, 14. Goal balanced: wolfssl 70 and 1182, 42, 17; stm32pqc 106 and 2122, 35, 17. Goal fast: pqm4 41 and 648, 48, 28; wolfssl 50 and 701, 61, 25; mldsa-native 75 and 1183, 53, 12.](mldsa44.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | pqm4 | 2.15 | 4.14 | 13.51 | 276.51 | 3.32 | 4.98 | 0.00 | 3.80 | 33.11 |
| `smallram` | mldsa-native | 2.48 | 3.89 | 14.44 | 306.81 | 2.59 | 10.94 | 0.00 | 3.79 | 11.77 |
| `smallram` | stm32pqc | 2.03 | 3.84 | 13.35 | 279.24 | 2.26 | 1.09 | 0.00 | 14.88 | 17.16 |
| `smallram` | wolfssl | 2.25 | 3.72 | 14.03 | 298.99 | 2.35 | 1.73 | 15.16 | 8.89 | 16.43 |
| `smallcode` | wolfssl | 3.44 | 4.98 | 19.46 | 418.05 | 3.49 | 1.59 | 15.16 | 8.89 | 13.60 |
| `balanced` | wolfssl | 2.24 | 3.30 | 7.65 | 130.07 | 2.35 | 1.76 | 31.16 | 8.89 | 16.97 |
| `balanced` | stm32pqc | 2.04 | 3.57 | 11.62 | 233.39 | 2.26 | 1.11 | 0.00 | 33.88 | 17.30 |
| `fast` | pqm4 | 1.68 | 2.11 | 4.53 | 71.28 | 1.70 | 44.66 | 0.00 | 3.80 | 28.30 |
| `fast` | wolfssl | 2.11 | 2.84 | 5.45 | 77.06 | 2.05 | 2.71 | 49.00 | 8.89 | 25.14 |
| `fast` | mldsa-native | 2.54 | 3.82 | 8.20 | 130.16 | 2.65 | 48.88 | 0.00 | 3.79 | 12.02 |

### ML-DSA-65

![ML-DSA-65 on the STM32L552 (Cortex-M33, 110 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: pqm4 238 and 4909, 12, 33; mldsa-native 242 and 5265, 19, 11; stm32pqc 218 and 4640, 22, 17; wolfssl 248 and 5424, 31, 16. Goal smallcode: wolfssl 347 and 7639, 31, 14. Goal balanced: wolfssl 112 and 1844, 61, 17; stm32pqc 193 and 4028, 49, 17. Goal fast: pqm4 65 and 985, 74, 28; wolfssl 77 and 1055, 88, 25; mldsa-native 117 and 1804, 79, 12.](mldsa65.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | pqm4 | 4.07 | 7.00 | 26.17 | 540.01 | 5.79 | 6.49 | 0.00 | 5.86 | 32.62 |
| `smallram` | mldsa-native | 4.29 | 6.02 | 26.64 | 579.12 | 4.31 | 12.76 | 0.00 | 5.84 | 11.29 |
| `smallram` | stm32pqc | 3.47 | 5.84 | 23.98 | 510.38 | 3.70 | 1.09 | 0.00 | 20.95 | 16.76 |
| `smallram` | wolfssl | 3.90 | 6.07 | 27.32 | 596.59 | 3.90 | 1.73 | 20.16 | 8.88 | 16.43 |
| `smallcode` | wolfssl | 6.05 | 8.20 | 38.14 | 840.29 | 5.90 | 1.59 | 20.16 | 8.88 | 13.61 |
| `balanced` | wolfssl | 3.88 | 5.19 | 12.30 | 202.83 | 3.89 | 1.76 | 50.16 | 8.88 | 16.98 |
| `balanced` | stm32pqc | 3.47 | 5.49 | 21.23 | 443.05 | 3.70 | 1.11 | 0.00 | 47.95 | 16.89 |
| `fast` | pqm4 | 2.95 | 3.40 | 7.17 | 108.31 | 2.88 | 68.16 | 0.00 | 5.86 | 28.27 |
| `fast` | wolfssl | 3.56 | 4.47 | 8.49 | 116.00 | 3.43 | 2.71 | 76.00 | 8.88 | 25.15 |
| `fast` | mldsa-native | 4.40 | 5.99 | 12.91 | 198.49 | 4.41 | 72.95 | 0.00 | 5.84 | 11.94 |

### ML-DSA-87

![ML-DSA-87 on the STM32L552 (Cortex-M33, 110 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: pqm4 319 and 6250, 15, 33; mldsa-native 307 and 6391, 22, 12; stm32pqc 274 and 5569, 28, 17; wolfssl 329 and 6904, 37, 16. Goal smallcode: wolfssl 462 and 9790, 37, 14. Goal balanced: wolfssl 142 and 1954, 93, 17; stm32pqc 246 and 4922, 65, 17. Goal fast: pqm4 85 and 1026, 113, 28; wolfssl 102 and 1088, 130, 25; mldsa-native 152 and 1918, 117, 12.](mldsa87.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | pqm4 | 6.82 | 11.55 | 35.12 | 687.46 | 10.10 | 7.99 | 0.00 | 7.33 | 32.95 |
| `smallram` | mldsa-native | 7.21 | 9.61 | 33.77 | 703.04 | 7.25 | 15.02 | 0.00 | 7.32 | 11.65 |
| `smallram` | stm32pqc | 5.79 | 9.07 | 30.15 | 612.61 | 6.16 | 1.09 | 0.00 | 26.41 | 16.99 |
| `smallram` | wolfssl | 6.46 | 10.12 | 36.16 | 759.43 | 6.61 | 1.73 | 26.16 | 8.89 | 16.43 |
| `smallcode` | wolfssl | 10.18 | 13.88 | 50.78 | 1076.86 | 10.19 | 1.59 | 26.16 | 8.89 | 13.61 |
| `balanced` | wolfssl | 6.43 | 8.39 | 15.62 | 214.89 | 6.60 | 1.76 | 82.16 | 8.89 | 16.98 |
| `balanced` | stm32pqc | 5.79 | 8.59 | 27.09 | 541.37 | 6.16 | 1.11 | 0.00 | 63.41 | 17.12 |
| `fast` | pqm4 | 5.00 | 5.67 | 9.39 | 112.84 | 4.96 | 106.16 | 0.00 | 7.33 | 28.44 |
| `fast` | wolfssl | 6.02 | 7.28 | 11.17 | 119.67 | 5.90 | 2.71 | 118.00 | 8.89 | 25.14 |
| `fast` | mldsa-native | 7.42 | 9.71 | 16.73 | 210.94 | 7.46 | 109.38 | 0.00 | 7.32 | 11.99 |

## ML-KEM

In the figures, the bar is the mean over the average keys and the dot is the worst-case key. In the tables, each
time is given as "average keys / worst-case key". Decapsulating an invalid ciphertext (implicit rejection) takes
the same time as a valid one: the two are equal at the precision of the tables.

### ML-KEM-512

![ML-KEM-512 on the STM32L552 (Cortex-M33, 110 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: pqm4 5.5 and 5.9, 2.8, 22; wolfssl 7.0 and 7.5, 11, 19. Goal smallcode: wolfssl 12.6 and 13.6, 14, 8.8. Goal balanced: wolfssl 7.0 and 7.5, 14, 15; stm32pqc 22.0 and 22.5, 4.7, 14. Goal fast: pqm4 5.4 and 5.9, 5.6, 25; wolfssl 6.7 and 7.3, 14, 22; mlkem-native 9.2 and 9.7, 13, 8.3.](mlkem512.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | pqm4 | 0.484 / 0.535 | 0.483 / 0.534 | 0.601 / 0.653 | 2.75 | 0.00 | 0.01 | 21.73 |
| `smallram` | wolfssl | 0.560 / 0.620 | 0.594 / 0.653 | 0.765 / 0.825 | 1.20 | 3.75 | 6.06 | 18.60 |
| `smallcode` | wolfssl | 0.990 / 1.100 | 1.067 / 1.177 | 1.381 / 1.491 | 8.59 | 0.00 | 4.98 | 8.76 |
| `balanced` | wolfssl | 0.561 / 0.620 | 0.598 / 0.658 | 0.770 / 0.830 | 8.73 | 0.00 | 4.98 | 15.18 |
| `balanced` | stm32pqc | 0.656 / 0.706 | 2.088 / 2.139 | 2.419 / 2.470 | 4.68 | 0.00 | 0.03 | 13.53 |
| `fast` | pqm4 | 0.483 / 0.535 | 0.478 / 0.530 | 0.595 / 0.647 | 5.63 | 0.00 | 0.01 | 24.53 |
| `fast` | wolfssl | 0.563 / 0.623 | 0.575 / 0.635 | 0.741 / 0.800 | 1.13 | 7.25 | 6.06 | 21.63 |
| `fast` | mlkem-native | 0.683 / 0.744 | 0.797 / 0.858 | 1.010 / 1.070 | 13.15 | 0.00 | 0.00 | 8.29 |

### ML-KEM-768

![ML-KEM-768 on the STM32L552 (Cortex-M33, 110 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: pqm4 8.8 and 9.4, 3.1, 22; wolfssl 11.0 and 11.7, 13, 19. Goal smallcode: wolfssl 20.0 and 21.2, 14, 8.8. Goal balanced: wolfssl 11.0 and 11.7, 14, 15; stm32pqc 31.4 and 32.0, 5.5, 14. Goal fast: pqm4 8.7 and 9.3, 6.6, 25; wolfssl 10.6 and 11.3, 19, 22; mlkem-native 14.4 and 15.1, 19, 8.1.](mlkem768.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | pqm4 | 0.787 / 0.851 | 0.805 / 0.869 | 0.973 / 1.037 | 3.12 | 0.00 | 0.01 | 21.62 |
| `smallram` | wolfssl | 0.920 / 0.994 | 0.974 / 1.048 | 1.212 / 1.286 | 1.20 | 5.56 | 6.06 | 18.61 |
| `smallcode` | wolfssl | 1.621 / 1.757 | 1.756 / 1.892 | 2.195 / 2.331 | 8.59 | 0.00 | 4.98 | 8.77 |
| `balanced` | wolfssl | 0.921 / 0.995 | 0.977 / 1.051 | 1.214 / 1.288 | 8.73 | 0.00 | 4.98 | 15.20 |
| `balanced` | stm32pqc | 1.073 / 1.136 | 3.001 / 3.064 | 3.455 / 3.518 | 5.49 | 0.00 | 0.03 | 13.53 |
| `fast` | pqm4 | 0.782 / 0.848 | 0.795 / 0.860 | 0.959 / 1.024 | 6.64 | 0.00 | 0.01 | 24.76 |
| `fast` | wolfssl | 0.891 / 0.965 | 0.934 / 1.009 | 1.165 / 1.239 | 1.13 | 11.56 | 6.06 | 21.64 |
| `fast` | mlkem-native | 1.116 / 1.191 | 1.292 / 1.367 | 1.580 / 1.656 | 19.23 | 0.00 | 0.00 | 8.07 |

### ML-KEM-1024

![ML-KEM-1024 on the STM32L552 (Cortex-M33, 110 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: pqm4 13.4 and 14.1, 3.8, 23; wolfssl 16.4 and 17.2, 15, 19. Goal smallcode: wolfssl 29.7 and 31.2, 14, 8.8. Goal balanced: wolfssl 16.4 and 17.2, 14, 15; stm32pqc 42.6 and 43.3, 6.5, 14. Goal fast: pqm4 13.2 and 13.9, 7.8, 25; wolfssl 15.8 and 16.6, 24, 22; mlkem-native 21.0 and 21.8, 26, 8.4.](mlkem1024.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | pqm4 | 1.239 / 1.315 | 1.259 / 1.334 | 1.479 / 1.555 | 3.79 | 0.00 | 0.01 | 22.59 |
| `smallram` | wolfssl | 1.426 / 1.514 | 1.496 / 1.584 | 1.804 / 1.892 | 1.20 | 7.53 | 6.06 | 18.62 |
| `smallcode` | wolfssl | 2.538 / 2.700 | 2.699 / 2.861 | 3.266 / 3.428 | 8.59 | 0.00 | 4.98 | 8.78 |
| `balanced` | wolfssl | 1.427 / 1.515 | 1.496 / 1.584 | 1.801 / 1.889 | 8.73 | 0.00 | 4.98 | 15.20 |
| `balanced` | stm32pqc | 1.690 / 1.765 | 4.094 / 4.169 | 4.687 / 4.762 | 6.46 | 0.00 | 0.03 | 13.76 |
| `fast` | pqm4 | 1.231 / 1.307 | 1.239 / 1.316 | 1.456 / 1.533 | 7.78 | 0.00 | 0.01 | 25.10 |
| `fast` | wolfssl | 1.386 / 1.474 | 1.434 / 1.522 | 1.734 / 1.822 | 1.13 | 17.03 | 6.06 | 21.65 |
| `fast` | mlkem-native | 1.725 / 1.815 | 1.939 / 2.029 | 2.308 / 2.398 | 26.25 | 0.00 | 0.00 | 8.41 |

## Versions

Commits are those of the measures. The third column says what `./initial-setup` installs, since it checks out the
versions pinned in [setup_manifest.py](../../setup_manifest.py).

| Component | Measured with | `./initial-setup` gives |
|---|---|---|
| [crypto-benchmark](https://github.com/sebastien-riou/crypto-benchmark) | the working tree that became commit `402f2549` (`b827647` with the changes of that commit: the STM32L552's platform, the STM32 Cryptographic library on the STM32L5, wolfSSL's 16 KiB stack window) | this repository |
| [lean-benchmark](https://github.com/sebastien-riou/lean-benchmark) | tag `v0.0.14`, commit `482da7466406863761940ec4c0356f523038ce19` | the same |
| [lean-bsp](https://github.com/sebastien-riou/lean-bsp) | commits `04f81f1` to `675d9f1`: the code of `ac2a4a3d15bfdbabb71b7ebaf645394e08d21a02`, the later commits changing only its documentation and adding a board check of its own | commit `ac2a4a3` |
| [lean-bsp-nucleo-l552](https://github.com/sebastien-riou/lean-bsp-nucleo-l552), the board package | commit `889bf54fa703de78295175ae78fe107102aedf48` | the same |
| [lean-bsp-nucleo-u5a5](https://github.com/sebastien-riou/lean-bsp-nucleo-u5a5), for the comparison | commit `c27bc8721b1efa90be06b2c2c01db74962cee5b0` | the same |
| [wolfSSL](https://github.com/sebastien-riou/wolfssl), fork | commit `a240b14dda5460944d67974c68993e9f3d3c3417` (tag `crypto-benchmark-0.0.16` + 1 commit), wolfSSL 5.9.4 | the same commit |
| [pqm4](https://github.com/mupq/pqm4) | commit `0dd10ee5c4572bcf3abb80f46b997edc3055d48c`, with its `mupq` submodule at `0a7c576923c7d00de49e4ce25b446451dc4fad3f` | the same |
| [mldsa-native](https://github.com/pq-code-package/mldsa-native) | commit `ea97cc798b85dad1662bbe9aea4e7e3ec9c4bbbb` | the same |
| [mlkem-native](https://github.com/pq-code-package/mlkem-native) | commit `def370229aa57d759e5779a27261086d5855aead` | the same |
| STM32 Cryptographic library | [X-CUBE-CRYPTOLIB](https://www.st.com/en/embedded-software/x-cube-cryptolib.html) V5.0.0 | nothing: download it from ST and extract it to `STM32_Cryptographic/` (see [Setup.md](../../Setup.md)) |
| Test vectors | BTVG-MLDSA v0.0.6 and BTVG-MLKEM 0.0.2 | in this repository (`libmldsa-lbmk/include`, `libmlkem-lbmk/include`) |
| Compiler | xPack GNU Arm Embedded GCC 14.2.1-1.1 (`arm-none-eabi-gcc 14.2.1 20241119`) | nothing: install it and put it first in `PATH` |
| Build and host tools | cmake 4.3.1, Python 3.12 with the packages of `Pipfile.lock` | the Python packages |
| Flashing | STM32CubeProgrammer v2.22.0, driven by [lean-hwbridge](https://github.com/sebastien-riou/lean-hwbridge) (commit `4e2ad66b9cc060959089b7fbed88248c50e64819` with uncommitted changes to its client protocol; it loads the firmware and carries the bytes, which the measures do not depend on) | nothing |

## Reproducing

Once, to set up: the compiler in `PATH`, X-CUBE-CRYPTOLIB V5.0.0 extracted to `STM32_Cryptographic/` (see
[Setup.md](../../Setup.md)), [lean-hwbridge](https://github.com/sebastien-riou/lean-hwbridge) running with the board
on it, then the dependencies, which are cloned next to crypto-benchmark (lean-bsp with the board package):

````
./initial-setup --addons wolfssl,pqm4,mldsa-native,mlkem-native,lean-bsp-nucleo-l552 --test-renode off -y
````

Then one command measures everything again and rebuilds the tables and the figures of this folder. It takes about
90 minutes:

````
pipenv run python benchmark.py --hw-platform nucleo-l552 --cores cortex-m33 \
    --lib wolfssl stm32pqc pqm4 mldsa-native mlkem-native --algo mldsa mlkem \
    --out results/nucleo-l552-20261130 --keep-going
git diff --stat results/nucleo-l552-20261130
````

- `--out` gathers the run's result files and firmware files in `results/nucleo-l552-20261130/data`, which git ignores, then
  writes the tables, the figures, `tables.md` (the figures and tables of this page, in Markdown) and `versions.txt`
  (the command and the versions of what was measured). See
  [Long runs and publishing a round](../../BENCHMARKING.md#long-runs-and-publishing-a-round).
- A run that fails on the board is tried again twice, the board power cycled through lean-hwbridge before each new
  try. With `--keep-going`, a run that still fails is left out and listed at the end.
- `git diff` shows how the reproduction differs from this page's files. The flash of a library can differ by a few
  bytes: it is measured against a firmware without library, which holds the version string of the harness. The
  tables' note "Library revision" gives stm32pqc's version (V5.0.0) where this folder's tables say `?`: crypto-benchmark
  did not record the version of that package yet.
- `--dry-run` lists the runs without making them; `--tables-only` rebuilds the tables and the figures from
  `results/nucleo-l552-20261130/data`.
- Use a commit of crypto-benchmark that has `--out`: it came after the measures.
- What was checked: the measures of this page were made before `--out` existed, by crypto-benchmark's own test
  scripts, one `benchmark.py` call per configuration. The same evening, the command above measured the whole round
  again on the same board: 54 runs in 88 minutes, none tried twice. It gave back this folder's tables, figures and
  `tables.md` byte for byte: the same cycles, stack, heap and flash. That run had crypto-benchmark `89166cc` with
  the changes that brought `--out`, and the board package one commit after the pinned one (`6204295`, contract
  1.7). `versions.txt` is that run's.

## Files

| File | Content |
|---|---|
| `README.md` | this page |
| `mldsa.csv`, `mlkem.csv` | the tables, as `format_results.py` prints them |
| `mldsa44.svg` to `mlkem1024.svg` | the figures, drawn from the tables by [plot_results.py](../../plot_results.py) |
| `tables.md` | the figures and tables of this page, in Markdown, as `benchmark.py --out` writes them |
| `versions.txt` | the command and the versions of the reproduction by `benchmark.py --out` (those of the measures are in [Versions](#versions)) |
| `vs-stm32u5a5.csv` | every operation's average on both boards, at the same version, and the ratios |

The figures are committed, although they are generated: this page is displayed as it is, without a build step.
