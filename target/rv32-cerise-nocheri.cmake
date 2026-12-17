# Cerise built without CHERI (cerise_core parameter CHERI = 0): RV32IMC + Zba Zbb Zbkb Zkne Zknd Zknh, ilp32, with
# the Cerise LLVM toolchain and the integer run time that cerise's tools/llvm/build-runtimes.sh --no-cheri installs
# in $CERISE_LLVM/cerise-sysroot-nocheri (picolibc, compiler-rt builtins, libcerise = sw/crt: crt0-nocheri.S, the
# start-up code, linker script, stack and heap). The installed cerise-toolchain.cmake builds RV32Y only, so this
# file is its copy for the integer ABI (the same compiler, flags and link otherwise), as tools/cerise_cc.py --no-cheri.
#
# Cache variables, which must match the RTL model or the bitstream that runs the firmware:
#   CERISE_CODE_SIZE, CERISE_DATA_SIZE  the RAM sizes in bytes, default the benchmark configuration of cerise's
#                                       PERF-PLAN.md (section 4.4): 128 KiB and 256 KiB
#   CERISE_STACK_SIZE                   the stack, a power of 2, default 128 KiB (as rv32y-cerise)
# CERISE_RV32E (set by target/rv32e-cerise-nocheri.cmake, which includes this file): code for 16 registers (x0-x15,
# -mabi=ilp32e), with the run time of build-runtimes.sh --no-cheri --rv32e in $CERISE_LLVM/cerise-sysroot-nocheri-rv32e.
set(CMAKE_SYSTEM_NAME Generic)
set(CMAKE_SYSTEM_PROCESSOR riscv32)

if(NOT CERISE_LLVM)
  if(NOT DEFINED ENV{CERISE_LLVM})
    message(FATAL_ERROR "rv32-cerise-nocheri: set CERISE_LLVM to the Cerise toolchain (its install prefix)")
  endif()
  set(CERISE_LLVM "$ENV{CERISE_LLVM}")
endif()
set(CERISE_LLVM "${CERISE_LLVM}" CACHE PATH "Cerise LLVM toolchain prefix")
set(CERISE_CODE_SIZE 131072 CACHE STRING "Cerise code RAM size in bytes")
set(CERISE_DATA_SIZE 262144 CACHE STRING "Cerise data RAM size in bytes")
set(CERISE_STACK_SIZE 131072 CACHE STRING "Cerise stack size in bytes, a power of 2")
# PQMicroLib's fast ML-DSA measures its stack in a 160 KiB window by default, which would paint below the stack (the
# trap stack and its control block): 8 KiB less than the stack, as fable's glue on Cerise (120 KiB by default)
math(EXPR UMLDSA_MAX_STACK_SIZE "${CERISE_STACK_SIZE} - 8192")
# $CERISE_MARCH overrides the ISA, e.g. rv32imc_zilsd_zba_zbb_zbkb_zkne_zknd_zknh for a toolchain with Zilsd (v0.0.5);
# with CERISE_RV32E only an RV32E one (the toolchain must have Zilsd: no ilp32e run time was built without it)
if(CERISE_RV32E)
  set(_cerise_name rv32e-cerise-nocheri)
  set(_cerise_abi ilp32e)
  set(_cerise_sysroot_name cerise-sysroot-nocheri-rv32e)
  set(_cerise_runtime_cmd "build-runtimes.sh --no-cheri --rv32e")
  if(DEFINED ENV{CERISE_MARCH} AND "$ENV{CERISE_MARCH}" MATCHES "^rv32e")
    set(_cerise_march_default "$ENV{CERISE_MARCH}")
  else()
    set(_cerise_march_default rv32emc_zilsd_zba_zbb_zbkb_zkne_zknd_zknh)
  endif()
else()
  set(_cerise_name rv32-cerise-nocheri)
  set(_cerise_abi ilp32)
  set(_cerise_sysroot_name cerise-sysroot-nocheri)
  set(_cerise_runtime_cmd "build-runtimes.sh --no-cheri")
  if(DEFINED ENV{CERISE_MARCH} AND NOT "$ENV{CERISE_MARCH}" STREQUAL "")
    set(_cerise_march_default "$ENV{CERISE_MARCH}")
  else()
    set(_cerise_march_default rv32imc_zba_zbb_zbkb_zkne_zknd_zknh)
  endif()
endif()
set(CERISE_MARCH ${_cerise_march_default} CACHE STRING "Cerise ISA (-march), the core without CHERI")
list(APPEND CMAKE_TRY_COMPILE_PLATFORM_VARIABLES CERISE_LLVM CERISE_CODE_SIZE CERISE_DATA_SIZE CERISE_MARCH
     CERISE_STACK_SIZE)

