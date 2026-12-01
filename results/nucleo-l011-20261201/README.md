# AES-128 CMAC on the STM32L011, December 2026

The smallest board of these rounds: the NUCLEO-L011K4, whose STM32L011K4 has a Cortex-M0+ at 32 MHz, 16 KiB of
flash, 2 KiB of RAM and no cache. ML-KEM and ML-DSA cannot fit (an ML-KEM-512 decapsulation key alone is 1,632 bytes,
an ML-DSA-44 secret key 2,560): this round measures AES-128 CMAC verification
([ALGORITHMS.md](../../ALGORITHMS.md#aes), a work in progress) with the two libraries that offer it, in every goal
they have.

- **Three configurations of four fit.** stm32pqc `smallcode` and `fast`, and wolfSSL `smallcode`, run with correct
  outputs. wolfSSL `fast` does not: its firmware is 3,784 bytes larger than the 16 KiB of flash.
- **stm32pqc is four times as fast as wolfSSL**: 19,060 cycles to verify the CMAC of a 64-byte message, against
  77,504 (0.60 ms and 2.42 ms).
- **Neither shows where a tag differs.** stm32pqc takes the same number of cycles for all 17 tags of the second
  operation. wolfSSL takes 8 cycles more to reject a wrong tag than to accept the right one, the same wherever the
  tag differs.

## Results

Two operations, described in [ALGORITHMS.md](../../ALGORITHMS.md#aes):
- the CMAC verification of a 64-byte message with its correct tag;
- a timing check: the verification of a 16-byte message against 17 tags, the correct one and 16 wrong ones, each
  with one byte changed. A verification that stops at the first differing byte would take longer the further the
  difference is, which lets an attacker forge a tag byte by byte. In constant time, all 16 wrong tags take the
  same time.

| Goal | Library | CMAC verification, 64-byte message | Timing check: 16-byte message, 17 tags, fewest to most cycles | Stack | Heap | Static RAM | Flash |
|---|---|---|---|---|---|---|---|
| `smallcode` | stm32pqc | 19,060 (0.60 ms) | 10,692 | 700 B | 0 | 0 | 3.69 KiB |
| `smallcode` | wolfssl | 77,504 (2.42 ms) | 38,985 to 38,993 | 824 B | 0 | 8 B | 2.53 KiB |
| `fast` | stm32pqc | 19,143 (0.60 ms) | 10,733 | 708 B | 0 | 0 | 3.72 KiB |
| `fast` | wolfssl | does not fit: the firmware is 3,784 bytes larger than the flash | | | | | |

- Times are in CPU cycles, as measured; one cycle is 31.25 ns at 32 MHz. The 5 measures of each test case gave the
  same count.
- In the timing check, stm32pqc takes the same number of cycles for all 17 tags. wolfSSL takes 38,985 cycles for the
  right tag and 38,993 for each of the 16 wrong ones, wherever the changed byte is: it shows whether a tag is right,
  which the result of the verification says anyway, and not where a wrong one differs.
- Memory as in the other rounds: the deepest stack, the most heap in use at once, and what the library adds to a
  firmware built without it (static RAM; flash is code, constants and the initial values of data).
- [aes.csv](aes.csv) has the table as `format_results.py` prints it.

## What fits

How the board's memory is used, by its lean-bsp board package
([lean-bsp-nucleo-l011](https://github.com/sebastien-riou/lean-bsp-nucleo-l011)):

- **Flash, 16 KiB:** the firmwares take 13,457 (stm32pqc `smallcode`), 13,484 (stm32pqc `fast`) and 12,694 bytes
  (wolfSSL `smallcode`). wolfSSL `fast`, whose AES uses large tables, would need 3,784 bytes more. Two changes made
  room: the board package no longer links newlib's input and output functions (2.4 KiB of flash, 496 bytes of RAM),
  and crypto-benchmark's board glue no longer formats a number with `snprintf` (2 KiB of flash).
- **RAM, 2 KiB:** the data take 476 to 484 bytes from the bottom, the stack grows down from the top, with no limit
  register: a stack that met the data would overwrite them without a fault. The calls down to the benchmarked
  operation take about 400 bytes, so the operations had about 1,160 bytes of stack; they used 700 to 824.

Measuring the stack also needs room: before each operation, lean-benchmark fills a window below the stack pointer
with a pattern, and the stack figure is how much of it the operation overwrote. Here the window is 1 KiB (40 KiB on
the other boards): it covers the 824 bytes of wolfSSL, and leaves 130 to 155 bytes between its bottom and the data
([hardware-platforms/nucleo-l011.py](../../hardware-platforms/nucleo-l011.py)).

## How it was measured

- **Board:** NUCLEO-L011K4. STM32L011K4, one Arm Cortex-M0+ at 32 MHz, code in internal flash, no cache, interrupts
  masked during the benchmark.
- **Software:** crypto-benchmark is a [lean-bsp](https://github.com/sebastien-riou/lean-bsp) application: its board
  glue, built with the board package, runs the harness and the library, built with `-Os` and link time
  optimization. Commits are in [Versions](#versions).
- **Time:** each operation runs 5 times on each test case, between two readings of the board's cycle counter. The
  Cortex-M0+ has no DWT cycle counter: the board package chains two timers (TIM2 into TIM21) into a 32-bit count of
  the core clock's cycles ([CYCLE_COUNTS.md](../../CYCLE_COUNTS.md)). The outputs are checked outside the timed code:
  the right tag must be accepted, every wrong one rejected.
- **Test vectors:** the AES-128 examples of NIST SP 800-38B (key, 16- and 64-byte messages and their tags).
- **Runs:** 3 configurations, one run on the board for each, all completed with correct outputs on their first try,
  on 1 December 2026 at 16:11 and 16:12.
  - An earlier run of stm32pqc's two configurations the same day, with the board package's previous commit (19a5366)
    and a 512-byte window, is superseded: its stack figures read the whole window, and the stack stm32pqc needs,
    about 700 bytes, was more than that board package left (about 680), so the stack likely overwrote the top of the
    data. Its cycle counts were the same as this round's.

## Versions

| Component | Measured with | `./initial-setup` gives |
|---|---|---|
| [crypto-benchmark](https://github.com/sebastien-riou/crypto-benchmark) | the working tree that became commit `529fdebf61ba4b9c21152b33b00d5a45561c4e72` (`eb3b875` with the NUCLEO-L011K4's support), except `setup_manifest.py`'s lean-benchmark pin, moved to `v0.0.18` after the run | this repository |
| [lean-benchmark](https://github.com/sebastien-riou/lean-benchmark) | tag `v0.0.17` (`4f94f2c193c44311eb809acff1e76b3744cc6b02`), with its `cortex-m0plus` library built from the working tree that became tag `v0.0.18` (`134d028ea9c8d225d15187290a241548f4fd0b50`) | `v0.0.18` |
| [lean-bsp](https://github.com/sebastien-riou/lean-bsp) | commit `c9c80c551b258b43a5e917cfb30def0e041cc746`: the pinned `e4b2a04` with the board in its registry and documentation; lean-bsp finds a board package by its directory, so the pinned commit builds the same | `e4b2a04` |
| [lean-bsp-nucleo-l011](https://github.com/sebastien-riou/lean-bsp-nucleo-l011), the board package | commit `e60ebf28eee0f321a9ace5630aede967b853e888552cedff141d33fc24d1068d` (the repository uses SHA-256 object names) | the same |
| [wolfSSL](https://github.com/sebastien-riou/wolfssl), fork | commit `a240b14dda5460944d67974c68993e9f3d3c3417`, wolfSSL 5.9.4, built without assembly on the Cortex-M0+ | the same |
| STM32 Cryptographic library | [X-CUBE-CRYPTOLIB](https://www.st.com/en/embedded-software/x-cube-cryptolib.html) V5.0.0, its Cortex-M0/M0+ library (`libSTM32Cryptographic_CM0_CM0PLUS.a`) | nothing: download it from ST and extract it to `STM32_Cryptographic/` (see [Setup.md](../../Setup.md)) |
| Test vectors | NIST SP 800-38B | in this repository (`libaes-lbmk/source/core.c`) |
| Compiler | xPack GNU Arm Embedded GCC 14.2.1-1.1 (`arm-none-eabi-gcc 14.2.1 20241119`) | nothing: install it and put it first in `PATH` |
| Build and host tools | cmake 4.3.1, Python 3.12 | the Python packages |
| Loading | STM32CubeProgrammer, driven by [lean-hwbridge](https://github.com/sebastien-riou/lean-hwbridge) (its daemon reports version `0.1.dev62+g1715fb1de`); it loads the firmware and carries the bytes, which the measures do not depend on | nothing |

`versions.txt` is what `benchmark.py` recorded for the run: its `--out` was a working folder, whose files were copied
here.

## Reproducing

Once, to set up: the compiler in `PATH`, X-CUBE-CRYPTOLIB V5.0.0 extracted to `STM32_Cryptographic/` (see
[Setup.md](../../Setup.md)), [lean-hwbridge](https://github.com/sebastien-riou/lean-hwbridge) running with the board
on it, then the dependencies, which are cloned next to crypto-benchmark (lean-bsp with the board package):

````
./initial-setup --addons wolfssl,lean-bsp-nucleo-l011 --test-renode off -y
````

Then one command measures everything again and rebuilds the table of this folder. It takes about 2 minutes:

````
pipenv run python benchmark.py --hw-platform nucleo-l011 --cores cortex-m0plus \
    --lib stm32pqc wolfssl --algo aes --keep-going --out results/nucleo-l011-20261201
git diff --stat results/nucleo-l011-20261201
````

- `--keep-going` leaves wolfSSL `fast` out, as its firmware does not build for the board, and lists it at the end;
  `benchmark.py` then exits with an error status.
- `--out` gathers the run's result files and firmware files in `results/nucleo-l011-20261201/data`, which git
  ignores, then writes `aes.csv` and `versions.txt`. It also writes `tables.md`, empty here: the figures and their
  tables are for ML-DSA and ML-KEM. See
  [Long runs and publishing a round](../../BENCHMARKING.md#long-runs-and-publishing-a-round).

## Files

| File | Content |
|---|---|
| `README.md` | this page |
| `aes.csv` | the table, as `format_results.py` prints it |
| `versions.txt` | the command and the versions of the run |
