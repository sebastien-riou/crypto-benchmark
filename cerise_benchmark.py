#!/usr/bin/env python3
"""Benchmark on Cerise's RTL model or on the Arty: build, run, report (the rv32y-cerise target).

    python3 cerise_benchmark.py <algo> <pset> [--lib FABLE] [--goal fast] [--quick] [--max-cycles N]
    python3 cerise_benchmark.py <algo> <pset> --board [--uart DEV]  (on the Arty instead of the model)
    python3 cerise_benchmark.py <algo> <pset> --uart-log <log>     (decode and report a log only)

1. Builds the library for rv32y-cerise (goals.py build), then the firmware, with RAW_COM=1 (the output goes one way:
   no lean-com handshake) and with QUICK=1 for --quick. For the footprint, the STUB firmware is built first with the
   same options, and build/rv32y-cerise/sizes.txt lists the sizes of the firmware built so far (report-footprint):
   format_results.py reports each library's flash and static RAM as the difference with the STUB
   (--no-footprint: neither).
2. Runs the firmware on the RTL model of a cerise clone (its tools/cerise_sim.py), whose RAMs must be those the
   firmware is linked for: CERISE_CODE_SIZE and CERISE_DATA_SIZE of target/rv32y-cerise.cmake, 128 KiB and 256 KiB
   by default (the benchmark configuration of cerise's PERF-PLAN.md). `make -C <cerise>/sim mem CODE_KB=128
   DATA_KB=256` builds that model in <cerise>/build/sim_mem128k_256k/.
   --board runs it on the Arty instead, whose bitstream must have the same RAMs (in the cerise clone: make arty
   ARTY_CODE_KB=128 ARTY_DATA_KB=256, then make arty-program with the same sizes): OpenOCD loads the ELF over the
   board's USB-JTAG (<cerise>/fpga/arty/openocd.cfg) and starts it, and the board's UART is recorded until its
   output decodes in full (the firmware then stops: it sends nothing more), --idle seconds without output, or
   --timeout.
3. Decodes the UART output with lean-benchmark's lean_benchmark.py, which writes its pickle in this folder, as for a
   board, and prints format_results.py's table of the rv32y-cerise runs (of the QUICK runs with --quick).

The build's output and the UART output are kept in --logs (build-<name>.log, lbmk-uart-<name>.log, <name> being
rv32y-cerise-<algo><pset>[-quick][-board]). --uart-log decodes and reports a log made elsewhere, for instance on the board
(no lean-bsp package for Cerise: such runs are not a round).

--no-cheri: the target rv32-cerise-nocheri, for the core built without CHERI (its model or bitstream). --rv32e: code
for 16 registers on the same core, the target rv32e-cerise (CHERI, il32pc64e), or with --no-cheri rv32e-cerise-nocheri
(ilp32e); the firmware must then pass the cerise clone's tools/check_elf.py --rv32e (no instruction names x16-x31).
--rv64: the target rv64y-cerise, for the core with 64-bit integers and RV32Y capabilities (cerise_core RV64 = 1; the
cerise clone's branch rv64-compiler): its model (<cerise>/build/sim_rv64_mem<code>k_<data>k: make -C <cerise>/sim mem
... MEM_RV64=1) or its bitstream (make arty ARTY_RV64=1 ...), whose misa has MXL 2; the firmware must pass check_elf.py
--rv64.
--opts <k=v,...>: the library's options (GOALS.md, "Tuning a goal"), for its build (goals.py build) and the firmware's
(GOAL_OPTS); the names of the logs then end in -<options>.

Environment: CERISE_LLVM, the Cerise toolchain for the build; without it, for rv32y-cerise and rv32-cerise-nocheri, the
toolchain of Cerise release CERISE_RELEASE, which fetch_cerise downloads into cerise_git_ignore/ and checks against
cerise-<release>.sha256 (it needs PQS_GITLAB_PAT_ARTIFACTS, a GitLab access token with the read_api scope), unpacked
there once; the release has no run time for --rv32e or --rv64, which need CERISE_LLVM (build-runtimes.sh --rv32e,
--rv64). PYTHON, the python with the packages of Pipfile for lean_benchmark.py and format_results.py (default: this
one).
"""
import argparse
import glob
import os
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.abspath(__file__))
# --no-cheri: the core built without CHERI (cerise_core parameter CHERI = 0), the target rv32-cerise-nocheri. Read
# before the arguments are parsed: the defaults of the help name the target.
NO_CHERI = '--no-cheri' in sys.argv[1:]
RV32E = '--rv32e' in sys.argv[1:]
RV64 = '--rv64' in sys.argv[1:]
TARGET = ('rv32e-cerise-nocheri' if RV32E else 'rv32-cerise-nocheri') if NO_CHERI else \
    ('rv32e-cerise' if RV32E else 'rv64y-cerise' if RV64 else 'rv32y-cerise')
