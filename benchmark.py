import os
import re
import argparse
import logging
import runpy
import glob
import subprocess
import multiprocessing as mp
import traceback
import sys
import time
import inspect
import pickle
import shlex
sys.path.insert(0, '../lean-benchmark')
import lean_benchmark
import goals as goals_module
import cores as cores_module
import round_outputs



class Process(mp.Process):
    def __init__(self, *args, **kwargs):
        mp.Process.__init__(self, *args, **kwargs)
        self._pconn, self._cconn = mp.Pipe()
        self._exception = None

    def run(self):
        try:
            mp.Process.run(self)
            self._cconn.send(None)
        except Exception as e:
            tb = traceback.format_exc()
            self._cconn.send((e, tb))
            # raise e  # You can still rise this exception if you need to

    @property
    def exception(self):
        if self._pconn.poll():
            self._exception = self._pconn.recv()
        return self._exception



def first(s):
    for e in s:
        break
    return e

class Mldsa(object):
    @staticmethod
    def psets():
        return ['44','65', '87']

    @staticmethod
    def pset_code(pset: str) -> str:
        return pset

    @staticmethod
    def operations():
        return ['key-exp','sign','verify']

class Mlkem(object):
    @staticmethod
    def psets():
        return ['512','768','1024']

    @staticmethod
    def pset_code(pset: str) -> str:
        return pset

    @staticmethod
    def operations():
        return ['key-exp','encaps','decaps','decaps-reject']

class Sha2(object):
    @staticmethod
    def psets():
        return ['224','256', '384', '512', '512/224', '512/256', '256-edge', '512-edge']

    @staticmethod
    def pset_code(pset: str) -> str:
        match pset:
            case '512/224':
                return '513'
            case '512/256':
                return '514'
            case '256-edge':
                return '1256'
            case '512-edge':
                return '1512'
            case _:
                return pset
    
    @staticmethod
    def operations():
        return ['hash']


class Aes(object):
    @staticmethod
    def psets():
        # key size in bits
        return ['128']

    @staticmethod
    def pset_code(pset: str) -> str:
        return pset

    @staticmethod
    def operations():
        return ['cmac_verify']


algorithms_catalog = {'mldsa':Mldsa(),'mlkem':Mlkem(),'sha2':Sha2(),'aes':Aes()}

goals_catalog = list(goals_module.STANDARD_GOALS)


def call_accepted(function, *args, **kwargs):
    """Call a manifest's function with the keyword arguments it declares: an older manifest takes fewer."""
    params = inspect.signature(function).parameters
    return function(*args, **{k: v for k, v in kwargs.items() if k in params})


def invoke_tool(cwd,*cmd,capture=False):
    logging.debug(cmd)
    if not capture:
        # Stream straight to our own stdout/stderr instead of buffering: the
        # caller doesn't need the text back, and unbuffered output is the
        # difference between watching a long-running command (e.g.
        # get-results driving the lean-com handshake) live versus only
        # finding out what happened after it exits -- or never, if it's
        # killed via Ctrl-C first.
        res = subprocess.run(cmd, check=True, shell=False, cwd=cwd)  # noqa: S603
        return None,res.returncode
    try:
        res = subprocess.run(cmd, capture_output=True, check=True, shell=False, cwd=cwd)  # noqa: S603
        outstr = res.stdout.decode()
        logging.debug(outstr)
        logging.debug(res.stderr.decode())
    except subprocess.CalledProcessError as e:
        nl = '\n'
        logging.debug(f'{cmd[0]} failed')
        logging.debug(f'arguments: {e.args}')
        logging.debug(f'stdout{nl}{e.stdout}')
        logging.debug(f'stderr{nl}{e.stderr}')
        logging.debug(f'return code: {e.returncode}')
        raise
    return outstr,res.returncode


class RunFailed(Exception):
    """A run on the board that failed (load, run or results); code: benchmark.py's exit status for it. manual: a
    step needs a person (lean-bsp's exit status 3, e.g. no lean-hwbridge to reach): no new try can do better, and no
    other run either."""
    def __init__(self, message, code, manual=False):
        super().__init__(message)
        self.code = code
        self.manual = manual


LBSP_EXIT_MANUAL = 3  # lean-bsp: the step needs a person (leanbsp/cli.py, EXIT_MANUAL)


