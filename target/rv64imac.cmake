
include("${CMAKE_CURRENT_LIST_DIR}/gcc-riscv-none-elf.cmake")
set(CMAKE_SYSTEM_PROCESSOR riscv64)

# Core MCU flags, CPU, instruction set and FPU setup
set(cpu_PARAMS ${cpu_PARAMS}
  # the cflags of lean-bsp-mpfs-disco-kit's e51 target (PolarFire SoC, hart 0: RV64IMAC, no FPU), so that the
  # footprint, Renode and the board describe the same code. In the BSP's order, so the compile lines stay the same
  # when the flags come from lean-bsp.
  -march=rv64imac_zicsr_zifencei
  -mabi=lp64
  -mcmodel=medany
  -mstrict-align
)
