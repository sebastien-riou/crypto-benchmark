# External libraries

Benchmarking a library that is not part of this repository. The libraries this repository integrates are in
[LIBRARIES.md](LIBRARIES.md), the goals a manifest lists in [GOALS.md](GOALS.md).

An ML-DSA or ML-KEM library which shall not be part of this repository (e.g. not public) can be benchmarked from a folder `external-libs_git_ignore/<name>/` (`<name>` in lower case, git ignores that folder), containing:
- `<name>.py`: the manifest used by `benchmark.py`, same interface as the files in `crypto-libraries`. Its `codename` is the `CRYPTO_LIB` value, i.e., `<name>` in upper case.
- for ML-DSA:
  - `mldsa.cmake`: sets `EXTERNAL_MLDSA_ARCHIVES` to the list of archives to link (`TARGET_CPU` gives the target, e.g. `rv32imcb`) and optionally `EXTERNAL_INCLUDE_DIRS`. Like `libpqrv.a`, the archives must contain only `.obj` members.
  - `impl_mldsa.h`: the glue between [libmldsa-lbmk/source/core.c](libmldsa-lbmk/source/core.c) and the library, same interface as [libmldsa-lbmk/source/impl_pqrv.h](libmldsa-lbmk/source/impl_pqrv.h). `IMPL_NAME` is `<name>-<goal>`.
  - Prepared keys (optional, any ML-DSA implementation): a library that can prepare a key once (expand the matrix, transform the key vectors) and sign or verify with it many times defines `DSA_PREPARED_KEYS` to 1 and provides `dsa_sk_prepare(pset)` and `dsa_pk_prepare(pset)` (prepare the key pair of the last `dsa_gen_key_from_seed`), `dsa_sign_prepared` and `dsa_verify_prepared` (same arguments as `dsa_sign` and `dsa_verify`). The harness then also benchmarks both preparations after each key generation (operations `sk-prepare` and `pk-prepare`), and signs and verifies every message with the prepared keys as well (`sign-prepared`, `verify-prepared`). Signing is deterministic, so a prepared-key signature must equal the plain one (error `0x20000003` otherwise). Prepared keys kept in static variables of `impl_mldsa.h` count in the static RAM reported for the library.
- for ML-KEM: the same with `mlkem.cmake` (setting `EXTERNAL_MLKEM_ARCHIVES`) and `impl_mlkem.h` (same interface as [libmlkem-lbmk/source/impl_pqrv.h](libmlkem-lbmk/source/impl_pqrv.h)). Its `kem_encaps` must include the FIPS 203 section 7.2 modulus check and its `kem_decaps` the section 7.3 hash check, in the library or in `impl_mlkem.h` ([libmlkem-lbmk/source/core.c](libmlkem-lbmk/source/core.c) provides `kem_ek_modulus_ok` and `ERROR_EK_CHECK`, `KEM_DK_EK_OFFSET`, `kem_dk_hash_matches` and `ERROR_DK_CHECK` for the latter).

The goals of an external library are those its manifest lists in `algorithms()`, among the [optimization goals](GOALS.md): the manifest says which variant of the library serves each of them.
The other variants and the build options of the library are options (`options(algo)`, see [Tuning a goal](GOALS.md#tuning-a-goal)), not goals of their own.

What a build is for reaches every part of the integration:
- The manifest's `build_cmd(sw_target, goal, pset, algo)` may take more arguments, by name: `opts` (the options, a dictionary), `cores` (the core set) and `hw_platform`.
- In the `.cmake` files: `PSET`, `GOAL`, `GOAL_OPTS` (`k=v,k=v`; `goal_opt(<variable> <key> <default>)` reads one option), `GOAL_ID` (the goal, or `custom_<hash>` when there are options: a name for the folder of a build), `CORES` and `TARGET_CPU`.
- In the glue: `GOAL`, `GOAL_CUSTOM` (1 when there are options) and `N_CORES` (the number of cores of the set).
- Optional in the manifest: `supports_cores(cores, algo)` for a library that can use several cores, and `revision()` when the library is not the git repository at the manifest's `path` (the firmware reports the library's revision with the results).

The library is then selected like the others, e.g. `./buildit on/rv32imcb mldsa 44 <NAME> minSizeRel GOAL=<goal>` or `pipenv run python benchmark.py --hw-platform pico2 --lib <name> --algo mldsa`.
Use `-DEXTERNAL_LIBS_DIR=<path>` to look for external libraries in another folder.
