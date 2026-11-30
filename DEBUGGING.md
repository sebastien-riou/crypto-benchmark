# Debugging

Debugging a benchmark firmware in Renode or as a Linux program. To trace an address of a firmware back to the
source, see [MEASURES.md](MEASURES.md#instructions-with-data-dependent-timing).

## Debugging using Renode
It is setup for VSCode for the following targets:
- cortex-m3
- rv32imc
- rv32imcb (which has a bug, but we assume it is in Renode 1.16 implementation of B extension)
- rv64imc

Example debug build:
````
python3 link_ext.py --preset=debug
./testit on/cortex-m3 mldsa 44 OPEN_SOURCE debug GOAL=smallram
````

----
**NOTES**

- STM's CMake extension generates an error when launching debug, you can ignore it (or disable that extension for your workspace and restart VSCode)
- Make sure you use a debug build, launching debug on binaries without debug information does not work well in vscode: it just runs through anything without debug info.
----

## Debugging using Linux build
In one terminal:
````
python3 link_ext.py --preset=debug
./testit on/linux mldsa 44 OPEN_SOURCE debug GOAL=smallram
````

This should display a line starting with '`ptsname`:', that information is needed for next step.


On another terminal:
````
./get-results <ptsname>
````

Alternatively, if you do not need to get the benchmark results, you can use a single terminal:
````
./build/linux/mldsa/44/lbmk-test --printf
````
