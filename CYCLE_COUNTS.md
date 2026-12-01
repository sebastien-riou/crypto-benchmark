# Cycle counts

How crypto-benchmark times an operation, and which counter each architecture provides. The other measures (stack,
heap, footprint) are in [MEASURES.md](MEASURES.md); what each algorithm reports, in [ALGORITHMS.md](ALGORITHMS.md).

## The method

lean-benchmark times each call of an operation (`LBMK_timeit`):

1. it clears the caches the platform can clear (`LBMK_clear_caches`);
2. it reads the CPU's cycle counter, calls the operation, and reads the counter again;
3. from that difference it subtracts the same measure of an empty function, so the figure leaves out the call and the
   two readings.

Each operation runs 5 times on each test case; the tables give the minimum, the average and the maximum. On the
lean-bsp boards, interrupts are masked while the benchmark runs, so no handler runs inside a timed call.

A duration is computed modulo the width of the counter (`LBMK_cpu_timestamp_bits()`, 32 bits unless the platform
declares more), which handles one wrap of the counter. With a 32-bit counter, one call can therefore last at most
2^32 cycles: 26.8 s at 160 MHz, 7.2 s at 600 MHz. A platform with a 64-bit counter has no such limit (lean-benchmark
v0.0.16 and later).

The tables are in millions of cycles. The figures convert them to milliseconds with the frequency the board reports
(the `frequency_mhz` info field).

## Per architecture

| Platform | Counter | Width | Caches cleared before each call |
|---|---|---|---|
| Arm Cortex-M boards: NUCLEO-U5A5ZJ-Q, NUCLEO-L552ZE-Q, NuMaker-M5531, the Pico 2's Cortex-M33 | DWT `CYCCNT`, the core's cycle counter, read by the board package's `bsp_cycle_count()` | 32 bits | STM32U5A5: instruction and data caches, flash prefetch buffer. STM32L552: instruction cache. M5531: data cache cleaned and invalidated, instruction cache invalidated. RP2350: XIP cache |
| The Pico 2's Hazard3 (`rv32imcb`) | `mcycle`, which the board package starts at boot (the Hazard3 comes out of reset with its counters stopped) | 32 bits (the low half of `mcycle`) | XIP cache |
| PolarFire SoC Discovery Kit: E51 (`rv64imac`) and U54 (`rv64gc`) | `mcycle`, read at its full width by `bsp_cycle_count64()` (lean-bsp contract 1.8) | 64 bits | instruction cache (`fence.i`). The E51 has no data cache; the U54's cannot be invalidated, so its figures are measured with a warm data cache (info field `cache_clear=icache-only`) |
| Renode, Cortex-M targets | DWT `CYCCNT` of Renode's model, at 72 MHz (`target/<cpu>/generic.repl`) | 32 bits | none |
| Renode, RISC-V targets | `mcycle` of Renode's model (with `mcycleh` on RV32) | 32 bits; 64 for `rv64imac` and `rv64gc` | none |
| Linux (`target/linux`, host tests) | `rdtsc`: the x86 time stamp counter, which runs at a constant rate, not in core cycles | 64 bits | none |

Renode does not model pipelines, caches or memory wait states: its counters follow the emulated instructions (on the
Cortex-M33 target, about 0.72 counts per executed instruction were observed). Renode figures compare code paths on one
target; they do not predict a board's cycles.
