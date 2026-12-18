# Cerise, RV32Y (CHERI, pure capability), with code for 16 registers (x0-x15: -mabi=il32pc64e): on the core built
# with CHERI (it runs this code as it is) the cost of 16 registers in the software alone, and on the core built with
# CHERI and 16 registers (cerise_core RV32E = 1) the code it needs. target/rv32y-cerise.cmake with CERISE_RV32E, which
# cerise-toolchain.cmake turns into rv32emc_zilsd_zba_zbb_zbkb_zkne_zknd_zknh_zcheripurecap, il32pc64e and the run
# time of cerise's tools/llvm/build-runtimes.sh --rv32e in $CERISE_LLVM/cerise-sysroot-rv32e (cerise branch rv32e).
set(CERISE_RV32E ON CACHE BOOL "Cerise: code for 16 registers (il32pc64e)")
include("${CMAKE_CURRENT_LIST_DIR}/rv32y-cerise.cmake")
