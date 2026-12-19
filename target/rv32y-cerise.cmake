# Cerise, RV32Y (CHERI, pure capability), with the Cerise toolchain: its CMake toolchain file,
# $CERISE_LLVM/cerise-toolchain.cmake, sets the compiler, the core's flags and the link: the start-up
# code, linker script, stack and heap of the Cerise run time (sw/crt of the cerise repository).
#
# Cache variables, which must match the RTL model or the bitstream that runs the firmware:
#   CERISE_CODE_SIZE, CERISE_DATA_SIZE  the RAM sizes in bytes, default the benchmark configuration
#                                       of cerise's PERF-PLAN.md (section 4.4): 128 KiB and 256 KiB
#   CERISE_STACK_SIZE                   the stack, a power of 2 (the run time aligns it to its size),
#                                       default 128 KiB, half the data RAM: the stack windows of the
#                                       benchmark (40 KiB for ML-KEM, 120 KiB for the fastest ML-DSA)
if(NOT CERISE_LLVM)
  if(NOT DEFINED ENV{CERISE_LLVM})
    message(FATAL_ERROR "rv32y-cerise: set CERISE_LLVM to the Cerise toolchain (its install prefix or the root of its package)")
  endif()
  set(CERISE_LLVM "$ENV{CERISE_LLVM}")
endif()
set(CERISE_CODE_SIZE 131072 CACHE STRING "Cerise code RAM size in bytes")
set(CERISE_DATA_SIZE 262144 CACHE STRING "Cerise data RAM size in bytes")
set(CERISE_STACK_SIZE 131072 CACHE STRING "Cerise stack size in bytes, a power of 2")
list(APPEND CMAKE_TRY_COMPILE_PLATFORM_VARIABLES CERISE_STACK_SIZE)
include("${CERISE_LLVM}/cerise-toolchain.cmake")
# the stack size goes before cerise.ld, which only provides a default
set(CMAKE_EXE_LINKER_FLAGS_INIT "-Wl,--defsym=__stack_size=${CERISE_STACK_SIZE} ${CMAKE_EXE_LINKER_FLAGS_INIT}")
# crypto-benchmark enables C++ too (cmake/generic_binary.cmake); nothing is written in it
set(CMAKE_CXX_COMPILER "${CERISE_LLVM}/bin/clang++")
# the toolchain file's triple (riscv64 for CERISE_RV64, cerise branch rv64-compiler), riscv32 before it had one
if(_cerise_triple)
  set(CMAKE_CXX_COMPILER_TARGET ${_cerise_triple})
else()
  set(CMAKE_CXX_COMPILER_TARGET riscv32-unknown-elf)
endif()
set(CMAKE_CXX_FLAGS_INIT "${_cerise_flags}")
# the extension of the objects in archives, as the GCC toolchain files have it (the libraries' CMakeLists.txt
# combine archives by it)
set(CMAKE_AR_O_EXT "obj")
