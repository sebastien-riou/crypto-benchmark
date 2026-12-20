import logging
import argparse
import os
import re
import sys
import report_footprint
import humanfriendly
import glob
import pickle
import copy
import statistics
import math
import ast
import functools
sys.path.insert(0, '../lean-benchmark')
import lean_benchmark
from lean_benchmark import get_field, format_number
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import goals as goals_module
import cores as cores_module


def format_size_kib(num: int, *,precision=2) -> str:
    divider = 1024
    r = num/divider
    out = f'{r:.{precision}f}'
    return out

# The unit of the performance tables: millions of cycles, except on the host (software target native, the
# lean-bsp-linux-host board), set by main() from the runs' counter (info field cycle_counter, CYCLE_COUNTS.md):
# thousands of core cycles ("rdpmc", "tsc+addchain"), followed by the same table in microseconds at each run's
# measured rate; microseconds alone for runs whose counter counts nanoseconds ("ns", or runs made before the field)
PERF_UNIT = 'million cycles'
PERF_DIVIDER = 1000*1000
HOST_CORE_CYCLES = ('rdpmc', 'tsc+addchain')
HOST_RATIO_DRIFT = 0.01 # tsc+addchain: a ratio that moved more than this between the start and the end of a run

def format_number_millions(num: int, *,precision=2) -> str:
    divider = PERF_DIVIDER
    r = num/divider
    out = f'{r:.{precision}f}'
    return out

def gen_latex_footprint_table(libs,*, lib_list=None, pset_list=None) -> str:
    out = r"""
    \begin{table}[H]
    \centering
    \setlength{\belowcaptionskip}{2pt}
    \caption{Memory footprint for key generation, signing and verification (in KiB).}
    \label{tab:mldsa-footprint}
    \footnotesize
    \begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}|l|r|r|r|r|r|}
    \hline
    \textbf{Implementation} &
    \textbf{Level} &
    \textbf{Stack} &
    \textbf{Heap} &
    \textbf{Static RAM} &
    \textbf{Flash} \\
    """

    for lib in sorted(libs.keys()):
        if lib_list and lib not in lib_list:
                continue
        out += '\\hline\n'
        for pset in sorted(libs[lib].keys()):
            if pset_list and pset not in pset_list:
                continue
            try:
                stack = f'{format_size_kib(libs[lib][pset]['stack']):>5}'
                heap  = f'{format_size_kib(libs[lib][pset]['heap']):>5}'
                rw    = f'{format_size_kib(libs[lib][pset]['rw']):>5}'
                flash = f'{format_size_kib(libs[lib][pset]['flash']):>5}'
            except KeyError:  # as in gen_csv_footprint_table: e.g. linux-host has no size report
                logging.warning(f'no size data for lib {lib}, pset {pset}')
                continue
            out += r'\texttt{'+f'{lib:20}'+'} & '+str(pset)+f' & {stack} & {heap} & {rw} & {flash} \\\\\n'

    out += r"""    \hline
    \end{tabular*}
    \end{table}
    """

    return out

# operations of the ML-DSA tables; the prepared-key ones are reported only by libraries that have them
MLDSA_TABLE_OPS = ['key-exp','sign','verify','sk-prepare','sign-prepared','pk-prepare','verify-prepared']

def gen_latex_perf_table(libs,*, lib_list=None, pset_list=None, op_list=None) -> str:
    out = r"""
    \begin{table}[H]
    \centering
    \setlength{\belowcaptionskip}{2pt}
    \caption{Performance for a 69-byte message and zero-length context (in @PERF_UNIT@).}
    \label{tab:mldsa-perf}
    \footnotesize
    \begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}|l|r|r|r|r|r|}
    \hline
    \textbf{Implementation} &
    \textbf{Level} &
    \textbf{Operation} &
    \textbf{Minimum} &
    \textbf{Average\textsuperscript{a}} &
    \textbf{Worst observed\textsuperscript{b}} \\
    """

    for lib in sorted(libs.keys()):
        if lib_list and lib not in lib_list:
            continue
        out += '\\hline\n'
        for pset in sorted(libs[lib].keys()):
            if pset_list and pset not in pset_list:
                continue
            for op in MLDSA_TABLE_OPS:
                if op_list and op not in op_list:
                    continue
                if op not in libs[lib][pset]:
                    continue
                min_cycles    = f'{format_number_millions(libs[lib][pset][op]['min_cycles']):>5}'
                ave_cycles    = f'{format_number_millions(libs[lib][pset][op]['ave_cycles']):>5}'
                max_cycles    = f'{format_number_millions(libs[lib][pset][op]['max_cycles']):>5}'
                out += r'\texttt{'+f'{lib:20}'+'} & '+str(pset)+f' & {op} & {min_cycles} & {ave_cycles} & {max_cycles} \\\\\n'

    out += r"""    \hline
    \end{tabular*}
    \vspace{2pt}
    \begin{minipage}{\textwidth}
    \footnotesize
    \raggedright
    \textsuperscript{a} Match long term average for \texttt{sign}.
    \textsuperscript{b} Probability of occurrence is $2^{-36}$ for \texttt{sign}.
    \end{minipage}
    \end{table}
    """
    return out.replace('@PERF_UNIT@', PERF_UNIT)

