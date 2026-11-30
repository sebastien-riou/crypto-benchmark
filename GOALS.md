# Optimization goals

What the goals of a library mean, and how whoever integrates a library finds what goes into each. What each
library's goals select is in [LIBRARIES.md](LIBRARIES.md).

A library is benchmarked for one or several goals. A goal names what an application needs most; it has the same meaning for every library and algorithm:

| Goal | Use case | What the library is configured for |
|---|---|---|
| `smallram` | RAM is the scarce resource | Least RAM (static, stack and heap), then least flash; speed last |
| `smallcode` | Flash is the scarce resource | Least flash (code, constants, initial values of data), then least RAM; speed last |
| `balanced` | No dominant constraint | What one would ship by default on a typical MCU: no extreme in any of the three |
| `fast` | Time or energy per operation matters most | Fewest cycles; RAM and flash unconstrained |

For every goal the library runs in constant time with respect to secrets where it offers that, with its standard API.

Which options of a library, compiler flags included, serve a goal best on a target is the choice of whoever integrates the library: it is written in its manifest ([crypto-libraries](crypto-libraries)), its build and its glue (`impl_*.h`).
A library provides only the goals it has a distinct configuration for. `python3 goals.py list` shows the goals of every library.

`benchmark.py --goal fast smallram` benchmarks each library with those of these goals it has; without `--goal`, with all its goals.
The scripts that take one goal (`buildit`, `build-all-targets`, `renode-benchmark*`) use the library's `balanced` goal when none is given, or its first goal when it has no `balanced`.

Results made before these goals keep the names they had: `small` meant `smallram` or `smallcode` depending on the library and the algorithm.

## Tuning a goal
This is for whoever integrates a library, to find out what should go into a goal.
A manifest can declare options (`options(algo)`): the knobs of the library that a goal sets, and the variants it does not use.
`--opt` overrides them for one library and one goal:
````
pipenv run python benchmark.py --hw-platform pico2 --lib mldsa-native --algo mldsa --goal fast --opt opt=-O3
````

Such a build is not the goal anymore. Its results are reported as `<library>-custom[n]`, with a note giving the goal it starts from and the options, and they are kept apart from the results of the goal itself, footprint included.
Once the best options are known, they belong in the goal's definition in the manifest: `custom` is for experiments, not for results to publish.

An option is `<key>=<value>`, the value without space, comma or quote. `python3 goals.py list` shows the options of every library.
A manifest that knows the values its options take checks them before anything is built (`check_options(algo, opts)`, which raises `ValueError`).
With `buildit`, the options are one argument: `GOAL_OPTS=opt=-O3,reduce_ram=1`.
A library built in its own repository is built first, with the same options: `python3 goals.py build <CRYPTO_LIB> <target> <algo> <pset> <goal> [<options>]`, then `python3 link_ext.py` (`benchmark.py` does both).
