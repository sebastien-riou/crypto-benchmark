"""Hardware platforms that are lean-bsp boards (../lean-bsp). hardware-platforms/<bsp>.py is

    from leanbsp_platform import LeanBspPlatform
    helper = LeanBspPlatform('<bsp>')

named after the BSP, whose name the results then carry: the BSP's name, followed by the target's for a BSP of
several targets (pico2-cortex-m33, pico2-rv32imcb).

benchmark.py builds the archive of a configuration with buildit, as for a run without a board; lean-bsp then links
it with the board glue (app.toml, lean-bsp/), loads it and starts it, through lean-hwbridge:
    lbsp build --app . --bsp <bsp> --target <target> --define CB_HW_PLATFORM="<name>" [--define CB_HELPERS=<n>]
    lbsp load ...
    lbsp run --detach ...
The firmware waits for the host's handshake, which get-results then makes on hwbridge:<board>.

lean-bsp is `lbsp`, or the command in LBSP (from a sandboxed session: "python3 -m leanbsp", with lean-bsp on
PYTHONPATH). lean-hwbridge is `hwbridge`, or the command in HWBRIDGE; the board is its nickname in HWBRIDGE_BOARD,
by default the BSP's name.

From `lbsp capabilities --json`:
- the core sets: per target, its CPU alone, then with its helper cores (contract 1.6, `helpers`): cortex-m33 and
  2xcortex-m33 for a target with one helper. In a firmware for a set of several cores, the glue starts the helpers
  for the library (CB_HELPERS, the set's number of helpers: CB_helper_start);
- the STM32 family, for a library that sets the chip up itself (STM32PQC's CRC clock): from the MCU's families;
- the flags and the compiler a target is built with. The archive must be built with them, LTO objects linking only
  with the GCC that wrote them. buildit builds with crypto-benchmark's target/<cpu>.cmake and the compiler of PATH,
  which also serve the runs without a board (footprint, Renode), so the platform checks that they are the BSP's,
  and stops otherwise.
"""

import json
import logging
import os
import re
import shlex
import shutil
import subprocess
import time

import cores


class LeanBspError(RuntimeError):
    pass


def _host_cpu():
    """The model name of this machine's CPU (/proc/cpuinfo), or None."""
    try:
        with open('/proc/cpuinfo') as f:
            for line in f:
                if line.startswith('model name'):
                    return line.split(':', 1)[1].strip()
    except OSError:
        pass
    return None


def _command(env, default, *args):
    return [*shlex.split(os.environ.get(env, default)), *args]