def gen_latex_perf_vs_msg_len_table(libs,*, lib_list=None, pset_list=None, op_list=None) -> str:
    out = r"""
    \begin{table}[H]
    \centering
    \setlength{\belowcaptionskip}{2pt}
    \caption{Performance vs message length, zero-length context (in @PERF_UNIT@).}
    \label{tab:mldsa-perf}
    \footnotesize
    \begin{tabular*}{\textwidth}{@{\extracolsep{\fill}}|l|r|r|r|r|r|}
    \hline
    \textbf{Implementation} &
    \textbf{Level} &
    \textbf{Operation} &
    \textbf{Minimum} &
    \textbf{Average\textsuperscript{a,c}} &
    \textbf{Worst observed\textsuperscript{b,c}} \\
    """
    for lib in sorted(libs.keys()):
        if lib_list and lib not in lib_list:
            continue

        out += '\\hline\n'
        for pset in sorted(libs[lib].keys()):
            if pset_list and pset not in pset_list:
                continue
            op = 'sign'
            min_cycles69    = libs[lib][pset][op]['min_cycles']
            min_cycles    = f'{format_number_millions(min_cycles69):>5}'
            ave_cycles69    = libs[lib][pset][op]['ave_cycles']
            ave_cycles    = f'{format_number_millions(ave_cycles69):>5}'
            max_cycles69    = libs[lib][pset][op]['max_cycles']
            max_cycles    = f'{format_number_millions(max_cycles69):>5}'
            out += r'\texttt{'+f'{lib:20}'+'} & '+str(pset)+f' & sign 69 & {min_cycles} & {ave_cycles} & {max_cycles} \\\\\n'
            for op in ['sign 10K','sign 1M']:
                if op_list and op not in op_list:
                    continue
                if op not in libs[lib][pset]:  # runs without the large test vectors (LARGE_TV=0)
                    continue
                min_cycles    = f'{format_number_millions(libs[lib][pset][op]['min_cycles']):>5}'
                ave = ave_cycles69 - min_cycles69 + libs[lib][pset][op]['min_cycles']
                ave_cycles    = f'{format_number_millions(ave):>5}'
                max = max_cycles69 - min_cycles69 + libs[lib][pset][op]['min_cycles']
                max_cycles    = f'{format_number_millions(max):>5}'
                out += r'\texttt{'+f'{lib:20}'+'} & '+str(pset)+f' & {op} & {min_cycles} & {ave_cycles} & {max_cycles} \\\\\n'

    out += r"""    \hline
    \end{tabular*}
    \vspace{2pt}
    \begin{minipage}{\textwidth}
    \footnotesize
    \raggedright
    \textsuperscript{a} Match long term average for \texttt{sign}.
    \textsuperscript{b} Probability of occurrence is $2^{-36}$ for \texttt{sign}.
    \textsuperscript{c} Extrapolated from 69-cycle baseline.
    \end{minipage}
    \end{table}
    """
    return out.replace('@PERF_UNIT@', PERF_UNIT)

def gen_csv_footprint_table(libs,*, pset_list=None) -> str:
    out = 'Memory footprint for all benchmarked operations (in KiB).\n'
    out += 'Implementation,Level,Stack,Heap,Static RAM,Flash\n'

    for lib in sorted(libs.keys()):
        for pset in sorted(libs[lib].keys()):
            try:
                stack = f'{format_size_kib(libs[lib][pset]['stack']):>5}'
                heap  = f'{format_size_kib(libs[lib][pset]['heap']):>5}'
                rw    = f'{format_size_kib(libs[lib][pset]['rw']):>5}'
                flash = f'{format_size_kib(libs[lib][pset]['flash']):>5}'
                out += f'{lib:20}'+' , '+str(pset)+f' , {stack} , {heap} , {rw} , {flash} \n'
            except KeyError:
                logging.warning(f'no size data for lib {lib}, pset {pset}')
                pass

    return out

def gen_csv_perf_table_mldsa(libs,*, lib_list=None, pset_list=None, op_list=None) -> str:
    out = f'Performance for a 69-byte message and zero-length context (in {PERF_UNIT}).\n'
    out += 'Implementation,Level,Operation,Minimum,Average(a),Worst observed(b)\n'

    for lib in sorted(libs.keys()):
        #if lib_list and lib not in lib_list:
        #    continue

        for pset in sorted(libs[lib].keys()):
            #if pset_list and pset not in pset_list:
            #    continue
            logging.debug(f'libs[lib][pset]={libs[lib][pset]}')
            for op in MLDSA_TABLE_OPS:
                if op_list and op not in op_list:
                    continue
                if op not in libs[lib][pset]:
                    continue
                min_cycles    = f'{format_number_millions(libs[lib][pset][op]['min_cycles']):>5}'
                ave_cycles    = f'{format_number_millions(libs[lib][pset][op]['ave_cycles']):>5}'
                max_cycles    = f'{format_number_millions(libs[lib][pset][op]['max_cycles']):>5}'
                out += f'{lib:20}'+' , '+str(pset)+f' , {op} , {min_cycles} , {ave_cycles} , {max_cycles}\n'

    out += '(a): Match long term average for sign.\n'
    out += '(b): Probability of occurrence is 2^-36 for sign.\n'
    return out

def gen_csv_perf_distribution(libs, algo, *, op_list=None) -> str:
    """The host's quartiles (format_results main, args_target native): over every trial of the test cases the average
    comes from, which resist interrupts and clock changes better than the minimum, the average and the maximum."""
    out = f'Performance distribution over the trials: first quartile, median, third quartile (in {PERF_UNIT}).\n'
    out += 'Implementation,Level,Operation,Q1,Median,Q3\n'
    ops = {'mldsa': MLDSA_TABLE_OPS, 'mlkem': ['key-exp','encaps','decaps','decaps-reject']}.get(algo)
    for lib in sorted(libs.keys()):
        for pset in sorted(libs[lib].keys()):
            entry = libs[lib][pset]
            for op in ops or sorted(k for k,v in entry.items() if isinstance(v, dict) and 'q1' in v):
                if op_list and op not in op_list:
                    continue
                if op not in entry or 'q1' not in entry[op]:
                    continue
                q = [f'{format_number_millions(entry[op][k]):>5}' for k in ('q1','median','q3')]
                out += f'{lib:20}'+' , '+str(pset)+f' , {op} , {q[0]} , {q[1]} , {q[2]}\n'
    match algo:
        case 'mldsa':
            out += 'Over all the trials of all the messages of the set (sign: the long-term average weighting of BTVG-MLDSA).\n'
        case 'mlkem':
            out += 'Over all the trials of the average set of BTVG-MLKEM (the keys of the long-term mean).\n'
        case _:
            out += 'Over all the trials of all the test cases.\n'
    return out

