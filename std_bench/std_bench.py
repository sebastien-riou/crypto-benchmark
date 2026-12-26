#!/usr/bin/env python3
"""CoreMark, Dhrystone 2.1 and pqcmark on every core of the Arty benchmarks, built by GCC: build, run on the board,
report.

    python3 std_bench/std_bench.py <target> {coremark,dhrystone,pqcmark} --bitstream <dir> [--program] [--gcc <gcc>]
    python3 std_bench/std_bench.py <target> {coremark,dhrystone,pqcmark} --uart-log <log>   (decode a log only)

pqcmark (PQC, SHA-2 and AES; one timed iteration, cold caches before every timed call) is built from its checkout
(PQCMARK_SRC) with the implementation of --impl (default ref): its core/, api/ and impl/<impl>/, and the port
std_bench/port/pqc_portme.c. None of these systems has a cache; the cores with dynamic branch prediction (VeeR EL2,
VexiiRiscv, Hazard3) run pqcmark's scrub before every timed call (cold: scrub 8192), the others nothing (cold: none).

The standard benchmarks of the cerise repository's comparison of cores (its docs/performance/), with the settings of
Cerise's own ports (cerise sw/coremark, sw/dhrystone, tools/bench_c.py), for the cores Cerise is compared with and
for Cerise itself built by the same compiler:

  target      core and system                                       compiler, -march / -mcpu
  cerise-gcc  Cerise built without CHERI, its reference SoC         riscv-none-elf-gcc, rv32imc_zicsr_zba_zbb_zbkb
              (std_bench/cerise-gcc/: start-up, linker script, UART)
  ibex        Ibex in the Ibex demo system (ibex-arty-bench)       riscv-none-elf-gcc, as target/rv32-ibex-arty
  el2         VeeR EL2 in veer-arty-bench                           riscv-none-elf-gcc, as target/rv32-el2-arty
  m3          the Cortex-M3 in m3-arty-bench                        arm-none-eabi-gcc, -mcpu=cortex-m3 -mthumb
  vexii       VexiiRiscv in rv-arty-bench (std_bench/rvb/)          riscv-none-elf-gcc, rv32imc_..._zbkb (--march
                                                                    for a configuration without RVC)
  hazard3     Hazard3 in rv-arty-bench (std_bench/rvb/)             riscv-none-elf-gcc, rv32imac_..._zbkb

Each target but cerise-gcc, vexii and hazard3 takes its start-up code, UART and cycle counter from crypto-benchmark's
target/<t>/ (startup.s, hal.c), and its linker script without the /DISCARD/ of the C library (these benchmarks use
newlib-nano's printf and string functions). The port is std_bench/port/: CoreMark's core_portme.[ch], Dhrystone's dhry_port.c and
newlib's system calls, the same for every target.

1. Builds the benchmark, unmodified: CoreMark (github.com/eembc/coremark at 1f483d5) with ITERATIONS=--iter (2000)
   and Dhrystone 2.1 (netlib.org/benchmark/dhry-c) for --runs runs (1,000,000), both at -O2 (--opt) with -g,
   newlib-nano (--specs=nano.specs, -u _printf_float), the clock of the bitstream as their timer's rate (BENCH_HZ,
   Dhrystone's HZ), and the flags of --cflag: build/std_bench/<target>-gcc<version>/<bench>.elf, its map, and
   size.txt. GCC 15 recognizes CoreMark's bit-by-bit CRC (crcu8) at -O2 and computes it from a table
   (-foptimize-crc); --cflag -fno-optimize-crc keeps the loop, as GCC 13 and clang compile it. --march builds a
   RISC-V target for another ISA, e.g. the RISC-V cores' common rv32imc_zicsr_zba_zbb: the same benchmark code on
   each. --bench-cc compiles the benchmark's own files with another compiler (e.g. Arm's clang for the M3, with
   --bench-cc-flag=--target=thumbv7m-none-eabi ...), linked by GCC with its C library.
2. Runs it on the Arty with the loader of the target's harness (cerise_benchmark.py, ibex_benchmark.py,
   el2_benchmark.py, m3_benchmark.py; rv-arty-bench's tools/rvb_load.py through m3_benchmark.py), the bitstream in --bitstream already loaded (--program loads it first), and
   records the UART until the benchmark's last line, --idle seconds without output, or --timeout.
3. Decodes the UART output and appends one JSON record to --results (build/std_bench/results.jsonl): CoreMark's
   ticks (cycles) and validation, or Dhrystone's cycles (dhry_port.c prints them) and final values, and the per-MHz
   figure, which does not depend on the clock.

The board is shared: run this under the board lock, e.g. flock ~/repos/.arty-board.lock python3 std_bench/...

Environment: the compiler in PATH, or --gcc; COREMARK_SRC and DHRY_SRC, the benchmarks' sources (default
../bench-src/coremark and ../bench-src/dhrystone beside this checkout); PQCMARK_SRC, pqcmark (default ../pqcmark); CERISE, IBEX_ARTY, EL2_ARTY, M3_ARTY, the
checkouts the loaders take their OpenOCD configurations and the M3's loader from; RV_ARTY, rv-arty-bench (default
../rv-arty-bench beside this checkout).
"""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, 'std_bench')
sys.path.insert(0, ROOT)
import cerise_benchmark as cb  # noqa: E402

