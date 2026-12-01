# Measures

How the footprint of a library is computed, and the report of the instructions whose timing can depend on
their operands. What the benchmark of each algorithm measures is in [ALGORITHMS.md](ALGORITHMS.md); how cycles are
counted on each architecture, in [CYCLE_COUNTS.md](CYCLE_COUNTS.md).

## Benchmark memory footprints
The performance benchmark is reporting the dynamic memory usage (stack, heap).
Static memory footprint is computed by the script `report_footprint.py`, as the difference with the `STUB` build (no crypto library):
- flash: what the library adds to flash, i.e. its code, its constants and the initial values of its initialized data;
- rw (the "Static RAM" column of the results): the RAM it adds, initialized and zero-initialized data.

The heap count of the harness ([common/lbmk_heap.c](common/lbmk_heap.c)) is in every build, the `STUB` included, so it is not part of a footprint. A library that allocates memory does carry the functions of the C library it calls (`malloc`, `free`...) and the harness's wrappers of those, a few instructions each.

The helper script `report-mldsa-footprint` provides an easy way to use it:

````
./report-mldsa-footprint on/cortex-m33
````

After the build of all libraries has completed, you should get something like:
````
cortex-m33 mldsa 44 OPEN_SOURCE         : flash =    12.44 KiB, rw =      0 bytes
cortex-m33 mldsa 44 STM32PQC            : flash =    17.93 KiB, rw =    11.09 KiB
cortex-m33 mldsa 65 OPEN_SOURCE         : flash =    11.89 KiB, rw =      0 bytes
cortex-m33 mldsa 65 STM32PQC            : flash =    17.92 KiB, rw =    15.09 KiB
cortex-m33 mldsa 87 OPEN_SOURCE         : flash =    12.13 KiB, rw =      0 bytes
cortex-m33 mldsa 87 STM32PQC            : flash =    17.92 KiB, rw =    19.09 KiB
````

## Instructions with data-dependent timing
Each build writes `build/<target>/<algo>/<pset>/non_ct.report`.
It lists, by function, the instructions of the linked firmware whose execution time can depend on their operands:
`umull`, `smull`, `umlal`, `smlal`, `sdiv` and `udiv`.
Each one is safe only if no secret value reaches its operands, which must be checked by hand.
The report is built by `report_non_ct.py` from `objdump -d` of the linked ELF, so it covers the code that actually runs, after LTO.
Only Arm targets are checked; for the others, the report says so.

To trace an address of the report back to the source, build with debug info: `-DDEBUG_INFO=ON` adds `-g`, which does not change the generated code.
For example `./buildit on/cortex-m3 mlkem 512 WOLFSSL minSizeRel GOAL=fast -DDEBUG_INFO=ON`, then `arm-none-eabi-addr2line -f -i -e <elf> <address>`.
External libraries need debug info too; for WolfSSL: `DEBUG_INFO=yes python3 goals.py build WOLFSSL <target> mlkem 768 fast`.
