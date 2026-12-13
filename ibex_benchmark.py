#!/usr/bin/env python3
"""Benchmark on lowRISC Ibex in the Ibex demo system on the Arty A7-100T: build, run, report (the rv32-ibex-arty target).

    python3 ibex_benchmark.py <algo> <pset> --bitstream <dir> [--lib PQSHIELD] [--goal fast] [--quick]
    python3 ibex_benchmark.py <algo> <pset> --uart-log <log>     (decode and report a log only)

The Ibex side of the Cerise-vs-Ibex benchmark, the counterpart of cerise_benchmark.py --board, whose board run it
reuses:

1. Builds the library for rv32-ibex-arty (goals.py build), then the firmware, with RAW_COM=1, QUICK=1 for --quick and
   IBEX_CLK_HZ, the clock of the bitstream (<dir>/top_artya7.version). For the footprint, the STUB firmware is built
   first and build/rv32-ibex-arty/sizes.txt lists the sizes (--no-footprint: neither).
2. Runs it on the Arty, the bitstream of ibex-arty-bench's bench/build_arty.tcl already loaded (--program loads
   <dir>/top_artya7.bit first): OpenOCD (<ibex>/bench/openocd-arty-a7-100.cfg) halts the hart, loads the ELF over the
   board's USB-JTAG and verifies it, then resets the hart through the debug module (ndmreset): Ibex starts the
   firmware at its boot address + 0x80. The UART is recorded until its output decodes in full, --idle seconds without
   output, or --timeout.
3. Decodes the UART output with lean-benchmark's lean_benchmark.py, which writes its pickle in this folder, and prints
   format_results.py's table of the rv32-ibex-arty runs.

The board is shared: run this under the board lock, e.g. flock ~/repos/.arty-board.lock python3 ibex_benchmark.py ...

Environment: the xPack riscv-none-elf- compiler in PATH (the build); PQMICROLIB_SRC, the pqmicrolib-library checkout
(crypto-libraries/pqmicrolib.py); PYTHON, the python with the packages of Pipfile (default: this one).
"""
import argparse
import glob
import os
import shlex
import subprocess
import sys
import time

import cerise_benchmark as cb

ROOT = os.path.dirname(os.path.abspath(__file__))
TARGET = 'rv32-ibex-arty'
ELF = cb.ELF
PSETS = cb.PSETS


def read_version(bitdir):
    """the settings of a bitstream, from its top_artya7.version"""
    out = {}
    with open(os.path.join(bitdir, 'top_artya7.version')) as f:
        for line in f:
            k, _, v = line.strip().partition(' ')
            out[k] = v
    return out