def gen_csv_perf_table_mlkem(libs,*, lib_list=None, pset_list=None, op_list=None, tv_names=None) -> str:
    # the test vectors of the reported runs: all from BTVG-MLKEM, or all without record (see main)
    names = sorted(set((tv_names or {}).values()), key=lambda name: int(name.split('-')[0][len('mlkem'):]))
    records = [mlkem_tv_record(name) for name in names]
    btvg = len(records) > 0 and all(records)
    # the stream harness's sets: one key of an average set, the ciphertext through callbacks (libmlkem-lbmk/source/
    # core_stream.h)
    single = btvg and all({c['role'] for c in r['cases']} == {'average'} for r in records)
    if single:
        out = f'Performance on one key of a BTVG-MLKEM average set (in {PERF_UNIT}).\n'
        out += 'Implementation,Level,Operation,Minimum,Average,Maximum\n'
    elif btvg:
        out = f'Performance on the test vectors of BTVG-MLKEM (in {PERF_UNIT}).\n'
        out += 'Implementation,Level,Operation,Best case(a),Average(b),Worst case(c)\n'
    else:
        out = f'Performance over all test cases (in {PERF_UNIT}).\n'
        out += 'Implementation,Level,Operation,Minimum,Average,Worst observed(a)\n'

    for lib in sorted(libs.keys()):
        for pset in sorted(libs[lib].keys(), key=int):
            logging.debug(f'libs[lib][pset]={libs[lib][pset]}')
            for op in ['key-exp','encaps','decaps','decaps-reject']:
                if op_list and op not in op_list:
                    continue
                if op not in libs[lib][pset]:
                    continue  # not measured (the stream harness has no key generation)
                min_cycles    = f'{format_number_millions(libs[lib][pset][op]['min_cycles'],precision=3):>5}'
                ave_cycles    = f'{format_number_millions(libs[lib][pset][op]['ave_cycles'],precision=3):>5}'
                max_cycles    = f'{format_number_millions(libs[lib][pset][op]['max_cycles'],precision=3):>5}'
                out += f'{lib:20}'+' , '+str(pset)+f' , {op} , {min_cycles} , {ave_cycles} , {max_cycles}\n'

    # no comma in the notes: they are lines of the CSV file
    # short lines: column -t (show-all-results) pads the first column to the longest one
    if single:
        for record in records:
            out += (f'Test vectors: {record["name"]} (gen-stream-tv.py): case {record["source_case"]} of '
                    f'{record["source"]} with its keys and ciphertext in flash.\n')
        out += 'The ciphertext goes through callbacks inside the timed call: no key generation (its keys do not fit).\n'
    elif btvg:
        out += '(a): Minimum on the best case: no extra SHAKE128 block for the matrix A and few SampleNTT iterations.\n'
        out += '(b): Mean over the average set: keys with the long term average cost of the matrix A.\n'
        out += '(c): Maximum on the worst cases: the most extra SHAKE128 blocks for the matrix A.\n'
        out += 'Test vectors of BTVG-MLKEM (https://github.com/sebastien-riou/BTVG-MLKEM):\n'
        for record in records:
            cases = [f'ML-KEM-{record["pset"]}: {record["name"]}']
            for c in record['cases']:
                if c['role'] == 'best':
                    cases.append(f'best case probability {c["probability"]}')
                elif c['role'] == 'worst':
                    cases.append(f'worst case {c["e"]} extra blocks (tier {c["tier"]} probability {c["probability"]})')
            out += '; '.join(cases) + '.\n'
    else:
        out += '(a): The test cases include keys whose matrix A generation needs a 4th SHAKE128 block for some polynomials.\n'
        if names:
            out += f'Test vectors: {"; ".join(names)}.\n'
            out += 'Sanity check sets (build option SANITY_TV=1) or runs made before BTVG-MLKEM.\n'
    out += 'decaps-reject: decapsulation of an invalid ciphertext (implicit rejection).\n'
    return out

def gen_csv_perf_table(libs,*, lib_list=None, pset_list=None, op_list=None) -> str:
    out = 'Performance in cycles.\n'
    out += 'Implementation,Parameter set,Operation,Minimum,Average(a),Worst observed(b)\n'

    for lib in sorted(libs.keys()):
        #if lib_list and lib not in lib_list:
        #    continue

        for pset in sorted(libs[lib].keys()):
            #if pset_list and pset not in pset_list:
            #    continue
            logging.debug(f'libs[lib][pset]={libs[lib][pset]}')
            for op in sorted(libs[lib][pset].keys()):
                if op in ['stack', 'heap', 'flash', 'rw']:
                    continue
                logging.debug(f'op={op}')
                if op_list and op not in op_list:
                    continue
                min_cycles    = f'{format_number(libs[lib][pset][op]['min_cycles']):>5}'
                ave_cycles    = f'{format_number(libs[lib][pset][op]['ave_cycles']):>5}'
                max_cycles    = f'{format_number(libs[lib][pset][op]['max_cycles']):>5}'
                out += f'{lib:20}'+' , '+str(pset)+f' , {op} , {min_cycles} , {ave_cycles} , {max_cycles}\n'

    return out

def run_info(data) -> dict:
    keys = data['info'][::2] #items at even index
    values = data['info'][1::2] #items at odd index
    return dict(zip(keys,values))

def run_cores(info) -> str:
    """The core set of a run (cores.py). A run made before core sets used one core, its software target."""
    return info.get('cores') or info['sw_target_cpu']

# ML-KEM test vectors: a set of BTVG-MLKEM comes with its record, libmlkem-lbmk/include/<name>.py, which gives the
# role of each test case. The sets of the sanity check build (SANITY_TV=1, libmlkem-lbmk/gen-tv.py), which the
# benchmark used before BTVG-MLKEM, have none.
MLKEM_TV_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'libmlkem-lbmk', 'include')

