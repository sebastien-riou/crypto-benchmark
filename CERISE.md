# Benchmarking on Cerise

Cerise is a 32-bit RISC-V core with CHERI (RV32Y, pure capability), in its own repository
(`cerise`), with a reference SoC, an RTL model of it (Verilator) and an Arty A7 bitstream. The
software target `rv32y-cerise` builds firmware for it; `cerise_benchmark.py` builds, runs it on the
RTL model or on the Arty, and reports, with the same tools as for a board. There is no lean-bsp package for Cerise,
so `benchmark.py --hw-platform` does not drive it and its results are not a round of `results/`.

## What it needs

- A cerise clone next to this repository (`../cerise`, or `--cerise`), with the RTL model of the
  RAMs the firmware is linked for: `make -C ../cerise/sim mem CODE_KB=128 DATA_KB=256`. 128 KiB of
  code RAM and 256 KiB of data RAM are the defaults of `target/rv32y-cerise.cmake`
  (`CERISE_CODE_SIZE`, `CERISE_DATA_SIZE`), the benchmark configuration of cerise's `PERF-PLAN.md`.
- The Cerise toolchain (clang, lld and the run time), named by `CERISE_LLVM`: its install prefix or
  the root of its package. `target/rv32y-cerise.cmake` includes its `cerise-toolchain.cmake`.
  Without `CERISE_LLVM`, `cerise_benchmark.py` takes, for `rv32y-cerise` and
  `rv32-cerise-nocheri`, the toolchain of Cerise release v0.0.7 (`CERISE_RELEASE`), which has the
  compiler's tuning for the core (`-mtune=cerise -mjal-calls`); `--rv32e` and `--rv64` need
  `CERISE_LLVM`, a toolchain whose run times `build-runtimes.sh --rv32e` or `--rv64` built. For
  `--rv64` it must be of v0.0.7 or later: its `cerise-toolchain.cmake` passes `_xcerisew` (the
  64-bit core's word instructions), which v0.0.6's compiler does not know.
  `fetch_cerise`, a copy of cerise's `tools/release/fetch_cerise` (at v0.0.7), downloads the
  release into `cerise_git_ignore/v0.0.7/` and checks it against `cerise-v0.0.7.sha256`, and the
  toolchain is unpacked there once. That needs `PQS_GITLAB_PAT_ARTIFACTS`, a GitLab access token
  with the `read_api` scope. The release also has the RTL models and the Arty bitstreams with the
  benchmark's RAMs (`cerise-sim --code-size 128K --data-size 256K`, and
  `cerise_arty_mem128k_256k.bit` in its FPGA bundle, which `--board` can run on once loaded); the
  model `cerise_benchmark.py` runs still comes from the cerise clone. The same commands give
  lean-benchmark's build its `CERISE_LLVM`:

  ```
  ./fetch_cerise v0.0.7 --dir cerise_git_ignore/v0.0.7 --sums cerise-v0.0.7.sha256
  tar -xf cerise_git_ignore/v0.0.7/cerise-toolchain-v0.0.7-linux-x86_64.tar.xz -C cerise_git_ignore/v0.0.7
  export CERISE_LLVM=$PWD/cerise_git_ignore/v0.0.7/cerise-toolchain
  ```
- lean-benchmark built for `rv32y-cerise` (its `on/rv32y-cerise`, branch `cerise`: fixes for
  pure-capability code), in the dist layout `link_ext.py` links: its `build-all-targets` builds the
  target when `CERISE_LLVM` is set.
- The library: for mlkem-fable5.2, `external-libs_git_ignore/fable` linked to its
  `integration/crypto-benchmark/fable` (EXTERNAL_LIBRARIES.md). Its goal `fast` is its `fastest`
  variant, in C on Cerise. ML-DSA's prepared keys are left out on this target: with fastest
  signing's stack they do not fit 256 KiB of data RAM.

## Running

```
python3 cerise_benchmark.py mlkem 768 --quick
python3 cerise_benchmark.py mldsa 87 --max-cycles -1
```

`--quick` builds with `QUICK=1`: a fixed subset of the test cases with 1 trial each, for tracking
changes between full runs (ML-KEM: the first worst case and the first key of the average set;
ML-DSA: three 69-byte messages, see `libmldsa-lbmk/source/core.c`). Its results carry
`"subset" "quick"`: `format_results.py` reports them only with `--quick`.

The STUB firmware (no library) is built too, with the same options, for the footprint: the sizes
of the firmware built so far go to `build/rv32y-cerise/sizes.txt`, and `format_results.py` reports
each library's flash and static RAM as the difference with the STUB (MEASURES.md).
`--no-footprint` skips both.

`--max-cycles` is the model's cycle limit (default -1, none); `--timeout` limits the run in seconds
of the host. The firmware's UART output and the build's output are kept in
`build/rv32y-cerise/logs/`, the pickle of the run in this folder, as for a board. `--uart-log`
decodes and reports a log made elsewhere, such as the board's UART.

The model runs about 0.7 million cycles per second: ML-KEM-768 with `--quick` takes 40 seconds,
ML-DSA-87 with `--quick` 9 minutes (its slowest message takes 85 attempts).

## On the Arty

```
python3 cerise_benchmark.py mldsa 87 --board
```

runs the same firmware on an Arty A7-100T. The bitstream must have the RAMs the firmware is linked
for: in the cerise clone, `make arty ARTY_CODE_KB=128 ARTY_DATA_KB=256`, then `make arty-program`
with the same sizes. OpenOCD (`fpga/arty/openocd.cfg` of the cerise clone) loads the ELF over the
board's USB-JTAG and starts it a second later. Coming out of the reset of `reset halt`, the hart
runs for a moment before the halt takes effect (Cerise's debug module has no `resethaltreq`), and
the firmware already in RAM sends its first frames again: the UART (found by its USB identity, or
`--uart`) is recorded from the moment the new firmware is loaded, in
`lbmk-uart-<name>-board.log`, until its output decodes in full (the firmware then sends nothing
more), `--idle` seconds pass without output (default 600) or `--timeout`. The report is then made
as for the model. The core has no cache and the RAMs the same latency on both: the cycle counts of
the board and of the model are equal (checked on the QUICK sets of ML-KEM-768 and ML-DSA-87: the
same cycles and stack for every operation and case).

## The target

- `target/rv32y-cerise.cmake`: the Cerise toolchain's CMake file, the RAM sizes and a 128 KiB stack
  (a power of 2, which the run time aligns to its size). Start-up code, linker script, stack and
  heap are the run time's. `-Wcheri-provenance` is an error.
- `target/rv32y-cerise/hal.c`: the UART through the run time, the 64-bit cycle counter (`cycle`
  and `cycleh`) at 50 MHz, the Arty's clock; `-DCERISE_CLK_HZ=<Hz>` for another bitstream. There
  is no receive path: `RAW_COM=1` builds only.
