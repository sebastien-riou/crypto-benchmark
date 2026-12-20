# crypto-benchmark
Benchmarking of various cryptographic primitives on embedded devices using:
- Framework from [lean-benchmark](https://github.com/sebastien-riou/lean-benchmark)
- Renode
- Various develpment boards by leveraging [lean-bsp](https://github.com/sebastien-riou/lean-bsp) 
- Test vectors for ML-DSA from [BTVG-MLDSA](https://github.com/sebastien-riou/BTVG-MLDSA/tree/v0.0.6)
- Test vectors for ML-KEM from [BTVG-MLKEM](https://github.com/sebastien-riou/BTVG-MLKEM/tree/v0.0.2)

It benchmarks the performances as well as the various memory footprints. Measurement conditions like clock settings, location of stack, code... are not necessarilly optimal, we prefer to align on what you get by default when using the vendor's SDK.

Results can be retrieved using Python or displayed using the provided script `show-results-pickle`.

## Results
The latest measures were made in November 2026 on the STM32U5A5 (NUCLEO-U5A5ZJ-Q board, Arm Cortex-M33 at 160 MHz), with wolfSSL, the STM32 Cryptographic library, pqm4, mldsa-native and mlkem-native, and every [optimization goal](GOALS.md) each of them has.

The two figures show ML-DSA-87 and ML-KEM-768. The libraries are grouped by goal, and sorted by what the goal optimizes.
Times are in milliseconds, at the board's 160 MHz. RAM is the sum of stack, heap and static RAM.
For ML-DSA, the signature is given twice: the average, and the slowest of the 100 messages signed. For ML-KEM, the bar is the average and the dot is the worst-case key.
Each column has its own scale.

![ML-DSA-87 on the STM32U5A5 (Cortex-M33, 160 MHz). For each library: signature in milliseconds (average, then the slowest message), RAM in KiB, flash in KiB. Goal smallram: pqm4 234 and 4580, 15, 33; mldsa-native 248 and 5173, 22, 12; stm32pqc 209 and 4264, 28, 17; wolfssl 234 and 4904, 61, 16. Goal smallcode: wolfssl 342 and 7248, 61, 14. Goal balanced: wolfssl 102 and 1406, 117, 17; stm32pqc 188 and 3782, 65, 17. Goal fast: pqm4 65 and 776, 114, 29; wolfssl 72 and 764, 209, 25; mldsa-native 124 and 1557, 117, 12.](results/stm32u5a5-20261125/mldsa87.svg)

![ML-KEM-768 on the STM32U5A5 (Cortex-M33, 160 MHz). For each library: decapsulation in milliseconds (average keys, then the worst-case key), RAM in KiB, flash in KiB. Goal smallram: pqm4 6.4 and 6.9, 3.2, 22; wolfssl 7.7 and 8.2, 13, 19. Goal smallcode: wolfssl 15.0 and 15.9, 14, 8.8. Goal balanced: wolfssl 7.8 and 8.3, 14, 15; stm32pqc 22.9 and 23.3, 5.6, 13. Goal fast: pqm4 6.3 and 6.7, 6.8, 25; wolfssl 7.4 and 7.9, 24, 22; mlkem-native 11.6 and 12.2, 19, 8.1.](results/stm32u5a5-20261125/mlkem768.svg)

The other parameter sets, every operation, the split of the RAM, the versions of the libraries and how all this was measured are in [results/stm32u5a5-20261125](results/stm32u5a5-20261125/README.md).

The same libraries, goals and parameter sets were measured on the smaller STM32L552 (NUCLEO-L552ZE-Q, Cortex-M33 at 110 MHz, 256 KiB of RAM) in [results/nucleo-l552-20261130](results/nucleo-l552-20261130/README.md).

wolfSSL, mldsa-native and mlkem-native were also measured on 64-bit RISC-V, the two cores of the PolarFire SoC Discovery Kit (U54 and E51 at 600 MHz), in [results/mpfs-disco-kit-20261201](results/mpfs-disco-kit-20261201/README.md).

mldsa-native and mlkem-native were also measured on an x86-64 laptop CPU (AMD Ryzen AI 9 HX PRO 370, one Zen 5 core), with their AVX2 code, in [results/linux-host-20261220](results/linux-host-20261220/README.md): 22 to 44 times fewer cycles than the Cortex-M33 of the STM32L552, reproducible within ±0.4 % from round to round.

AES-128 CMAC, the one algorithm that fits, was measured on the smallest board, the NUCLEO-L011K4 (Cortex-M0+, 2 KiB of RAM), in [results/nucleo-l011-20261201](results/nucleo-l011-20261201/README.md).

## Current status
- Boards, through lean-bsp ([Benchmarking on a board](BENCHMARKING.md)):
  - STMicroelectronics NUCLEO-U5A5ZJ-Q (STM32U5A5, Cortex-M33): `nucleo-u5a5`
  - STMicroelectronics NUCLEO-L552ZE-Q (STM32L552, Cortex-M33): `nucleo-l552`
  - Nuvoton NuMaker-M5531 (M5531, Cortex-M55): `numaker-m5531`
  - Raspberry Pi Pico 2 (RP2350, Cortex-M33 and Hazard3): `pico2`
  - Microchip PolarFire SoC Discovery Kit (MPFS095T, RV64 E51 and U54): `mpfs-disco-kit`
  - STMicroelectronics NUCLEO-L011K4 (STM32L011, Cortex-M0+, 2 KiB of RAM: AES only): `nucleo-l011`
  - the CPUs Renode emulates
  - this machine, as a board: `linux-host` (x86-64 Linux, core cycles; see [CYCLE_COUNTS.md](CYCLE_COUNTS.md#the-host))
- Algorithms ([ALGORITHMS.md](ALGORITHMS.md)):
  - [ML-DSA](ALGORITHMS.md#ml-dsa)
  - [ML-KEM](ALGORITHMS.md#ml-kem)
  - [AES](ALGORITHMS.md#aes), work in progress
  - [SHA-2](ALGORITHMS.md#sha-2), work in progress
- Libraries ([LIBRARIES.md](LIBRARIES.md)):
  - [dilithium-lowram](LIBRARIES.md#dilithium-lowram)
  - [mldsa-native](LIBRARIES.md#mldsa-native)
  - [mlkem-native](LIBRARIES.md#mlkem-native)
  - [pqm4](LIBRARIES.md#pqm4)
  - [PQMicroLib-Core](LIBRARIES.md#pqmicrolib-core)
  - [PQRV](LIBRARIES.md#pqrv)
  - [STM32 Cryptographic library](LIBRARIES.md#stm32-cryptographic-library)
  - [wolfSSL](LIBRARIES.md#wolfssl)
  - others can be added without changing this repository: [External libraries](EXTERNAL_LIBRARIES.md)
- Tools it is tested with: [Setup.md](Setup.md#tested-with)

## Getting started
Set up as [Setup.md](Setup.md) says. Then, to benchmark PQRV's ML-KEM-512 on the RISC-V core of the Raspberry Pi Pico 2 and view the results in the terminal:
````
pipenv run python benchmark.py --hw-platform pico2 --cores rv32imcb --lib pqrv --algo mlkem --pset 512
./show-all-results
````

[BENCHMARKING.md](BENCHMARKING.md) says what this does and what it needs (lean-bsp, lean-hwbridge); without a board, see [RENODE.md](RENODE.md).

## Documentation
| Page | What it covers |
|---|---|
| [Setup.md](Setup.md) | installing the tools and the dependencies |
| [BENCHMARKING.md](BENCHMARKING.md) | benchmarking on a board through lean-bsp, long runs and publishing a round, core sets |
| [GOALS.md](GOALS.md) | the optimization goals, and tuning a goal |
| [ALGORITHMS.md](ALGORITHMS.md) | the algorithms, their test vectors, and how their results are reported |
| [LIBRARIES.md](LIBRARIES.md) | the libraries integrated, and what each of their goals selects |
| [EXTERNAL_LIBRARIES.md](EXTERNAL_LIBRARIES.md) | benchmarking a library kept outside this repository |
| [CYCLE_COUNTS.md](CYCLE_COUNTS.md) | how cycle counts are measured, and the counter of each architecture |
| [MEASURES.md](MEASURES.md) | how footprints are computed, and the instructions with data-dependent timing |
| [RENODE.md](RENODE.md) | benchmarking without a board, in Renode, and its raw results |
| [DEBUGGING.md](DEBUGGING.md) | debugging a firmware in Renode or as a Linux program |
| [results](results) | the published rounds of measures |