@functools.cache
def mlkem_tv_record(tv_name):
    """The record of the BTVG-MLKEM set tv_name, as a dict of its variables; None for a set without record."""
    match = re.fullmatch(r'mlkem\d+-n(\d+)-h[0-9A-F]+', tv_name)
    if not match:
        return None
    path = os.path.join(MLKEM_TV_DIR, f'{tv_name}.py')
    if not os.path.exists(path):
        return None
    with open(path) as f:
        tree = ast.parse(f.read(), path)
    # Python literals only (BTVG-MLKEM SPEC.md section 7)
    record = {node.targets[0].id: ast.literal_eval(node.value) for node in tree.body
              if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)}
    if record.get('name') != tv_name or len(record.get('cases', [])) != int(match.group(1)):
        raise RuntimeError(f'{path} is not the record of {tv_name}')
    return record

def mlkem_sanity_run(info) -> bool:
    """True for an ML-KEM run on a set without record: a sanity check build, or a run made before BTVG-MLKEM."""
    return info['algo'] == 'mlkem' and mlkem_tv_record(info.get('tv_name', '')) is None

def run_timestamp(p, data) -> str:
    #every record carries the timestamp of its run, the file name starts with it as well
    timestamps = [r['timestamp'] for r in data['results'] if 'timestamp' in r]
    if timestamps:
        return max(timestamps)
    return os.path.basename(p)[:len('YYYYMMDD-HH-MM-SS')]

def select_latest_runs(result_files, root):
    """Keep only the most recent result file for each benchmarked configuration.

    Result files accumulate in the root directory, so the same configuration is
    usually present several times. All of them used to be reported, each one
    overwriting the previous, which made the outcome depend on the order glob()
    happens to return the files in: a stale run could silently win over the
    latest one. Only the latest run describes the current state of the target,
    so that is the one we keep.
    An ML-KEM run on the sanity check test vectors is kept apart: it does not
    supersede a run on those of BTVG-MLKEM, nor the reverse (main reports one
    kind or the other).
    """
    latest, batches = {}, {}
    for p in result_files:
        with open(os.path.join(root,p),'rb') as f:
            data = pickle.load(f)
        info = run_info(data)
        # the launches of one firmware (benchmark.py, tag_launches) are one run: the batch's file names
        batch = data.get('launch', {}).get('batch', p)
        batches.setdefault(batch, []).append(p)
        # a goal built with options (goal_opts) is another configuration than the goal itself
        key = (info['hw_platform'],
               run_cores(info),
               info['algo'],
               info['impl_name'],
               info.get('goal_opts',''),
               info['pset'],
               mlkem_sanity_run(info))
        ts = run_timestamp(p,data)
        if key not in latest or ts > latest[key][0]:
            latest[key] = (ts,batch)
    selected = set(p for ts,batch in latest.values() for p in batches[batch])
    superseded = sorted(set(result_files) - selected)
    for p in superseded:
        logging.debug(f'ignoring {p}: superseded by a more recent run')
    if superseded:
        logging.info(f'using {len(selected)} result files, {len(superseded)} superseded by more recent runs')
    return sorted(tuple(sorted(batches[batch])) for ts,batch in latest.values())

def merge_launches(paths, root):
    """The data of one run: of its one result file, or of the launches of a batch (select_latest_runs) as one, each
    record with the trials of all the launches (the same firmware: the same records, in the same order). The host
    counts each test case for its fastest trial: over the launches, it is the fastest of all. 'launch parts' keeps
    each launch's data (their counters, info and end info)."""
    parts = []
    for p in paths:
        with open(os.path.join(root,p),'rb') as f:
            parts.append(pickle.load(f))
    if len(parts) == 1:
        return parts[0]
    merged = dict(parts[0])
    merged['results'] = [dict(r, data=list(r['data'])) for r in parts[0]['results']]
    for p, part in zip(paths[1:], parts[1:]):
        if len(part['results']) != len(merged['results']):
            raise RuntimeError(f'{p}: {len(part["results"])} records, not {len(merged["results"])} as {paths[0]}')
        for r, other in zip(merged['results'], part['results']):
            if r['setup info'] != other['setup info'] or r.get('case_index') != other.get('case_index'):
                raise RuntimeError(f'{p}: its records are not those of {paths[0]}')
            r['data'].extend(other['data'])
    merged['launch parts'] = parts
    return merged