def check_results_of_build(pickles_before, expected):
    """The results get-results has just written must be those of the firmware just built. A load that reports
    success without programming the board leaves the previous firmware there, which answers the handshake with its own
    results: seen once on the STM32U5A5 through lean-hwbridge (2026-11-28), with every step reporting success.
    pickles_before: the result files there before get-results. expected: the info fields that name the build, {field:
    value}. Returns what is wrong, or None. Results that are not the build's are renamed *.pickle.stale, so that
    format_results.py leaves them out."""
    new = sorted(set(glob.glob('*.pickle')) - pickles_before)
    if len(new) != 1:
        return f'get-results should have written one result file, it wrote {len(new)}: {", ".join(new) or "none"}'
    with open(new[0], 'rb') as f:
        info = pickle.load(f)['info']
    got = dict(zip(info[0::2], info[1::2]))
    wrong = [f'{k} {got.get(k)!r} instead of {v!r}' for k, v in expected.items() if got.get(k) != v]
    if not wrong:
        return None
    os.rename(new[0], new[0] + '.stale')
    return (f'the board ran another firmware than the one just built (did the load really program it?): its results '
            f'have {", ".join(wrong)}; set aside as {new[0]}.stale')


def tag_launches(result_files):
    """The result files of the launches of one firmware (a platform's launches, e.g. the host's): each gets the field
    'launch', {'batch': the first one's file name, 'index': 1.., 'of': their number}, so that format_results.py merges
    them, and keeps the latest batch of a configuration whole."""
    for i, p in enumerate(result_files):
        with open(p, 'rb') as f:
            data = pickle.load(f)
        data['launch'] = {'batch': os.path.basename(result_files[0]), 'index': i + 1, 'of': len(result_files)}
        with open(p, 'wb') as f:
            pickle.dump(data, f)