set(CERISE_SYSROOT "${CERISE_LLVM}/${_cerise_sysroot_name}")
if(NOT EXISTS "${CERISE_SYSROOT}/lib/libcerise.a")
  message(FATAL_ERROR "${_cerise_name}: no run time in ${CERISE_SYSROOT} (cerise: tools/llvm/${_cerise_runtime_cmd})")
endif()

set(CMAKE_C_COMPILER "${CERISE_LLVM}/bin/clang")
set(CMAKE_CXX_COMPILER "${CERISE_LLVM}/bin/clang++")
set(CMAKE_ASM_COMPILER "${CERISE_LLVM}/bin/clang")
set(CMAKE_AR "${CERISE_LLVM}/bin/llvm-ar" CACHE FILEPATH "")
set(CMAKE_RANLIB "${CERISE_LLVM}/bin/llvm-ranlib" CACHE FILEPATH "")
set(CMAKE_NM "${CERISE_LLVM}/bin/llvm-nm" CACHE FILEPATH "")
set(CMAKE_OBJCOPY "${CERISE_LLVM}/bin/llvm-objcopy" CACHE FILEPATH "")
set(CMAKE_OBJDUMP "${CERISE_LLVM}/bin/llvm-objdump" CACHE FILEPATH "")
set(CMAKE_SIZE "${CERISE_LLVM}/bin/llvm-size" CACHE FILEPATH "")
set(CMAKE_C_COMPILER_TARGET riscv32-unknown-elf)
set(CMAKE_CXX_COMPILER_TARGET riscv32-unknown-elf)
set(CMAKE_ASM_COMPILER_TARGET riscv32-unknown-elf)
set(CMAKE_SYSROOT "${CERISE_SYSROOT}")
set(CMAKE_EXECUTABLE_SUFFIX_C ".elf")
set(CMAKE_EXECUTABLE_SUFFIX_CXX ".elf")
set(CMAKE_EXECUTABLE_SUFFIX_ASM ".elf")
set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)

set(_cerise_flags "-march=${CERISE_MARCH} -mabi=${_cerise_abi} -mno-relax -ffunction-sections -fdata-sections")
set(CMAKE_C_FLAGS_INIT "${_cerise_flags}")
set(CMAKE_CXX_FLAGS_INIT "${_cerise_flags}")
set(CMAKE_ASM_FLAGS_INIT "${_cerise_flags}")

# Link: ld.lld through the clang driver, no default start files or libraries; cerise.ld from the sysroot, with a
# cerise-memory.ld of the RAM sizes above from the build tree (searched first). The stack size goes before cerise.ld,
# which only provides a default.
set(_cerise_lddir "${CMAKE_BINARY_DIR}/cerise-ld")
file(READ "${CERISE_SYSROOT}/lib/cerise-memory.ld" _cerise_mem)
string(REPLACE "ORIGIN = 0x00000000, LENGTH = 64K" "ORIGIN = 0x00000000, LENGTH = ${CERISE_CODE_SIZE}"
       _cerise_mem "${_cerise_mem}")
string(REPLACE "ORIGIN = 0x20000000, LENGTH = 64K" "ORIGIN = 0x20000000, LENGTH = ${CERISE_DATA_SIZE}"
       _cerise_mem "${_cerise_mem}")
file(WRITE "${_cerise_lddir}/cerise-memory.ld" "${_cerise_mem}")
set(CMAKE_EXE_LINKER_FLAGS_INIT
    "-Wl,--defsym=__stack_size=${CERISE_STACK_SIZE} -nostdlib -fuse-ld=lld -L${_cerise_lddir} -L${CERISE_SYSROOT}/lib -Wl,-T,cerise.ld")
# CERISE_LINK_LTO=1 (environment): link with LTO, from the bitcode of fat LTO objects: a library built by the Cerise
# LLVM toolchain with -flto -ffat-lto-objects (pqmicrolib-library's rv32-cerise-nocheri-fast-llvm). Without it, lld
# links the machine code of such objects. Objects without bitcode are linked as before.
if("$ENV{CERISE_LINK_LTO}")
  string(APPEND CMAKE_EXE_LINKER_FLAGS_INIT " -flto -Wl,--fat-lto-objects")
endif()
set(CMAKE_C_STANDARD_LIBRARIES "-Wl,--start-group -lc -lcerise -lclang_rt.builtins -Wl,--end-group")
set(CMAKE_CXX_STANDARD_LIBRARIES "${CMAKE_C_STANDARD_LIBRARIES}")
set(CMAKE_ASM_STANDARD_LIBRARIES "${CMAKE_C_STANDARD_LIBRARIES}")

set(CMAKE_FIND_ROOT_PATH "${CERISE_SYSROOT}")
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
# the extension of the objects in archives, as the GCC toolchain files have it (the libraries' CMakeLists.txt
# combine archives by it)
set(CMAKE_AR_O_EXT "obj")
