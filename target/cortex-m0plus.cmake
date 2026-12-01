include("${CMAKE_CURRENT_LIST_DIR}/gcc-arm-none-eabi.cmake")
set(CMAKE_SYSTEM_PROCESSOR armv6-m)

# Core MCU flags, CPU, instruction set and FPU setup
set(cpu_PARAMS ${cpu_PARAMS}
  # the cflags of lean-bsp-nucleo-l011's target (STM32L011, Cortex-M0+, no FPU), in the BSP's order, so that the
  # footprint, Renode and the board describe the same code
  -mcpu=cortex-m0plus
  -mthumb
)
