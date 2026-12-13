include("${CMAKE_CURRENT_LIST_DIR}/gcc-riscv-none-elf.cmake")
set(CMAKE_SYSTEM_PROCESSOR riscv32)

# lowRISC Ibex in the Ibex demo system on the Arty A7-100T, for the Cerise-vs-Ibex benchmark (the bitstream of
# ibex-arty-bench's bench/build_arty.tcl): maxperf with RV32B Full (RV32M SingleCycle, writeback stage, branch target
# ALU). Ibex has no A extension. RV32B Full decodes the ratified Zbkb (pack, packh, brev8, rev8, zip, unzip are its
# draft Zbp's pack, packh, grevi 7, grevi 24, shfli 15, unshfli 15).
set(cpu_PARAMS ${cpu_PARAMS}
  -march=rv32imc_zicsr_zifencei_zba_zbb_zbs_zbkb
  -mabi=ilp32
)