RV = ['-mabi=ilp32']
TARGETS = {
    'cerise-gcc': dict(gcc='riscv-none-elf-gcc', arch=['-march=rv32imc_zicsr_zba_zbb_zbkb', *RV],
                       dir=os.path.join(HERE, 'cerise-gcc'), startup='startup.S', bit='cerise_arty',
                       name='Cerise without CHERI'),
    'ibex': dict(gcc='riscv-none-elf-gcc', arch=['-march=rv32imc_zicsr_zifencei_zba_zbb_zbs_zbkb', *RV],
                 dir=os.path.join(ROOT, 'target', 'rv32-ibex-arty'), startup='startup.s', bit='top_artya7',
                 name='Ibex'),
    'el2': dict(gcc='riscv-none-elf-gcc', arch=['-march=rv32imc_zicsr_zifencei_zba_zbb_zbs', *RV],
                dir=os.path.join(ROOT, 'target', 'rv32-el2-arty'), startup='startup.s', bit='top_arty_el2',
                name='VeeR EL2', scrub=8192),
    'm3': dict(gcc='arm-none-eabi-gcc', arch=['-mcpu=cortex-m3', '-mthumb'],
               dir=os.path.join(ROOT, 'target', 'cortex-m3-arty'), startup='startup.s', bit='m3_arty',
               name='Cortex-M3'),
    'vexii': dict(gcc='riscv-none-elf-gcc', arch=['-march=rv32imc_zicsr_zifencei_zba_zbb_zbs_zbkb', *RV],
                  dir=os.path.join(HERE, 'rvb'), startup='startup.S', bit='rvb_arty', name='VexiiRiscv',
                  scrub=8192),
    # pqcmark only: Cerise's own toolchain (CERISE_LLVM: clang, lld and the Cerise run time with picolibc), as the
    # cerise repository ships it; with CHERI (pure capability) and without
    'cerise-cheri': dict(llvm='cerise-sysroot', arch=['-march=rv32imc_zilsd_zba_zbb_zbkb_zkne_zknd_zknh_zcheripurecap',
                                                      '-mabi=il32pc64'],
                         dir=os.path.join(ROOT, 'target', 'rv32y-cerise'), bit='cerise_arty', name='Cerise with CHERI',
                         cheri=True),
    'cerise-llvm': dict(llvm='cerise-sysroot-nocheri', arch=['-march=rv32imc_zilsd_zba_zbb_zbkb_zkne_zknd_zknh',
                                                             '-mabi=ilp32'],
                        dir=os.path.join(ROOT, 'target', 'rv32y-cerise'), bit='cerise_arty',
                        name='Cerise without CHERI'),
    'hazard3': dict(gcc='riscv-none-elf-gcc', arch=['-march=rv32imac_zicsr_zifencei_zba_zbb_zbs_zbkb', *RV],
                    dir=os.path.join(HERE, 'rvb'), startup='startup.S', bit='rvb_arty', name='Hazard3',
                    scrub=8192),
}
# the targets of rv-arty-bench: its UART loader, as the M3's
RVB = ('vexii', 'hazard3')
# the end of each benchmark's output, once complete
DONE = {'coremark': re.compile(r'Correct operation validated|Errors detected|ERROR'),
        'dhrystone': re.compile(r'Dhrystones per Second:\s*[\d.]+'),
        'pqcmark': re.compile(r'PQCMark \S+ : [^\n]*\n|Errors detected')}
