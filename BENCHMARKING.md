# Benchmarking on a board

How `benchmark.py` measures the libraries on a board through lean-bsp, how a long run survives a failure and
becomes a published round, and which cores a benchmark may use. Setting up is in [Setup.md](Setup.md), the
goals in [GOALS.md](GOALS.md), benchmarking without a board in [RENODE.md](RENODE.md).

To benchmark PQRV's ML-KEM-512 on the RISC-V core of the Raspberry Pi Pico 2:
````
pipenv run python benchmark.py --hw-platform pico2 --cores rv32imcb --lib pqrv --algo mlkem --pset 512
````

The boards are lean-bsp boards: `hardware-platforms/<bsp>.py` names the BSP, and [leanbsp_platform.py](leanbsp_platform.py) drives it. For each configuration, `benchmark.py`:
1. builds its archive, `build/<cpu>/libcrypto-benchmark.a`, with `buildit`, as for a run without a board. The archive must be built with the flags and the compiler of the BSP's target, so `benchmark.py` stops when `lbsp capabilities` gives others than `target/<cpu>.cmake` and `PATH`;
2. has lean-bsp link it with the board glue ([app.toml](app.toml), [lean-bsp/](lean-bsp)), load it and start it, through lean-hwbridge (`lbsp build`, `load`, `run --detach`);
3. collects the results from the board's serial port (`get-results`).

