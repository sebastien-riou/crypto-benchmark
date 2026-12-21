include("${CMAKE_CURRENT_LIST_DIR}/gcc-arm-none-eabi.cmake")
set(CMAKE_SYSTEM_PROCESSOR armv7-m)

# Arm Cortex-M3 (DesignStart Eval r0p0) on the Arty A7-100T, for the Cerise-vs-M3 benchmark (the bitstream of
# m3-arty-bench's fpga/build.tcl): the flags of target/cortex-m3.cmake, whose PQMicroLib build it takes
set(cpu_PARAMS ${cpu_PARAMS}
    -mthumb
    -mcpu=cortex-m3
)