# pqcmark's report: the memories of these systems
PQC_MEMORY = 'code and data in on-chip block RAM, zero wait states'


def read_version(bitdir, base):
    """the settings of a bitstream, from its <base>.version: 'key value' lines"""
    out = {}
    with open(os.path.join(bitdir, base + '.version')) as f:
        for line in f:
            k, _, v = line.strip().partition(' ')
            out[k] = v
    return out


def link_script(t, out):
    """the target's linker script; crypto-benchmark's discard the C library (/DISCARD/ { libc.a ( * ) ... }),
    which these benchmarks need: that block is left out"""
    with open(os.path.join(t['dir'], 'link.ld')) as f:
        s = f.read()
    s, n = re.subn(r'\n\s*/DISCARD/\s*:\s*\{[^}]*\}', '', s)
    path = os.path.join(out, 'link.ld')
    with open(path, 'w') as f:
        f.write(s)
    return path


def pqcmark_parts(a, t, port, arch, pqc_cc, tag, hz):
    """pqcmark's sources, flags, libraries and build name, from its checkout (PQCMARK_SRC) and impl/<impl>"""
    src = os.path.abspath(os.environ.get('PQCMARK_SRC', os.path.join(ROOT, '..', 'pqcmark')))
    v = subprocess.run(['make', '-s', '-C', src, f'IMPL={a.impl}', *a.impl_var, 'impl-vars'], capture_output=True,
                       text=True, check=True).stdout
    mk = dict(line.split('=', 1) for line in v.splitlines() if '=' in line)
    rel = lambda f: f if os.path.isabs(f) else os.path.join(src, f)  # noqa: E731
    bench = [rel(f) for f in (mk['CORE_SRC'] + ' ' + mk['IMPL_SRC']).split()] + [os.path.join(port, 'pqc_portme.c')]
    if a.bench_cc:
        vv = subprocess.run([a.bench_cc.split()[0], '--version'], capture_output=True, text=True).stdout
        pqc_cc = vv.splitlines()[0] if vv else a.bench_cc.split()[0]
        pqc_flags = ' '.join([f'-O{a.opt}', *a.bench_cc_flag, *a.cflag])
    else:
        pqc_flags = ' '.join([*arch, f'-O{a.opt}', *a.cflag])
    libs = [rel(f) for f in mk.get('IMPL_LIBS', '').split()]
    flags = [f'-I{src}/api', f'-I{src}/core',
             *[i[:2] + rel(i[2:]) if i.startswith('-I') else i for i in mk['IMPL_INC'].split()],
             f'-DPQC_COMPILER="{pqc_cc}"', f'-DPQC_FLAGS="{pqc_flags}"', f'-DPQC_MEMORY="{PQC_MEMORY}"']
    if t.get('scrub'):
        flags.append(f'-DPQC_SCRUB_BYTES={t["scrub"]}')
    pqc_rev = subprocess.run(['git', '-C', src, 'describe', '--always', '--dirty'], capture_output=True,
                             text=True).stdout.strip()
    itag = ''.join('_' + re.sub(r'[^\w.-]', '', os.path.basename(v.split('=', 1)[1])) for v in a.impl_var)
    return bench, flags, libs, f'pqcmark-{pqc_rev}_{a.impl}{itag}_O{a.opt}{tag}_hz{hz}'


