#!/usr/bin/env python3
"""Benchmark on CHIPS Alliance VeeR EL2 on the Arty A7-100T: build, run, report (the rv32-el2-arty target).

    python3 el2_benchmark.py <algo> <pset> --bitstream <dir> [--lib PQSHIELD] [--goal fast] [--quick]
    python3 el2_benchmark.py <algo> <pset> --uart-log <log>     (decode and report a log only)

The EL2 side of the Cerise-vs-EL2 benchmark, the counterpart of cerise_benchmark.py --board, whose board run it
reuses (as ibex_benchmark.py does):

1. Builds the library for rv32-el2-arty (goals.py build), then the firmware, with RAW_COM=1, QUICK=1 for --quick and
   EL2_CLK_HZ, the clock of the bitstream (<dir>/top_arty_el2.version). For the footprint, the STUB firmware is built
   first and build/rv32-el2-arty/sizes.txt lists the sizes (--no-footprint: neither). --mfdc-set 8 builds a firmware
   that disables EL2's branch prediction at start-up (bit 3 of mfdc, the feature-disable CSR).
2. Runs it on the Arty, the bitstream of veer-arty-bench's bench/build_arty.tcl already loaded (--program loads
   <dir>/top_arty_el2.bit first): OpenOCD (<el2>/bench/openocd-arty-a7-100-el2.cfg) halts the hart, loads the ELF
   into the ICCM and the DCCM through the debug module's abstract commands over the board's USB-JTAG and verifies
   it, then resets the hart through the debug module (ndmreset): EL2 starts the firmware at its reset vector, the
   ICCM's base. The UART is recorded until its output decodes in full, --idle seconds without output, or --timeout.
3. Decodes the UART output with lean-benchmark's lean_benchmark.py, which writes its pickle in this folder, and prints
   format_results.py's table of the rv32-el2-arty runs.

The board is shared: run this under the board lock, e.g. flock ~/repos/.arty-board.lock python3 el2_benchmark.py ...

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
TARGET = 'rv32-el2-arty'
ELF = cb.ELF
PSETS = cb.PSETS


def read_version(bitdir):
    """the settings of a bitstream, from its top_arty_el2.version"""
    out = {}
    with open(os.path.join(bitdir, 'top_arty_el2.version')) as f:
        for line in f:
            k, _, v = line.strip().partition(' ')
            out[k] = v
    return out


def load_and_start(a, elf, started):
    """One OpenOCD session: halt the hart, load elf and verify it, print a mark, then reset the hart through the debug
    module: EL2 starts at its reset vector, the ICCM's base, where the firmware's _start is. started() is called
    at the mark (as cerise_benchmark.load_and_start), to drop what the earlier firmware wrote and start recording.
    Returns OpenOCD's (status, output)."""
    cfg = os.path.join(a.el2, 'bench', 'openocd-arty-a7-100-el2.cfg')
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
    ap.add_argument('--el2', default=os.environ.get('EL2_ARTY', os.path.join(ROOT, '..', '..', 'veer-arty-bench')),
                    help='the veer-arty-bench clone (default $EL2_ARTY, or ../../veer-arty-bench)')
    ap.add_argument('--bitstream', help='the bitstream folder, <el2>/build/arty/<name> (its clock and memories)')
    ap.add_argument('--program', action='store_true', help='load <bitstream>/top_arty_el2.bit into the FPGA first')
    ap.add_argument('--logs', default=os.path.join(ROOT, 'build', TARGET, 'logs'),
                    help=f'where the build and UART logs go (default build/{TARGET}/logs)')
    ap.add_argument('--uart', help="the board's UART (default: found by its USB identity)")
    ap.add_argument('--idle', type=float, default=600,
                    help='give up after this many seconds without output (default 600)')
    ap.add_argument('--uart-log', help='decode and report this UART log: no build, no run')
    ap.add_argument('--no-build', action='store_true', help='run the firmware already built')
    ap.add_argument('--no-run', action='store_true', help='build only')
    ap.add_argument('--mfdc-set', type=lambda v: int(v, 0),
                    help="set these bits of EL2's mfdc (CSR 0x7f9) at start-up: 8 disables branch prediction")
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
        if (int(ver.get('iccm_kib', 0)), int(ver.get('dccm_kib', 0))) != (128, 256):
            sys.exit(f'the bitstream has an ICCM of {ver.get("iccm_kib")} KiB and a DCCM of {ver.get("dccm_kib")} KiB: '
                     f'target/{TARGET}/link.ld is linked for 128 and 256')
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
                          f'QUICK={int(a.quick)}', '-DRAW_COM=1', f'-DEL2_CLK_HZ={ver["clk_hz"]}',
                          *([f'-DEL2_MFDC_SET={a.mfdc_set:#x}'] if a.mfdc_set is not None else [])], blog, ROOT)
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
            bit = os.path.join(a.bitstream, 'top_arty_el2.bit')
            cfg = os.path.join(os.environ.get('CERISE', os.path.join(ROOT, '..', 'cerise')), 'fpga', 'arty',
                               'openocd.cfg')
            cb.run(['openocd', '-c', 'set CERISE_RAW 1', '-f', cfg, '-c', f'init; pld load 0 {bit}; shutdown'])
        # cerise_benchmark's board run, with this loader. Its misa check (OpenOCD prints misa) wants a core without
        # CHERI, as EL2 is: no Y (bit 24)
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