class LeanBspPlatform:

    def __init__(self, bsp, *, build_params=(), cacheless=False):
        """build_params: KEY=VALUE build parameters for every library on this board (benchmark.py), e.g. a smaller
        stack window for a board with little RAM. cacheless: the board has no cache, so a target without the
        cache_clear primitive has nothing to clear, and its results are not marked as measured with warm caches."""
        self.bsp = bsp
        self.build_params = list(build_params)
        self.cacheless = cacheless
        self.path = os.path.dirname(os.path.abspath(__file__))  # crypto-benchmark: the application lean-bsp builds
        self.run_in_parallel = False  # 'run' returns once the firmware runs; the host connects after
        self.sw_target = None
        self._capabilities = None
        self._checked_targets = None

    def lbsp(self, *args):
        return _command('LBSP', 'lbsp', *args)

    def capabilities(self):
        if self._capabilities is None:
            cmd = self.lbsp('capabilities', '--bsp', self.bsp, '--json')
            done = subprocess.run(cmd, capture_output=True, text=True)
            if done.returncode != 0:
                raise LeanBspError(f'{shlex.join(cmd)} failed: {done.stderr.strip() or done.stdout.strip()}')
            self._capabilities = json.loads(done.stdout)
        return self._capabilities

    def _targets(self):
        """The BSP's targets crypto-benchmark can build for (a target/<cpu>.cmake), their flags checked."""
        if self._checked_targets is None:
            targets = []
            for t in self.capabilities()['targets']:
                try:
                    flags = cores.cpu_flags(t['cpu'])
                except ValueError:
                    logging.warning(f'{self.bsp}: crypto-benchmark has no software target {t["cpu"]} '
                                    f'(target/{t["cpu"]}.cmake): target {t["name"]} left out')
                    continue
                if flags != t['cflags']:
                    raise LeanBspError(f'{self.bsp} {t["name"]} builds with {" ".join(t["cflags"])}, crypto-benchmark '
                                       f'with {" ".join(flags)} (target/{t["cpu"]}.cmake): the archive must be built '
                                       f'with the BSP\'s flags, so write them in target/{t["cpu"]}.cmake, in the same '
                                       f'order')
                targets.append(t)
            cpus = [t['cpu'] for t in targets]
            if len(set(cpus)) != len(cpus):
                raise LeanBspError(f'{self.bsp} has several targets of one CPU ({", ".join(cpus)}): which one a core '
                                   f'set means is not said yet')
            self._checked_targets = targets
        return self._checked_targets

    @staticmethod
    def _native(t):
        """A target that runs as a process of this machine (lean-bsp-linux-host), not on a board."""
        return t.get('run_mode') == 'native-process'

    def _check_compiler(self, t):
        """buildit, run just before, compiled with the {triple}-gcc of PATH (target/gcc-*.cmake), or for a native
        target with the gcc of PATH (on/native)."""
        if t.get('toolchain_problem'):
            raise LeanBspError(f'{self.bsp} {t["name"]}: {t["toolchain_problem"]}')
        cc = shutil.which(t['toolchain'] if self._native(t) else f'{t["toolchain"]}-gcc')
        cc = os.path.abspath(cc) if cc else None  # not resolved, as lean-bsp does it
        if cc != t['cc']:
            raise LeanBspError(f'{self.bsp} {t["name"]} links with {t["cc"]}, buildit compiles with {cc} (the '
                               f'{t["toolchain"]}-gcc of PATH): LTO objects link only with the GCC that wrote them, '
                               f'so put the same compiler first in PATH (and CROSS_COMPILE, if set, to it)')

    def core_sets(self):
        # the core sets a benchmark can use, the caller first (see "Core sets" in BENCHMARKING.md): per target, its CPU
        # alone, then with 1 to all of its helpers, which are cores of the same CPU
        return [t['cpu'] if n == 1 else f'{n}x{t["cpu"]}'
                for t in self._targets() for n in range(1, 2 + t.get('helpers', 0))]

    def _target(self, sw_target):
        for t in self._targets():
            if t['cpu'] == sw_target:
                return t
        raise LeanBspError(f'{self.bsp} has no target for {sw_target}')

    def platform_name(self, sw_target):
        """The name the results carry, which the firmware reports (benchmark.py computes the same)."""
        return self.bsp if len(self._targets()) == 1 else f'{self.bsp}-{sw_target}'

    @property
    def stm32_family(self):
        """The STM32 series, e.g. U5 for STM32U5, or None for a chip that is not an STM32."""
        mcu = self.capabilities().get('mcu') or {}
        for family in mcu.get('families', []):
            m = re.fullmatch(r'STM32([A-Z][0-9])', family)
            if m:
                return m.group(1)
        return None

    def _where(self, sw_target):
        return ['--app', self.path, '--bsp', self.bsp, '--target', self._target(sw_target)['name']]

    def build_cmd(self, sw_target, core_set=None):
        self._check_compiler(self._target(sw_target))
        self.sw_target = sw_target
        name = self.platform_name(sw_target)
        # a core set of several cores: the glue's helper code, for that many helpers (one-core firmwares go without)
        helpers = cores.count(core_set) - 1 if core_set else 0
        extra = ['--define', f'CB_HELPERS={helpers}'] if helpers else []
        if self._native(self._target(sw_target)):
            # a process of this machine: nothing can clear its caches, and on such a CPU warm caches are what a
            # latency is measured with (info field cache_clear=none)
            extra += ['--define', 'CB_NO_CACHE_CLEAR=2']
        # a target that cannot clear its caches (the PolarFire's U54: its data cache): the results say so (app.toml)
        elif not self.cacheless and not self._target(sw_target).get('primitives', {}).get('cache_clear', True):
            logging.warning(f'{self.bsp} {sw_target}: the BSP cannot clear the data cache, the figures are measured '
                            f'with a warm data cache (info field cache_clear=icache-only)')
            extra += ['--define', 'CB_NO_CACHE_CLEAR=1']
        # CB_LBSP_DEFINES: more definitions for the glue, "K=V K2=V2" (experiments: lean-bsp/crypto_benchmark_lean_bsp.c)
        extra += [a for d in shlex.split(os.environ.get('CB_LBSP_DEFINES', '')) for a in ('--define', d)]
        return {
            'cmd': self.lbsp('build', *self._where(sw_target), '--define', f'CB_HW_PLATFORM="{name}"', *extra)
        }

    def load_cmd(self, sw_target):
        if self.sw_target != sw_target:
            raise RuntimeError(f'last build was targeting {self.sw_target} but load for {sw_target} is requested')
        return {
            'cmd': self.lbsp('load', *self._where(sw_target))
        }

    def run_cmd(self, sw_target):
        if self.sw_target != sw_target:
            raise RuntimeError(f'last build was targeting {self.sw_target} but run for {sw_target} is requested')
        return {
            'cmd': self.lbsp('run', '--detach', *self._where(sw_target))
        }

    def chip_name(self):
        """The chip, for the titles of a round's figures: the most specific of the MCU's families (STM32L552,
        RP2350...), else the BSP's name."""
        families = (self.capabilities().get('mcu') or {}).get('families') or []
        if not families and any(self._native(t) for t in self._targets()):
            # the host (lean-bsp-linux-host), called before any build: its CPU, without the graphics of an APU
            # ("AMD Ryzen AI 9 HX PRO 370 w/ Radeon 890M")
            cpu = _host_cpu()
            return cpu.split(' w/ ')[0] if cpu else self.bsp
        return families[-1] if families else self.bsp

    def versions(self, sw_target):
        """What benchmark.py --out records of the board's side (versions.txt): lean-bsp, the BSP and its commit, the
        target's compiler."""
        def out(cmd, cwd=None):
            done = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
            return done.stdout.strip() if done.returncode == 0 else '?'
        def commit_of(path):
            commit = out(['git', 'rev-parse', 'HEAD'], cwd=path)
            if out(['git', 'status', '--porcelain', '--untracked-files=no'], cwd=path):
                commit += ' with local changes'
            return commit
        caps, t = self.capabilities(), self._target(sw_target)
        lean_bsp = out(self.lbsp('--version'))
        lbsp = self.lbsp()
        if lbsp[1:3] == ['-m', 'leanbsp']:  # run from a clone: its commit, which its version does not give
            clone = out([lbsp[0], '-c', 'import leanbsp, os; '
                         'print(os.path.dirname(os.path.dirname(os.path.abspath(leanbsp.__file__))))'])
            lean_bsp += f', commit {commit_of(clone)}'
        host = []
        if self._native(t):
            # the machine is the board: its CPU, and the CPUs the benchmark was pinned to (LEAN_BSP_CPUS)
            host = [f'host CPU: {_host_cpu() or "?"}, pinned to CPUs {os.environ.get("LEAN_BSP_CPUS") or "any"}']
        return [lean_bsp,
                f'BSP {caps["name"]} {caps.get("version", "?")} (contract {caps.get("contract_version", "?")}), '
                f'commit {commit_of(caps["path"])}', *host,
                # the compiler's name, not its path: the version line says which build it is (xPack...)
                f'{t["name"]} compiler: {os.path.basename(t["cc"])}, '
                f'{(out([t["cc"], "--version"]).splitlines() or ["?"])[0]}']

    def reset_board(self):
        """Brings the board back before a new try of a run that failed: its port on lean-hwbridge closed, the board
        power cycled, then back on the bridge (the Pico 2 takes a few seconds to come back on USB). Best effort: a
        step that fails is logged, and the new try says whether the board is back."""
        if self.sw_target is not None and self._native(self._target(self.sw_target)):
            return  # a native process: the next run starts a new one
        board = os.environ.get('HWBRIDGE_BOARD', self.bsp)
        for args in (('serial', 'close', board), ('power', board, 'cycle', '--off-s', '2')):
            done = subprocess.run(_command('HWBRIDGE', 'hwbridge', *args), capture_output=True, text=True)
            if done.returncode != 0:
                logging.warning(f'hwbridge {" ".join(args)}: {done.stderr.strip() or done.stdout.strip()}')
        for _ in range(30):
            status = subprocess.run(_command('HWBRIDGE', 'hwbridge', 'status'), capture_output=True, text=True).stdout
            if re.search(rf'^  board {re.escape(board)}: .*state known', status, re.M):
                time.sleep(3)
                return
            time.sleep(1)
        logging.warning(f'{board} is not back on lean-hwbridge after its power cycle')

    def com_device_cmd(self):
        if self.sw_target is not None and self._native(self._target(self.sw_target)):
            # a native process: its pseudo-terminal, which the BSP links as uart0 in the build folder when the
            # run starts (lbsp run --detach), before get-results opens it
            t = self._target(self.sw_target)
            return {
                'cmd': ['echo', os.path.join(self.path, 'build', self.bsp, t['name'], 'uart0')]
            }
        # get-results opens the port through the bridge
        return {
            'cmd': ['echo', f'hwbridge:{os.environ.get("HWBRIDGE_BOARD", self.bsp)}']
        }
