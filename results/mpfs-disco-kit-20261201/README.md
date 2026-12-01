# ML-DSA and ML-KEM on the PolarFire SoC, December 2026

The first 64-bit RISC-V hardware of these rounds: the Microchip PolarFire SoC Discovery Kit (MPFS095T), whose two
kinds of core were measured at 600 MHz, the U54 (RV64GC, hart 1) and the E51 (RV64IMAC, hart 0). Three libraries,
every goal they have, every parameter set of ML-DSA and ML-KEM.

- **Everything fits.** All 66 configurations (33 per core) run with correct outputs. The largest firmware takes
  90 KiB of the 127.75 KiB of program memory, and leaves 183 to 187 KiB of heap where the most any configuration uses
  is 118 KiB. See [What fits](#what-fits).
- **The U54 is about twice as fast as the E51**: the E51 needs 1.75 to 2.50 times the U54's cycles. The U54 works
  from a data cache, which cannot be cleared before each measure: its figures are measured with a warm data cache.
  See [The two cores](#the-two-cores).
- **Against the Cortex-M33 of the STM32L552** (the [round of 30 November](../nucleo-l552-20261130/README.md), same
  library versions): the U54 needs 0.57 to 0.98 times the cycles, and at 600 MHz instead of 110 takes 10 to 18 % of
  the time, except wolfSSL's `smallcode` (1.67 to 1.91 times the cycles). See
  [Compared with the STM32L552](#compared-with-the-stm32l552).
- **One configuration was measured again**: on the E51, the slowest ML-DSA-87 signature of wolfSSL `smallcode`
  takes 4.6 billion cycles (7.7 s), more than the 32-bit cycle counts of the first run could hold. Its three ML-DSA
  runs were repeated with 64-bit counts. See [How it was measured](#how-it-was-measured).

## Libraries

The same libraries, at the same commits and in the same configurations as in the
[STM32U5A5 round](../stm32u5a5-20261125/README.md#libraries), where the table of what each goal selects is. On RISC-V
they run their C code: no assembly.

| Library | Name in the results | Version | ML-DSA goals | ML-KEM goals |
|---|---|---|---|---|
| [wolfSSL](https://github.com/sebastien-riou/wolfssl) | wolfssl | 5.9.4, commit `a240b14dd` of the `crypto-benchmark` branch | `smallram`, `smallcode`, `balanced`, `fast` | `smallram`, `smallcode`, `balanced`, `fast` |
| [mldsa-native](https://github.com/pq-code-package/mldsa-native) | mldsa-native | commit `ea97cc79` | `smallram`, `fast` | |
| [mlkem-native](https://github.com/pq-code-package/mlkem-native) | mlkem-native | commit `def37022` | | `fast` |

The other libraries of the earlier rounds do not run here: pqm4 and the STM32 Cryptographic library are for Arm only,
and PQRV for 32-bit RISC-V.

## What fits

How the kit's memory is used, by its lean-bsp board package
([lean-bsp-mpfs-disco-kit](https://github.com/sebastien-riou/lean-bsp-mpfs-disco-kit)):

- **Program memory:** the firmware is stored in the eNVM, 128 KiB less a 256-byte header. The largest firmware of
  this round (wolfSSL ML-DSA-87 `fast`) takes 90.2 KiB on the E51 and 90.5 KiB on the U54.
- **RAM:** at each reset the firmware copies itself to a 512 KiB scratchpad (the L2 cache's memory) and runs from
  there. The scratchpad holds, in order: the firmware's code and data, the heap, a 192 KiB stack for the core that
  runs the benchmark (on the U54, also 4 KiB for the E51, which only starts the board), and 4 KiB for the board's
  own use. The heap gets what the firmware leaves: for the largest firmware, 187.1 KiB on the E51 and 183.0 KiB on
  the U54. The DDR memory is not used.

As measured on the kit (KiB):

| Configuration | Stack | Heap | Room left |
|---|---|---|---|
| wolfssl ML-DSA-87 `fast` | 2.9 | 118.0 | heap: 69.1 (E51), 65.0 (U54) |
| mldsa-native ML-DSA-87 `fast` | 109.6 | 0.0 | stack: 82.4 |

Measuring the stack also needs room: before each operation, lean-benchmark fills a window below the stack pointer
with a pattern, and the stack figure is how much of it the operation overwrote. The window is 160 KiB for
mldsa-native `fast`, 16 KiB for wolfSSL's ML-DSA and 40 KiB for the others: all fit in the 192 KiB stack. Nothing
stops the stack from growing into the heap, so these margins matter.

## The two cores

| Core | Hart | Instruction set | Caches | Cleared before each measure |
|---|---|---|---|---|
| U54 | 1 | RV64GC: integer, compressed, single and double precision floating point | instruction and data caches | instruction cache only: the U54's data cache cannot be invalidated |
| E51 | 0 | RV64IMAC: no floating point | instruction cache; no data cache | instruction cache |

The E51 reads its data from the scratchpad, without a data cache; the U54 keeps them in its data cache, which
nothing empties between measures. Both run the same integer instructions (RV64IMAC); the U54 adds floating point,
which these libraries do not use. The data cache is therefore the likely reason the E51 needs 1.75 to 2.50 times
the U54's cycles: 1.75 to 2.05 for every library and goal but wolfSSL `smallcode`, 2.32 to 2.50 for it. It was not
checked by an experiment. The U54's results carry the info field `cache_clear=icache-only`.

## Compared with the STM32L552

The same library versions on the Cortex-M33 of the STM32L552 at 110 MHz
([round of 30 November](../nucleo-l552-20261130/README.md)). Per library, the range of the ratio of the averages,
over all goals, operations and parameter sets:

| Library | Cycles, U54 / Cortex-M33 | Time, U54 / Cortex-M33 | Cycles, E51 / Cortex-M33 | Time, E51 / Cortex-M33 |
|---|---|---|---|---|
| mldsa-native | 0.61 to 0.79 | 0.11 to 0.14 | 1.13 to 1.60 | 0.21 to 0.29 |
| mlkem-native | 0.68 to 0.79 | 0.12 to 0.14 | 1.28 to 1.44 | 0.23 to 0.26 |
| wolfssl `fast` | 0.57 to 0.83 | 0.10 to 0.15 | 1.07 to 1.48 | 0.20 to 0.27 |
| wolfssl `balanced` | 0.62 to 0.96 | 0.11 to 0.18 | 1.26 to 1.71 | 0.23 to 0.31 |
| wolfssl `smallram` | 0.62 to 0.98 | 0.11 to 0.18 | 1.25 to 1.73 | 0.23 to 0.32 |
| wolfssl `smallcode` | 1.67 to 1.91 | 0.31 to 0.35 | 3.88 to 4.77 | 0.71 to 0.87 |

For example, an average ML-DSA-65 signature with wolfSSL `fast` takes 5.70 million cycles on the U54 against 8.49 on
the Cortex-M33: 9.5 ms against 77 ms. wolfSSL's `smallcode` stands apart on RISC-V; why was not investigated.

## How it was measured

- **Board:** Microchip PolarFire SoC Discovery Kit, MPFS095T, the U54 (hart 1) or the E51 (hart 0) at 600 MHz, code
  and data in the L2 scratchpad (see [What fits](#what-fits)), interrupts masked during the benchmark.
- **Software:** crypto-benchmark is a [lean-bsp](https://github.com/sebastien-riou/lean-bsp) application: its board
  glue, built with the board package, runs the harness and the library, built with `-Os` and link time
  optimization. Commits are in [Versions](#versions).
- **Time:** each operation runs 5 times on each test case, between two readings of the core's cycle counter
  (`mcycle`), the instruction cache cleared before each. The outputs are checked against the test vectors, outside
  the timed code. How each architecture counts cycles: [CYCLE_COUNTS.md](../../CYCLE_COUNTS.md).
- **Memory:**
  - Stack: the deepest use over all the operations, found by filling the stack with a pattern beforehand.
  - Heap: the most heap in use at once over all the operations, in bytes the library asked for.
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
- **Runs:** 66 configurations (core, library, goal, parameter set), one run on the kit for each, all completed with
  correct outputs on their first try, on 1 December 2026 between 08:07 and 09:17.
  - Then the E51's three wolfSSL `smallcode` ML-DSA runs were repeated, at 10:03 to 10:13. In the first run, the
    slowest ML-DSA-87 signature (4.6 billion cycles, 7.7 s) read 317 million: the cycle counts were 32-bit, the
    board's and lean-benchmark's alike, and wrapped. Its average read 172.0 million instead of 214.9. The repeated
    runs count in 64 bits (lean-benchmark v0.0.16, lean-bsp's 64-bit cycle count of contract 1.8).
  - Their ML-DSA-44 and -65 figures are within 0.2 % of the first run's. The tables have the repeated runs for these
    three configurations and the first run for the other 63.

## Reading the figures and the tables

- There is one figure and one table per core and parameter set. Their rows are grouped by goal, and sorted by what
  the goal optimizes: RAM for `smallram`, flash for `smallcode`, time otherwise.
- In the figures, times are in milliseconds, at 600 MHz. In the tables, they are in millions of CPU cycles, as
  measured: one million cycles is 1.67 ms.
- Memory is in KiB. In the figures, RAM is the sum of stack, heap and static RAM.
- The figures print rounded values, without decimal places from 10. The tables have them in full.
- In the figures, each column has its own scale from zero: compare bars inside a column of one figure, not across
  columns or figures.
- ML-DSA: in the figures, the signature has two columns, the average and the slowest of the 100 messages, on scales
  of their own: the slowest takes 11 to 22 times the average. In the tables, key generation and verification are
  averages; signature gives the fastest, the average and the slowest of the 100 messages.
- ML-KEM: in the figures, the bar is the mean over the average keys and the dot is the worst-case key. In the tables,
  each time is given as "average keys / worst-case key". Decapsulating an invalid ciphertext (implicit rejection)
  takes the same time as a valid one: their averages differ by 0.001 million cycles at most.

## On the U54

### ML-DSA-44

![ML-DSA-44 on the PolarFire SoC (RV64GC, 600 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 16 and 337, 15, 12; wolfssl 19 and 396, 28, 19. Goal smallcode: wolfssl 57 and 1235, 28, 17. Goal balanced: wolfssl 11 and 209, 44, 19. Goal fast: wolfssl 6.1 and 90, 63, 32; mldsa-native 11 and 178, 53, 12.](mpfs-disco-kit-rv64gc-mldsa44.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 1.56 | 2.73 | 9.63 | 201.97 | 1.67 | 11.11 | 0.00 | 3.79 | 11.66 |
| `smallram` | wolfssl | 1.45 | 3.17 | 11.31 | 237.80 | 1.61 | 2.10 | 15.16 | 10.88 | 18.58 |
| `smallcode` | wolfssl | 6.50 | 8.51 | 34.26 | 741.15 | 6.41 | 1.98 | 15.16 | 10.88 | 17.43 |
| `balanced` | wolfssl | 1.45 | 2.72 | 6.89 | 125.31 | 1.61 | 2.13 | 31.16 | 10.88 | 19.16 |
| `fast` | wolfssl | 1.21 | 1.84 | 3.67 | 53.83 | 1.20 | 2.89 | 49.00 | 10.88 | 31.95 |
| `fast` | mldsa-native | 1.59 | 2.83 | 6.42 | 107.08 | 1.71 | 49.03 | 0.00 | 3.79 | 11.74 |

### ML-DSA-65

![ML-DSA-65 on the PolarFire SoC (RV64GC, 600 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 29 and 622, 19, 11; wolfssl 36 and 778, 33, 19. Goal smallcode: wolfssl 112 and 2495, 33, 17. Goal balanced: wolfssl 19 and 334, 63, 19. Goal fast: wolfssl 9.5 and 137, 90, 32; mldsa-native 17 and 279, 79, 12.](mpfs-disco-kit-rv64gc-mldsa65.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 2.65 | 4.19 | 17.46 | 373.28 | 2.75 | 12.88 | 0.00 | 5.85 | 11.19 |
| `smallram` | wolfssl | 2.46 | 5.11 | 21.72 | 466.85 | 2.60 | 2.10 | 20.16 | 10.88 | 18.58 |
| `smallcode` | wolfssl | 11.58 | 14.09 | 67.46 | 1497.00 | 11.04 | 1.98 | 20.16 | 10.88 | 17.43 |
| `balanced` | wolfssl | 2.46 | 4.16 | 11.20 | 200.19 | 2.60 | 2.13 | 50.16 | 10.88 | 19.16 |
| `fast` | wolfssl | 2.04 | 2.84 | 5.70 | 82.12 | 1.99 | 2.89 | 76.00 | 10.88 | 31.95 |
| `fast` | mldsa-native | 2.71 | 4.33 | 10.19 | 167.38 | 2.80 | 73.16 | 0.00 | 5.85 | 11.91 |

### ML-DSA-87

![ML-DSA-87 on the PolarFire SoC (RV64GC, 600 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 37 and 746, 22, 12; wolfssl 48 and 981, 39, 19. Goal smallcode: wolfssl 148 and 3170, 39, 17. Goal balanced: wolfssl 23 and 358, 95, 19. Goal fast: wolfssl 12 and 145, 132, 32; mldsa-native 21 and 299, 117, 12.](mpfs-disco-kit-rv64gc-mldsa87.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 4.41 | 6.53 | 21.93 | 447.60 | 4.56 | 15.12 | 0.00 | 7.32 | 11.53 |
| `smallram` | wolfssl | 4.01 | 8.32 | 28.51 | 588.31 | 4.27 | 2.10 | 26.16 | 10.88 | 18.58 |
| `smallcode` | wolfssl | 19.39 | 23.87 | 89.03 | 1902.01 | 19.06 | 1.98 | 26.16 | 10.88 | 17.42 |
| `balanced` | wolfssl | 4.00 | 6.43 | 13.75 | 214.83 | 4.27 | 2.13 | 82.16 | 10.88 | 19.16 |
| `fast` | wolfssl | 3.41 | 4.55 | 7.41 | 87.14 | 3.39 | 2.89 | 118.00 | 10.88 | 31.94 |
| `fast` | mldsa-native | 4.53 | 6.83 | 12.88 | 179.43 | 4.68 | 109.58 | 0.00 | 7.32 | 11.97 |

### ML-KEM-512

![ML-KEM-512 on the PolarFire SoC (RV64GC, 600 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: wolfssl 1.2 and 1.3, 13, 17. Goal smallcode: wolfssl 3.8 and 4.2, 14, 10. Goal balanced: wolfssl 1.2 and 1.3, 14, 12. Goal fast: wolfssl 1.0 and 1.1, 17, 24; mlkem-native 1.3 and 1.4, 13, 7.8.](mpfs-disco-kit-rv64gc-mlkem512.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | wolfssl | 0.465 / 0.495 | 0.536 / 0.566 | 0.746 / 0.776 | 1.46 | 3.75 | 8.08 | 16.66 |
| `smallcode` | wolfssl | 1.779 / 2.002 | 1.801 / 2.025 | 2.303 / 2.526 | 8.87 | 0.00 | 5.01 | 10.38 |
| `balanced` | wolfssl | 0.461 / 0.491 | 0.533 / 0.563 | 0.742 / 0.772 | 8.99 | 0.00 | 5.01 | 11.53 |
| `fast` | wolfssl | 0.413 / 0.445 | 0.458 / 0.490 | 0.610 / 0.642 | 1.48 | 7.25 | 8.08 | 24.29 |
| `fast` | mlkem-native | 0.472 / 0.502 | 0.611 / 0.641 | 0.798 / 0.828 | 13.33 | 0.00 | 0.00 | 7.77 |

### ML-KEM-768

![ML-KEM-768 on the PolarFire SoC (RV64GC, 600 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: wolfssl 1.90 and 1.96, 15, 17. Goal smallcode: wolfssl 6.10 and 6.56, 14, 10. Goal balanced: wolfssl 1.88 and 1.95, 14, 12. Goal fast: wolfssl 1.62 and 1.68, 21, 24; mlkem-native 2.01 and 2.07, 19, 7.8.](mpfs-disco-kit-rv64gc-mlkem768.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | wolfssl | 0.765 / 0.802 | 0.856 / 0.893 | 1.139 / 1.176 | 1.46 | 5.56 | 8.08 | 16.66 |
| `smallcode` | wolfssl | 2.816 / 3.088 | 2.953 / 3.226 | 3.663 / 3.936 | 8.87 | 0.00 | 5.01 | 10.38 |
| `balanced` | wolfssl | 0.756 / 0.794 | 0.847 / 0.885 | 1.129 / 1.167 | 8.99 | 0.00 | 5.01 | 11.53 |
| `fast` | wolfssl | 0.695 / 0.734 | 0.764 / 0.803 | 0.970 / 1.010 | 1.48 | 11.56 | 8.08 | 24.29 |
| `fast` | mlkem-native | 0.776 / 0.813 | 0.956 / 0.993 | 1.204 / 1.242 | 19.36 | 0.00 | 0.00 | 7.79 |

### ML-KEM-1024

![ML-KEM-1024 on the PolarFire SoC (RV64GC, 600 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: wolfssl 2.7 and 2.8, 17, 17. Goal smallcode: wolfssl 9.4 and 9.9, 14, 10. Goal balanced: wolfssl 2.7 and 2.8, 14, 12. Goal fast: wolfssl 2.4 and 2.5, 27, 24; mlkem-native 2.8 and 2.9, 26, 8.1.](mpfs-disco-kit-rv64gc-mlkem1024.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | wolfssl | 1.162 / 1.206 | 1.272 / 1.316 | 1.632 / 1.676 | 1.46 | 7.53 | 8.08 | 16.66 |
| `smallcode` | wolfssl | 4.522 / 4.852 | 4.676 / 5.006 | 5.617 / 5.947 | 8.87 | 0.00 | 5.01 | 10.38 |
| `balanced` | wolfssl | 1.150 / 1.194 | 1.256 / 1.300 | 1.614 / 1.659 | 8.99 | 0.00 | 5.01 | 11.53 |
| `fast` | wolfssl | 1.086 / 1.133 | 1.165 / 1.212 | 1.430 / 1.476 | 1.48 | 17.03 | 8.08 | 24.29 |
| `fast` | mlkem-native | 1.173 / 1.216 | 1.389 / 1.432 | 1.704 / 1.748 | 26.34 | 0.00 | 0.00 | 8.10 |

## On the E51

### ML-DSA-44

![ML-DSA-44 on the PolarFire SoC (RV64IMAC, 600 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 33 and 687, 15, 12; wolfssl 36 and 768, 28, 19. Goal smallcode: wolfssl 135 and 2939, 28, 17. Goal balanced: wolfssl 21 and 382, 44, 19. Goal fast: wolfssl 11 and 157, 63, 32; mldsa-native 22 and 365, 53, 12.](mpfs-disco-kit-rv64imac-mldsa44.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 3.04 | 5.71 | 19.75 | 412.34 | 3.41 | 11.11 | 0.00 | 3.79 | 11.65 |
| `smallram` | wolfssl | 2.85 | 5.99 | 21.79 | 460.72 | 3.18 | 2.10 | 15.16 | 10.88 | 18.58 |
| `smallcode` | wolfssl | 15.91 | 19.79 | 81.19 | 1763.55 | 15.62 | 1.98 | 15.16 | 10.88 | 17.42 |
| `balanced` | wolfssl | 2.85 | 5.06 | 12.69 | 228.90 | 3.18 | 2.13 | 31.16 | 10.88 | 19.16 |
| `fast` | wolfssl | 2.26 | 3.23 | 6.43 | 94.05 | 2.28 | 2.90 | 49.00 | 10.88 | 31.95 |
| `fast` | mldsa-native | 3.01 | 5.73 | 13.08 | 219.26 | 3.35 | 49.03 | 0.00 | 3.79 | 11.73 |

### ML-DSA-65

![ML-DSA-65 on the PolarFire SoC (RV64IMAC, 600 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 59 and 1246, 19, 11; wolfssl 71 and 1525, 33, 19. Goal smallcode: wolfssl 268 and 5970, 33, 17. Goal balanced: wolfssl 34 and 608, 63, 19. Goal fast: wolfssl 17 and 238, 90, 32; mldsa-native 34 and 560, 79, 12.](mpfs-disco-kit-rv64imac-mldsa65.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 5.17 | 8.61 | 35.17 | 747.50 | 5.48 | 12.88 | 0.00 | 5.85 | 11.19 |
| `smallram` | wolfssl | 4.87 | 9.75 | 42.32 | 915.24 | 5.21 | 2.10 | 20.16 | 10.88 | 18.58 |
| `smallcode` | wolfssl | 28.50 | 32.98 | 160.72 | 3582.18 | 27.09 | 1.98 | 20.16 | 10.88 | 17.42 |
| `balanced` | wolfssl | 4.87 | 7.79 | 20.61 | 364.81 | 5.21 | 2.13 | 50.16 | 10.88 | 19.16 |
| `fast` | wolfssl | 3.86 | 5.08 | 10.04 | 142.76 | 3.85 | 2.90 | 76.00 | 10.88 | 31.95 |
| `fast` | mldsa-native | 5.08 | 8.62 | 20.38 | 335.89 | 5.43 | 73.16 | 0.00 | 5.85 | 11.91 |

### ML-DSA-87

![ML-DSA-87 on the PolarFire SoC (RV64IMAC, 600 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 73 and 1486, 22, 12; wolfssl 93 and 1940, 39, 19. Goal smallcode: wolfssl 358 and 7689, 39, 17. Goal balanced: wolfssl 43 and 657, 95, 19. Goal fast: wolfssl 22 and 252, 132, 32; mldsa-native 42 and 595, 117, 12.](mpfs-disco-kit-rv64imac-mldsa87.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 8.56 | 13.31 | 43.98 | 891.81 | 9.04 | 15.12 | 0.00 | 7.32 | 11.53 |
| `smallram` | wolfssl | 8.14 | 16.09 | 56.02 | 1164.02 | 8.70 | 2.10 | 26.16 | 10.88 | 18.58 |
| `smallcode` | wolfssl | 48.53 | 56.90 | 214.88 | 4613.21 | 47.51 | 1.98 | 26.16 | 10.88 | 17.43 |
| `balanced` | wolfssl | 8.14 | 12.20 | 25.58 | 394.06 | 8.70 | 2.13 | 82.16 | 10.88 | 19.16 |
| `fast` | wolfssl | 6.59 | 8.27 | 13.22 | 151.32 | 6.68 | 2.90 | 118.00 | 10.88 | 31.96 |
| `fast` | mldsa-native | 8.41 | 13.35 | 25.38 | 356.93 | 8.91 | 109.58 | 0.00 | 7.32 | 11.97 |

### ML-KEM-512

![ML-KEM-512 on the PolarFire SoC (RV64IMAC, 600 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: wolfssl 2.2 and 2.3, 13, 17. Goal smallcode: wolfssl 8.9 and 9.9, 14, 10. Goal balanced: wolfssl 2.2 and 2.3, 14, 12. Goal fast: wolfssl 1.8 and 1.9, 17, 24; mlkem-native 2.4 and 2.5, 13, 7.8.](mpfs-disco-kit-rv64imac-mlkem512.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | wolfssl | 0.865 / 0.929 | 0.944 / 1.007 | 1.324 / 1.388 | 1.46 | 3.75 | 8.08 | 16.65 |
| `smallcode` | wolfssl | 4.274 / 4.837 | 4.217 / 4.781 | 5.353 / 5.918 | 8.87 | 0.00 | 5.01 | 10.37 |
| `balanced` | wolfssl | 0.867 / 0.931 | 0.938 / 1.002 | 1.320 / 1.384 | 8.99 | 0.00 | 5.01 | 11.52 |
| `fast` | wolfssl | 0.740 / 0.807 | 0.805 / 0.871 | 1.065 / 1.132 | 1.48 | 7.25 | 8.08 | 24.28 |
| `fast` | mlkem-native | 0.902 / 0.965 | 1.085 / 1.148 | 1.452 / 1.514 | 13.33 | 0.00 | 0.00 | 7.77 |

### ML-KEM-768

![ML-KEM-768 on the PolarFire SoC (RV64IMAC, 600 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: wolfssl 3.4 and 3.5, 15, 17. Goal smallcode: wolfssl 14.5 and 15.6, 14, 10. Goal balanced: wolfssl 3.4 and 3.5, 14, 12. Goal fast: wolfssl 2.9 and 3.0, 21, 24; mlkem-native 3.6 and 3.8, 19, 7.8.](mpfs-disco-kit-rv64imac-mlkem768.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | wolfssl | 1.423 / 1.502 | 1.528 / 1.607 | 2.050 / 2.129 | 1.46 | 5.56 | 8.08 | 16.66 |
| `smallcode` | wolfssl | 6.814 / 7.509 | 7.031 / 7.726 | 8.677 / 9.373 | 8.87 | 0.00 | 5.01 | 10.38 |
| `balanced` | wolfssl | 1.426 / 1.506 | 1.519 / 1.599 | 2.043 / 2.122 | 8.99 | 0.00 | 5.01 | 11.53 |
| `fast` | wolfssl | 1.254 / 1.336 | 1.362 / 1.445 | 1.720 / 1.803 | 1.48 | 11.56 | 8.08 | 24.29 |
| `fast` | mlkem-native | 1.457 / 1.535 | 1.697 / 1.775 | 2.188 / 2.265 | 19.36 | 0.00 | 0.00 | 7.78 |

### ML-KEM-1024

![ML-KEM-1024 on the PolarFire SoC (RV64IMAC, 600 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: wolfssl 5.0 and 5.1, 17, 17. Goal smallcode: wolfssl 22.2 and 23.6, 14, 10. Goal balanced: wolfssl 5.0 and 5.1, 14, 12. Goal fast: wolfssl 4.2 and 4.4, 27, 24; mlkem-native 5.2 and 5.3, 26, 8.1.](mpfs-disco-kit-rv64imac-mlkem1024.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `smallram` | wolfssl | 2.180 / 2.273 | 2.310 / 2.404 | 2.983 / 3.077 | 1.46 | 7.53 | 8.08 | 16.66 |
| `smallcode` | wolfssl | 10.895 / 11.728 | 11.131 / 11.964 | 13.313 / 14.146 | 8.87 | 0.00 | 5.01 | 10.38 |
| `balanced` | wolfssl | 2.186 / 2.280 | 2.297 / 2.391 | 2.973 / 3.067 | 8.99 | 0.00 | 5.01 | 11.53 |
| `fast` | wolfssl | 1.984 / 2.082 | 2.096 / 2.194 | 2.550 / 2.647 | 1.48 | 17.03 | 8.08 | 24.29 |
| `fast` | mlkem-native | 2.200 / 2.292 | 2.479 / 2.571 | 3.110 / 3.202 | 26.34 | 0.00 | 0.00 | 8.09 |

## Versions

| Component | The 63 configurations of the first run | The E51's three wolfSSL `smallcode` ML-DSA runs | `./initial-setup` gives |
|---|---|---|---|
| [crypto-benchmark](https://github.com/sebastien-riou/crypto-benchmark) | commit `cf4b27e` | commit `7e2e953` | this repository |
| [lean-benchmark](https://github.com/sebastien-riou/lean-benchmark) | tag `v0.0.15`, commit `61970e2938df9a557f974ad836a7146ad19a57c5` | tag `v0.0.16`, commit `e61bdf10273d9699279e8b1f18ed6dc8e38492f3` | `v0.0.16` |
| [lean-bsp](https://github.com/sebastien-riou/lean-bsp) | commit `887f84dd3e1e3ee46945dc10e5b75ab8477133a3` | commit `e4b2a04ec36ae8467884e282eb3abaf74bdfdaca` (contract 1.8) | `e4b2a04` |
| [lean-bsp-mpfs-disco-kit](https://github.com/sebastien-riou/lean-bsp-mpfs-disco-kit), the board package | commit `ea0821ba3d9ea8383fae855dfa301c01b6c9ded4` | commit `61f50ce4df43cc6b53462beeb96a13d0b734d0be` | `61f50ce` |
| [wolfSSL](https://github.com/sebastien-riou/wolfssl), fork | commit `a240b14dda5460944d67974c68993e9f3d3c3417`, wolfSSL 5.9.4 | the same | the same |
| [mldsa-native](https://github.com/pq-code-package/mldsa-native) | commit `ea97cc798b85dad1662bbe9aea4e7e3ec9c4bbbb` | | the same |
| [mlkem-native](https://github.com/pq-code-package/mlkem-native) | commit `def370229aa57d759e5779a27261086d5855aead` | | the same |
| Test vectors | BTVG-MLDSA v0.0.6 and BTVG-MLKEM 0.0.2 | the same | in this repository |
| Compiler | xPack GNU RISC-V Embedded GCC 15.2.0-1 (`riscv-none-elf-gcc 15.2.0`) | the same | nothing: install it and put it first in `PATH` |
| Build and host tools | cmake 4.3.1, Python 3.12 | the same | the Python packages |
| Loading | Microchip's tools, driven by [lean-hwbridge](https://github.com/sebastien-riou/lean-hwbridge) (its daemon reports version `0.1.dev58+gd84417806`); they load the firmware and carry the bytes, which the measures do not depend on | the same | nothing |

`versions.txt` and `versions-e51-smallcode-mldsa.txt` are what `benchmark.py` recorded for the two runs. The first
run's `--out` was a working folder, whose files were copied here.

## Reproducing

Once, to set up: the RISC-V compiler in `PATH`, [lean-hwbridge](https://github.com/sebastien-riou/lean-hwbridge)
running with the kit on it, then the dependencies, which are cloned next to crypto-benchmark (lean-bsp with the board
package):

````
./initial-setup --addons wolfssl,mldsa-native,mlkem-native,lean-bsp-mpfs-disco-kit --test-renode off -y
````

Then one command measures everything again and rebuilds the tables and the figures of this folder. It takes about
70 minutes:

````
pipenv run python benchmark.py --hw-platform mpfs-disco-kit --cores rv64imac rv64gc \
    --lib mldsa-native mlkem-native wolfssl --algo mldsa mlkem \
    --sync-timeout 30 --out results/mpfs-disco-kit-20261201 --keep-going
git diff --stat results/mpfs-disco-kit-20261201
````

- `--sync-timeout 30`: the kit's firmware answers 5 to 10 s after each reset, while its board package trains the DDR;
  the default 3 s are too short.
- `--out` gathers the run's result files and firmware files in `results/mpfs-disco-kit-20261201/data`, which git
  ignores, then writes the tables, the figures, `tables.md` (the figures and tables of this page, in Markdown) and
  `versions.txt`. See [Long runs and publishing a round](../../BENCHMARKING.md#long-runs-and-publishing-a-round).
- A reproduction measures every configuration with 64-bit counts, at the versions `./initial-setup` gives:
  `git diff` shows how far the first run's 63 configurations move with them. The flash of a library can also differ
  by a few bytes: it is measured against a firmware without library, which holds the version string of the harness.
- `--dry-run` lists the runs without making them; `--tables-only` rebuilds the tables and the figures from
  `results/mpfs-disco-kit-20261201/data`.

## Files

| File | Content |
|---|---|
| `README.md` | this page |
| `mpfs-disco-kit-rv64gc-mldsa.csv`, `mpfs-disco-kit-rv64gc-mlkem.csv` | the U54's tables, as `format_results.py` prints them |
| `mpfs-disco-kit-rv64imac-mldsa.csv`, `mpfs-disco-kit-rv64imac-mlkem.csv` | the E51's tables |
| `mpfs-disco-kit-<core>-mldsa44.svg` to `-mlkem1024.svg` | the figures, drawn from the tables by [plot_results.py](../../plot_results.py) |
| `tables.md` | the figures and tables of this page, in Markdown, as `benchmark.py --out` writes them |
| `versions.txt` | the command and the versions of the first run |
| `versions-e51-smallcode-mldsa.txt` | the command and the versions of the E51's repeated wolfSSL `smallcode` ML-DSA runs |

The figures are committed, although they are generated: this page is displayed as it is, without a build step.