def build_llvm(a, t, hz):
    """pqcmark by Cerise's own toolchain (CERISE_LLVM): clang, lld, and the Cerise run time's start-up, linker script
    (128 KiB of code RAM, 256 KiB of data RAM, a 128 KiB stack: its --defsym before -T, as cerise-memory.ld says)
    and picolibc; the target's hal.c. (path, version, command)"""
    if a.bench != 'pqcmark':
        sys.exit(f'{a.target}: pqcmark only')
    llvm = os.environ.get('CERISE_LLVM') or sys.exit('CERISE_LLVM: the Cerise toolchain')
    cc = os.path.join(llvm, 'bin', 'clang')
    v = subprocess.run([cc, '--version'], capture_output=True, text=True, check=True).stdout.splitlines()[0]
    version = re.search(r'version (\S+)', v).group(1)
    sysroot = os.path.join(llvm, t['llvm'])
    out = os.path.join(ROOT, 'build', 'std_bench', f'{a.target}-clang{version}')
    os.makedirs(os.path.join(out, 'ld'), exist_ok=True)
    with open(os.path.join(sysroot, 'lib', 'cerise-memory.ld')) as f:
        mem = f.read()
    for org, size in (('0x00000000', '128K'), ('0x20000000', '256K')):
        o = f'ORIGIN = {org}, LENGTH = 64K'
        assert o in mem, o
        mem = mem.replace(o, f'ORIGIN = {org}, LENGTH = {size}')
    with open(os.path.join(out, 'ld', 'cerise-memory.ld'), 'w') as f:
        f.write(mem)
    port = os.path.join(HERE, 'port')
    arch = [*t['arch'], '-mno-relax', '-mtune=cerise', '-mjal-calls']
    tag = ''.join('_' + re.sub(r'[^\w.-]', '', f.lstrip('-')) for f in a.cflag)
    bench, flags, libs, name = pqcmark_parts(a, t, port, arch, v, tag, hz)
    elf = os.path.join(out, name + '.elf')
    cmd = [cc, '--target=riscv32-unknown-elf', f'--sysroot={sysroot}', *arch, f'-O{a.opt}', *a.cflag, '-g',
           '-ffunction-sections', '-fdata-sections', f'-I{port}', f'-DBENCH_HZ={hz}u', f'-DBENCH_TARGET="{t["name"]}"',
           '-DPQC_CERISE_RUNTIME', *flags, '-nostdlib', '-fuse-ld=lld', f'-L{out}/ld', f'-L{sysroot}/lib',
           '-Wl,--defsym=__stack_size=131072', '-Wl,-T,cerise.ld', '-Wl,--gc-sections', f'-Wl,-Map={elf[:-4]}.map',
           '-o', elf, *bench, os.path.join(t['dir'], 'hal.c'), *libs,
           '-Wl,--start-group', '-lc', '-lcerise', '-lclang_rt.builtins', '-Wl,--end-group']
    print('+ ' + ' '.join(cmd), flush=True)
    subprocess.run(cmd, check=True)
    with open(elf[:-4] + '.size.txt', 'w') as f:
        subprocess.run([os.path.join(llvm, 'bin', 'llvm-size'), elf], stdout=f, check=True)
    return elf, f'clang {version}', cmd


