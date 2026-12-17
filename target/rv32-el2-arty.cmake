include("${CMAKE_CURRENT_LIST_DIR}/gcc-riscv-none-elf.cmake")
set(CMAKE_SYSTEM_PROCESSOR riscv32)

# CHIPS Alliance VeeR EL2 on the Arty A7-100T, for the Cerise-vs-EL2 benchmark (the bitstreams of veer-arty-bench's
# bench/build_arty.tcl): code in the ICCM, data in the DCCM. EL2 is RV32IMC with Zba, Zbb, Zbs and, in some
# configurations, Zbc (left out: one firmware runs on every configuration). It has no A extension and no Zbkb.
set(cpu_PARAMS ${cpu_PARAMS}
  -march=rv32imc_zicsr_zifencei_zba_zbb_zbs
  -mabi=ilp32
)
