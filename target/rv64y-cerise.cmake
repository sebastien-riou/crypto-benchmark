# Cerise's core with 64-bit integers and RV32Y capabilities (RV64-32Y, cerise_core RV64 = 1): target/rv32y-cerise.cmake
# with CERISE_RV64, which the Cerise toolchain's cerise-toolchain.cmake (Cerise v0.0.7 and later) turns into riscv64
# with xcerise32y and xcerisew, -mabi=il32pc64 (the 32-bit core's C types: int, long and pointers' addresses 32 bits,
# 8-byte capabilities) and the run time of tools/llvm/build-runtimes.sh --rv64 in $CERISE_LLVM/cerise-sysroot-rv64.
set(CERISE_RV64 ON CACHE BOOL "Cerise: the core with 64-bit integers (RV64-32Y)")
include("${CMAKE_CURRENT_LIST_DIR}/rv32y-cerise.cmake")
