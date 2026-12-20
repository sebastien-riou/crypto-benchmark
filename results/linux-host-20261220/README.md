# ML-DSA and ML-KEM on an x86-64 laptop CPU, December 2026

mldsa-native and mlkem-native on one core of a laptop: an AMD Ryzen AI 9 HX PRO 370, used as a board through the
`linux-host` board package. Both libraries run with their x86-64 AVX2 code, every goal they have, every parameter
set of ML-DSA and ML-KEM, on the test vectors of the board rounds.

- **Thousands of cycles, not millions.** ML-KEM-768 decapsulation takes 41.9 thousand cycles (8.8 µs), and an
  ML-DSA-65 signature 312 thousand cycles on average (67 µs), with the `fast` goals. See
  [The figures and the tables](#the-figures-and-the-tables).
- **22 to 44 times fewer cycles than the Cortex-M33** of the STM32L552 (the
  [round of 30 November](../nucleo-l552-20261130/README.md), same library versions): 36 to 44 times for the `fast`
  goals, 22 to 23 times for ML-DSA `smallram`. Against the U54 of the PolarFire SoC: 13 to 34 times. See
  [Compared with the boards](#compared-with-the-boards).
- **Reproducible within ±0.4 %.** The figures are core cycles, which do not depend on the clock. Ten other rounds
  of the same code, on the laptop in daily use, kept every average within ±0.34 % of their mean, and this round is
  within 0.12 % of it. See [How steady](#how-steady).

This round replaces the one of 19 December, whose figures moved by up to 12 % from one round to the next.

## Libraries

The libraries are at the commits of the board rounds since 25 November. On the host they run their x86-64 code,
which the microcontrollers do not have.

| Library | Name in the results | Version | ML-DSA goals | ML-KEM goals |
|---|---|---|---|---|
| [mldsa-native](https://github.com/pq-code-package/mldsa-native) | mldsa-native | commit `ea97cc79` | `smallram`, `fast` | |
| [mlkem-native](https://github.com/pq-code-package/mlkem-native) | mlkem-native | commit `def37022` | | `fast` |

| Library | Goal | Configuration on the host |
|---|---|---|
| mldsa-native | `smallram` | `MLD_CONFIG_REDUCE_RAM`, the AVX2 backends (arithmetic, and Keccak four states at a time), `-march=x86-64-v3 -O3` |
| mldsa-native | `fast` | the default memory mode, the AVX2 backends, `-march=x86-64-v3 -O3` |
| mlkem-native | `fast` | the AVX2 backends (arithmetic, and Keccak four states at a time), `-march=x86-64-v3 -O3` |

On the boards, the same goals are built with `-Os` and without the AVX2 backends, and mlkem-native's `fast` uses one
Keccak state at a time (`MLK_CONFIG_SERIAL_FIPS202_ONLY`): those were the fastest on microcontrollers.
On the host, `-O3`, the backends and the 4-way Keccak are the libraries' own defaults. See
[LIBRARIES.md](../../LIBRARIES.md#mldsa-native).

## How it was measured

- **Machine:** a laptop with an AMD Ryzen AI 9 HX PRO 370, which has 4 Zen 5 cores (up to 5.16 GHz) and 8 Zen 5c
  cores (up to 3.29 GHz), under Linux 7.0 (Ubuntu), its desktop session running and in use. The benchmark process
  was pinned to CPU 2, a Zen 5 core (`LEAN_BSP_CPUS=2`). Nothing else was set up: no `host-bench-prep`, ASLR on, the
  clock free (between 4,210 and 5,054 MHz at the start of the launches).
- **Software:** crypto-benchmark is a [lean-bsp](https://github.com/sebastien-riou/lean-bsp) application. The board
  package [lean-bsp-linux-host](https://github.com/sebastien-riou/lean-bsp-linux-host) builds it as a Linux process,
  which `benchmark.py` talks to as it does to a board. The harness is built with GCC 15.2 and `-Os`, the libraries
  with the flags of [Libraries](#libraries). Commits are in [Versions](#versions).
- **Time:** core cycles, counted by the CPU and read with `rdpmc` (Linux perf, `kernel.perf_event_paranoid` at 2).
  They do not depend on the clock, as a board's cycles do not. See
  [CYCLE_COUNTS.md](../../CYCLE_COUNTS.md#the-host).
  - Each configuration runs as 5 processes in a row (launches), each a fresh copy of the executable, and each
    operation runs 50 times on each test case in each launch: 250 trials, not 5 as on the boards.
  - Each test case counts for the fastest of its 250 trials: other work on the machine only adds cycles. The
    averages are means of these minima, the worst cases the slowest one.
  - The caches are not cleared between trials: each trial runs with the caches as the previous one left them. On
    the boards they are cleared before each trial, except the U54's data cache.
  - The outputs are checked against the test vectors, outside the timed code.
- **Memory:**
  - Stack: the deepest use over all the operations, found by filling the stack with a pattern beforehand.
  - Heap: the most heap in use at once over all the operations, in bytes the library asked for. Neither library uses
    any.
  - Static RAM and flash: what the library adds to the executable, against one built without it. Flash is code,
    constants and the initial values of data. On the host this is x86-64 code built with `-O3`: 50 to 96 KiB, 6 to 8
    times the `-Os` builds of the boards. mlkem-native takes more at ML-KEM-512 (69 KiB) than at ML-KEM-768 (50 KiB):
    with two polynomials per vector, GCC inlines and unrolls more of the encryption and key generation.
  - For ML-DSA, the static RAM includes the key pair, which the benchmark keeps for the library: 3.8, 5.9 and 7.3 KiB
    for ML-DSA-44, -65 and -87.
- **Test vectors:** those of the board rounds.
  - ML-DSA: [BTVG-MLDSA](https://github.com/sebastien-riou/BTVG-MLDSA/tree/v0.0.6) v0.0.6. For each parameter set,
    one key pair and 100 messages of 69 bytes, signed deterministically with an empty context.
  - ML-KEM: [BTVG-MLKEM](https://github.com/sebastien-riou/BTVG-MLKEM/tree/v0.0.2) 0.0.2: 32, 42 and 17 key pairs
    for ML-KEM-512, -768 and -1024. Each set has a best case, keys whose cost matches the long term average, and
    worst cases, whose matrix A needs 4, 5 and 6 extra SHAKE128 blocks.
- **Runs:** 9 configurations (library, goal, parameter set), 45 launches, all with correct outputs, on 20 December
  2026 between 15:30 and 15:33: 2 minutes 20 seconds for the whole round, builds included.

## How steady

The same afternoon, the same code ran ten full rounds on CPU 2: five with `host-bench-prep on` (CPU 2's SMT
sibling offline, the other tasks and the interrupts moved to the other CPUs) and five without, the machine in use.

| Figure | Largest deviation from the mean of the ten rounds | Median deviation |
|---|---|---|
| Averages | ±0.34 % | ±0.11 % |
| Fastest | ±0.46 % | ±0.14 % |
| Worst cases | ±0.37 % | ±0.15 % |

The five rounds with `host-bench-prep` and the five without were as steady as each other (averages within ±0.26 and
±0.23 % of their own means). This round, measured afterwards without it, is within 0.12 % of the mean of the ten on
every average.

Three things made the round of 19 December move by up to 12 %, and are now handled
([CYCLE_COUNTS.md](../../CYCLE_COUNTS.md#the-host)):
- **Where the stack starts in its page,** which Linux randomizes: whole ML-DSA operations moved by up to 18 %. The
  benchmark now moves the stack pointer to a page boundary first.
- **Bursts of other work** on the core or its SMT sibling, seconds long, slowed every trial of several test cases by
  20 to 30 %: each test case now counts for its fastest trial over 5 launches.
- **The executable's physical pages,** shared by all the launches of a build: two builds of the same bytes differed by
  2 to 4 % in whole configurations. Each launch now runs a fresh copy of the executable.

The `.csv` files also give, for each operation, the quartiles of all its trials (the first quartile, the median and
the third quartile): they show the noise that the minima leave out. For ML-KEM and for ML-DSA key generation and
verification, the first and third quartiles are within 3.1 % of each other. The quartiles of a signature spread for
another reason: the number of attempts differs from message to message.

## Compared with the boards

How many times the host's cycles each board needs, on the average figures, for the main operation. The boards are
the STM32L552 (Cortex-M33, the [round of 30 November](../nucleo-l552-20261130/README.md)) and the PolarFire SoC's
U54 (RV64GC, the [round of 1 December](../mpfs-disco-kit-20261201/README.md)), with the same library versions.

| Library | Goal | Operation | Parameter set | Host (thousand cycles) | STM32L552 (million cycles) | STM32L552 / host | U54 (million cycles) | U54 / host |
|---|---|---|---|---|---|---|---|---|
| mldsa-native | `smallram` | Signature | ML-DSA-44 | 623.6 | 14.44 | 23.2 | 9.63 | 15.4 |
| mldsa-native | `smallram` | Signature | ML-DSA-65 | 1141.7 | 26.64 | 23.3 | 17.46 | 15.3 |
| mldsa-native | `smallram` | Signature | ML-DSA-87 | 1494.1 | 33.77 | 22.6 | 21.93 | 14.7 |
| mldsa-native | `fast` | Signature | ML-DSA-44 | 199.4 | 8.20 | 41.1 | 6.42 | 32.2 |
| mldsa-native | `fast` | Signature | ML-DSA-65 | 312.1 | 12.91 | 41.4 | 10.19 | 32.6 |
| mldsa-native | `fast` | Signature | ML-DSA-87 | 380.2 | 16.73 | 44.0 | 12.88 | 33.9 |
| mlkem-native | `fast` | Decapsulation | ML-KEM-512 | 27.5 | 1.01 | 36.8 | 0.80 | 29.0 |
| mlkem-native | `fast` | Decapsulation | ML-KEM-768 | 41.9 | 1.58 | 37.7 | 1.20 | 28.8 |
| mlkem-native | `fast` | Decapsulation | ML-KEM-1024 | 58.7 | 2.31 | 39.3 | 1.70 | 29.0 |

Over all the operations, the ratios are 36 to 42 for mlkem-native, 38 to 44 for mldsa-native `fast` and 22 to 23
for mldsa-native `smallram` against the STM32L552; 25 to 30, 24 to 34, and 13 to 15 against the U54. The board
figures are built for small code (`-Os`, no vector instructions), and the host's caches are warm: the ratios compare
a configuration made for each machine, not the CPUs alone.

## Reading the figures and the tables

- There is one figure and one table per parameter set.
- Times are in thousands of cycles, in the figures and the tables: the clock moved from launch to launch, so no
  single frequency turns them into durations. The `.csv` files also give them in microseconds, each configuration
  at the clock measured when its first launch started.
- Memory is in KiB. In the figures, RAM is the sum of stack, heap and static RAM.
- The figures print rounded values, without decimal places from 10. The tables have them in full.
- In the figures, each column has its own scale from zero: compare bars inside a column of one figure, not across
  columns or figures.
- ML-DSA: in the figures, the signature has two columns, the average and the slowest of the 100 messages, on scales
  of their own. In the tables, key generation and verification are averages; signature gives the fastest, the
  average and the slowest of the 100 messages.
- ML-KEM: in the figures, the bar is the mean over the average keys and the dot is the worst-case key. In the tables,
  each time is given as "average keys / worst-case key". Decapsulating an invalid ciphertext (implicit rejection)
  takes the same time as a valid one: their averages differ by less than 0.1 %.

## The figures and the tables

### ML-DSA-44

![ML-DSA-44 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: signature in thousands of cycles (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 624 and 13343, 15, 84. Goal fast: mldsa-native 199 and 3174, 53, 88.](mldsa44.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 108.31 | 164.08 | 623.59 | 13343.38 | 111.67 | 11.23 | 0.00 | 3.79 | 84.02 |
| `fast` | mldsa-native | 66.70 | 91.98 | 199.37 | 3173.95 | 70.01 | 49.24 | 0.00 | 3.80 | 88.06 |

### ML-DSA-65

![ML-DSA-65 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: signature in thousands of cycles (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 1142 and 25046, 19, 91. Goal fast: mldsa-native 312 and 4843, 79, 96.](mldsa65.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 185.33 | 249.78 | 1141.73 | 25046.11 | 187.48 | 13.08 | 0.00 | 5.85 | 90.84 |
| `fast` | mldsa-native | 113.03 | 142.60 | 312.13 | 4842.89 | 113.85 | 73.27 | 0.00 | 5.86 | 96.19 |

### ML-DSA-87

![ML-DSA-87 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: signature in thousands of cycles (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 1494 and 31361, 23, 82. Goal fast: mldsa-native 380 and 4767, 118, 87.](mldsa87.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 326.47 | 415.47 | 1494.12 | 31361.21 | 325.16 | 15.30 | 0.00 | 7.32 | 82.42 |
| `fast` | mldsa-native | 181.12 | 221.08 | 380.17 | 4767.05 | 179.78 | 110.37 | 0.00 | 7.33 | 87.09 |

### ML-KEM-512

![ML-KEM-512 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: decapsulation in thousands of cycles (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal fast: mlkem-native 27 and 29, 18, 69.](mlkem512.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `fast` | mlkem-native | 18.796 / 20.422 | 20.863 / 22.415 | 27.472 / 29.122 | 17.68 | 0.00 | 0.00 | 68.92 |

### ML-KEM-768

![ML-KEM-768 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: decapsulation in thousands of cycles (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal fast: mlkem-native 42 and 46, 24, 50.](mlkem768.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `fast` | mlkem-native | 30.699 / 34.640 | 32.313 / 36.305 | 41.872 / 45.909 | 24.30 | 0.00 | 0.00 | 50.47 |

### ML-KEM-1024

![ML-KEM-1024 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: decapsulation in thousands of cycles (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal fast: mlkem-native 59 and 63, 31, 53.](mlkem1024.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `fast` | mlkem-native | 43.376 / 49.466 | 46.170 / 50.660 | 58.738 / 63.274 | 30.87 | 0.00 | 0.00 | 53.03 |

## Versions

| Component | This round | `./initial-setup` gives |
|---|---|---|
| [crypto-benchmark](https://github.com/sebastien-riou/crypto-benchmark) | commit `ae83815` | this repository |
| [lean-benchmark](https://github.com/sebastien-riou/lean-benchmark) | tag `v0.0.19`, commit `5bb3c3b87ef10c56952da93cb3a10f775dc33826` | `v0.0.19` |
| [lean-bsp](https://github.com/sebastien-riou/lean-bsp) | commit `aa1adfa86d696faee1f943aa8ca4d3aa38e207af` (contract 1.9) | the same |
| [lean-bsp-linux-host](https://github.com/sebastien-riou/lean-bsp-linux-host), the board package | commit `c7671eb861b73db0a1582957e42b15eb6fa46063` | the same |
| [mldsa-native](https://github.com/pq-code-package/mldsa-native) | commit `ea97cc798b85dad1662bbe9aea4e7e3ec9c4bbbb` | the same |
| [mlkem-native](https://github.com/pq-code-package/mlkem-native) | commit `def370229aa57d759e5779a27261086d5855aead` | the same |
| Test vectors | BTVG-MLDSA v0.0.6 and BTVG-MLKEM 0.0.2 | in this repository |
| Compiler | GCC 15.2.0 (Ubuntu 15.2.0-16ubuntu1) | nothing: the system's `gcc` |
| Operating system | Linux 7.0.0-48-generic (Ubuntu) | |
| Build and host tools | cmake 4.3.1, Python 3.12 | the Python packages |

`versions.txt` is what `benchmark.py` recorded.

## Reproducing

Once, to set up: the dependencies, which are cloned next to crypto-benchmark (lean-bsp with the board package), and
the right for a process to read the core's cycle counter. GCC is the system's; no lean-hwbridge is needed:

````
./initial-setup --addons mldsa-native,mlkem-native,lean-bsp-linux-host --test-renode off -y
sudo sysctl kernel.perf_event_paranoid=2
````

Without that last line, the board package counts cycles another way (the TSC scaled by an add chain) and says so in
the results: see [CYCLE_COUNTS.md](../../CYCLE_COUNTS.md#the-host). `sudo sysctl kernel.perf_event_paranoid=4`
restores Ubuntu's default afterwards.

Then one command measures everything again and rebuilds the tables and the figures of this folder, in about two
and a half minutes. Choose a fast core for `LEAN_BSP_CPUS` (`lscpu -e` lists them):

````
LEAN_BSP_CPUS=2 pipenv run python benchmark.py --hw-platform linux-host --cores native \
    --lib mldsa-native mlkem-native --algo mldsa mlkem --out results/linux-host-20261220 --keep-going
git diff --stat results/linux-host-20261220
````

- `--out` gathers the run's result files and executables in `results/linux-host-20261220/data`, which git ignores,
  then writes the tables, the figures, `tables.md` (the figures and tables of this page, in Markdown) and
  `versions.txt`. See [Long runs and publishing a round](../../BENCHMARKING.md#long-runs-and-publishing-a-round).
- On a busier machine, `sudo ./host-bench-prep on --cpu 2` before and `sudo ./host-bench-prep off` after leave the
  core to the benchmark; it was not needed here.
- On another machine, the figures are that machine's, and the chip in the figures' titles is its CPU.
- `--dry-run` lists the runs without making them; `--tables-only` rebuilds the tables and the figures from
  `results/linux-host-20261220/data`.

## Files

| File | Content |
|---|---|
| `README.md` | this page |
| `mldsa.csv`, `mlkem.csv` | the tables, as `format_results.py` prints them: in thousands of cycles, the quartiles, then the same in microseconds |
| `mldsa44.svg` to `mlkem1024.svg` | the figures, drawn from the tables by [plot_results.py](../../plot_results.py) |
| `tables.md` | the figures and tables of this page, in Markdown, as `benchmark.py --out` writes them |
| `versions.txt` | the command and the versions of the run |

The figures are committed, although they are generated: this page is displayed as it is, without a build step.
