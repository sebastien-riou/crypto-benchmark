# Cycle counts

How crypto-benchmark times an operation, and which counter each architecture provides. The other measures (stack,
heap, footprint) are in [MEASURES.md](MEASURES.md); what each algorithm reports, in [ALGORITHMS.md](ALGORITHMS.md).

## The method

lean-benchmark times each call of an operation (`LBMK_timeit`):

1. it clears the caches the platform can clear (`LBMK_clear_caches`);
2. it reads the CPU's cycle counter, calls the operation, and reads the counter again;
3. from that difference it subtracts the same measure of an empty function, so the figure leaves out the call and the
   two readings.

Each operation runs 5 times on each test case (50 on `linux-host`: build parameter `NTRIALS`, see
[The host](#the-host)); the tables give the minimum, the average and the maximum. On the
lean-bsp boards, interrupts are masked while the benchmark runs, so no handler runs inside a timed call.

A duration is computed modulo 2^bits, where bits is the width of the counter (`LBMK_cpu_timestamp_bits()`, 32 unless
the platform declares more): it is right whenever the call lasts less than 2^bits cycles, even if the counter passes
through zero during it. With a 32-bit counter, a call must therefore last less than 2^32 cycles, 26.8 s at 160 MHz
or 7.2 s at 600 MHz; a longer one reads its duration modulo 2^32, with nothing to show it. A platform with a 64-bit
counter has no such limit (lean-benchmark v0.0.16 and later).

On a board, the host checks each reading against its own timing (lean-benchmark v0.0.17 and later): the device sends each trial's reading right after the trial, at the rate its board package gives (`bsp_cpu_freq_hz()`), so the time the host sees pass tells how many periods of 2^32 cycles a reading lost. Such a reading is corrected, exactly since its low bits are right, and the tables list it in a note ("Corrected for cycle counter wraps from the host's timing"). When the trials of one test case disagree, nothing is corrected and the tables list a possible wrap. Logs read afterwards, such as Renode's, are not checked.

The tables are in millions of cycles. The figures convert them to milliseconds with the frequency the board reports
(the `frequency_mhz` info field).

## Per architecture

| Platform | Counter | Width | Caches cleared before each call |
|---|---|---|---|
| Arm Cortex-M boards: NUCLEO-U5A5ZJ-Q, NUCLEO-L552ZE-Q, NuMaker-M5531, the Pico 2's Cortex-M33 | DWT `CYCCNT`, the core's cycle counter, read by the board package's `bsp_cycle_count()` | 32 bits | STM32U5A5: instruction and data caches, flash prefetch buffer. STM32L552: instruction cache. M5531: data cache cleaned and invalidated, instruction cache invalidated. RP2350: XIP cache |
| NUCLEO-L011K4 (Cortex-M0+) | TIM2 chained into TIM21 by the board package's `bsp_cycle_count()`: the Cortex-M0+ has no DWT | 32 bits | none: the STM32L011 has no cache |
| The Pico 2's Hazard3 (`rv32imcb`) | `mcycle`, which the board package starts at boot (the Hazard3 comes out of reset with its counters stopped) | 32 bits (the low half of `mcycle`) | XIP cache |
| PolarFire SoC Discovery Kit: E51 (`rv64imac`) and U54 (`rv64gc`) | `mcycle`, read at its full width by `bsp_cycle_count64()` (lean-bsp contract 1.8) | 64 bits | instruction cache (`fence.i`). The E51 has no data cache; the U54's cannot be invalidated, so its figures are measured with a warm data cache (info field `cache_clear=icache-only`) |
| Renode, Cortex-M targets | DWT `CYCCNT` of Renode's model, at 72 MHz (`target/<cpu>/generic.repl`); SysTick on `cortex-m0plus`, which has no DWT | 32 bits; 24 for `cortex-m0plus` | none |
| Renode, RISC-V targets | `mcycle` of Renode's model (with `mcycleh` on RV32) | 32 bits; 64 for `rv64imac` and `rv64gc` | none |
| This machine as a board (`linux-host`, software target `native`, lean-bsp-linux-host) | Core cycles, by the first method the machine allows (see [The host](#the-host)): `rdpmc`, `tsc+addchain`, or nanoseconds (`ns`) | 64 bits (`bsp_cycle_count64()`) | none (info field `cache_clear=none`): each trial runs with the caches as the previous one left them |
| Linux (`target/linux`, host tests) | `rdtsc`: the x86 time stamp counter, which runs at a constant rate, not in core cycles | 64 bits | none |

Renode does not model pipelines, caches or memory wait states: its counters follow the emulated instructions (on the
Cortex-M33 target, about 0.72 counts per executed instruction were observed). Renode figures compare code paths on one
target; they do not predict a board's cycles.

## The host

On `linux-host`, the board package picks the counter when the process starts, and the info field `cycle_counter`
says which one it took:

1. **`rdpmc`:** the core's cycle counter, through Linux perf (`perf_event_open`, `PERF_COUNT_HW_CPU_CYCLES`, user
   code only, on the CPU the process is pinned to), read with the `rdpmc` instruction. These are the cycles the core
   executed, whatever its clock does. Perf must be open to users: `kernel.perf_event_paranoid` at 2 or less (Rocky 9's
   default; Ubuntu ships 4), and `/sys/bus/event_source/devices/cpu/rdpmc` not 0.
2. **`tsc+addchain`:** where perf is refused, the x86 time stamp counter, which runs at a constant rate, scaled to
   core cycles by a ratio measured when the process starts: a chain of dependent additions, one cycle each, timed with
   the TSC. The info field `cycles_per_tsc_tick` has that ratio. The ratio is measured again once the last record is
   sent (lean-benchmark's end info, v0.0.19 and later). If the two differ by more than 1 %, the core clock moved
   during the run, and the tables say so in a note.
3. **`ns`:** where neither is available (no invariant TSC, or not x86): nanoseconds of `CLOCK_MONOTONIC`, as before
   core cycles. The tables of such runs are in microseconds only.

Each operation runs 50 times on each test case, not 5, and the process runs 5 times (launches), not once.
`NTRIALS=<n>` and `HOST_LAUNCHES=<n>` in the environment of `benchmark.py` set other numbers. On a desktop, other
work only adds cycles: an interrupt, or another process on the core or on its SMT sibling. Such a burst can last
seconds and slow every trial of several test cases by 20-30 %, and another launch most likely does not meet it. So a
host report counts each test case for its fastest trial in all the launches. The average is the mean of these minima
(over the same test cases as on the boards), and the worst figure is the slowest test case's minimum. The host's
reports add a table of quartiles (first quartile, median, third quartile) over all the trials of the test cases the
average comes from: for ML-DSA, all the messages of the set; for ML-KEM, the average set. It shows the noise that the
minimum leaves out.

The process's address layout matters too. Linux starts the stack at a random place in its page (ASLR), and the
size of the environment moves it as well. The operations' stack buffers then fall on other cache sets from one
launch to the next, which moved whole operations by up to 18 % (ML-DSA-65 and -87, December 2026). So the
benchmark's glue moves the stack pointer down to a page boundary before the first operation
(`lean-bsp/crypto_benchmark_lean_bsp.c`, `CB_LINUX_HOST`). Code, data and heap move by whole pages, so their places
in a page do not change.

The physical pages matter as well: the L2 cache is indexed by physical address, and the benchmark's code does not fit
in the L1 instruction cache. A process maps its executable from the page cache, so all the launches of one build used
the same physical pages for code and read-only data, and two builds of the same bytes differed by 2 to 4 % in whole
configurations. So the executable is copied to a new file before each launch (`hardware-platforms/linux-host.py`;
`HOST_FRESH_EXE=0` in the environment: not): each launch draws its own placement, and the fastest launch does not
depend on one draw.

With all of this, ten full rounds of mldsa-native and mlkem-native on an AMD Ryzen AI 9 HX PRO 370 (December 2026),
five of them with `host-bench-prep on` (below) and five on the machine in daily use, gave every operation's average
within ±0.4 % of the mean of the ten, and the fastest and worst figures within ±0.5 %.

`LEAN_BSP_CYCLES` (`rdpmc`, `tsc` or `ns`) forces one of them. With core cycles, the tables are in thousands of
cycles. They are followed by the same tables in microseconds, at the core clock the board package measured when the
process started (the `frequency_mhz` info field). Set the process's CPU with `LEAN_BSP_CPUS` (pinning, see
`hardware-platforms/linux-host.py`) and keep the machine quiet. Frequency changes move the microseconds only.
Other work on the core or on its SMT sibling also moves the cycles: the launches and the minimum absorb it. On a
busier machine, `host-bench-prep on` (as root, before a round; `off` after) leaves the core to the benchmark: its SMT
sibling goes offline, and the other tasks and the interrupts move to the other CPUs. It was not needed on the laptop
above.
