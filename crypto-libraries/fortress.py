import os


class Fortress:
    """FN-DSA-512 verify of pqs-fw-fortress-rot: the firmware's verify set, prebuilt by ../fndsa-fortress
    (FNDSA_FORTRESS_DIR) from the firmware tree ../fortress-rot (FORTRESS_SRC), at -Os as the firmware's Release
    build: goal smallcode. Compiler: FNDSA_TC (llvm: Cerise LLVM, the Cerise ISA; gcc: GCC 15, rv32imc_zba_zbb,
    which runs on Cerise, Ibex and EL2; arm: arm-none-eabi-gcc, the Cortex-M3); by default gcc for rv32-ibex-arty
    and rv32-el2-arty, arm for cortex-m3-arty, and llvm for Cerise."""

    @staticmethod
    def sw_targets():
        return ['rv32-cerise-nocheri', 'rv32-ibex-arty', 'rv32-el2-arty', 'cortex-m3-arty']

    @staticmethod
    def algorithms():
        return {'fndsa': ['smallcode']}

    def __init__(self):
        self.sw_target = None
        self.codename = 'FORTRESS'
        self.path = os.environ.get('FNDSA_FORTRESS_DIR', '../fndsa-fortress')

    @staticmethod
    def source():
        return os.environ.get('FORTRESS_SRC', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                                                           'fortress-rot'))

    @classmethod
    def revision(cls):
        import goals
        return goals.git_revision(cls.source())

    @staticmethod
    def toolchain(sw_target):
        return os.environ.get('FNDSA_TC') or {'rv32-ibex-arty': 'gcc', 'rv32-el2-arty': 'gcc',
                                              'cortex-m3-arty': 'arm'}.get(sw_target, 'llvm')

    def build_cmd(self, sw_target, goal, pset, algo):
        self.sw_target = sw_target
        return {'cmd': ['make', f'TC={self.toolchain(sw_target)}', f'FW_ROOT={os.path.abspath(self.source())}']}


helper = Fortress()
