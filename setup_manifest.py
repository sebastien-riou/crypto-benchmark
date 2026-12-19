CORE = [
    {
        "name": "lean-benchmark",
        "host": "github",
        "path": "sebastien-riou/lean-benchmark",
        "default_tag": "v0.0.19",
        "recurse_submodules": True,
        "build": ["./build-all-targets debug", "./build-all-targets minSizeRel"],
    },
]

MINIMAL_DEMO = [
    {
        "name": "dilithium-lowram",
        "codename": "OPEN_SOURCE",
        "host": "github",
        "path": "sebastien-riou/dilithium-lowram",
        "default_tag": "crypto-benchmark-0.0.16",
        "recurse_submodules": True,
        "build": ["./build-all-targets"],
    },
]

ADDONS = {
    "crypto-libraries": [
        {
            "name": "wolfssl",
            "codename": "WOLFSSL",
            "host": "github",
            "path": "sebastien-riou/wolfssl",
            # the fork: wolfSSL with a change to configure.ac, which makes it build its Thumb-2 assembly for a
            # Cortex-M (the wolfSSL glue, impl_wolfssl.h, requires it). crypto-benchmark runs wolfSSL's own configure
            # (crypto-libraries/wolfssl.py); the fork's build scripts are not used. Once upstream's configure does
            # this, point here at wolfSSL/wolfssl and one of its commits.
            # Pinned by commit instead of default_tag: its last tag, crypto-benchmark-0.0.16, builds ML-DSA without
            # the Thumb-2 assembly
            "commit": "a240b14dda5460944d67974c68993e9f3d3c3417",
            "branch": "crypto-benchmark",  # for --version latest: the default branch (master) is upstream wolfSSL
            "recurse_submodules": False,
            "build": None,  # see repo's own README -- no proven single command
            "docs_hint": "wolfssl/README.md",
        },
        {
            "name": "PQRV",  # link_ext.py expects ../PQRV/libpqrv
            "codename": "PQRV",
            "host": "github",
            "path": "sebastien-riou/PQRV",
            "default_tag": "crypto-benchmark-0.0.16",
            "branch": "crypto-benchmark",  # for --version latest: the default branch (main) has no libpqrv
            "recurse_submodules": False,
            "build": ["./libpqrv/buildit rv32imcb rv32imc"],  # the only targets PQRV supports
        },
        {
            "name": "mldsa-native",
            "codename": "MLDSA_NATIVE",
            "host": "github",
            "path": "pq-code-package/mldsa-native",  # upstream, used unmodified
            # pinned by commit instead of default_tag: v2.0.0, the last release, predates the RV32IM NTT
            "commit": "ea97cc798b85dad1662bbe9aea4e7e3ec9c4bbbb",
            "branch": "main",
            "recurse_submodules": False,
            "build": None,  # compiled by crypto-benchmark itself, see libmldsa-lbmk/CMakeLists.txt
        },
        {
            "name": "mlkem-native",
            "codename": "MLKEM_NATIVE",
            "host": "github",
            "path": "pq-code-package/mlkem-native",  # upstream, used unmodified
            "commit": "def370229aa57d759e5779a27261086d5855aead",  # main, a snapshot like mldsa-native's
            "branch": "main",
            "recurse_submodules": False,
            "build": None,  # compiled by crypto-benchmark itself, see libmlkem-lbmk/CMakeLists.txt
        },
        {
            "name": "pqm4",
            "codename": "PQM4",
            "host": "github",
            "path": "mupq/pqm4",  # upstream, used unmodified
            # its last tag (SignatureRound1, 2024) predates the current ML-DSA code
            "commit": "0dd10ee5c4572bcf3abb80f46b997edc3055d48c",
            "branch": "master",
            "recurse_submodules": False,
            "submodules": ["mupq"],  # fips202 and the common headers; libopencm3 is not used
            "build": None,  # compiled by crypto-benchmark itself, see cmake/pqm4.cmake
        },
        {
            "name": "pqmicrolib-library",
            "codename": "PQSHIELD",
            "host": "gitlab.pqsh.net",
            "path": "engineering/sw/pqmicrolib/pqmicrolib-library",
            "default_tag": "crypto-benchmark-v0.0.19",
            "branch": "crypto-benchmark",  # for --version latest: presets/crypto-benchmark.json is not on the default branch
            "recurse_submodules": False,
            "internal": True,  # requires gitlab.pqsh.net access; clone may fail
            "build": None,
            "docs_hint": "pqmicrolib-library/BUILD.md",
        },
    ],
    # the boards: lean-bsp BSPs, cloned next to this repository where lean-bsp looks for them. initial-setup sets up
    # LEAN_BSP before the first of them, then builds a firmware per target with hardware-platforms/<helper_module>.py:
    # ML-DSA-44, or the setup_firmware an entry names.
    # Pinned by commit: lean-bsp's repositories have no tags.
    "hardware-platforms": [
        {
            "name": "lean-bsp-nucleo-u5a5",
            "host": "github",
            "path": "sebastien-riou/lean-bsp-nucleo-u5a5",
            "commit": "c27bc8721b1efa90be06b2c2c01db74962cee5b0",
            "helper_module": "nucleo-u5a5",
            "setup": None,
        },
        {
            "name": "lean-bsp-nucleo-l552",
            "host": "github",
            "path": "sebastien-riou/lean-bsp-nucleo-l552",
            "commit": "889bf54fa703de78295175ae78fe107102aedf48",
            "helper_module": "nucleo-l552",
            "setup": None,
        },
        {
            "name": "lean-bsp-numaker-m5531",
            "host": "github",
            "path": "sebastien-riou/lean-bsp-numaker-m5531",
            "commit": "c3d49e535b02d69c7ebd2c5975876808a363534b",
            "helper_module": "numaker-m5531",
            "setup": None,
        },
        {
            "name": "lean-bsp-pico2",
            "host": "github",
            "path": "sebastien-riou/lean-bsp-pico2",
            "commit": "3079783f9384a2d35d3add0dcbad337bfe713259",
            "helper_module": "pico2",
            "setup": ["./setup-pico-sdk"],  # idempotent: clones pico-sdk 2.2.0 next to it if missing
        },
        {
            "name": "lean-bsp-mpfs-disco-kit",
            "host": "github",
            "path": "sebastien-riou/lean-bsp-mpfs-disco-kit",
            "commit": "61f50ce4df43cc6b53462beeb96a13d0b734d0be",
            "helper_module": "mpfs-disco-kit",
            "setup": None,
        },
        {
            "name": "lean-bsp-nucleo-l011",
            "host": "github",
            "path": "sebastien-riou/lean-bsp-nucleo-l011",
            "commit": "34436fc6492f669dd4be8a5eba83104747000e077ace792ef1ff16f8ac1e84d7",  # SHA-256 object format
            "helper_module": "nucleo-l011",
            "setup": None,
            # the setup firmware (initial-setup): 2 KiB of RAM hold AES only. (algorithm, parameter set, goal)
            "setup_firmware": ("aes", "128", "smallcode"),
        },
        {
            # this machine as a board: the benchmark runs as a Linux process (x86-64, core cycles). The commit is on
            # the branch pin-and-uart-link; a pinned commit is fetched alone, from whichever branch holds it
            "name": "lean-bsp-linux-host",
            "host": "github",
            "path": "sebastien-riou/lean-bsp-linux-host",
            "commit": "c7671eb861b73db0a1582957e42b15eb6fa46063",
            "helper_module": "linux-host",
            "setup": None,
        },
    ],
}

