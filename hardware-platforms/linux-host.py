# The machine crypto-benchmark runs on, as a lean-bsp board: the BSP linux-host (../lean-bsp-linux-host), whose one
# target, native, builds the benchmark as a native process. Figures are nanoseconds of CLOCK_MONOTONIC (the BSP's
# "cycle" counter runs at 1 GHz). LEAN_BSP_CPUS pins the process (e.g. LEAN_BSP_CPUS=2): set it for measurements.
# See leanbsp_platform.py.
from leanbsp_platform import LeanBspPlatform

helper = LeanBspPlatform('linux-host')