def versions_text(libs, platform_versions):
    """DIR/versions.txt of --out: the command and the versions of what was measured. libs: the libraries
    benchmarked (their dicts: name, helper); platform_versions: the lines of the hardware platforms."""
    def out(*cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout.strip()
        except (OSError, subprocess.CalledProcessError):
            return '?'
    try:
        with open('target/ext/liblean-benchmark/version.txt') as f:
            lean_benchmark_version = f.read().strip()
    except OSError:
        lean_benchmark_version = '?'
    lines = [f'command: python3 benchmark.py {shlex.join(sys.argv[1:])}',
             f'date: {time.strftime("%Y-%m-%d %H:%M %z")}',
             f'crypto-benchmark: {out("git", "describe", "--always", "--tags", "--dirty")}, commit '
             f'{out("git", "rev-parse", "HEAD")}',
             f'lean-benchmark: {lean_benchmark_version}',
             'libraries (revision, "+": with local changes):']
    lines += [f'  {lib["name"]}: {goals_module.lib_rev(lib["helper"].codename)}' for lib in libs]
    lines += ['hardware platforms:', *platform_versions]
    lines.append(f'cmake: {(out("cmake", "--version").splitlines() or ["?"])[0]}')
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    scriptname = os.path.basename(__file__)
    parser = argparse.ArgumentParser(scriptname)
    levels = ('DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL')
    parser.add_argument('--log-level', default='INFO', choices=levels)
    parser.add_argument(
        '--device', default=None, help='Path to the serial device', type=str
    )
    parser.add_argument(
        '--baud', default=115200, help='Baudrate', type=int
    )
    parser.add_argument(
        '--exclusive', help='Exclusive access', action='store_true'
    )
    parser.add_argument(
        '--sync-timeout', default=3, type=float,
        help='Maximum seconds to wait for the lean-com handshake with the device to complete '
             '(passed through to get-results/lean_benchmark.py). -1 blocks indefinitely.'
    )
    parser.add_argument(
        '--dry-run', help='List the benchmarks without running them', action='store_true'
    ) 
    parser.add_argument(
        '--hw-platform', help='Specify one or more hardware platforms (must be reachable using "device")', default=None, nargs='+', type=str
    )  
    parser.add_argument(
        '--cores', default=None, nargs='+', type=str,
        help='List of core sets to benchmark on: the cores the library may use, the caller first, '
             'e.g. cortex-m33, rv32imcb, 2xcortex-m33 (see "Core sets" in BENCHMARKING.md). '
             'Default: every one-core set of the hardware platforms'
    )
    parser.add_argument(
        '--sw-target', default=None, nargs='+', type=str, help=argparse.SUPPRESS
    )
    parser.add_argument(
        '--goal', default=None, nargs='+', type=str, choices=goals_catalog,
        help='List of goals to benchmark (see GOALS.md). '
             'Each library is benchmarked with those of these goals it has. Default: every goal of each library'
    )
    parser.add_argument(
        '--opt', default=None, nargs='+', type=str, metavar='KEY=VALUE',
        help='Options of the library on top of the goal, to tune what goes into a goal (see "Tuning a goal" in '
             'GOALS.md). Needs exactly one library and one goal; the results are reported as "custom"'
    )
    parser.add_argument(
        '--lib', help='List of libraries to benchmark', default=None, nargs='+', type=str
    )
    parser.add_argument(
        '--algo', help='List of algorithms to benchmark', default=None, nargs='+', type=str
    )
    parser.add_argument(
        '--pset', help='List of parameter sets to benchmark, this require --algo with exactly one algorithm', default=None, nargs='+', type=str
    )
    parser.add_argument(
        '--sanity-tv', action='store_true',
        help='ML-KEM: build with the sanity check test vectors (SANITY_TV=1) instead of those of BTVG-MLKEM. '
             'The CSV file then reports these runs only.'
    )
    parser.add_argument(
        '--out', default=None, metavar='DIR',
        help='Also make the run a round, as the folders of results/ (see "Long runs and publishing a round" in BENCHMARKING.md): its '
             'result files and firmware ELFs in DIR/data, one table per algorithm over all the libraries '
             '(DIR/<algo>.csv), the figures (DIR/<algo><pset>.svg), DIR/tables.md and DIR/versions.txt'
    )
    parser.add_argument(
        '--tables-only', action='store_true',
        help='With --out: build and run nothing, rebuild the tables and figures of DIR from DIR/data'
    )
    parser.add_argument(
        '--retries', default=2, type=int, metavar='N',
        help='How many times a run that fails on the board (load, run, results) is tried again, without building '
             'again (default 2). Before each new try, the board is power cycled when its platform can (lean-bsp '
             'boards, through lean-hwbridge)'
    )
    parser.add_argument(
        '--reset-each-run', action='store_true',
        help='Power cycle the board before every run, not only before a new try'
    )
    parser.add_argument(
        '--keep-going', action='store_true',
        help='A run that still fails after its tries, or whose firmware does not build for the board (too large), is '
             'reported and left out, and the others go on: benchmark.py then exits with an error at the end. Without '
             'it, the first such run stops benchmark.py'
    )

    args = parser.parse_args()
    if args.sw_target:
        parser.error(f'--sw-target is replaced by --cores: use --cores {" ".join(args.sw_target)}')

    logformat = '%(asctime)s.%(msecs)03d %(levelname)s:\t%(message)s'
    logdatefmt = '%Y-%m-%d %H:%M:%S'
    logging.basicConfig(level=args.log_level, format=logformat, datefmt=logdatefmt)

    if args.tables_only:
        if not args.out:
            parser.error('--tables-only needs --out DIR')
        round_outputs.build(args.out, sanity_tv=args.sanity_tv, log=logging.info)
        exit(0)

    def get_names(c):
        return [x['name'] for x in c]

    #- detect hw platforms
    if args.hw_platform:
        hwp = args.hw_platform
    else:
        hwp = glob.glob(os.path.join('hardware-platforms','*.py'))
        logging.info(f'Detected hardware platforms: {hwp}')
    #refine hw_platforms: each entry can be 
    # - a path to a python file describing the platform
    # - a name, i.e., 'pico2'
    hw_platforms = []
    for i in range(len(hwp)):
        original = hwp[i]
        org = original
        if os.path.exists(org) and org.endswith('.py'):
            #it is a path
            manifest = org
            name = os.path.basename(org)[:-3]
        else:
            #it is a name
            name = org
            p = os.path.join('hardware-platforms',f'{name}.py')
            if not os.path.exists(p):
                m = f'HW platform {name}: {p} does not exist'
                logging.error(m)
                raise RuntimeError(m)
            manifest = p
        if not os.path.exists(manifest):
            m = f'HW platform {name} discarded: {manifest} does not exist'
            logging.warning(m)
            continue
        params = runpy.run_path(manifest)
        hw_platform = {'name':name, 'helper': params['helper']}
        logging.debug(f'{original} -> {hw_platform}')
        hw_platforms.append(hw_platform)
    logging.info(f'Valid hardware platforms: {get_names(hw_platforms)}')
    if len(hw_platforms) == 0:
        logging.error('Need at least one hardware platform')
        exit(-1)
    
    #- detect sw_libs
    if args.lib:
        libs = args.lib
    else:
        libs = glob.glob(os.path.join('crypto-libraries','*.py'))
        logging.info(f'Detected crypto libraries: {libs}')
    #refine sw_libs: each entry can be 
    # - a path to a python file describing the lib
    # - a name, i.e., 'dilithium-lowram'
    #   or the name of an external library, i.e., 'foo' for external-libs_git_ignore/foo/foo.py

    sw_libs = []
    for i in range(len(libs)):
        original = libs[i]
        org = original
        if os.path.exists(org) and org.endswith('.py'):
            #it is a path
            manifest = org
            name = os.path.basename(org)[:-3]
        else:
            #it is a name
            name = org
            p = os.path.join('crypto-libraries',f'{name}.py')
            if not os.path.exists(p):
                p_ext = os.path.join('external-libs_git_ignore',name,f'{name}.py')
                if not os.path.exists(p_ext):
                    m = f'SW library {name}: neither {p} nor {p_ext} exist'
                    logging.error(m)
                    raise RuntimeError(m)
                p = p_ext
            manifest = p
        if not os.path.exists(manifest):
            m = f'SW library {name} discarded: {manifest} does not exist'
            logging.warning(m)
            continue
        params = runpy.run_path(manifest)
        sw_lib = {'name':name, 'path':manifest, 'helper': params['helper']}
        logging.debug(f'{original} -> {sw_lib}')
        sw_libs.append(sw_lib)
    logging.info(f'Valid software libraries (preliminary): {get_names(sw_libs)}')
    if len(sw_libs) == 0:
        logging.error('Need at least one software library')
        exit(-2)

    #- detect core sets: the cores the library may use, the caller first (cores.py)
    try:
        declared_core_sets = []
        for hwp in hw_platforms:
            for c in hwp['helper'].core_sets():
                cores_module.parse(c)
                if c not in declared_core_sets:
                    declared_core_sets.append(c)
        if args.cores:
            core_sets = list(dict.fromkeys(args.cores))
            for c in core_sets:
                cores_module.parse(c)
                if c not in declared_core_sets:
                    logging.error(f'Core set "{c}" is not one of the selected hardware platforms, which have: {", ".join(declared_core_sets)}')
                    exit(-3)
        else:
            # by default the sets of one core
            core_sets = [c for c in declared_core_sets if cores_module.count(c) == 1]
    except cores_module.CoreSetError as e:
        logging.error(e)
        exit(-3)
    if len(core_sets) == 0:
        logging.error('Need at least one core set')
        exit(-3)

    def lib_supports_cores(helper, core_set, algo):
        # optional: a library that can use several cores says for which sets; the others run on one core, the
        # one of a software target they are built for
        supports_cores = getattr(helper, 'supports_cores', None)
        if supports_cores:
            return supports_cores(core_set, algo)
        return cores_module.count(core_set) == 1 and cores_module.caller(core_set) in helper.sw_targets()

    usable_core_sets = []
    for lib in list(sw_libs):
        # check there is at least one core set which is supported
        found = False
        for c in core_sets:
            if any(lib_supports_cores(lib['helper'], c, a) for a in lib['helper'].algorithms()):
                found = True
                if c not in usable_core_sets:
                    usable_core_sets.append(c)
        if not found:
            one_core = [c for c in core_sets if cores_module.count(c) > 1 and cores_module.caller(c) in lib['helper'].sw_targets()]
            if one_core:
                # not a limitation to warn about: its results on these sets are those on their first core
                logging.info(f'SW library {lib['name']} discarded: it uses one core, its results on {", ".join(one_core)} are those on {", ".join(dict.fromkeys(cores_module.caller(c) for c in one_core))}')
            else:
                logging.warning(f'SW library {lib['name']} discarded because it does not support any of the selected core sets ({", ".join(core_sets)})')
            sw_libs.remove(lib)
    if len(sw_libs) == 0:
        logging.error('Need at least one software library')
        exit(-3)
    # Keep only the core sets which are useful, i.e., there is at least one lib on one platform that needs it
    core_sets = [c for c in core_sets if c in usable_core_sets]
    logging.info(f'Core sets: {core_sets}')

    algos = set()
    for lib in sw_libs:
        for algo in lib['helper'].algorithms():
            algos.add(algo)
    if args.algo:
        for a in args.algo:
            if a not in algos:
                logging.error(f'Algorithm "{a}" is not supported by any of the selected software libraries {sw_libs}')
                exit(-5)
        algos = set(args.algo)
    logging.info(f'Algorithms: {algos}')

    psets = args.pset
    if psets:
        if len(algos) > 1:
            logging.error(f'--pset cannot be used because several algorithms are selected ({len(algos)})')
            exit(-4)
        # check specified psets exist for the selected algo
        for p in psets:
            a = first(algos)
            if p not in algorithms_catalog[a].psets():
                logging.error(f'"{p}" in not a valid parameter set for algorithm "{a}"')
                exit(-6)
    
    # goals: each library is benchmarked with those of the requested goals it has for the algorithm (all of
    # its goals when none is requested)
    goals = list(dict.fromkeys(args.goal)) if args.goal else None
    try:
        def lib_goals(lib, algo):
            all_goals = goals_module.goals_of(lib['helper'], algo)
            if goals is None:
                return all_goals
            return [g for g in goals if g in all_goals]

        # every goal of the selected libraries must be a standard one, whatever is requested
        for lib in sw_libs:
            for a in lib['helper'].algorithms():
                goals_module.goals_of(lib['helper'], a)

        # final pass on software libraries: remove the ones with nothing to benchmark
        useful_sw_libs = []
        for lib in sw_libs:
            if any(lib_goals(lib, a) for a in algos):
                useful_sw_libs.append(lib)
            else:
                logging.info(f'"{lib['name']}" discarded: none of the selected goals for the selected algorithms')
        sw_libs = useful_sw_libs
        for g in goals or []:
            if not any(g in lib_goals(lib, a) for lib in sw_libs for a in algos):
                logging.error(f'No selected software library has the goal "{g}" for {", ".join(sorted(algos))}')
                exit(-9)
        logging.info(f'Valid software libraries: {get_names(sw_libs)}')
        if len(sw_libs) == 0:
            logging.error('Need at least one software library')
            exit(-2)

        # options: a tool to tune what goes into a goal, for one library and one goal at a time
        opts = goals_module.parse_opts(args.opt)
        if opts:
            if len(sw_libs) != 1 or goals is None or len(goals) != 1:
                logging.error(f'--opt needs exactly one library (--lib) and one goal (--goal): got {len(sw_libs)} libraries and {len(goals or [])} goals')
                exit(-10)
            for a in algos:
                if lib_goals(sw_libs[0], a):
                    goals_module.check_opts(sw_libs[0]['helper'], a, opts)
    except goals_module.GoalError as e:
        logging.error(e)
        exit(-9)
    opts_str = goals_module.opts_string(opts)

    def tool(cwd, *cmd, capture=False):
        if cwd:
            logging.info(f'Executing from {cwd}: {' '.join(cmd)}')
        else:
            logging.info(f'Executing {' '.join(cmd)}')
        logging.debug(f'cwd={cwd}, cmd={cmd}')
        if args.dry_run:
            return '',0
        else:
            out,res = invoke_tool(cwd, *cmd, capture=capture)
            if res != 0:
                raise RuntimeError(res)
            return out,res

    def process_cmd(full_cmd, root, capture=False):
        out = None
        if full_cmd:
            cwd = None
            if 'dir' in full_cmd:
                cwd=full_cmd['dir']
                if os.path.relpath(cwd) == cwd:
                    # if cwd is relative, make it relative to the path of the manifest
                    cwd=os.path.join(root,cwd)
            if cwd is None:
                cwd=root
            out,res = tool(cwd,*full_cmd['cmd'], capture=capture)
            logging.debug(out)
            if res != 0:
                raise RuntimeError(res)
        else:
            logging.debug('process_cmd: full_cmd is None')
        return out

    link_ext_dict = runpy.run_path('link_ext.py')
    def link_ext():
        logging.debug('link_ext()')
        if not args.dry_run:
            link_ext_dict['main']()
    
    format_result_dict = runpy.run_path('format_results.py')
    def format_result(target,algo,format,*,
         root='.',
         lib=None,
         pset=None,
         op=None,
         hw_platform=None,
         sanity_tv=False,
         file=None):
        logging.debug(f'format_result({target},{algo},{format},{root},{lib},{pset},{op},{hw_platform},{sanity_tv},{file})')
        if not args.dry_run:
            file = open(file,'w')
            format_result_dict['main'](target,algo,format,
                                       root=root,
                                       args_lib=lib,
                                       args_pset=pset,
                                       args_op=op,
                                       args_hw_platform=hw_platform,
                                       args_sanity_tv=sanity_tv,
                                       file=file)

    # extra build options, the same for the library under test and for the STUB build that gives its footprint
    buildit_options = ['-DSANITY_TV=1'] if args.sanity_tv else []

    def run_on_board(hwp, hwp_path, swt, expected):
        """One try on the board of the firmware just built: load it, run it, read its results (get-results).
        expected: the info fields that name the build (check_results_of_build). Returns the result file get-results
        wrote, None in a dry run. Raises RunFailed."""
        logging.info('load firmware')
        try:
            process_cmd(hwp.load_cmd(swt), hwp_path)
        except (RuntimeError, subprocess.CalledProcessError) as e:
            manual = getattr(e, 'returncode', None) == LBSP_EXIT_MANUAL
            raise RunFailed(f'Hardware platform failed to load the firmware ({e})'
                            + ('; it needs a manual step, see above' if manual else ''), -12, manual) from None

        device = args.device
        if device is None:
            logging.info('find device')
            for _trials in range(0,6):
                try:
                    device = process_cmd(hwp.com_device_cmd(),hwp_path,capture=True).strip()
                    break
                except:
                    time.sleep(1)
            if device is None:
                raise RunFailed('Could not find communication device, use "--device=" to specify it.', -13)

        logging.info('run firmware')
        # The run command must complete before the host starts listening.
        # Loading the firmware already left an instance running, so a host
        # started in parallel handshakes with that one instead of with the
        # instance this reset is about to start -- and on the m5531 that
        # post-load instance boots while pyocd is still detaching, i.e. with
        # DEMCR.TRCENA cleared under it, so every cycle count reads 0.
        p1 = Process(target=process_cmd, args=[hwp.run_cmd(swt),hwp_path])
        p1.start()
        p2 = None
        def p1_join():
            p1.join()
            if p1.exception:
                error,trace = p1.exception
                logging.error(trace)
                if p2 is not None:
                    p2.terminate()
                    p2.join()
                raise RunFailed('Hardware platform failed to run the firmware', -7)
        if(not hwp.run_in_parallel):
            p1_join()
        pickles_before = set(glob.glob('*.pickle'))  # get-results' own is the one that appears
        p2 = Process(target=tool,args=[None,'./get-results',device,'--device-timeout=180','--write=1',f'--sync-timeout={args.sync_timeout}'])
        p2.start()
        if(hwp.run_in_parallel):
            p1_join()
        p2.join()
        if p2.exception:
            error,trace = p2.exception
            logging.error(trace)
            raise RunFailed('An exception occured in lean_benchmark.py', -8)
        if args.dry_run:
            return None
        problem = check_results_of_build(pickles_before, expected)
        if problem:
            raise RunFailed(problem, -11)
        return (set(glob.glob('*.pickle')) - pickles_before).pop()

    def reset_board(hwp):
        """Power cycles the board when its platform can (reset_board() of its helper), before a new try."""
        reset = getattr(hwp, 'reset_board', None)
        if reset is None:
            return
        logging.info('power cycle the board')
        if not args.dry_run:
            reset()

    # --out: the runs that gave results, the chip and the versions of each platform; --keep-going: the failed runs
    runs_done, chips, platform_versions, failures = [], {}, [], []
    out_files = []
    for hwp_dict in hw_platforms:
        hwp = hwp_dict['helper']
        hwp_name = hwp_dict['name']
        hwp_path = hwp.path
        hwp_core_sets = hwp.core_sets()
        # the software targets the board's firmware is built for: the callers of its core sets
        hwp_sw_targets = list(dict.fromkeys(cores_module.caller(c) for c in hwp_core_sets))
        for core_set in core_sets:
            if core_set not in hwp_core_sets:
                logging.info(f'{hwp_name} has no core set {core_set}, skipped')
                continue
            # the software target (compiler target) of the caller: where the library is called and timed
            swt = cores_module.caller(core_set)
            # the platform's name in the results (the firmware's hw_platform info field)
            round_hwp_name = hwp_name + (f'-{swt}' if len(hwp_sw_targets) > 1 else '')
            if args.out and round_hwp_name not in chips:
                chip_name = getattr(hwp, 'chip_name', None)
                chips[round_hwp_name] = chip_name() if chip_name else hwp_name
                versions = getattr(hwp, 'versions', None)
                platform_versions.append(f'  {round_hwp_name}:')
                platform_versions += [f'    {v}' for v in (versions(swt) if versions else ['?'])]
            for lib in sw_libs:
                lib_codename = lib['helper'].codename
                for algo in algos:
                    all_goals = lib_goals(lib, algo)
                    if not all_goals:
                        continue
                    if not lib_supports_cores(lib['helper'], core_set, algo):
                        if cores_module.count(core_set) > 1 and swt in lib['helper'].sw_targets():
                            logging.info(f'{lib['name']} uses one core for {algo}: on {core_set} its results are those on {swt}, skipped')
                        else:
                            logging.info(f'{lib['name']} does not support {algo} on {core_set}, skipped')
                        continue
                    # optional: a library can restrict an algorithm to some software targets
                    supports_algo = getattr(lib['helper'], 'supports_algo', None)
                    if supports_algo and not supports_algo(swt, algo):
                        logging.info(f'{lib['name']} does not support {algo} on {swt}, skipped')
                        continue
                    # build parameters of the library under test only, not of its STUB build
                    lib_build_params = []
                    # optional: a library that runs only on an STM32 (STM32PQC) gets the board's STM32 family, for
                    # what it must set up itself (common/stm32pqc_ll.c)
                    if getattr(lib['helper'], 'stm32_only', False):
                        stm32_family = getattr(hwp, 'stm32_family', None)
                        if not stm32_family:
                            logging.info(f'{lib['name']} runs only on an STM32, {hwp_name} is not one: skipped')
                            continue
                        lib_build_params.append(f'STM32PQC_FAMILY={stm32_family}')
                    # optional: build parameters of the board (e.g. a smaller stack window for little RAM)
                    lib_build_params += getattr(hwp, 'build_params', [])
                    if psets is None:
                        all_psets = algorithms_catalog[algo].psets()
                    else:
                        all_psets = psets

                    #args.dry_run=True
                    # build and run benchmark    
                    built_variants = []
                    for goal in all_goals:
                        # optional: a library can restrict a goal to some software targets
                        supports = getattr(lib['helper'], 'supports', None)
                        if supports and not supports(swt, goal, algo):
                            logging.info(f'{lib['name']} does not support goal "{goal}" on {swt}, skipped')
                            continue
                        for pset in all_psets:
                            
                            logging.info(f'{hwp_name}, {core_set}, {lib['name']}, {algo}, {goal}{" with " + opts_str if opts_str else ""}, {pset}')
                            pset_code = algorithms_catalog[algo].pset_code(pset)

                            # what is built, for the library under test and for the STUB build: buildit's 5th
                            # argument is the CMake preset
                            build_params = ['minSizeRel', f'GOAL={goal}']
                            if opts_str:
                                build_params.append(f'GOAL_OPTS={opts_str}')
                            if core_set != swt:
                                build_params.append(f'CORES={core_set}')

                            logging.info('build library')
                            build_cmd = call_accepted(lib['helper'].build_cmd, swt, goal, pset_code, algo,
                                                      opts=dict(opts), cores=core_set, hw_platform=hwp_name)
                            process_cmd(build_cmd,lib['helper'].path)

                            link_ext()

                            logging.info('build crypto-benchmark')
                            out,res = tool(None, './buildit',f'on/{swt}',algo,pset_code,lib_codename,*build_params,*lib_build_params,*buildit_options)
                            
                            logging.info('build firmware')
                            what = f'{hwp_name}, {core_set}, {lib['name']}, {algo}, {goal}, {pset}'
                            try:
                                process_cmd(call_accepted(hwp.build_cmd, swt, core_set=core_set),hwp_path)
                            except (RuntimeError, subprocess.CalledProcessError):
                                # the board's firmware does not build: typically, it does not fit the board's memory
                                if not args.keep_going:
                                    raise
                                logging.error(f'{what}: the firmware does not build for the board (too large?): left out')
                                failures.append(f'{what}: the firmware does not build for the board (too large?)')
                                continue

                            expected = {'algo': algo, 'pset': str(pset_code), 'crypto_lib': lib_codename,
                                        'goal': goal, 'goal_opts': opts_str, 'cores': core_set}
                            # a platform may run each firmware several times (its helper's launches, e.g. the host:
                            # hardware-platforms/linux-host.py), the runs of one batch then count as one run, each
                            # test case for its fastest trial in all of them (format_results.py, merge_launches)
                            launches = 1 if args.dry_run else max(1, int(getattr(hwp, 'launches', 1)))
                            result_files = []
                            for launch in range(launches):
                                if launches > 1:
                                    logging.info(f'launch {launch + 1} of {launches}')
                                attempt, failure = 0, None
                                while True:
                                    if attempt or args.reset_each_run:
                                        reset_board(hwp)
                                    try:
                                        result_file = run_on_board(hwp, hwp_path, swt, expected)
                                        failure = None
                                        break
                                    except RunFailed as e:
                                        failure = e
                                        logging.error(e)
                                        attempt += 1
                                        if e.manual:
                                            logging.error('a manual step is needed (lean-hwbridge not reachable?): no '
                                                          'new try, and no other run, until it is done')
                                            exit(e.code)
                                        if attempt > args.retries:
                                            break
                                        logging.warning(f'the run failed: try {attempt + 1} of {args.retries + 1}')
                                if failure:
                                    break
                                result_files.append(result_file)
                            if failure:
                                # a batch is whole or not at all: the launches done are set aside
                                for done_file in result_files:
                                    if done_file:
                                        os.replace(done_file, done_file + '.stale')
                                if not args.keep_going:
                                    logging.error(f'{what}: failed {attempt} times')
                                    exit(failure.code)
                                failures.append(f'{what}: failed {attempt} times on the board: {failure}')
                                continue
                            if launches > 1:
                                tag_launches(result_files)

                            # build stub target for static memory sizes
                            logging.info('build crypto-benchmark STUB for size')
                            # the board's build parameters too (e.g. KEM_STREAM): the footprint compares firmwares with the
                            # same harness
                            out,res = tool(None, './buildit',f'on/{swt}',algo,pset_code,'STUB',*build_params,
                                           *getattr(hwp, 'build_params', []),*buildit_options)

                            # the ELF files are named after the goal, or custom_<hash> with options
                            built_variants.append((goals_module.goal_id(goal, opts),pset_code))
                            for result_file in (result_files if args.out else []):
                                if not result_file:  # dry run
                                    continue
                                goal_id = goals_module.goal_id(goal, opts)
                                runs_done.append({'result': result_file, 'elfs': [
                                    f'build/{core_set}/crypto-benchmark-{name}-{goal_id}-{algo}-{pset_code}.elf'
                                    for name in (lib_codename, 'STUB')]})
                    #args.dry_run=False
                    if args.dry_run:
                        continue
                    # compute sizes
                    logging.info('Compute size')
                    # the ELF files of a core set are in its own folder (cmake/generic_binary.cmake)
                    outdir = f'build/{core_set}'
                    # only report on what this run actually built: leftover elf files from
                    # previous runs (other algos, or runs which died before the STUB build)
                    # would otherwise end up in sizes.txt without their STUB counterpart
                    elf_files = []
                    for built_goal,built_pset_code in built_variants:
                        elf_files += glob.glob(f'{outdir}/crypto-benchmark-{lib_codename}-{built_goal}-{algo}-{built_pset_code}.elf')
                        elf_files += glob.glob(f'{outdir}/crypto-benchmark-STUB-{built_goal}-{algo}-{built_pset_code}.elf')
                    if len(elf_files) == 0:
                        logging.warning(f'No elf file built for {algo} on {swt} with {lib['name']}, skipping size report')
                        continue
                    out,res = tool(None, 'size',*elf_files,capture=True)
                    with open(f'{outdir}/sizes.txt','w') as f:
                        print(out,file=f)
                    file_name = f'{lean_benchmark.get_timestamp()}-{hwp_name}-{core_set}-{lib['name']}-{algo}.csv'
                    # hw_platform string as reported by the firmware in its info fields:
                    # platforms supporting several sw targets append the one they were built
                    # for. Must not modify hwp_name itself, it is reused by the next sw target.
                    fw_hwp_name = hwp_name
                    if len(hwp_sw_targets) > 1:
                        fw_hwp_name += f'-{swt}'
                    logging.info('Formating results')
                    format_result(core_set,algo,'csv',lib=[lib_codename],hw_platform=fw_hwp_name,sanity_tv=args.sanity_tv,file=file_name)
                    out_files.append(file_name)
    logging.info(f'All benchmark done, see output files:\n\t{'\n\t'.join(out_files)}')
    if failures:
        logging.error(f'{len(failures)} run(s) left out:\n\t' + '\n\t'.join(failures))
    if args.out:
        if args.dry_run:
            logging.info(f'--out: the round would go to {args.out}')
        elif runs_done:
            round_outputs.collect(args.out, runs_done, chips, versions_text(sw_libs, platform_versions))
            round_outputs.build(args.out, sanity_tv=args.sanity_tv, log=logging.info)
        else:
            logging.warning(f'--out: no run gave results, {args.out} is left as it was')
    if failures:
        exit(-15)
    
                            
                            
                            