# lean-bsp itself, which every hardware platform needs: set up once, before the first of them. Its build step installs
# `lbsp` with pipx, for benchmark.py; initial-setup's own firmware builds run it from this clone instead.
LEAN_BSP = {
    "name": "lean-bsp",
    "host": "github",
    "path": "sebastien-riou/lean-bsp",
    "commit": "aa1adfa86d696faee1f943aa8ca4d3aa38e207af",  # contract 1.9 (linux-host); knows 1.0 to 1.9
    "build": ["pipx install --editable ."],
}

MANUAL_ONLY = [
    {
        "name": "STM32_Cryptographic",
        "codename": "STM32PQC",
        "note": (
            "Proprietary ST STM32 Cryptographic middleware package (V5.0.0 "
            "or later, which includes ML-KEM and ML-DSA), not git-cloneable. "
            "Download X-CUBE-CRYPTOLIB from "
            "https://www.st.com/en/embedded-software/x-cube-cryptolib.html "
            "and extract it to STM32_Cryptographic/ "
            "at the crypto-benchmark repo root. See Setup.md."
        ),
    },
    {
        "name": "lean-hwbridge",
        "note": (
            "Serves the boards to benchmark.py (flash, reset, serial port). Set up the bench by hand, outside any "
            "sandbox, from a commit you have reviewed: see "
            "https://github.com/sebastien-riou/lean-hwbridge#set-up-the-bench-once-outside-any-sandbox"
        ),
    },
]

HOST_URL_TEMPLATES = {
    "github": {
        "https": "https://github.com/{path}.git",
        "ssh": "git@github.com:{path}.git",
    },
    "gitlab.pqsh.net": {
        "https": "https://gitlab.pqsh.net/{path}.git",
        "ssh": "git@gitlab.pqsh.net:{path}.git",
    },
}