It needs lean-bsp and the BSP cloned next to this repository (`../lean-bsp`, `../lean-bsp-<bsp>`), lean-bsp installed (`lbsp`), and lean-hwbridge (`hwbridge`) serving the board. `./initial-setup --addons=lean-bsp-<bsp>` (e.g. `lean-bsp-pico2`; `--level full` takes them all) clones lean-bsp and the BSP at the commits [setup_manifest.py](setup_manifest.py) pins, installs lean-bsp with pipx and builds a firmware per target. lean-hwbridge is set up by hand, outside any sandbox: see [its README](https://github.com/sebastien-riou/lean-hwbridge#set-up-the-bench-once-outside-any-sandbox). `LBSP` and `HWBRIDGE` give other commands for them, e.g. `LBSP="python3 -m leanbsp"` with lean-bsp on `PYTHONPATH`. `HWBRIDGE_BOARD` names the board in lean-hwbridge, by default the BSP's name.

The results carry the BSP's name, followed by the target's for a BSP of several targets: `nucleo-u5a5`, `nucleo-l552`, `numaker-m5531`, `pico2-cortex-m33`, `pico2-rv32imcb`, `mpfs-disco-kit-rv64imac`, `mpfs-disco-kit-rv64gc`, `nucleo-l011`, `linux-host`. The rounds taken before the move to lean-bsp carry the names of the board repositories they were taken with (`stm32u5`, `m5531`, `rp2350-cortex-m33`, `rp2350-rv32imcb`); those repositories, `crypto-benchmark-stm32u5`, `-m5531` and `-rp2350`, are retired.

The NUCLEO-L011K4 has 16 KiB of flash and 2 KiB of RAM: only AES runs there (`--algo aes`), and not with every library and goal; its platform sets a 1 KiB stack window for it ([hardware-platforms/nucleo-l011.py](hardware-platforms/nucleo-l011.py)). With `--keep-going`, a configuration too large for the board is left out and listed.

The PolarFire SoC Discovery Kit's firmware answers 5 to 10 s after each reset, while the BSP trains the DDR: give `benchmark.py` `--sync-timeout 30`, as the default 3 s are too short. Its U54 cannot invalidate its data cache, so its results are measured with a warm data cache and carry the info field `cache_clear=icache-only`.

This machine is a board too: `--hw-platform linux-host --cores native` (`./initial-setup --addons=lean-bsp-linux-host`) builds the benchmark as a Linux process of this machine, which needs no lean-hwbridge. It counts core cycles when `kernel.perf_event_paranoid` is 2 or less; `LEAN_BSP_CPUS` names the CPU to pin it to (e.g. `LEAN_BSP_CPUS=2`). Each firmware runs as 5 processes in a row (`HOST_LAUNCHES=<n>` sets another number), whose results count as one run. On a busy machine, the CPU can be left to the benchmark during the round (optional): `sudo ./host-bench-prep on --cpu 2` before, `sudo ./host-bench-prep off` after (its SMT sibling offline, the other tasks and the interrupts moved to the other CPUs; `./host-bench-prep status` shows the state). See [CYCLE_COUNTS.md](CYCLE_COUNTS.md#the-host).

You can view the results in terminal using:
````
./show-all-results
````

`--lib`, `--algo`, `--pset`, `--goal` and `--cores` select what is benchmarked; without them, everything the hardware platform and the libraries support.

## Long runs and publishing a round
A run that fails on the board (load, run or results) is tried again, twice by default (`--retries N`), the board power cycled before each new try (lean-bsp boards: through lean-hwbridge; `--reset-each-run` does it before every run). With `--keep-going`, a run that still fails, or whose firmware does not build for the board (too large for its memory), is left out and the others go on; the failures are listed at the end, and `benchmark.py` exits with an error.

`--out DIR` also makes the run a round, the form of the folders of [results](results):
- `DIR/data`: the run's result files and the firmware ELFs their footprint is measured on (git ignores them);
- `DIR/<algo>.csv`: one table per algorithm over all the libraries, as `format_results.py` prints it;
- `DIR/<algo><pset>.svg`: the figures, for ML-DSA and ML-KEM, drawn by [plot_results.py](plot_results.py);
- `DIR/tables.md`: the figures and tables in Markdown, as a round's README shows them;
- `DIR/versions.txt`: the command, and the versions of crypto-benchmark, lean-benchmark, the libraries, lean-bsp, the BSP and the compiler.

With several hardware platforms or core sets in one run, these file names start with `<platform>-<core set>-`, or `<platform>-` when the platform's name already ends with its core set (`mpfs-disco-kit-rv64gc-mldsa.csv`). `--out DIR --tables-only` rebuilds the tables and figures from `DIR/data`, without building or running anything. A published round is reproduced by running its command again with `--out` on its folder, then `git diff`; each round's README gives its command, e.g.:
````
pipenv run python benchmark.py --hw-platform nucleo-l552 --cores cortex-m33 \
    --lib wolfssl stm32pqc pqm4 mldsa-native mlkem-native --algo mldsa mlkem --out results/nucleo-l552-20261130
````

## Core sets
A benchmark runs on a core set: the cores of the board that the library may use. `--cores` selects it:

| Core set | Meaning |
|---|---|
| `cortex-m33` | One core, a Cortex-M33 |
| `2xcortex-m33` | Two Cortex-M33 |
| `cortex-m7+cortex-m4` | A Cortex-M7 and a Cortex-M4 |

The first core is the caller: the library is called there and time is measured there; the others help.
A core is named by its software target, i.e., the name of its toolchain file in [on](on), unless the board gives it a name of its own.
A software target's compiler flags (`cpu_PARAMS` of `target/<cpu>.cmake`, which wolfSSL's build reads too) are those of the lean-bsp targets for that CPU: `cortex-m33` and `cortex-m55` are built for `softfp` with the FPU, `rv32imcb` for the Hazard3's extensions (`rv32imac_zicsr_zifencei_zba_zbb_zbs_zbkb`), `rv64imac` and `rv64gc` for the PolarFire SoC's E51 and U54 (`lp64` and `lp64d`, with `-mcmodel=medany -mstrict-align`). The footprint, Renode and the boards thus describe the same code; `benchmark.py` checks that they are the BSP's before it runs a lean-bsp board.
Each hardware platform declares its core sets (`core_sets()` in [hardware-platforms](hardware-platforms), for a lean-bsp board one per target); without `--cores`, the sets of one core are benchmarked.
A core set is independent of the goal: `fast` on one core and `fast` on two are two different results.

With several cores:
- Time is the elapsed cycles of the caller: latency, not the work of all the cores. When the cores have different clocks, it depends on their ratio.
- A library must declare that it can use the set (`supports_cores(cores, algo)` in its manifest). A library that uses one core has the same results on a larger set as on its first core alone: it is not benchmarked again.
- The results are reported apart from those on one core, in `build/<core set>/` and in a CSV file named after the core set.

On a lean-bsp board, the sets of several cores are those of lean-bsp's helper cores (contract 1.6): the other cores of the caller's CPU that the BSP offers, e.g. `cortex-m33` and `2xcortex-m33` on `pico2`, likewise `rv32imcb` and `2xrv32imcb`. The library starts them through the board glue, `CB_helper_start` in [common/lbmk_helpers.h](common/lbmk_helpers.h), on stacks of its own: static, they count in the reported footprint. Cores of another CPU, which need an image of their own, are not supported yet.