def load_and_start(a, elf, started):
    """One OpenOCD session: halt the hart, load elf and verify it, print a mark, then reset the hart through the debug
    module: Ibex starts at its boot address + 0x80, the reset entry of the firmware's vector table. started() is called
    at the mark (as cerise_benchmark.load_and_start), to drop what the earlier firmware wrote and start recording.
    Returns OpenOCD's (status, output)."""
    cfg = os.path.join(a.ibex, 'bench', 'openocd-arty-a7-100.cfg')
    ocd = ['openocd', '-c', 'tcl_port disabled', '-f', cfg]
    for c in ('init', 'halt', f'load_image {elf}', f'verify_image {elf}', f'echo {cb.LOADED}', 'sleep 1000',
              'reset run', 'shutdown'):
        ocd += ['-c', c]
    print('+ ' + ' '.join(shlex.quote(x) for x in ocd), flush=True)
    p = subprocess.Popen(ocd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    out = []
    try:
        for line in p.stdout:
            out.append(line)
            if line.strip() == cb.LOADED:
                time.sleep(0.3)
                started()
        rc = p.wait(timeout=600)
    finally:
        if p.poll() is None:
            p.kill()
    return rc, ''.join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], epilog=__doc__.split('\n', 3)[3],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('algo', choices=sorted(PSETS))
    ap.add_argument('pset')
    ap.add_argument('--lib', default='PQSHIELD', help='CRYPTO_LIB (default PQSHIELD, PQMicroLib)')
    ap.add_argument('--goal', default='fast', help='the goal (default fast)')
    ap.add_argument('--quick', action='store_true',
                    help='QUICK=1: a fixed subset of the test cases, 1 trial each; never part of a round')
    ap.add_argument('--timeout', type=float, default=-1,
                    help='limit on the run in seconds of this machine, -1 for none (default)')
    ap.add_argument('--ibex', default=os.environ.get('IBEX_ARTY', os.path.join(ROOT, '..', '..', 'ibex-arty-bench')),
                    help='the ibex-arty-bench clone (default $IBEX_ARTY, or ../../ibex-arty-bench)')
    ap.add_argument('--bitstream', help='the bitstream folder, <ibex>/build/arty/<name> (its clock and RAM)')
    ap.add_argument('--program', action='store_true', help='load <bitstream>/top_artya7.bit into the FPGA first')
    ap.add_argument('--logs', default=os.path.join(ROOT, 'build', TARGET, 'logs'),
                    help=f'where the build and UART logs go (default build/{TARGET}/logs)')
    ap.add_argument('--uart', help="the board's UART (default: found by its USB identity)")
    ap.add_argument('--idle', type=float, default=600,
                    help='give up after this many seconds without output (default 600)')
    ap.add_argument('--uart-log', help='decode and report this UART log: no build, no run')
    ap.add_argument('--no-build', action='store_true', help='run the firmware already built')
    ap.add_argument('--no-run', action='store_true', help='build only')
    ap.add_argument('--no-footprint', action='store_true',
                    help='do not build the STUB firmware for the footprint, nor list the sizes')
    ap.add_argument('--format', default='csv', choices=('csv', 'latex', 'none'),
                    help="format_results.py's output (default csv; none: no table)")
    a = ap.parse_args()
    if a.pset not in PSETS[a.algo]:
        ap.error(f'{a.algo} has the parameter sets {", ".join(PSETS[a.algo])}')
    if not a.uart_log and not a.bitstream:
        ap.error('give --bitstream (its clock is built into the firmware)')
    python = shlex.split(os.environ.get('PYTHON', '')) or [sys.executable]
    os.makedirs(a.logs, exist_ok=True)
    name = f'{TARGET}-{a.algo}{a.pset}{"-quick" if a.quick else ""}-board'
    log = os.path.abspath(a.uart_log) if a.uart_log else os.path.join(os.path.abspath(a.logs), f'lbmk-uart-{name}.log')

    if not a.uart_log:
        ver = read_version(a.bitstream)
        if int(ver.get('mem_kib', 0)) != 256:
            sys.exit(f'the bitstream has {ver.get("mem_kib")} KiB of RAM: target/{TARGET}/link.ld is linked for 256')
        elf = os.path.join(ROOT, 'build', TARGET, a.algo, a.pset, ELF)
        if not a.no_build:
            blog = os.path.join(os.path.abspath(a.logs), f'build-{name}.log')
            if os.path.exists(blog):
                os.remove(blog)
            if a.lib != 'STUB':
                cb.build([*python, 'goals.py', 'build', a.lib, TARGET, a.algo, a.pset, a.goal], blog, ROOT)
            cb.build([*python, 'link_ext.py'], blog, ROOT)
            for lib in (['STUB'] if a.lib != 'STUB' and not a.no_footprint else []) + [a.lib]:
                cb.build(['./buildit', f'on/{TARGET}', a.algo, a.pset, lib, 'minSizeRel', f'GOAL={a.goal}',
                          f'QUICK={int(a.quick)}', '-DRAW_COM=1', f'-DIBEX_CLK_HZ={ver["clk_hz"]}'], blog, ROOT)
            if not a.no_footprint:
                out = os.path.join(ROOT, 'build', TARGET)
                elfs = sorted(os.path.basename(e) for e in glob.glob(os.path.join(out, 'crypto-benchmark-*.elf')))
                with open(os.path.join(out, 'sizes.txt'), 'w') as f:
                    cb.run(['riscv-none-elf-size', *elfs], cwd=out, stdout=f)
        if not os.path.exists(elf):
            sys.exit(f'{elf} is missing: build it first')
        if a.no_run:
            return
        if a.program:
            bit = os.path.join(a.bitstream, 'top_artya7.bit')
            cfg = os.path.join(os.environ.get('CERISE', os.path.join(ROOT, '..', 'cerise')), 'fpga', 'arty',
                               'openocd.cfg')
            cb.run(['openocd', '-c', 'set CERISE_RAW 1', '-f', cfg, '-c', f'init; pld load 0 {bit}; shutdown'])
        # cerise_benchmark's board run, with this loader. Its misa check (OpenOCD prints misa) wants a core without
        # CHERI, as Ibex is: no Y (bit 24)
        cb.load_and_start = load_and_start
        cb.NO_CHERI = True
        lbmk = [*python, os.path.join(ROOT, '..', 'lean-benchmark', 'lean_benchmark.py'), '--uart-log', log]
        err = cb.board_run(a, elf, log, lambda: subprocess.run(lbmk + ['--write-pickle', '0', '--details', '0'],
                                                                cwd=ROOT, stdout=subprocess.DEVNULL,
                                                                stderr=subprocess.DEVNULL).returncode == 0)
        if err:
            sys.exit(err)

    cb.run([*python, os.path.join(ROOT, '..', 'lean-benchmark', 'lean_benchmark.py'), '--uart-log', log,
            '--details', '0'], cwd=ROOT)
    if a.format != 'none':
        cb.run([*python, 'format_results.py', TARGET, a.algo, a.format, '--lib', a.lib,
                *(['--quick'] if a.quick else [])], cwd=ROOT)


if __name__ == '__main__':
    main()
