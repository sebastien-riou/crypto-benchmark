include("${CMAKE_CURRENT_LIST_DIR}/../cortex-m3-arty.cmake")
set(TARGET_NAME cortex-m3-arty)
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
