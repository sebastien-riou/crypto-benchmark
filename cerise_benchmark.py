#!/usr/bin/env python3
"""Benchmark on Cerise's RTL model: build, run, report (the rv32y-cerise target).

    python3 cerise_benchmark.py <algo> <pset> [--lib FABLE] [--goal fast] [--quick] [--max-cycles N]
    python3 cerise_benchmark.py <algo> <pset> --uart-log <log>     (decode and report a log only)

1. Builds the library for rv32y-cerise (goals.py build), then the firmware, with RAW_COM=1 (the output goes one way:
   no lean-com handshake) and with QUICK=1 for --quick.
2. Runs the firmware on the RTL model of a cerise clone (its tools/cerise_sim.py), whose RAMs must be those the
   firmware is linked for: CERISE_CODE_SIZE and CERISE_DATA_SIZE of target/rv32y-cerise.cmake, 128 KiB and 256 KiB
   by default (the benchmark configuration of cerise's PERF-PLAN.md). `make -C <cerise>/sim mem CODE_KB=128
   DATA_KB=256` builds that model in <cerise>/build/sim_mem128k_256k/.
3. Decodes the UART output with lean-benchmark's lean_benchmark.py, which writes its pickle in this folder, as for a
   board, and prints format_results.py's table of the rv32y-cerise runs (of the QUICK runs with --quick).

The build's output and the UART output are kept in --logs (build-<name>.log, lbmk-uart-<name>.log, <name> being
rv32y-cerise-<algo><pset>[-quick]). --uart-log decodes and reports a log made elsewhere, for instance on the board
(no lean-bsp package for Cerise: such runs are not a round).

Environment: CERISE_LLVM (the Cerise toolchain, for the build); PYTHON, the python with the packages of Pipfile for
lean_benchmark.py and format_results.py (default: this one).
"""
import argparse
import os
import shlex
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
TARGET = 'rv32y-cerise'
ELF = 'lbmk-test.elf'
PSETS = {'mlkem': ('512', '768', '1024'), 'mldsa': ('44', '65', '87')}


def run(cmd, **kw):
    print('+ ' + ' '.join(shlex.quote(str(c)) for c in cmd), flush=True)
    kw.setdefault('check', True)
    return subprocess.run([str(c) for c in cmd], **kw)


def build(cmd, log, cwd):
    """Run a build step with its output in log; print the end of it if the step fails."""
    with open(log, 'ab') as f:
        p = run(cmd, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, check=False)
    if p.returncode != 0:
        with open(log, errors='replace') as f:
            sys.stdout.write(''.join(f.readlines()[-30:]))
        sys.exit(f'build step failed (exit status {p.returncode}), its output in {log}')