def build(a, t, hz):
    """the benchmark's ELF: (path, compiler version)"""
    if t.get('llvm'):
        return build_llvm(a, t, hz)
    gcc = a.gcc or t['gcc']
    version = subprocess.run([gcc, '-dumpfullversion'], capture_output=True, text=True, check=True).stdout.strip()
    out = os.path.join(ROOT, 'build', 'std_bench', f'{a.target}-gcc{version}')
    os.makedirs(out, exist_ok=True)
    port = os.path.join(HERE, 'port')
    arch = [f'-march={a.march}', *t['arch'][1:]] if a.march else t['arch']
    common = [*arch, f'-O{a.opt}', *a.cflag, '-g', f'-I{port}', f'-DBENCH_HZ={hz}u',
              f'-DBENCH_TARGET="{t["name"]}"']
    tag = ''.join('_' + re.sub(r'[^\w.-]', '', f.lstrip('-')) for f in a.cflag) + (f'_{a.march}' if a.march else '')
    if a.bench_cc:
        v = subprocess.run([a.bench_cc.split()[0], '--version'], capture_output=True, text=True).stdout
        m = re.search(r'version (\S+)', v)
        tag += '_' + re.sub(r'[^\w.-]', '', os.path.basename(a.bench_cc.split()[0])) + (m.group(1) if m else '') + \
            ''.join('_' + re.sub(r'[^\w.-]', '', f.lstrip('-'))[:40] for f in a.bench_cc_flag
                    if not f.startswith(('--sysroot', '--target')))
    libs = []  # pqcmark: an implementation's prebuilt libraries (impl/fable)
    ld = ['-T', link_script(t, out), '-nostartfiles', '--specs=nano.specs', '-Wl,--gc-sections']
    if a.bench != 'pqcmark':  # pqcmark prints without printf
        ld += ['-u', '_printf_float']
    sys_c = [os.path.join(t['dir'], t['startup']), os.path.join(t['dir'], 'hal.c'), os.path.join(port, 'syscalls.c')]
    if a.bench == 'coremark':
        src = os.environ.get('COREMARK_SRC', os.path.join(ROOT, '..', 'bench-src', 'coremark'))
        bench = [os.path.join(src, f) for f in ('core_list_join.c', 'core_main.c', 'core_matrix.c', 'core_state.c',
                                                'core_util.c')] + [os.path.join(port, 'core_portme.c')]
        flags = [f'-I{src}', f'-DITERATIONS={a.iter}', f'-DFLAGS_STR="-O{a.opt}"']
        name = f'coremark_O{a.opt}{tag}_i{a.iter}_hz{hz}'
    elif a.bench == 'pqcmark':
        bench, flags, libs, name = pqcmark_parts(a, t, port, arch, f'GCC {version}', tag, hz)
    else:
        src = os.environ.get('DHRY_SRC', os.path.join(ROOT, '..', 'bench-src', 'dhrystone'))
        bench = [os.path.join(src, 'dhry_1.c'), os.path.join(src, 'dhry_2.c'), os.path.join(port, 'dhry_port.c')]
        flags = ['-std=gnu89', f'-I{src}', f'-DHZ={hz}', f'-DDHRY_RUNS={a.runs}', '-Wno-implicit-int',
                 '-Wno-implicit-function-declaration', '-Wno-return-type']
        name = f'dhrystone_O{a.opt}{tag}_r{a.runs}_hz{hz}'
    elf = os.path.join(out, name + '.elf')
    # the target's files with the compiler's default C standard (Dhrystone's K&R C wants -std=gnu89)
    sys_o = []
    for s in sys_c:
        o = os.path.join(out, os.path.basename(s) + f'-{name}.o')
        cb.run([gcc, *common, '-c', '-o', o, s])
        sys_o.append(o)
    if a.bench_cc:
        # the benchmark's files (and its port) by another compiler, with the same -O, -D and -I; GCC links them
        # with the target's files and its C library, which the timed code does not call (but for Dhrystone's
        # strcmp)
        cc = a.bench_cc.split()
        bench_o = []
        for src_c in bench:
            o = os.path.join(out, os.path.basename(src_c) + f'-{name}.o')
            ccmd = [*cc, *a.bench_cc_flag, f'-O{a.opt}', '-g', f'-I{port}', f'-DBENCH_HZ={hz}u',
                    f'-DBENCH_TARGET="{t["name"]}"', *[f for f in flags if f.startswith(('-D', '-I', '-std', '-W'))],
                    '-c', '-o', o, src_c]
            print('+ ' + ' '.join(ccmd), flush=True)
            subprocess.run(ccmd, check=True)
            bench_o.append(o)
        cmd = [gcc, *arch, *ld, f'-Wl,-Map={elf[:-4]}.map', '-o', elf, *bench_o, *sys_o, *libs]
    else:
        cmd = [gcc, *common, *flags, *ld, f'-Wl,-Map={elf[:-4]}.map', '-o', elf, *bench, *sys_o, *libs]
    print('+ ' + ' '.join(cmd), flush=True)
    subprocess.run(cmd, check=True)
    size = gcc[:-3] + 'size'
    with open(elf[:-4] + '.size.txt', 'w') as f:
        subprocess.run([size, elf], stdout=f, check=True)
    return elf, version, cmd


