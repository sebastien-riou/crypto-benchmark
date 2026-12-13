include("${CMAKE_CURRENT_LIST_DIR}/../rv32-ibex-arty.cmake")
set(TARGET_NAME rv32-ibex-arty)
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

# the bitstream's clock (its top_artya7.version), which mcycle counts: ibex_benchmark.py passes -DIBEX_CLK_HZ=<Hz>
if(DEFINED IBEX_CLK_HZ)
	add_definitions(-DIBEX_CLK_HZ=${IBEX_CLK_HZ}u)
endif()
