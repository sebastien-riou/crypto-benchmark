# ML-DSA and ML-KEM on an x86-64 laptop CPU, December 2026

mldsa-native and mlkem-native on one core of a laptop: an AMD Ryzen AI 9 HX PRO 370, used as a board through the
`linux-host` board package. Both libraries run with their x86-64 AVX2 code, every goal they have, every parameter
set of ML-DSA and ML-KEM, on the test vectors of the board rounds.

- **Thousands of cycles, not millions.** ML-KEM-768 decapsulation takes 43.4 thousand cycles (9.0 µs), and an
  ML-DSA-65 signature 322 thousand cycles on average (68 µs), with the `fast` goals. See
  [The figures and the tables](#the-figures-and-the-tables).
- **21 to 43 times fewer cycles than the Cortex-M33** of the STM32L552 (the
  [round of 30 November](../nucleo-l552-20261130/README.md), same library versions): 35 to 43 times for the `fast`
  goals, 21 to 23 times for ML-DSA `smallram`. Against the U54 of the PolarFire SoC: 13 to 33 times. See
  [Compared with the boards](#compared-with-the-boards).
- **Less steady than a board.** The figures are core cycles, which do not depend on the clock, but a laptop is not a
  quiet machine. Two other rounds of the same afternoon gave averages within 4.6 % of these for ML-KEM and within
  12 % for ML-DSA. See [How steady](#how-steady).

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
  cores (up to 3.29 GHz), under Linux 7.0 (Ubuntu), its desktop session running. The benchmark process was pinned to
  CPU 2, a Zen 5 core (`LEAN_BSP_CPUS=2`). The clock was not fixed: at the start of the runs it was between 4,555 and
  4,898 MHz.
- **Software:** crypto-benchmark is a [lean-bsp](https://github.com/sebastien-riou/lean-bsp) application. The board
  package [lean-bsp-linux-host](https://github.com/sebastien-riou/lean-bsp-linux-host) builds it as a Linux process,
  which `benchmark.py` talks to as it does to a board. The harness is built with GCC 15.2 and `-Os`, the libraries
  with the flags of [Libraries](#libraries). Commits are in [Versions](#versions).
- **Time:** core cycles, counted by the CPU and read with `rdpmc` (Linux perf, `kernel.perf_event_paranoid` at 2).
  They do not depend on the clock, as a board's cycles do not. See
  [CYCLE_COUNTS.md](../../CYCLE_COUNTS.md#the-host).
  - Each operation runs 50 times on each test case, not 5 as on the boards. Each test case counts for the median of
    its 50 trials: the averages are means of these medians, the worst cases the slowest median.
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
- **Runs:** 9 configurations (library, goal, parameter set), one run each, all with correct outputs, on 19 December
  2026 between 16:56 and 16:58: 75 seconds for the whole round, builds included. See [How steady](#how-steady) for
  the rounds that were not published.

## How steady

Four rounds were run that afternoon on CPU 2, with the same code. This one is the last.

- **The third was disturbed, and was not kept.** In its ML-KEM-512 runs, the medians were 18 % above the first
  quartiles, and the worst-case key of decapsulation read faster than the best case: something else ran on the CPU
  or its SMT sibling for part of the run. This round was then accepted after a check: in every operation, the
  fastest ≤ the average ≤ the slowest figure, and for ML-KEM the median within 3 % of the first quartile.
- **The first two, against this one:**
  - Averages: within 4.6 % for ML-KEM, within 12 % for ML-DSA. The largest gaps are ML-DSA-87 `fast` in the first
    round: key generation, signature and verification read 8 to 12 % higher there.
  - Minima: within 0.7 % for 51 of the 60 figures. The others are ML-DSA-65 and -87 `smallram` (2 to 12 %),
    ML-DSA-87 `fast` key generation (1.0 %) and ML-KEM-1024 key generation in the second round (6.8 %).
  - Worst cases: within 16 %, except two ML-DSA `smallram` verifications, whose slowest message read 24 and 32 %
    apart.

The `.csv` files also give, for each operation, the quartiles of all its trials (the first quartile, the median
and the third quartile). For ML-KEM-512 and -1024, the first and third quartiles are within 1.4 % of each other.
ML-KEM-768's third quartile is 10 to 16 % above its median in every round: this comes from its test vectors, not
from noise. For ML-DSA key generation and verification, the first and third quartiles are 1 to 19 % of the median
apart. The quartiles of a signature spread for another reason: the number of attempts differs from message to
message.

For steadier figures: a quiet machine, the SMT sibling of the measured CPU left idle (CPU 14 here), and a fixed
clock. See [CYCLE_COUNTS.md](../../CYCLE_COUNTS.md#the-host).

## Compared with the boards

How many times the host's cycles each board needs, on the average figures, for the main operation. The boards are
the STM32L552 (Cortex-M33, the [round of 30 November](../nucleo-l552-20261130/README.md)) and the PolarFire SoC's
U54 (RV64GC, the [round of 1 December](../mpfs-disco-kit-20261201/README.md)), with the same library versions.

| Library | Goal | Operation | Parameter set | Host (thousand cycles) | STM32L552 (million cycles) | STM32L552 / host | U54 (million cycles) | U54 / host |
|---|---|---|---|---|---|---|---|---|
| mldsa-native | `smallram` | Signature | ML-DSA-44 | 650.0 | 14.44 | 22.2 | 9.63 | 14.8 |
| mldsa-native | `smallram` | Signature | ML-DSA-65 | 1162.6 | 26.64 | 22.9 | 17.46 | 15.0 |
| mldsa-native | `smallram` | Signature | ML-DSA-87 | 1600.2 | 33.77 | 21.1 | 21.93 | 13.7 |
| mldsa-native | `fast` | Signature | ML-DSA-44 | 203.4 | 8.20 | 40.3 | 6.42 | 31.6 |
| mldsa-native | `fast` | Signature | ML-DSA-65 | 322.4 | 12.91 | 40.0 | 10.19 | 31.6 |
| mldsa-native | `fast` | Signature | ML-DSA-87 | 389.7 | 16.73 | 42.9 | 12.88 | 33.1 |
| mlkem-native | `fast` | Decapsulation | ML-KEM-512 | 28.0 | 1.01 | 36.1 | 0.80 | 28.5 |
| mlkem-native | `fast` | Decapsulation | ML-KEM-768 | 43.4 | 1.58 | 36.4 | 1.20 | 27.7 |
| mlkem-native | `fast` | Decapsulation | ML-KEM-1024 | 59.6 | 2.31 | 38.7 | 1.70 | 28.6 |

Over all the operations, the ratios are 35 to 42 for mlkem-native, 35 to 43 for mldsa-native `fast` and 21 to 23
for mldsa-native `smallram` against the STM32L552; 25 to 30, 22 to 33, and 13 to 15 against the U54. The board
figures are built for small code (`-Os`, no vector instructions), and the host's caches are warm: the ratios compare
a configuration made for each machine, not the CPUs alone.

## Reading the figures and the tables

- There is one figure and one table per parameter set.
- Times are in thousands of cycles, in the figures and the tables: the clock moved from run to run, so no single
  frequency turns them into durations. The `.csv` files also give them in microseconds, each run at the clock
  measured when it started.
- Memory is in KiB. In the figures, RAM is the sum of stack, heap and static RAM.
- The figures print rounded values, without decimal places from 10. The tables have them in full.
- In the figures, each column has its own scale from zero: compare bars inside a column of one figure, not across
  columns or figures.
- ML-DSA: in the figures, the signature has two columns, the average and the slowest of the 100 messages, on scales
  of their own. In the tables, key generation and verification are averages; signature gives the fastest, the
  average and the slowest of the 100 messages.
- ML-KEM: in the figures, the bar is the mean over the average keys and the dot is the worst-case key. In the tables,
  each time is given as "average keys / worst-case key". Decapsulating an invalid ciphertext (implicit rejection)
  takes the same time as a valid one: their averages differ by less than 1 %.

## The figures and the tables

### ML-DSA-44

![ML-DSA-44 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: signature in thousands of cycles (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 650 and 14474, 15, 84. Goal fast: mldsa-native 203 and 3197, 53, 88.](mldsa44.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 113.24 | 164.21 | 649.96 | 14473.74 | 114.69 | 11.25 | 0.00 | 3.79 | 84.02 |
| `fast` | mldsa-native | 66.99 | 92.17 | 203.41 | 3197.35 | 71.36 | 49.23 | 0.00 | 3.80 | 88.06 |

### ML-DSA-65

![ML-DSA-65 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: signature in thousands of cycles (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 1163 and 25215, 19, 91. Goal fast: mldsa-native 322 and 5054, 79, 96.](mldsa65.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 187.02 | 250.27 | 1162.59 | 25214.79 | 195.50 | 13.06 | 0.00 | 5.85 | 90.84 |
| `fast` | mldsa-native | 125.61 | 142.90 | 322.35 | 5053.54 | 117.36 | 73.26 | 0.00 | 5.86 | 96.19 |

### ML-DSA-87

![ML-DSA-87 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: signature in thousands of cycles (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: mldsa-native 1600 and 34037, 23, 82. Goal fast: mldsa-native 390 and 4807, 118, 87.](mldsa87.svg)

| Goal | Library | Key generation | Signature, fastest | Signature, average | Signature, slowest | Verification | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|---|---|
| `smallram` | mldsa-native | 336.33 | 414.90 | 1600.15 | 34036.98 | 342.86 | 15.30 | 0.00 | 7.32 | 82.42 |
| `fast` | mldsa-native | 183.49 | 220.45 | 389.70 | 4807.06 | 183.33 | 110.37 | 0.00 | 7.33 | 87.09 |

### ML-KEM-512

![ML-KEM-512 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: decapsulation in thousands of cycles (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal fast: mlkem-native 28 and 32, 18, 69.](mlkem512.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `fast` | mlkem-native | 19.073 / 20.640 | 21.089 / 22.530 | 28.010 / 31.852 | 17.70 | 0.00 | 0.00 | 68.92 |

### ML-KEM-768

![ML-KEM-768 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: decapsulation in thousands of cycles (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal fast: mlkem-native 43 and 46, 24, 50.](mlkem768.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `fast` | mlkem-native | 31.574 / 34.731 | 33.917 / 36.383 | 43.448 / 46.053 | 24.32 | 0.00 | 0.00 | 50.47 |

### ML-KEM-1024

![ML-KEM-1024 on the AMD Ryzen AI 9 HX PRO 370 (one core). For each library: decapsulation in thousands of cycles (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal fast: mlkem-native 60 and 64, 31, 53.](mlkem1024.svg)

| Goal | Library | Key generation | Encapsulation | Decapsulation | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|---|
| `fast` | mlkem-native | 43.394 / 49.550 | 46.278 / 50.810 | 59.591 / 63.733 | 30.88 | 0.00 | 0.00 | 53.06 |

## Versions

| Component | This round | `./initial-setup` gives |
|---|---|---|
| [crypto-benchmark](https://github.com/sebastien-riou/crypto-benchmark) | commit `c67b612`; `versions.txt` says `-dirty` for changes outside the code (editor settings, the main README) | this repository |
| [lean-benchmark](https://github.com/sebastien-riou/lean-benchmark) | tag `v0.0.19`, commit `5bb3c3b87ef10c56952da93cb3a10f775dc33826` | `v0.0.19` |
| [lean-bsp](https://github.com/sebastien-riou/lean-bsp) | commit `aa1adfa86d696faee1f943aa8ca4d3aa38e207af` (contract 1.9) | `e4b2a04` (contract 1.8), too old for this board package |
| [lean-bsp-linux-host](https://github.com/sebastien-riou/lean-bsp-linux-host), the board package | commit `c7671eb861b73db0a1582957e42b15eb6fa46063`, branch `pin-and-uart-link` | nothing |
| [mldsa-native](https://github.com/pq-code-package/mldsa-native) | commit `ea97cc798b85dad1662bbe9aea4e7e3ec9c4bbbb` | the same |
| [mlkem-native](https://github.com/pq-code-package/mlkem-native) | commit `def370229aa57d759e5779a27261086d5855aead` | the same |
| Test vectors | BTVG-MLDSA v0.0.6 and BTVG-MLKEM 0.0.2 | in this repository |
| Compiler | GCC 15.2.0 (Ubuntu 15.2.0-16ubuntu1) | nothing: the system's `gcc` |
| Operating system | Linux 7.0.0-48-generic (Ubuntu) | |
| Build and host tools | cmake 4.3.1, Python 3.12 | the Python packages |

`versions.txt` is what `benchmark.py` recorded.

## Reproducing

Once, to set up: the dependencies, cloned next to crypto-benchmark, then lean-bsp at contract 1.9 and the board
package, and the right for a process to read the core's cycle counter:

````
./initial-setup --addons mldsa-native,mlkem-native --test-renode off -y
git -C ../lean-bsp checkout aa1adfa86d696faee1f943aa8ca4d3aa38e207af
git clone -b pin-and-uart-link https://github.com/sebastien-riou/lean-bsp-linux-host ../lean-bsp-linux-host
sudo sysctl kernel.perf_event_paranoid=2
````

Without that last line, the board package counts cycles another way (the TSC scaled by an add chain) and says so in
the results: see [CYCLE_COUNTS.md](../../CYCLE_COUNTS.md#the-host). `sudo sysctl kernel.perf_event_paranoid=4`
restores Ubuntu's default afterwards.

Then one command measures everything again and rebuilds the tables and the figures of this folder, in about a
minute. Choose a fast core for `LEAN_BSP_CPUS` (`lscpu -e` lists them):

````
LEAN_BSP_CPUS=2 pipenv run python benchmark.py --hw-platform linux-host --cores native \
    --lib mldsa-native mlkem-native --algo mldsa mlkem --out results/linux-host-20261219 --keep-going
git diff --stat results/linux-host-20261219
````

- `--out` gathers the run's result files and executables in `results/linux-host-20261219/data`, which git ignores,
  then writes the tables, the figures, `tables.md` (the figures and tables of this page, in Markdown) and
  `versions.txt`. See [Long runs and publishing a round](../../BENCHMARKING.md#long-runs-and-publishing-a-round).
- On another machine, the figures are that machine's, and the chip in the figures' titles is its CPU.
- `--dry-run` lists the runs without making them; `--tables-only` rebuilds the tables and the figures from
  `results/linux-host-20261219/data`.

## Files

| File | Content |
|---|---|
| `README.md` | this page |
| `mldsa.csv`, `mlkem.csv` | the tables, as `format_results.py` prints them: in thousands of cycles, the quartiles, then the same in microseconds |
| `mldsa44.svg` to `mlkem1024.svg` | the figures, drawn from the tables by [plot_results.py](../../plot_results.py) |
| `tables.md` | the figures and tables of this page, in Markdown, as `benchmark.py --out` writes them |
| `versions.txt` | the command and the versions of the run |

The figures are committed, although they are generated: this page is displayed as it is, without a build step.
