"""A benchmark run as a round, the form the folders of results/ have (benchmark.py --out DIR, BENCHMARKING.md "Long runs
and publishing a round"):
 - collect(): the run's result files and the firmware ELFs their footprint is measured on go to DIR/data (sizes.txt
   included, over all of them), its versions to DIR/versions.txt;
 - build(): from DIR/data alone, per hardware platform and core set:
   - one table per algorithm over all the libraries: DIR/<algo>.csv, as format_results.py prints it;
   - for ML-DSA and ML-KEM, one figure per parameter set: DIR/<algo><pset>.svg (plot_results.py);
   - DIR/tables.md: for each parameter set its heading, its figure and its table, as a round's README shows them.
   With several platforms or core sets in DIR/data, the names start with <platform>-<core set>-, or <platform>- when
   the platform's name already ends with its core set (mpfs-disco-kit-rv64gc).
DIR/data has a .gitignore of its own that ignores all of it: a round's folder commits the tables, the figures,
tables.md and versions.txt. benchmark.py --out DIR --tables-only runs build() alone.
"""

import glob
import json
import os
import pickle
import runpy
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'lean-benchmark'))  # format_results.py imports lean_benchmark
import cores as cores_module  # noqa: E402
import plot_results  # noqa: E402

ROUND_FILE = 'round.json'  # in DIR/data: what build() needs that the result files do not say


def info_of(path):
    with open(path, 'rb') as f:
        info = pickle.load(f)['info']
    return dict(zip(info[0::2], info[1::2]))


def collect(out_dir, runs, chips, versions):
    """runs: one dict per run, {'result': its result file, 'elfs': [the library's and the STUB's ELF files, as
    build/<core set>/<file>.elf]}, paths relative to the current directory (crypto-benchmark's root). chips: the chip
    of each hardware platform, {platform name as the results carry it: name}, for the figures' titles. versions: the
    text of DIR/versions.txt. DIR/data is emptied first: it holds this run's files only."""
    data = os.path.join(out_dir, 'data')
    shutil.rmtree(data, ignore_errors=True)
    os.makedirs(data)
    with open(os.path.join(data, '.gitignore'), 'w') as f:
        f.write('# benchmark.py --out: the run\'s own files, not committed (round_outputs.py)\n*\n')
    for run in runs:
        shutil.copy2(run['result'], data)
        for elf in run['elfs']:
            os.makedirs(os.path.join(data, os.path.dirname(elf)), exist_ok=True)
            shutil.copy2(elf, os.path.join(data, elf))
    # the footprint of every library of the run, against its STUB build (format_results.py, report_footprint.py)
    for folder in sorted(glob.glob(os.path.join(data, 'build', '*'))):
        elfs = sorted(os.path.relpath(e, data) for e in glob.glob(os.path.join(folder, '*.elf')))
        sizes = subprocess.run(['size', *elfs], cwd=data, capture_output=True, text=True, check=True).stdout
        with open(os.path.join(folder, 'sizes.txt'), 'w') as f:
            print(sizes, file=f)
    with open(os.path.join(data, ROUND_FILE), 'w') as f:
        json.dump({'chips': chips}, f, indent=1, sort_keys=True)
        f.write('\n')
    with open(os.path.join(out_dir, 'versions.txt'), 'w') as f:
        f.write(versions)


def cpu_title(core_set):
    """'cortex-m33' -> 'Cortex-M33', '2xcortex-m33' -> '2x Cortex-M33', 'rv32imcb' -> 'RV32IMCB'"""
    def name(cpu):
        return 'Cortex-' + cpu[len('cortex-'):].upper() if cpu.startswith('cortex-') else cpu.upper()
    if core_set == 'native':
        return 'one core'  # the host (linux-host): the chip's name says which CPU
    return ' + '.join(name(cpu) if n == 1 else f'{n}x {name(cpu)}' for n, cpu in cores_module.parse(core_set))


def build(out_dir, sanity_tv=False, log=print):
    """The tables, figures and tables.md of DIR from DIR/data. Returns the files written."""
    data = os.path.join(out_dir, 'data')
    with open(os.path.join(data, ROUND_FILE)) as f:
        chips = json.load(f)['chips']
    # what the run measured: per (platform, core set), per algorithm, the libraries and the CPU frequency
    groups = {}
    for p in sorted(glob.glob(os.path.join(data, '*.pickle'))):
        info = info_of(p)
        group = groups.setdefault((info['hw_platform'], info.get('cores', info.get('sw_target_cpu'))), {})
        # the host's core cycles (format_results.py HOST_CORE_CYCLES): its clock moves from run to run, so no one
        # frequency converts its figures to durations; the charts stay in cycles (the csv has microseconds per run)
        mhz = None if info.get('cycle_counter') in ('rdpmc', 'tsc+addchain') else info.get('frequency_mhz')
        algo = group.setdefault(info['algo'], {'libs': set(), 'mhz': mhz})
        algo['libs'].add(info['crypto_lib'])
    format_main = runpy.run_path(os.path.join(HERE, 'format_results.py'))['main']
    written, sections = [], []
    for (platform, core_set), algos in sorted(groups.items()):
        # the platform's name already ends with its core set for a BSP of several targets (mpfs-disco-kit-rv64gc)
        name = platform if platform.endswith(f'-{core_set}') else f'{platform}-{core_set}'
        prefix = '' if len(groups) == 1 else f'{name}-'
        if len(groups) > 1:
            sections.append(f'## {name}\n')
        for algo in sorted(algos):
            csv = os.path.join(out_dir, f'{prefix}{algo}.csv')
            with open(csv, 'w') as f:
                format_main(core_set, algo, 'csv', root=data, args_lib=sorted(algos[algo]['libs']),
                            args_hw_platform=platform, args_sanity_tv=sanity_tv, file=f)
            written.append(csv)
            if algo not in plot_results.NAMES:
                continue  # no figure for this algorithm
            perf, mem, _ = plot_results.parse(csv)
            mhz = float(algos[algo]['mhz']) if algos[algo]['mhz'] else None
            clock = f', {mhz:g} MHz' if mhz else ''
            for pset in plot_results.psets_of(perf):
                name = f'{plot_results.NAMES[algo]}-{pset}'
                svg = f'{prefix}{algo}{pset}.svg'
                title = f'{name} on the {chips.get(platform, platform)} ({cpu_title(core_set)}{clock})'
                alt = plot_results.draw(csv, pset, title, os.path.join(out_dir, svg), mhz)
                written.append(os.path.join(out_dir, svg))
                sections.append(f'### {name}\n\n![{alt}]({svg})\n\n{plot_results.table(perf, mem, pset, algo)}\n')
            # the readings the host corrected for cycle counter wraps, or found doubtful (format_results.py's notes):
            # under the algorithm's tables, where a reader of the round sees them
            with open(csv) as f:
                wraps = [line.strip() for line in f if line.startswith(('Corrected for cycle counter wraps',
                                                                        'Possible cycle counter wraps'))]
            if wraps:
                sections.append('\n'.join(f'*{w}*' for w in wraps) + '\n')
    md = os.path.join(out_dir, 'tables.md')
    with open(md, 'w') as f:
        f.write('\n'.join(sections))
    written.append(md)
    for w in written:
        log(f'written: {w}')
    return written