CERISE_RELEASE = 'v0.0.6'       # the toolchain without CERISE_LLVM; cerise-<release>.sha256 pins its files
ELF = 'lbmk-test.elf'
PSETS = {'mlkem': ('512', '768', '1024'), 'mldsa': ('44', '65', '87'), 'fndsa': ('512', '1024')}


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


def find_uart():
    """the Arty's USB-UART: interface 1 of the Digilent FT2232H"""
    for t in sorted(glob.glob('/dev/ttyUSB*')):
        try:
            props = subprocess.run(['udevadm', 'info', '-q', 'property', '-n', t], capture_output=True,
                                   text=True).stdout
        except OSError:
            continue
        if 'Digilent' in props and 'ID_USB_INTERFACE_NUM=01' in props:
            return t
    return None


LOADED = 'CERISE-BENCHMARK-LOADED'


def load_and_start(a, elf, started):
    """One OpenOCD session: reset and halt the hart, load elf and verify it, then start it at 0. Coming out of the
    reset of `reset halt`, the hart runs for a moment before the halt request takes effect (Cerise's debug module has
    no resethaltreq): the firmware already in RAM starts again, and its first frames reach the UART. So OpenOCD prints
    a mark once the firmware is loaded and waits a second before starting it; started() is called at the mark, once
    those frames have had time to arrive, to drop them and start recording. Returns OpenOCD's (status, output). (A
    second session would not do: its init lets a halted hart run.)"""
    cfg = os.path.join(a.cerise, 'fpga', 'arty', 'openocd.cfg')
    ocd = ['openocd', '-c', 'set CERISE_RAW 0', '-c', 'tcl_port disabled', '-f', cfg]
    for c in ('init', 'reset halt', f'load_image {elf}', f'verify_image {elf}', f'echo {LOADED}', 'sleep 1000',
              'resume 0', 'shutdown'):
        ocd += ['-c', c]
    print('+ ' + ' '.join(shlex.quote(x) for x in ocd), flush=True)
    p = subprocess.Popen(ocd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    out = []
    try:
        for line in p.stdout:
            out.append(line)
            if line.strip() == LOADED:
                time.sleep(0.3)     # the UART drains what the earlier firmware wrote (its FIFO, then USB)
                started()
        rc = p.wait(timeout=600)
    finally:
        if p.poll() is None:
            p.kill()
    return rc, ''.join(out)


def board_run(a, elf, log, decodes):
    """Load elf on the Arty and record its UART in log until decodes(log), --idle seconds of silence or --timeout.
    Returns an error message, or None."""
    try:
        import serial
    except ImportError:
        sys.exit('--board needs pyserial (the packages of Pipfile: PYTHON)')
    dev = a.uart or find_uart()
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

    def started():
        ser.reset_input_buffer()
        last[0] = time.time()
        th.start()
    try:
        rc, out = load_and_start(a, elf, started)
        if rc != 0 or 'verified' not in out or not th.is_alive():
            return f'OpenOCD could not load {elf} (bitstream loaded? make arty-program):\n{out[-800:]}'
        m = re.search(r'misa=0x([0-9a-fA-F]+)', out)
        if m and (int(m.group(1), 16) >> 62 == 2) != RV64:
            return (f'the bitstream on the board is the core with {32 if RV64 else 64}-bit integers '
                    f'(misa 0x{m.group(1)}){": drop --rv64" if not RV64 else ": load that of ARTY_RV64=1"}')
        if m and bool(int(m.group(1), 16) & (1 << 24)) == NO_CHERI:
            return (f'the bitstream on the board is the core {"with" if NO_CHERI else "without"} CHERI '
                    f'(misa 0x{m.group(1)}){": drop --no-cheri" if NO_CHERI else ": give --no-cheri"}')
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


def release_toolchain():
    """The toolchain of release CERISE_RELEASE: fetched and checked by fetch_cerise, unpacked once."""
    d = os.path.join(ROOT, 'cerise_git_ignore', CERISE_RELEASE)
    tc = os.path.join(d, 'cerise-toolchain')
    if not os.path.exists(os.path.join(tc, 'VERSION')):
        if run([os.path.join(ROOT, 'fetch_cerise'), CERISE_RELEASE, '--dir', d,
                '--sums', os.path.join(ROOT, f'cerise-{CERISE_RELEASE}.sha256')], check=False).returncode:
            sys.exit(f'no toolchain: set CERISE_LLVM, or fix what stopped fetch_cerise (above)')
        tmp = os.path.join(d, 'unpacking')
        if os.path.exists(tmp):
            shutil.rmtree(tmp)
        os.makedirs(tmp)
        run(['tar', '-xf', os.path.join(d, f'cerise-toolchain-{CERISE_RELEASE}-linux-x86_64.tar.xz'), '-C', tmp])
        os.replace(os.path.join(tmp, 'cerise-toolchain'), tc)
        os.rmdir(tmp)
    return tc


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
    ap.add_argument('--no-cheri', action='store_true',
                    help='the core built without CHERI: target rv32-cerise-nocheri, the model or bitstream with CHERI = 0')
    ap.add_argument('--rv32e', action='store_true',
                    help='code for 16 registers, target rv32e-cerise (with --no-cheri: rv32e-cerise-nocheri)')
    ap.add_argument('--rv64', action='store_true',
                    help='the core with 64-bit integers (RV64-32Y), target rv64y-cerise')
    ap.add_argument('--opts', default='', help="the library's options, <k=v>[,<k=v>...] (goals.py build, GOAL_OPTS)")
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
                    help=f'where the build and UART logs go (default build/{TARGET}/logs)')
    ap.add_argument('--board', action='store_true',
                    help='run on the Arty (bitstream with the same RAMs loaded) instead of the RTL model')
    ap.add_argument('--uart', help="--board: the board's UART (default: found by its USB identity)")
    ap.add_argument('--idle', type=float, default=600,
                    help='--board: give up after this many seconds without output (default 600)')
    ap.add_argument('--uart-log', help='decode and report this UART log: no build, no run')
    ap.add_argument('--no-build', action='store_true', help='run the firmware already built')
    ap.add_argument('--no-footprint', action='store_true',
                    help='do not build the STUB firmware for the footprint, nor list the sizes')
    ap.add_argument('--format', default='csv', choices=('csv', 'latex', 'none'),
                    help="format_results.py's output (default csv; none: no table)")
    a = ap.parse_args()
    if a.opts and not re.fullmatch(r'[a-z][a-z0-9_]*=[A-Za-z0-9_.+=:/@-]*(,[a-z][a-z0-9_]*=[A-Za-z0-9_.+=:/@-]*)*',
                                   a.opts):
        ap.error(f'--opts {a.opts} is not <key>=<value>[,<key>=<value>...]')
    if a.rv64 and (a.no_cheri or a.rv32e):
        ap.error('--rv64 goes with neither --no-cheri nor --rv32e')
    if a.pset not in PSETS[a.algo]:
        ap.error(f'{a.algo} has the parameter sets {", ".join(PSETS[a.algo])}')
    python = shlex.split(os.environ.get('PYTHON', '')) or [sys.executable]
    os.makedirs(a.logs, exist_ok=True)
    opts_tag = '-' + re.sub(r'[^A-Za-z0-9_.+-]+', '_', a.opts) if a.opts else ''
    name = f'{TARGET}-{a.algo}{a.pset}{opts_tag}{"-quick" if a.quick else ""}{"-board" if a.board else ""}'
    log = os.path.abspath(a.uart_log) if a.uart_log else os.path.join(os.path.abspath(a.logs), f'lbmk-uart-{name}.log')

    if not a.uart_log:
        elf = os.path.join(ROOT, 'build', TARGET, a.algo, a.pset, ELF)
        if not a.no_build:
            if not os.environ.get('CERISE_LLVM'):
                if TARGET not in ('rv32y-cerise', 'rv32-cerise-nocheri'):
                    sys.exit(f'{TARGET}: set CERISE_LLVM to a toolchain with its run time (build-runtimes.sh '
                             f'{"--rv64" if RV64 else "--rv32e"}): release {CERISE_RELEASE} has none')
                os.environ['CERISE_LLVM'] = release_toolchain()
                print(f"CERISE_LLVM={os.environ['CERISE_LLVM']}: the toolchain of Cerise {CERISE_RELEASE}", flush=True)
            blog = os.path.join(os.path.abspath(a.logs), f'build-{name}.log')
            if os.path.exists(blog):
                os.remove(blog)
            if a.lib != 'STUB':
                build([*python, 'goals.py', 'build', a.lib, TARGET, a.algo, a.pset, a.goal, *([a.opts] if a.opts else [])],
                      blog, ROOT)
            build([*python, 'link_ext.py'], blog, ROOT)
            # the STUB first: both builds write the firmware of this algorithm and parameter set
            for lib in (['STUB'] if a.lib != 'STUB' and not a.no_footprint else []) + [a.lib]:
                build(['./buildit', f'on/{TARGET}', a.algo, a.pset, lib, 'minSizeRel', f'GOAL={a.goal}',
                       *([f'GOAL_OPTS={a.opts}'] if a.opts and lib != 'STUB' else []),
                       f'QUICK={int(a.quick)}', '-DRAW_COM=1'], blog, ROOT)
            if not a.no_footprint:
                # report-footprint's list, with the toolchain's llvm-size (the same figures as GNU size)
                out = os.path.join(ROOT, 'build', TARGET)
                elfs = sorted(os.path.basename(e) for e in glob.glob(os.path.join(out, 'crypto-benchmark-*.elf')))
                with open(os.path.join(out, 'sizes.txt'), 'w') as f:
                    run([os.path.join(os.environ['CERISE_LLVM'], 'bin', 'llvm-size'), *elfs], cwd=out, stdout=f)
        if not os.path.exists(elf):
            sys.exit(f'{elf} is missing: build it first')
        if RV64:
            run([sys.executable, os.path.join(a.cerise, 'tools', 'check_elf.py'), elf, '--rv64',
                 '--code-size', a.code_size, '--data-size', a.data_size])
        if RV32E:
            # 16 registers: the whole firmware (library, harness, run time) names x0-x15 only
            run([sys.executable, os.path.join(a.cerise, 'tools', 'check_elf.py'), elf, *(['--no-cheri'] if NO_CHERI else []),
                 '--rv32e', '--code-size', a.code_size, '--data-size', a.data_size])
    if a.board and not a.uart_log:
        lbmk = [*python, os.path.join(ROOT, '..', 'lean-benchmark', 'lean_benchmark.py'), '--uart-log', log]
        err = board_run(a, elf, log, lambda: subprocess.run(lbmk + ['--write-pickle', '0', '--details', '0'],
                                                             cwd=ROOT, stdout=subprocess.DEVNULL,
                                                             stderr=subprocess.DEVNULL).returncode == 0)
        if err:
            sys.exit(err)
    elif not a.uart_log:
        code_kb = a.code_size.rstrip('Kk')
        data_kb = a.data_size.rstrip('Kk')
        model = a.model or os.path.join(a.cerise, 'build', f'sim{"_nocheri" if NO_CHERI else ""}{"_rv64" if RV64 else ""}'
                                        f'_mem{code_kb}k_{data_kb}k',
                                        'Vtb_top')
        if not os.path.exists(model):
            sys.exit(f'{model} is missing: make -C {a.cerise}/sim mem CODE_KB={code_kb} DATA_KB={data_kb}'
                     f'{" MEM_CHERI=0" if NO_CHERI else ""}{" MEM_RV64=1" if RV64 else ""}')
        sim = [*python, os.path.join(a.cerise, 'tools', 'cerise_sim.py'), elf, '--model', model,
               '--code-size', a.code_size, '--data-size', a.data_size, '--max-cycles', a.max_cycles,
               *(['--no-cheri'] if NO_CHERI else []), *(['--rv64'] if RV64 else [])]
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
