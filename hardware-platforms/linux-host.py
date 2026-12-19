# The machine crypto-benchmark runs on, as a lean-bsp board: the BSP linux-host (../lean-bsp-linux-host), whose one
# target, native, builds the benchmark as a native process. Figures are core cycles: perf's rdpmc, or the TSC scaled
# by an add chain, or nanoseconds where neither works (info field cycle_counter, CYCLE_COUNTS.md "The host"; force one
# with LEAN_BSP_CYCLES; needs lean-bsp-linux-host c7671eb or later, contract 1.9). LEAN_BSP_CPUS pins the process
# (e.g. LEAN_BSP_CPUS=2): set it for measurements.
# LARGE_TV=1 adds the 1 MiB-message test vectors (-DLARGE_TV=1, see ALGORITHMS.md); a host has the memory.
# See leanbsp_platform.py.
import os

from leanbsp_platform import LeanBspPlatform

helper = LeanBspPlatform('linux-host', build_params=['LARGE_TV=1'] if os.environ.get('LARGE_TV') == '1' else [])
