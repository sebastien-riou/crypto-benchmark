# Cerise built without CHERI, with code for 16 registers (x0-x15, as RV32E: -mabi=ilp32e), which that core runs as it
# is: the cost of 16 registers in the software alone, on the model or bitstream of rv32-cerise-nocheri. The same file
# with CERISE_RV32E: rv32emc_zilsd_zba_zbb_zbkb_zkne_zknd_zknh, the run time of cerise's
# tools/llvm/build-runtimes.sh --no-cheri --rv32e in $CERISE_LLVM/cerise-sysroot-nocheri-rv32e (cerise branch rv32e).
set(CERISE_RV32E ON)
include("${CMAKE_CURRENT_LIST_DIR}/rv32-cerise-nocheri.cmake")
