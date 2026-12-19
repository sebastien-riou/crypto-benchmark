class MlkemNative:

    @staticmethod
    def sw_targets():
        # the targets of mldsa-native, see mldsa-native.py
        return [
            'cortex-m3',
            'cortex-m4',
            'cortex-m7',
            'cortex-m33',
            'cortex-m52',
            'cortex-m55',
            'rv32imc',
            'rv32imcb',
            'rv64imc',
            'rv64imac',  # PolarFire SoC E51
            'rv64gc',  # PolarFire SoC U54
            'native',  # the host (x86-64): with its AVX2 backends, see libmlkem-lbmk/CMakeLists.txt
            ]

    @staticmethod
    def algorithms():
        # fast: MLK_CONFIG_SERIAL_FIPS202_ONLY and -Os, the fastest configuration measured on microcontrollers; on
        # native, the 4-way AVX2 Keccak and -O3 (see libmlkem-lbmk/CMakeLists.txt)
        return {
            'mlkem':['fast'],
        }

    @staticmethod
    def options(algo):
        # read by libmlkem-lbmk/CMakeLists.txt
        return {
            'opt': 'compiler optimization flag, e.g. -O3 (default -Os; -O3 on native)',
            'march': 'native only: the -march of mlkem-native (default x86-64-v3, which its AVX2 backends need)',
            'serial_fips202': '1: MLK_CONFIG_SERIAL_FIPS202_ONLY, 0: the 4-way Keccak (default 1; 0 on native)',
        }

    def __init__(self):
        self.sw_target = None
        self.codename = 'MLKEM_NATIVE'
        self.path = '../mlkem-native'

    def build_cmd(self,sw_target,goal,pset,algo):
        self.sw_target = sw_target
        # nothing to build here: crypto-benchmark compiles the sources itself, see libmlkem-lbmk/CMakeLists.txt
        return None


helper = MlkemNative()