def cycles_arg(s):
    """--max-cycles: a number of cycles, or -1 for no limit"""
    n = int(s, 0)
    if n < -1 or n == 0:
        raise argparse.ArgumentTypeError('give a number of cycles, or -1 for no limit')
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], epilog=__doc__.split('\n', 3)[3],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('algo', choices=sorted(PSETS))
    ap.add_argument('pset')
    ap.add_argument('--lib', default='FABLE', help='CRYPTO_LIB (default FABLE)')
    ap.add_argument('--goal', default='fast', help='the goal (default fast)')
    ap.add_argument('--quick', action='store_true',
                    help='QUICK=1: a fixed subset of the test cases, 1 trial each; never part of a round')
    ap.add_argument('--max-cycles', type=cycles_arg, default=-1,
                    help="the model's cycle limit: the run stops there and reports no results (default -1: no limit)")
    ap.add_argument('--timeout', type=float, default=-1,
                    help='limit on the run in seconds of this machine, -1 for none (default)')
    ap.add_argument('--cerise', default=os.environ.get('CERISE', os.path.join(ROOT, '..', 'cerise')),
                    help='the cerise clone (default $CERISE, or ../cerise)')
    ap.add_argument('--model', help='the RTL model (default <cerise>/build/sim_mem<code>k_<data>k/Vtb_top)')
    ap.add_argument('--code-size', default='128K', help="the model's code RAM (default 128K)")
    ap.add_argument('--data-size', default='256K', help="the model's data RAM (default 256K)")
    ap.add_argument('--logs', default=os.path.join(ROOT, 'build', TARGET, 'logs'),
                    help='where the build and UART logs go (default build/rv32y-cerise/logs)')
    ap.add_argument('--uart-log', help='decode and report this UART log: no build, no run')
    ap.add_argument('--no-build', action='store_true', help='run the firmware already built')
    ap.add_argument('--format', default='csv', choices=('csv', 'latex', 'none'),
                    help="format_results.py's output (default csv; none: no table)")
    a = ap.parse_args()
    if a.pset not in PSETS[a.algo]:
        ap.error(f'{a.algo} has the parameter sets {", ".join(PSETS[a.algo])}')
    python = shlex.split(os.environ.get('PYTHON', '')) or [sys.executable]
    os.makedirs(a.logs, exist_ok=True)
    name = f'{TARGET}-{a.algo}{a.pset}{"-quick" if a.quick else ""}'
    log = os.path.abspath(a.uart_log) if a.uart_log else os.path.join(os.path.abspath(a.logs), f'lbmk-uart-{name}.log')

    if not a.uart_log:
        elf = os.path.join(ROOT, 'build', TARGET, a.algo, a.pset, ELF)
        if not a.no_build:
            if not os.environ.get('CERISE_LLVM'):
                sys.exit('set CERISE_LLVM to the Cerise toolchain')
            blog = os.path.join(os.path.abspath(a.logs), f'build-{name}.log')
            if os.path.exists(blog):
                os.remove(blog)
            if a.lib != 'STUB':
                build([*python, 'goals.py', 'build', a.lib, TARGET, a.algo, a.pset, a.goal], blog, ROOT)
            build([*python, 'link_ext.py'], blog, ROOT)
            build(['./buildit', f'on/{TARGET}', a.algo, a.pset, a.lib, 'minSizeRel', f'GOAL={a.goal}',
                   f'QUICK={int(a.quick)}', '-DRAW_COM=1'], blog, ROOT)
        if not os.path.exists(elf):
            sys.exit(f'{elf} is missing: build it first')
        code_kb = a.code_size.rstrip('Kk')
        data_kb = a.data_size.rstrip('Kk')
        model = a.model or os.path.join(a.cerise, 'build', f'sim_mem{code_kb}k_{data_kb}k', 'Vtb_top')
        if not os.path.exists(model):
            sys.exit(f'{model} is missing: make -C {a.cerise}/sim mem CODE_KB={code_kb} DATA_KB={data_kb}')
        sim = [*python, os.path.join(a.cerise, 'tools', 'cerise_sim.py'), elf, '--model', model,
               '--code-size', a.code_size, '--data-size', a.data_size, '--max-cycles', a.max_cycles]
        start = time.time()
        with open(log, 'wb') as f:
            try:
                p = run(sim, stdout=f, stderr=subprocess.PIPE, check=False,
                        timeout=None if a.timeout < 0 else a.timeout)
            except subprocess.TimeoutExpired:
                sys.exit(f'the run took more than {a.timeout:g} s (--timeout): no results')
        summary = p.stderr.decode(errors='replace').strip()
        print(summary.splitlines()[-1] if summary else '', f'({time.time() - start:.0f} s)')
        if p.returncode == 2:
            sys.exit(f'the run reached --max-cycles {a.max_cycles}: no results')
        if p.returncode != 0:
            sys.exit(f'the firmware failed (exit status {p.returncode}); UART output in {log}')

    run([*python, os.path.join(ROOT, '..', 'lean-benchmark', 'lean_benchmark.py'), '--uart-log', log,
         '--details', '0'], cwd=ROOT)
    if a.format != 'none':
        # the positional arguments first: --lib takes several values
        run([*python, 'format_results.py', TARGET, a.algo, a.format, '--lib', a.lib,
             *(['--quick'] if a.quick else [])], cwd=ROOT)


if __name__ == '__main__':
    main()
