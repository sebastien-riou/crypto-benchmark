include("${CMAKE_CURRENT_LIST_DIR}/../rv32-cerise-nocheri.cmake")
set(TARGET_NAME rv32-cerise-nocheri)
set(TARGET_DIR ${CMAKE_CURRENT_SOURCE_DIR}/target/${TARGET_NAME})

# no start-up code nor linker script here: the Cerise run time's (target/rv32-cerise-nocheri.cmake)
set(target_SRCS
	${TARGET_DIR}/hal.c
)

set(linker_OPTS
	-Wl,-Map=${CMAKE_PROJECT_NAME}.map
	-Wl,--gc-sections
)
