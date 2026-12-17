include("${CMAKE_CURRENT_LIST_DIR}/../rv32-el2-arty.cmake")
set(TARGET_NAME rv32-el2-arty)
set(TARGET_DIR ${CMAKE_CURRENT_SOURCE_DIR}/target/${TARGET_NAME})

set(linker_script_SRC ${TARGET_DIR}/link.ld)

set(target_SRCS
	${TARGET_DIR}/startup.s
	${TARGET_DIR}/hal.c
)

set(target_include_c_DIRS
)

set(linker_OPTS
    --specs=nosys.specs
    -ffreestanding -nostdlib
    -Wl,-Map=${CMAKE_PROJECT_NAME}.map
    -Wl,--start-group
    -Wl,--end-group
    -Wl,-z,max-page-size=8
    -Wl,--print-memory-usage
)

# the bitstream's clock (its top_arty_el2.version), which mcycle counts: el2_benchmark.py passes -DEL2_CLK_HZ=<Hz>
if(DEFINED EL2_CLK_HZ)
	add_definitions(-DEL2_CLK_HZ=${EL2_CLK_HZ}u)
endif()
# bits to set in mfdc at start-up (hal.c init): el2_benchmark.py --mfdc-set passes -DEL2_MFDC_SET=<mask>
if(DEFINED EL2_MFDC_SET)
	add_definitions(-DEL2_MFDC_SET=${EL2_MFDC_SET})
endif()
