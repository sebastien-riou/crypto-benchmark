# Benchmarking using Renode

Benchmarking without a board, on the CPUs Renode emulates, and reading the results Renode logs. Benchmarking on
a board is in [BENCHMARKING.md](BENCHMARKING.md), debugging in Renode in [DEBUGGING.md](DEBUGGING.md).

Using renode is like using a physical board except that the communication is strictly one way (Renode -> uart log file).
To achieve this, build must be done with `-DRAW_COM=1`.

## Single algorithm and parameter set
````
./build-all-targets mldsa 44 OPEN_SOURCE smallram minSizeRel -DRAW_COM=1
./test-renode
./show-all-uart-results --details=0
````

This benchmark a default aglorithm with its default parameter set (ML-DSA-44). 
It try to run the following simulations:
- cortex-m3
- cortex-m33
- rv32imc
- rv64imc

You can tweak that by editing [renode.robot](renode.robot).

It uses the latest binaries built for those target CPUs.

## ML-DSA, all parameter sets
````
./renode-benchmark-mldsa
````

This successively build and benchmark all parameter sets for ML-DSA.
You can optionally specify:

- a crypto-library
  - `MLDSA_NATIVE`
  - `OPEN_SOURCE`
  - `PQSHIELD`
  - `STM32PQC`
  - `WOLFSSL`
- an [optimization goal](GOALS.md), by default the library's `balanced` goal, or its first goal when it has none

The output is a set of files `renode-mldsa-benchmark-*-*-*.csv`. You can display them in terminal using:
````
./show-all-results
````

You should get something like:
````
renode-mldsa-benchmark-cortex-m33-OPEN_SOURCE-smallram.csv
Performance for a 69-byte message and zero-length context (in million cycles).                                                                       
Implementation                                                                  Level                                Operation  Minimum  Average(a)  Worst observed(b)
pqcrystals-lowram-smallram                                                       44                                   key-exp     1.92     1.97        2.01
pqcrystals-lowram-smallram                                                       44                                   sign        3.47    11.23       230.40
pqcrystals-lowram-smallram                                                       44                                   verify      2.76     2.77        2.78
pqcrystals-lowram-smallram                                                       65                                   key-exp     3.74     3.74        3.74
pqcrystals-lowram-smallram                                                       65                                   sign        5.68    20.98       444.43
pqcrystals-lowram-smallram                                                       65                                   verify      4.91     4.92        4.93
pqcrystals-lowram-smallram                                                       87                                   key-exp     6.13     6.26        6.38
pqcrystals-lowram-smallram                                                       87                                   sign        9.23    27.56       550.51
pqcrystals-lowram-smallram                                                       87                                   verify      8.50     8.52        8.54
(a): Match long term average for sign.                                                                                                               
(b): Probability of occurrence is 2^-37 for sign.                                                                                                    
Memory footprint for key generation                                              signing and verification (in KiB).                                  
Implementation                                                                  Level                                Stack      Heap     Static RAM      Flash
pqcrystals-lowram-smallram                                                       44                                    5.19       0.00     3.77       12.52 
pqcrystals-lowram-smallram                                                       65                                    6.69       0.00     5.84       11.96 
pqcrystals-lowram-smallram                                                       87                                    8.19       0.00     7.30       12.21 
-----------------------------------------------------------------------------------------------------------------------------------------------------------------------
-----------------------------------------------------------------------------------------------------------------------------------------------------------------------renode-mldsa-benchmark-cortex-m3-OPEN_SOURCE-smallram.csv
Performance for a 69-byte message and zero-length context (in million cycles).                                                                       
Implementation                                                                  Level                                Operation  Minimum  Average(a)  Worst observed(b)
pqcrystals-lowram-smallram                                                       44                                   key-exp     1.92     1.97        2.01
pqcrystals-lowram-smallram                                                       44                                   sign        3.51    11.33       232.38
pqcrystals-lowram-smallram                                                       44                                   verify      2.76     2.77        2.78
...
````


----
**NOTE**

- PQSHIELD, STM32PQC and WOLFSSL require additional setup.
----

## ML-KEM
````
./renode-benchmark-mlkem
````

Same as above for ML-KEM, limited to ML-KEM-512 for now.
You can optionally specify:

- a crypto-library
  - `MLKEM_NATIVE` (goal `fast`)
  - `PQSHIELD` (default, goal `balanced` or `fast`)
  - `WOLFSSL` (goal `smallram`, `smallcode`, `balanced` or `fast`)
- an optimization goal

The external library must be built for each target beforehand (for WolfSSL: `python3 goals.py build WOLFSSL <target> mlkem 768 <goal>`, then `python3 link_ext.py`), targets for which it is not available are skipped.
`STM32PQC` is not supported: it runs only on STM32 hardware.

The output is a set of files `renode-mlkem-benchmark-*-*-*.csv`.

## Display raw results

````
./show-all-uart-results --details=0
````

You should get something like:
````
$ ./show-all-uart-results --details=0
+ for i in lbmk-uart-*.log
+ pipenv run python ../lean-benchmark/lean_benchmark.py --write=0 --uart-log lbmk-uart-cortex-m33.log --details=0
hw_platform: cortex-m33
sw_target_cpu: cortex-m33
mldsa_pset: 87
impl_name: pqcrystals-mldsa-lowram
sw_version: 0.0.7-15-g4d92b8d-dirty-untracked
tv_name: mldsa87-m69-h7D444798
84 records
Consolidated stats for mldsa_gen_key-mldsa_gen_key:
        Min cycles: 6.1M
        Ave cycles: 6.3M
        Max cycles: 6.4M
        Max stack:  3.88 KiB (3976 bytes)
        Max heap:   0 bytes
Consolidated stats for mldsa_sign-mldsa_sign69:
        Min cycles: 9.2M
        Ave cycles: 27.6M
        Max cycles: 550.5M
        Max stack:  8.19 KiB (8384 bytes)
        Max heap:   0 bytes
Consolidated stats for mldsa_verify-mldsa_verify69:
        Min cycles: 8.5M
        Ave cycles: 8.5M
        Max cycles: 8.5M
        Max stack:  2.87 KiB (2936 bytes)
        Max heap:   0 bytes
Consolidated stats for mldsa_sign-mldsa_sign10K:
        Min cycles: 10.1M
        Ave cycles: 10.1M
        Max cycles: 10.1M
        Max stack:  8.19 KiB (8384 bytes)
        Max heap:   0 bytes
Consolidated stats for mldsa_verify-mldsa_verify10K:
        Min cycles: 9.4M
        Ave cycles: 9.4M
        Max cycles: 9.4M
        Max stack:  2.87 KiB (2936 bytes)
        Max heap:   0 bytes

+ for i in lbmk-uart-*.log
+ pipenv run python ../lean-benchmark/lean_benchmark.py --write=0 --uart-log lbmk-uart-cortex-m3.log --details=0
hw_platform: cortex-m3
sw_target_cpu: cortex-m3
mldsa_pset: 87
impl_name: pqcrystals-mldsa-lowram
sw_version: 0.0.7-15-g4d92b8d-dirty-untracked
tv_name: mldsa87-m69-h7D444798
...
````

## Import UART log result in Python
The following create pickle files with all data

````
./show-all-uart-results --write=1
````

The pickle files can be imported in any Python script using the `pickle` module.
See [lean-benchmarck README.md](https://github.com/sebastien-riou/lean-benchmark)