def decode(bench, text, hz):
    """(record fields, error or None) from the UART output"""
    if bench == 'pqcmark':
        text = text.replace('\r', '')
        ops, fams = {}, {}
        for m in re.finditer(r'^(\S.*?)\s+(\d+)\s+(\d+)\s+(-|[\d.]+)\s+(n/a|overflow|\d+)$', text, re.M):
            ops[m.group(1)] = dict(calls=int(m.group(2)), cycles=int(m.group(3)),
                                   cycles_per_byte=None if m.group(4) == '-' else float(m.group(4)),
                                   stack={'n/a': None, 'overflow': 'overflow'}.get(m.group(5)) or int(m.group(5)))
        for m in re.finditer(r'^(\S.*?)\s+(\d+)\s+([\d.]+) %$', text, re.M):
            fams[m.group(1)] = dict(cycles=int(m.group(2)), share=float(m.group(3)))
        it = re.search(r'^Iteration\s+(\d+) cycles', text, re.M)
        line = re.search(r'PQCMark \S+ : ([\d.]+) iterations/s at ([\d.]+) MHz.*', text)
        cold = re.search(r'^Cold caches\s*:\s*(.*)$', text, re.M)
        ovh = re.search(r'^Timer overhead\s*:\s*(\d+)', text, re.M)
        selftest = 'Self-test with official vectors: passed' in text
        valid = 'Correct operation validated.' in text and 'Errors detected' not in text and selftest
        if not (it and len(ops) == 12 and len(fams) == 5):
            return {}, 'pqcmark output incomplete'
        c = int(it.group(1))
        rec = dict(cycles=c, iterations_per_second=hz / c, operations=ops, families=fams, selftest=selftest,
                   validated=valid, cold=cold.group(1) if cold else None,
                   timer_overhead=int(ovh.group(1)) if ovh else None, pqcmark_line=line.group(0) if line else None)
        return rec, None if valid and line else 'pqcmark: not validated'
    if bench == 'coremark':
        ticks = re.search(r'Total ticks\s*:\s*(\d+)', text)
        iters = re.search(r'Iterations\s*:\s*(\d+)', text)
        valid = 'Correct operation validated' in text and 'Errors detected' not in text
        if not (ticks and iters):
            return {}, 'CoreMark output incomplete'
        c, n = int(ticks.group(1)), int(iters.group(1))
        rec = dict(cycles=c, iterations=n, cycles_per_iteration=c / n, coremark_per_mhz=n * 1e6 / c,
                   validated=valid, ten_seconds=c >= 10 * hz,
                   coremark_line=(re.search(r'CoreMark 1\.0 : .*', text) or [None])[0])
        return rec, None if valid else 'CoreMark: not validated'
    cyc = re.search(r'Cycles: (\d+) for (\d+) runs', text)
    dps = re.search(r'Dhrystones per Second:\s*([\d.]+)', text)
    if not (cyc and dps):
        return {}, 'Dhrystone output incomplete'
    c, n = int(cyc.group(1)), int(cyc.group(2))
    # every final value of dhry_1.c's report must equal its "should be", as Cerise's tools/bench_c.py checks them
    lines = text.replace('\r', '').splitlines()
    wrong, checked = [], 0
    for i, line in enumerate(lines):
        m = re.match(r'\s*should be:\s*(.*)$', line)
        if not m or i == 0 or 'implementation-dependent' in m.group(1):
            continue
        want = m.group(1).strip()
        if want == 'Number_Of_Runs + 10':
            want = str(n + 10)
        got = lines[i - 1].split(':', 1)[1].strip() if ':' in lines[i - 1] else None
        checked += 1
        if got != want:
            wrong.append(f'{lines[i - 1].strip()} (should be {want})')
    rec = dict(cycles=c, runs=n, cycles_per_run=c / n, dmips_per_mhz=n * 1e6 / c / 1757, dhrystones_per_second=
               float(dps.group(1)), final_values_checked=checked, final_values_wrong=wrong)
    return rec, None if checked >= 20 and not wrong else 'Dhrystone: a final value is wrong'


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], epilog=__doc__.split('\n', 3)[3],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('target', choices=sorted(TARGETS))
    ap.add_argument('bench', choices=['coremark', 'dhrystone', 'pqcmark'])
    ap.add_argument('--bitstream', help='the bitstream\'s folder: its .bit, and .version for the clock')
    ap.add_argument('--hz', type=int, help='the clock, if not from --bitstream')
    ap.add_argument('--program', action='store_true', help='load the bitstream into the FPGA first')
    ap.add_argument('--gcc', help='the compiler (default: riscv-none-elf-gcc or arm-none-eabi-gcc in PATH)')
    ap.add_argument('--opt', default='2', help='the optimisation level (default 2)')
    ap.add_argument('--march', help='a RISC-V target\'s -march in place of its own, e.g. the cores\' common '
                    'rv32imc_zicsr_zba_zbb')
    ap.add_argument('--cflag', action='append', default=[],
                    help='a compiler flag to add, e.g. -fno-optimize-crc (GCC 15: no table for CoreMark\'s CRC); repeat')
    ap.add_argument('--bench-cc', help='compile the benchmark\'s own files (and its port) with this compiler, '
                    'e.g. a clang; GCC builds the target\'s files and links')
    ap.add_argument('--bench-cc-flag', action='append', default=[],
                    help='a flag for --bench-cc, e.g. --target=thumbv7m-none-eabi; repeat')
    ap.add_argument('--iter', type=int, default=2000, help='CoreMark iterations (default 2000)')
    ap.add_argument('--runs', type=int, default=1000000, help='Dhrystone runs (default 1,000,000)')
    ap.add_argument('--impl', default='ref', help="pqcmark's implementation, impl/<impl> (default ref)")
    ap.add_argument('--impl-var', action='append', default=[],
                    help="a variable for pqcmark's impl/<impl>/impl.mk, e.g. FABLE_LIB=<dir> FABLE_SYM=zkn; repeat")
    ap.add_argument('--no-run', action='store_true', help='build only')
    ap.add_argument('--uart-log', help='decode this UART log: no build, no run (give --hz or --bitstream)')
    ap.add_argument('--results', default=os.path.join(ROOT, 'build', 'std_bench', 'results.jsonl'))
    ap.add_argument('--uart', help="the board's UART (default: found by its USB identity)")
    ap.add_argument('--idle', type=float, default=120, help='give up after this many seconds without output')
    ap.add_argument('--timeout', type=float, default=600, help='give up after this many seconds (default 600)')
    a = ap.parse_args()
    t = TARGETS[a.target]
    version = read_version(a.bitstream, t['bit']) if a.bitstream else {}
    hz = a.hz or int(version.get('clk_hz', 0))
    if not hz:
        sys.exit('the clock: give --bitstream (its .version has clk_hz) or --hz')
    rec = dict(date=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds'), target=a.target,
               core=t['name'], bench=a.bench, clk_hz=hz, bitstream=version,
               harness=subprocess.run(['git', '-C', ROOT, 'describe', '--always', '--dirty'], capture_output=True,
                                      text=True).stdout.strip())
    if a.uart_log:
        log = a.uart_log
    else:
        elf, gcc_version, cmd = build(a, t, hz)
        rec.update(compiler=gcc_version if t.get('llvm') else f'GCC {gcc_version}', elf=os.path.relpath(elf, ROOT),
                   flags=' '.join(x for x in cmd if x.startswith(('-m', '-O', '-D', '-std', '--specs', '-f'))))
        if a.bench_cc:
            v = subprocess.run([a.bench_cc.split()[0], '--version'], capture_output=True, text=True).stdout
            rec.update(bench_compiler=v.splitlines()[0] if v else a.bench_cc.split()[0],
                       bench_flags=' '.join(x for x in [f'-O{a.opt}', *a.bench_cc_flag] if not x.startswith('--sysroot')),
                       compiler=f'{v.splitlines()[0] if v else a.bench_cc} (the benchmark), GCC {gcc_version} (link)')
        with open(elf[:-4] + '.size.txt') as f:
            text, data, bss = (int(x) for x in f.read().split('\n')[1].split()[:3])
        rec.update(text=text, data=data, bss=bss)
        if a.no_run:
            return
        log = elf[:-4] + '-uart.log'
        a.cerise = os.environ.get('CERISE', os.path.join(ROOT, '..', '..', 'cerise'))
        a.ibex = os.environ.get('IBEX_ARTY', os.path.join(ROOT, '..', '..', 'ibex-arty-bench'))
        a.el2 = os.environ.get('EL2_ARTY', os.path.join(ROOT, '..', '..', 'veer-arty-bench'))
        a.m3 = os.environ.get('M3_ARTY', os.path.join(ROOT, '..', 'm3-arty-bench'))
        a.rvb = os.environ.get('RV_ARTY', os.path.join(ROOT, '..', 'rv-arty-bench'))
        if a.program:
            bit = os.path.join(a.bitstream, t['bit'] + '.bit')
            if a.target == 'm3':
                cfg = ['-f', os.path.join(a.m3, 'fpga', 'openocd.cfg')]
            elif a.target in RVB:
                cfg = ['-f', os.path.join(a.rvb, 'fpga', 'openocd.cfg')]
            else:
                cfg = ['-c', 'set CERISE_RAW 1', '-f', os.path.join(a.cerise, 'fpga', 'arty', 'openocd.cfg')]
            cb.run(['openocd', *cfg, '-c', f'init; pld load 0 {bit}; shutdown'])

        def decodes():
            with open(log, errors='replace') as f:
                return bool(DONE[a.bench].search(f.read()))
        if a.target == 'm3':
            import m3_benchmark
            err = m3_benchmark.board_run(a, elf, log, decodes)
        elif a.target in RVB:
            import m3_benchmark
            err = m3_benchmark.board_run(a, elf, log, decodes, os.path.join(a.rvb, 'tools'), 'rvb_load')
        else:
            if a.target == 'ibex':
                import ibex_benchmark
                cb.load_and_start = ibex_benchmark.load_and_start
            elif a.target == 'el2':
                import el2_benchmark
                cb.load_and_start = el2_benchmark.load_and_start
            cb.NO_CHERI = not t.get('cheri')  # misa without Y: no core but cerise-cheri has CHERI
            err = cb.board_run(a, elf, log, decodes)
        if err:
            sys.exit(err)
    with open(log, errors='replace') as f:
        text = f.read()
    fields, err = decode(a.bench, text, hz)
    rec.update(fields, uart_log=os.path.relpath(log, ROOT), ok=err is None)
    os.makedirs(os.path.dirname(os.path.abspath(a.results)), exist_ok=True)
    with open(a.results, 'a') as f:
        f.write(json.dumps(rec) + '\n')
    if a.bench == 'coremark' and fields:
        print(f'{t["name"]} CoreMark: {fields["cycles"]:,} cycles for {fields["iterations"]} iterations, '
              f'{fields["coremark_per_mhz"]:.3f} CoreMark/MHz, validated {fields["validated"]}')
    elif a.bench == 'pqcmark' and fields:
        print(f'{t["name"]} pqcmark ({a.impl}): {fields["cycles"]:,} cycles for the iteration, '
              f'{fields["iterations_per_second"]:.3f} iterations/s at {hz / 1e6:.3f} MHz, validated {fields["validated"]}; '
              + ', '.join(f'{k} {v["share"]} %' for k, v in fields['families'].items()))
    elif fields:
        print(f'{t["name"]} Dhrystone: {fields["cycles_per_run"]:.1f} cycles a run, '
              f'{fields["dmips_per_mhz"]:.3f} DMIPS/MHz, {fields["final_values_checked"]} final values, '
              f'wrong: {fields["final_values_wrong"] or "none"}')
    if err:
        sys.exit(err)


if __name__ == '__main__':
    main()
