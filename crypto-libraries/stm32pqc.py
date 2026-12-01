class Stm32pqc:

    @staticmethod
    def sw_targets():
        # the cores with a libSTM32Cryptographic_CM<n>.a in the STM32 Cryptographic package (V5), see
        # cmake/stm32_cryptographic.cmake. There is no Cortex-M52 library.
        # The library runs only on STM32 devices.
        return [
            'cortex-m0plus',  # AES only: ST's library for this core has no ML-KEM or ML-DSA
            'cortex-m3',
            'cortex-m4',
            'cortex-m7',
            'cortex-m33',
            'cortex-m55',
            'cortex-m85',
            #'rv32i',
            #'rv32imc',
            #'rv32imcb',
            #'rv64imc'
            ]

    @staticmethod
    def supports_algo(sw_target, algo):
        # ST's library for the Cortex-M0 and M0+ (libSTM32Cryptographic_CM0_CM0PLUS.a) has no ML-KEM or ML-DSA
        return sw_target != 'cortex-m0plus' or algo == 'aes'

    @staticmethod
    def algorithms():
        return {
            # smallram: the library's low RAM signing and verification
            'mldsa':['smallram','balanced'],
            'mlkem':['balanced'],
            # smallcode: the library's small AES (small tables)
            'aes':['smallcode','fast'],
        }
    
    def __init__(self):
        self.sw_target = None
        self.codename = 'STM32PQC'
        self.path = 'STM32_Cryptographic'
        # benchmark.py skips the boards that are not an STM32, and passes the others' family (stm32_family of the
        # hardware platform) to the build: cmox_ll_init switches on that family's CRC unit (common/stm32pqc_ll.c)
        self.stm32_only = True
    
    def build_cmd(self,sw_target,goal,pset,algo):
        self.sw_target = sw_target
        return None

    def revision(self):
        """The firmware's lib_rev field (goals.py lib_rev): the package is not a git repository, so the version of
        the package, as its release notes give it ("V5.0.0 / <date>", the newest release first), e.g. "V5.0.0".
        "+" appended when a library file differs from the package's own lib/SHA1SUM (changed, replaced or
        missing), as for a git repository with local changes. "?" without the package or its release notes."""
        import hashlib, os, re
        # goals.py of the repository's root, which is in the path of every script that loads a manifest
        import goals as goals_module
        root = os.path.join(goals_module.ROOT, self.path)
        try:
            with open(os.path.join(root, 'Release_Notes.html'), encoding='utf-8', errors='replace') as f:
                newest = re.search(r'\bV(\d+\.\d+\.\d+)\s*/', f.read())
        except OSError:
            return '?'
        if newest is None:
            return '?'
        rev = 'V' + newest.group(1)
        lib = os.path.join(root, 'lib')
        try:
            with open(os.path.join(lib, 'SHA1SUM')) as f:
                sums = [line.split() for line in f if line.strip()]
            for digest, name in sums:
                with open(os.path.join(lib, name.lstrip('*')), 'rb') as a:
                    if hashlib.sha1(a.read()).hexdigest() != digest.lower():
                        return rev + '+'
        except (OSError, ValueError):
            return rev + '+'
        return rev

    
helper = Stm32pqc()