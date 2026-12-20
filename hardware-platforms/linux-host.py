# The machine crypto-benchmark runs on, as a lean-bsp board: the BSP linux-host (../lean-bsp-linux-host), whose one
# target, native, builds the benchmark as a native process. Figures are core cycles: perf's rdpmc, or the TSC scaled
# by an add chain, or nanoseconds where neither works (info field cycle_counter, CYCLE_COUNTS.md "The host"; force one
# with LEAN_BSP_CYCLES; needs lean-bsp-linux-host c7671eb or later, contract 1.9). LEAN_BSP_CPUS pins the process
# (e.g. LEAN_BSP_CPUS=2): set it for measurements.
# LARGE_TV=1 adds the 1 MiB-message test vectors (-DLARGE_TV=1, see ALGORITHMS.md); a host has the memory.
# Each operation runs 50 times on each test case, not 5 as on the boards (build parameter NTRIALS, common/lbmk.h): a
# host's caches, branch predictors and clock make a small sample noisy. NTRIALS=<n> in the environment sets another.
# Each firmware runs 5 times, as 5 processes (HOST_LAUNCHES=<n> in the environment sets another number): a process
# may meet a burst of other work (another process on the core or on its SMT sibling) that slows every trial of
# several test cases by 20-30 %; the other launches most likely do not. The launches count as one run, each test case
# for its fastest trial in all of them (benchmark.py tag_launches, format_results.py merge_launches).
# Before each launch, the executable is copied to a new file (HOST_FRESH_EXE=0 in the environment: not): its code
# and read-only data then sit on other physical pages. A process maps its executable from the page cache, so all
# the launches of one build share those pages, and where they fall in the physically indexed L2 moved whole
# configurations by 2-4 % from one build to the next (the same bytes, 2026-12-20). With a copy per launch, each
# launch has its own placement, and the fastest of the launches does not depend on one draw.
# See leanbsp_platform.py.
import json
import os
import shutil

from leanbsp_platform import LeanBspPlatform


class LinuxHostPlatform(LeanBspPlatform):
    def run_cmd(self, sw_target):
        if os.environ.get('HOST_FRESH_EXE', '1') != '0':
            state = os.path.join(self.path, 'build', self.bsp, self._target(sw_target)['name'], 'linux-host.json')
            with open(state) as f:
                exe = json.load(f)['exe']
            # the copy is written while the old file still holds its pages, so it gets others; then it takes its place
            shutil.copy2(exe, exe + '.fresh')
            os.replace(exe + '.fresh', exe)
        return super().run_cmd(sw_target)


helper = LinuxHostPlatform('linux-host',
                         build_params=[f'NTRIALS={int(os.environ.get("NTRIALS", "50"))}',
                                       *(['LARGE_TV=1'] if os.environ.get('LARGE_TV') == '1' else [])])
helper.launches = int(os.environ.get('HOST_LAUNCHES', '5'))