def main(args_target,args_algo,format,*,
         root='.',
         args_lib=None,
         args_pset=None,
         args_op=None,
         args_hw_platform=None,
         args_sanity_tv=False,
         file=None):
    
    global PERF_UNIT, PERF_DIVIDER
    PERF_UNIT, PERF_DIVIDER = 'million cycles', 1000*1000 # the host's: once its runs are read
    # the host (native): the counter of each reported run, its rate (lean-benchmark's 'counter'), and the runs whose
    # core clock moved (tsc+addchain: the ratio at the start and at the end, lean-benchmark's 'end info')
    host_counters = {}
    host_mhz = {}
    host_drift = set()
    host_launches = set() # the number of launches of the process the host's runs have (benchmark.py, tag_launches)
    libs = {}
    wraps_corrected = set() # rows whose reading the host corrected for cycle counter wraps (notes)
    wraps_ambiguous = set()
    # ML-KEM: name of the test vectors of each reported (implementation, parameter set)
    tv_names = {}

    impl_to_lib_name = {
        'pqcrystals-mldsa-lowram':'pqcrystals-lowram',
        'umldsa-small':'pqshield',
        'umldsa-balanced':'pqshield',
        'umldsa-fast':'pqshield',
        'umlkem-balanced':'pqshield',
        'umlkem-fast':'pqshield',
        'pqcle':'pqshield',
        'wolfssl-small':'wolfssl',
        'wolfssl-balanced':'wolfssl',
        'wolfssl-fast':'wolfssl',
        # results of the former goals small-armasm and fast-armasm: existing result files still use these names (the
        # goals small and fast now use wolfSSL's Thumb-2 assembly on cortex-m*)
        'wolfssl-small-armasm':'wolfssl',
        'wolfssl-fast-armasm':'wolfssl',
        'stm32pqc-small':'stm32pqc',
        'stm32pqc-balanced':'stm32pqc',
        'stm32pqc-fast':'stm32pqc',
        'pqrv':'pqrv'
    }
    impl_to_goal_name = {
        'pqcrystals-mldsa-lowram':'small',
        'umldsa-small':'small',
        'umldsa-balanced':'balanced',
        'umldsa-fast':'fast',
        'umlkem-balanced':'balanced',
        'umlkem-fast':'fast',
        'pqcle':'balanced',
        'wolfssl-small':'small',
        'wolfssl-balanced':'balanced',
        'wolfssl-fast':'fast',
        # results of the former goals small-armasm and fast-armasm (see impl_to_lib_name)
        'wolfssl-small-armasm':'small-armasm',
        'wolfssl-fast-armasm':'fast-armasm',
        'stm32pqc-small':'small',
        'stm32pqc-balanced':'balanced',
        'stm32pqc-fast':'fast',
        'pqrv':'fast'
    }
    build_target_to_lib_name = {
        'OPEN_SOURCE':'pqcrystals-lowram',
        'PQSHIELD':'pqshield',
        'WOLFSSL':'wolfssl',
        'STM32PQC':'stm32pqc',
        'PQRV':'pqrv',
        'MLDSA_NATIVE':'mldsa-native',
        'MLKEM_NATIVE':'mlkem-native',
        'PQM4':'pqm4'
    }
    # External libraries are not in the tables above: their library name is the build target name
    # in lower case, and their implementation name is '<library name>-<goal>'
    def lib_name(build_target):
        return build_target_to_lib_name.get(build_target, build_target.lower())
    def impl_to_lib_and_goal_name(impl_name):
        # result files made before the firmware reported 'crypto_lib' and 'goal': from the implementation name.
        # Their goals keep the names they had (e.g. small, or the variants of an external library).
        if impl_name in impl_to_lib_name:
            return impl_to_lib_name[impl_name], impl_to_goal_name[impl_name]
        lib, _, goal = impl_name.rpartition('-')
        if lib and re.fullmatch(r'\w+', goal):
            return lib, goal
        raise RuntimeError(f'unknown implementation name "{impl_name}", the implementation name of an external library must be "<library name>-<goal>"')
    def info_to_lib_and_goal_name(info):
        # the goal, or custom_<hash> for a goal built with options: what the ELF files are named after as well
        if 'crypto_lib' in info and 'goal' in info:
            return lib_name(info['crypto_lib']), goals_module.goal_id(info['goal'], info.get('goal_opts',''))
        return impl_to_lib_and_goal_name(info['impl_name'])
    def build_target_to_full_lib_name(lib,goal):
        return f'{lib_name(lib)}-{goal}'
    # goals built with options, reported as 'custom': full name -> (library, goal, options)
    customs = {}
    # library name -> the revisions of the library in the reported runs; (row, parameter set) -> (library, revision)
    lib_revs = {}
    run_revs = {}

    lib_names = []
    if args_lib:
        for lib in args_lib:
            lib_names.append(lib_name(lib))
    else:
        for lib in build_target_to_lib_name.keys():
            lib_names.append(build_target_to_lib_name[lib])
    logging.debug(f'lib_names: {lib_names}')

    #get perf results
    result_files = select_latest_runs(glob.glob('*.pickle',root_dir=root), root)
    hw_platforms = {}
    for paths in result_files:
        p = paths[0]
        data = merge_launches(paths, root)
        results = data['results']
        info = run_info(data)
        # the target is a core set: one core (its software target) or several
        target = run_cores(info)
        if target != args_target:
            continue
        hw_platform = info['hw_platform']
        if args_hw_platform and args_hw_platform != hw_platform:
            continue
        hw_platforms[hw_platform] = p
        logging.debug(info)
        algo = info['algo']
        if args_algo != algo:
            logging.debug(f'ignoring algo {algo}')
            continue
        lib,goal = info_to_lib_and_goal_name(info)
        if lib not in lib_names:
            logging.debug(f'ignoring lib {lib}')
            continue
        logging.debug(f"info['impl_name']={info['impl_name']}")
        full_name = f'{lib}-{goal}'
        logging.debug(f'adding perf data for {full_name}')
        pset = info['pset']

        if args_pset and pset not in args_pset:
            logging.debug(f'ignoring pset {pset}')
            continue
        if goals_module.is_custom(goal):
            customs[full_name] = (lib, info['goal'], info['goal_opts'])
        if info.get('lib_rev'):
            lib_revs.setdefault(lib, set()).add(info['lib_rev'])
            run_revs[(full_name,pset)] = (lib, info['lib_rev'])

        # ML-KEM: the runs on the test vectors of BTVG-MLKEM, or with args_sanity_tv the others (see mlkem_tv_record)
        tv_record = None
        if algo == 'mlkem':
            if mlkem_sanity_run(info) != args_sanity_tv:
                logging.debug(f'ignoring {p}: ML-KEM test vectors {info.get("tv_name")}, sanity check set: {not args_sanity_tv}')
                continue
            tv_record = mlkem_tv_record(info['tv_name'])
            tv_names[(full_name,pset)] = info['tv_name']

        if args_target == 'native':
            host_launches.add(len(data.get('launch parts', [data])))
            method = info.get('cycle_counter', 'ns')
            host_counters[(full_name,pset)] = method
            hz = data.get('counter', {}).get('hz', 0)
            if method in HOST_CORE_CYCLES and not hz:
                raise RuntimeError(f'{p}: counter {method} without its rate: microseconds cannot be derived')
            host_mhz[(full_name,pset)] = hz/1e6
            if method == 'tsc+addchain':
                for part in data.get('launch parts', [data]):  # each launch of a batch has its own ratios
                    end = part.get('end info', [])
                    end = dict(zip(end[::2], end[1::2]))
                    start_ratio = float(run_info(part)['cycles_per_tsc_tick'])
                    end_ratio = float(end.get('cycles_per_tsc_tick', 'nan'))
                    if not abs(end_ratio/start_ratio - 1) <= HOST_RATIO_DRIFT: # nan (no end ratio) too
                        host_drift.add(f'{full_name} {pset} ({start_ratio:.4f} then {end_ratio:.4f})')

        if full_name not in libs:
            libs[full_name] = {}
        if pset not in libs[full_name]:
            libs[full_name][pset] = {}

        consolidated = {}
        for r in results:
            info=r['setup info']
            case_index=r.get('case_index',0)
            # a counter wrap the host found during the run (lean-benchmark's lean_benchmark.py, since v0.0.17):
            # its corrected reading, and the row is listed in a note
            cycles = [t.get('cycles corrected', t['cycles']) for t in r['data']]
            corrected = any('cycles corrected' in t for t in r['data'])
            ambiguous = any('counter wraps' in t and t['counter wraps'] is None for t in r['data'])
            min_cycles = min(cycles)
            # the host: a test case's figure, for the worst and for the average (the mean over the test cases),
            # is the fastest of its trials. There, disturbances (interrupts, other processes, the SMT sibling) only
            # add cycles, so the minimum reproduces where the median, the mean and the maximum follow the noise
            if args_target == 'native':
                max_cycles = ave_cycles = min_cycles
            else:
                max_cycles = max(cycles)
                ave_cycles = math.ceil(sum(cycles)/len(cycles))
            stack_sizes = get_field(r['data'],'stack size')
            max_stack = max(stack_sizes)
            try:
                heap_sizes = get_field(r['data'],'heap size')
                max_heap = max(heap_sizes)
            except:
                max_heap = 0
                heap_reported = False
            key = f'{info['dut name']}-{info['args setup name']}'
            if max_heap == 2**64-1:
                # common/lbmk_heap.c: more live blocks than its table holds, the figure is unknown
                raise RuntimeError(f'{p}: {key}: heap use unknown, more live blocks than LBMK_HEAP_MAX_BLOCKS (common/lbmk_heap.c)')
            if key not in consolidated:
                consolidated[key]={'dut':info['dut name'], 'setup':info['args setup name'], 'data':[]}
            role = None
            if tv_record:
                if case_index >= len(tv_record['cases']):
                    raise RuntimeError(f'{p}: test case {case_index} is not in {tv_record["name"]}')
                role = tv_record['cases'][case_index]['role']
            consolidated[key]['data'].append({'min_cycles':min_cycles,'max_cycles':max_cycles,'ave_cycles':ave_cycles,'max_stack':max_stack,'max_heap':max_heap,'role':role,'trials':cycles,
                                              'corrected':corrected,'ambiguous':ambiguous})
        # stack and heap of the parameter set: the most any operation uses. The heap figure of an operation is
        # the most it had allocated at one time (common/lbmk_heap.c), so they do not add up.
        ms = 0
        max_heap_all = 0
        for key,value in consolidated.items():
            val = value['data']
            if tv_record:
                # BTVG-MLKEM: minimum on the best case, mean over the average set, maximum on the worst cases
                # a set without a best or worst case (the stream harness's single key): the average set's
                # minimum or maximum instead
                record_roles = {c['role'] for c in tv_record['cases']}
                by_role = {role:[v for v in val if v['role'] == role] for role in ('best','average','worst')}
                for role,v in by_role.items():
                    if role in record_roles and not v:
                        raise RuntimeError(f'{p}: {key} has no result for the {role} case(s) of {tv_record["name"]}')
                min_cycles = min([v['min_cycles'] for v in by_role['best' if by_role['best'] else 'average']])
                max_cycles = max([v['max_cycles'] for v in by_role['worst' if by_role['worst'] else 'average']])
                ave_cycles = math.ceil(sum([v['ave_cycles'] for v in by_role['average']])/len(by_role['average']))
                quartile_trials = [t for v in by_role['average'] for t in v['trials']]
            else:
                min_cycles = min([v['min_cycles'] for v in val])
                max_cycles = max([v['max_cycles'] for v in val])
                ave_cycles = math.ceil(sum([v['ave_cycles'] for v in val])/len(val))
                quartile_trials = [t for v in val for t in v['trials']]
            # the host's distribution table (gen_csv_perf_distribution): quartiles over every trial of the test
            # cases the average comes from
            q1, median, q3 = (statistics.quantiles(quartile_trials, n=4, method='inclusive')
                              if len(quartile_trials) > 1 else quartile_trials * 3)
            max_stack = max([v['max_stack'] for v in val])
            max_heap = max([v['max_heap'] for v in val])
            try:
                special_case_algo = True
                match algo:
                    case 'mldsa':
                        setup_to_report = {
                            'mldsa_gen_key':'key-exp',
                            'mldsa_sign69':'sign',
                            'mldsa_verify69':'verify',
                            'mldsa_sign10K':'sign 10K',
                            'mldsa_verify10K':'verify 10K',
                            'mldsa_sign1M':'sign 1M',
                            'mldsa_verify1M':'verify 1M',
                            # libraries with prepared keys only (DSA_PREPARED_KEYS)
                            'mldsa_sk_prepare':'sk-prepare',
                            'mldsa_pk_prepare':'pk-prepare',
                            'mldsa_sign_prepared69':'sign-prepared',
                            'mldsa_verify_prepared69':'verify-prepared',
                            'mldsa_sign_prepared10K':'sign-prepared 10K',
                            'mldsa_verify_prepared10K':'verify-prepared 10K',
                            'mldsa_sign_prepared1M':'sign-prepared 1M',
                            'mldsa_verify_prepared1M':'verify-prepared 1M',
                        }
                    case 'mlkem':
                        setup_to_report = {
                            'mlkem_keygen':'key-exp',
                            'mlkem_encaps':'encaps',
                            'mlkem_decaps':'decaps',
                            'mlkem_decaps_reject':'decaps-reject',
                        }
                    case _:
                        special_case_algo=False
                if special_case_algo:
                    operation = setup_to_report[value['setup']]
                else:
                    operation = value['setup']
                if any(v['corrected'] for v in val):
                    wraps_corrected.add(f'{full_name} {pset} {operation}')
                if any(v['ambiguous'] for v in val):
                    wraps_ambiguous.add(f'{full_name} {pset} {operation}')
                libs[full_name][pset][operation] = {
                            'min_cycles':min_cycles,
                            'max_cycles':max_cycles,
                            'ave_cycles':ave_cycles,
                            'q1':q1, 'median':median, 'q3':q3,
                            }
            except KeyError:
                pass 
            ms = max(ms,max_stack)
            max_heap_all = max(max_heap_all,max_heap)

        libs[full_name][pset]['stack'] = ms
        libs[full_name][pset]['heap'] = max_heap_all

    if len(hw_platforms) > 1:
        logging.error(f'hw_platforms: {hw_platforms}')
        raise RuntimeError(f'More than one hw_platform found, please use --hw-platform')
    #get footprint results
    sizes = report_footprint.report_footprint(os.path.join(root,'build'))
    # no size report for this core set and algorithm (the ELF files are those of the last build): the
    # performance is reported without the static footprint
    if args_algo not in sizes.get(args_target,{}):
        logging.warning(f'no size report for {args_algo} in build/{args_target}/sizes.txt: static RAM and flash are not reported')
    sizes = sizes.get(args_target,{}).get(args_algo,{})
    
    #re struct results by libs
    for pset in sizes.keys():
        if args_pset and pset not in args_pset:
            continue
        for lib in sizes[pset].keys():
            if args_lib and lib not in args_lib:
                logging.debug(f'{lib} ignored')
                continue
            for goal in sizes[pset][lib].keys():
                full_name = build_target_to_full_lib_name(lib,goal)
                logging.debug(f'process {full_name} sizes')
                d = sizes[pset][lib][goal]
                try:
                    libs[full_name][pset]['flash']=d['flash']
                    libs[full_name][pset]['rw']=d['ram']
                except KeyError:
                    logging.debug(libs.get(full_name))
                    logging.warning(f'discarding size info for {full_name} {pset} because dynamic sizes info does not exist')
                    pass
                #if full_name not in libs:
                #    libs[full_name] = {}
                #if pset not in libs[full_name]:
                #    libs[full_name][pset] = {}
                #libs[full_name][pset]['flash']=d['flash']
                #libs[full_name][pset]['rw']=d['ram']
                

    logging.debug(libs)

    # the host's unit, from its runs' counter: core cycles, or nanoseconds (runs made before core cycles, a host
    # without perf nor an invariant TSC)
    host_us = None # core cycles: the same results in nanoseconds, for the table in microseconds
    host_notes = ''
    if args_target == 'native':
        launches = ' or '.join(str(n) for n in sorted(host_launches))
        host_notes += ('On the host each test case counts for the fastest of its trials (disturbances only add '
                       'cycles)' + (f', in all the {launches} launches of the process' if host_launches - {1} else '')
                       + ': the average is the mean of these minima and the worst the slowest one.\n')
        methods = set(host_counters.values())
        if methods & set(HOST_CORE_CYCLES) and 'ns' in methods:
            # nanoseconds (runs made before core cycles, or on a host without them) cannot share a table with core
            # cycles: the core-cycle runs are reported, the others left out
            dropped = sorted(k for k,m in host_counters.items() if m == 'ns')
            logging.warning(f'host runs in nanoseconds left out, the others count core cycles: '
                            f'{", ".join(f"{n} {ps}" for n,ps in dropped)}')
            for full_name,pset in dropped:
                del libs[full_name][pset]
                del host_counters[(full_name,pset)]
                del host_mhz[(full_name,pset)]
                if not libs[full_name]:
                    del libs[full_name]
            # what else the left-out runs gave: custom goals of which no run is left, their wrap notes, revisions
            customs = {k: v for k, v in customs.items() if k in libs}
            gone = {f'{n} {ps} ' for n,ps in dropped}
            wraps_corrected = {w for w in wraps_corrected if not any(w.startswith(g) for g in gone)}
            wraps_ambiguous = {w for w in wraps_ambiguous if not any(w.startswith(g) for g in gone)}
            lib_revs = {}
            for key,(lib,rev) in run_revs.items():
                if key not in dropped:
                    lib_revs.setdefault(lib, set()).add(rev)
            methods = set(host_counters.values())
        if methods and methods <= set(HOST_CORE_CYCLES):
            PERF_UNIT, PERF_DIVIDER = 'thousand cycles', 1000
            host_us = {} # filled once the rows have their final names (custom goals, below)
            what = {'rdpmc': 'core cycles counted by the CPU (perf rdpmc)',
                    'tsc+addchain': 'the time stamp counter scaled to core cycles by an add chain measured at the start of the run'}
            host_notes += f'Cycle counter: {"; ".join(what[m] for m in sorted(methods))} (CYCLE_COUNTS.md).\n'
            rates = sorted({f'{mhz:.0f}' for mhz in host_mhz.values()})
            host_notes += f'Microseconds at the core clock measured at the start of each run: {" / ".join(rates)} MHz.\n'
            if host_drift:
                host_notes += f'Core clock moved during the run (cycles per TSC tick at the start then at the end): {"; ".join(sorted(host_drift))}.\n'
        else:
            PERF_UNIT, PERF_DIVIDER = 'microseconds', 1000

    # A goal built with options is not a standard goal: its rows read '<library>-custom[n]', and a note gives
    # the goal it starts from and the options. No comma in the notes: they are lines of the CSV file.
    notes = ''
    # the rows with a reading the host corrected for counter wraps, or found doubtful (lean-benchmark's check of each
    # reading against its own timing): a 32-bit cycle counter gives durations modulo 2^32
    if wraps_corrected:
        notes += f'Corrected for cycle counter wraps from the host\'s timing: {"; ".join(sorted(wraps_corrected))}.\n'
    if wraps_ambiguous:
        notes += f'Possible cycle counter wraps not corrected (the host\'s timing disagreed across the trials): {"; ".join(sorted(wraps_ambiguous))}.\n'
    for n,full_name in enumerate(sorted(customs), start=1):
        lib,goal,goal_opts = customs[full_name]
        display_name = f'{lib}-{goals_module.CUSTOM}[{n}]'
        libs[display_name] = libs.pop(full_name)
        for key in [k for k in host_mhz if k[0] == full_name]:
            host_mhz[(display_name,key[1])] = host_mhz.pop(key)
        for key in [k for k in tv_names if k[0] == full_name]:
            tv_names[(display_name,key[1])] = tv_names.pop(key)
        notes += f'[{n}]: {lib}-{goal} with {goal_opts.replace(",", " ")} (not a standard goal).\n'
    # several cores: what the figures mean
    if cores_module.count(args_target) > 1:
        notes += f'Cores: {cores_module.title(args_target)}. The first one calls the library: time is its elapsed cycles.\n'
        notes += 'Only the libraries that use the other cores are listed: for the others see the results on one core.\n'
    if lib_revs:
        revs = [f'{lib} {" / ".join(sorted(lib_revs[lib]))}' for lib in sorted(lib_revs)]
        notes += f'Library revision: {"; ".join(revs)}'
        if any(rev.endswith('+') for lib in lib_revs for rev in lib_revs[lib]):
            notes += ' (+: with local changes)'
        notes += '.\n'

    notes = host_notes + notes
    if host_us is not None:
        host_us = copy.deepcopy(libs)
        for full_name in host_us:
            for pset in host_us[full_name]:
                mhz = host_mhz[(full_name,pset)]
                for v in host_us[full_name][pset].values():
                    if isinstance(v, dict) and 'ave_cycles' in v:
                        for k in ('min_cycles','ave_cycles','max_cycles','q1','median','q3'):
                            v[k] = round(v[k] * 1000 / mhz) # nanoseconds

    def perf_tables(libs, notes):
        match format:
            case 'latex':
                print(gen_latex_perf_table(libs,pset_list=args_pset, op_list=args_op),file=file)
                print(gen_latex_perf_vs_msg_len_table(libs,pset_list=args_pset, op_list=args_op),file=file)
            case 'csv':
                match args_algo:
                    case 'mldsa':
                        print(gen_csv_perf_table_mldsa(libs, op_list=args_op) + notes,file=file)
                    case 'mlkem':
                        print(gen_csv_perf_table_mlkem(libs, op_list=args_op, tv_names=tv_names) + notes,file=file)
                    case _:
                        print(gen_csv_perf_table(libs, op_list=args_op) + notes,file=file)
                if args_target == 'native':
                    print(gen_csv_perf_distribution(libs, args_algo, op_list=args_op),file=file)

    perf_tables(libs, notes)
    if host_us is not None and args_algo in ('mldsa', 'mlkem'):
        # the same tables in microseconds, at each run's measured core clock
        PERF_UNIT, PERF_DIVIDER = 'microseconds', 1000
        perf_tables(host_us, '')
    match format:
        case 'latex':
            print(gen_latex_footprint_table(libs,pset_list=args_pset),file=file)
        case 'csv':
            print(gen_csv_footprint_table(libs),file=file)






