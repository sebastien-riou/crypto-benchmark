#!/usr/bin/env python3
"""Benchmark on the Arm Cortex-M3 on the Arty A7-100T: build, run, report (the cortex-m3-arty target).

    python3 m3_benchmark.py <algo> <pset> --bitstream <dir> [--lib PQSHIELD] [--goal fast] [--quick]
    python3 m3_benchmark.py <algo> <pset> --uart-log <log>     (decode and report a log only)

The M3 side of the Cerise-vs-M3 benchmark, the counterpart of cerise_benchmark.py --board, whose recording it
follows (as el2_benchmark.py does):

1. Builds the library for cortex-m3-arty (goals.py build: PQMicroLib's cortex-m3 presets, crypto-libraries/
   pqmicrolib.py), then the firmware, with RAW_COM=1 and QUICK=1 for --quick. For the footprint, the STUB firmware is
   built first and build/cortex-m3-arty/sizes.txt lists the sizes (--no-footprint: neither). The firmware reads the
   clock that the DWT's cycle counter counts from the system (target/cortex-m3-arty/hal.c).
2. Runs it on the Arty, the bitstream of m3-arty-bench's fpga/build.tcl already loaded (--program loads
   <dir>/m3_arty.bit first, through the board's USB-JTAG). The Arty has no probe on the M3's debug port: a BREAK on
   the UART holds the core in reset and gives the line to the bitstream's loader, which writes the ELF's segments,
   checks them by CRC-32 and releases the core (m3-arty-bench's tools/m3_load.py). The UART is then recorded until
   its output decodes in full, --idle seconds without output, or --timeout.
3. Decodes the UART output with lean-benchmark's lean_benchmark.py, which writes its pickle in this folder, and prints
   format_results.py's table of the cortex-m3-arty runs.

The board is shared: run this under the board lock, e.g. flock ~/repos/.arty-board.lock python3 m3_benchmark.py ...

Environment: arm-none-eabi-gcc in PATH (the build); PQMICROLIB_SRC, the pqmicrolib-library checkout
(crypto-libraries/pqmicrolib.py); M3_ARTY, the m3-arty-bench clone; PYTHON, the python with the packages of Pipfile
(default: this one).
"""
import argparse
import glob
import os
import shlex
import subprocess
import sys
import threading
import time

import cerise_benchmark as cb

ROOT = os.path.dirname(os.path.abspath(__file__))
TARGET = 'cortex-m3-arty'
ELF = cb.ELF
PSETS = cb.PSETS


def read_version(bitdir):
    """the settings of a bitstream, from its m3_arty.version"""
    out = {}
    with open(os.path.join(bitdir, 'm3_arty.version')) as f:
        for line in f:
            k, _, v = line.strip().partition(' ')
            out[k] = v
    return out


def board_run(a, elf, log, decodes, tools=None, loader='m3_load'):
    """Load elf on the Arty through the bitstream's UART loader and record the UART in log until decodes(log),
    --idle seconds of silence or --timeout (cerise_benchmark.board_run's loop). Returns an error message, or None.
    tools, loader: the folder and module of the loader's host side (default: m3-arty-bench's tools/m3_load.py;
    rv-arty-bench's tools/rvb_load.py has the same load())."""
    try:
        import serial
    except ImportError:
        sys.exit('the board run needs pyserial (the packages of Pipfile: PYTHON)')
    sys.path.insert(0, tools or os.path.join(a.m3, 'tools'))
    m3_load = __import__(loader)
    dev = a.uart or cb.find_uart()
    if not dev:
        sys.exit('no Arty UART found (Digilent FT2232H interface 1): give --uart')
    ser = serial.Serial(dev, 115200, timeout=0.1)
    last = [time.time()]
    stop = threading.Event()

    def record():
        with open(log, 'wb') as f:
            while not stop.is_set():
                d = ser.read(4096)
                if d:
                    f.write(d)
                    f.flush()
                    last[0] = time.time()
    th = threading.Thread(target=record, daemon=True)
    try:
        try:
            # what the core sends after the loader's last answer stays in the port's buffer for record()
            m3_load.load(ser, elf)
        except RuntimeError as e:
            return f'the loader did not take {elf} (bitstream loaded? --program): {e}'
        last[0] = time.time()
        th.start()
        start = time.time()
        checked = 0
        while True:
            time.sleep(0.5)
            now = time.time()
            if a.timeout >= 0 and now - start > a.timeout:
                return f'the run took more than {a.timeout:g} s (--timeout): no results'
            if now - last[0] > a.idle:
                return f'no output for {a.idle:g} s (--idle): the firmware stopped before the end; UART output in {log}'
            # a pause of 2 s: is the output complete? (it then stops: the firmware has exited)
            if now - last[0] > 2 and last[0] != checked and os.path.getsize(log):
                checked = last[0]
                if decodes():
                    print(f'the board ran for {now - start:.0f} s')
                    return None
    finally:
        stop.set()
        if th.ident is not None:
            th.join()
        ser.close()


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
    ap.add_argument('--m3', default=os.environ.get('M3_ARTY', os.path.join(ROOT, '..', 'm3-arty-bench')),
                    help='the m3-arty-bench clone (default $M3_ARTY, or ../m3-arty-bench)')
    ap.add_argument('--bitstream', help='the bitstream folder, <m3>/build/fpga/<name> (its memories)')
    ap.add_argument('--program', action='store_true', help='load <bitstream>/m3_arty.bit into the FPGA first')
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
        ap.error('give --bitstream (its memories are checked against the linker script)')
    python = shlex.split(os.environ.get('PYTHON', '')) or [sys.executable]
    os.makedirs(a.logs, exist_ok=True)
    name = f'{TARGET}-{a.algo}{a.pset}{"-quick" if a.quick else ""}-board'
    log = os.path.abspath(a.uart_log) if a.uart_log else os.path.join(os.path.abspath(a.logs), f'lbmk-uart-{name}.log')

    if not a.uart_log:
        ver = read_version(a.bitstream)
        if (int(ver.get('code_kb', 0)), int(ver.get('sram_kb', 0))) != (128, 256):
            sys.exit(f'the bitstream has {ver.get("code_kb")} KiB of code RAM and {ver.get("sram_kb")} KiB of SRAM: '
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
                          f'QUICK={int(a.quick)}', '-DRAW_COM=1'], blog, ROOT)
            if not a.no_footprint:
                out = os.path.join(ROOT, 'build', TARGET)
                elfs = sorted(os.path.basename(e) for e in glob.glob(os.path.join(out, 'crypto-benchmark-*.elf')))
                with open(os.path.join(out, 'sizes.txt'), 'w') as f:
                    cb.run(['arm-none-eabi-size', *elfs], cwd=out, stdout=f)
        if not os.path.exists(elf):
            sys.exit(f'{elf} is missing: build it first')
        if a.no_run:
            return
        if a.program:
            bit = os.path.join(a.bitstream, 'm3_arty.bit')
            cb.run(['openocd', '-f', os.path.join(a.m3, 'fpga', 'openocd.cfg'), '-c', f'init; pld load 0 {bit}; shutdown'])
        lbmk = [*python, os.path.join(ROOT, '..', 'lean-benchmark', 'lean_benchmark.py'), '--uart-log', log]
        err = board_run(a, elf, log, lambda: subprocess.run(lbmk + ['--write-pickle', '0', '--details', '0'],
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
