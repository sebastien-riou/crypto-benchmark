
include("${CMAKE_CURRENT_LIST_DIR}/gcc-riscv-none-elf.cmake")
set(CMAKE_SYSTEM_PROCESSOR riscv64)

# Core MCU flags, CPU, instruction set and FPU setup
set(cpu_PARAMS ${cpu_PARAMS}
  # the cflags of lean-bsp-mpfs-disco-kit's u54 target (PolarFire SoC, hart 1: RV64GC, double precision FPU), so
  # that the footprint, Renode and the board describe the same code. In the BSP's order, so the compile lines stay
  # the same when the flags come from lean-bsp.
  -march=rv64gc
  -mabi=lp64d
  -mcmodel=medany
  -mstrict-align
)