if __name__ == '__main__':
    scriptname = os.path.basename(__file__)
    parser = argparse.ArgumentParser(scriptname)
    levels = ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL')
    formats = ('csv', 'latex')
    parser.add_argument('--log-level', default='INFO', choices=levels)
    parser.add_argument(
        '--root', help='Path to crypto-benchmark root', default='.', type=str
    )
    parser.add_argument(
        '--lib', help='List of libraries to report', default=None, nargs='+', type=str
    )
    parser.add_argument(
        '--pset', help='List of parameter sets to report', default=None, nargs='+', type=str
    )
    parser.add_argument(
        '--op', help='List of operations to report', default=None, nargs='+', type=str
    )
    parser.add_argument(
        '--hw-platform', help='Specify a hardware platform', type=str
    )
    parser.add_argument(
        '--file', help='Specify the output file', type=str
    )
    parser.add_argument(
        '--sanity-tv', action='store_true',
        help='ML-KEM: report the runs on the sanity check test vectors (SANITY_TV=1 builds, and runs made before '
             'BTVG-MLKEM) instead of those on the test vectors of BTVG-MLKEM'
    )
    parser.add_argument(
        'target', help='Core set to report: the software target for one core, e.g. cortex-m33, or a set of '
                       'several cores, e.g. 2xcortex-m33 (see "Core sets" in BENCHMARKING.md)', type=str
    )
    parser.add_argument(
        'algo', help='Algorithm to report', type=str
    )
    parser.add_argument(
        'format', help='Desired output format', choices=formats
    )

    args = parser.parse_args()

    logformat = '%(asctime)s.%(msecs)03d %(levelname)s:\t%(message)s'
    logdatefmt = '%Y-%m-%d %H:%M:%S'
    logging.basicConfig(level=args.log_level, format=logformat, datefmt=logdatefmt)

    file=None
    if args.file:
        file = open(args.file,'w')

    main(args.target,args.algo,args.format,
         root=args.root,
         args_lib=args.lib,
         args_pset=args.pset,
         args_op=args.op,
         args_hw_platform=args.hw_platform,
         args_sanity_tv=args.sanity_tv,
         file=file)