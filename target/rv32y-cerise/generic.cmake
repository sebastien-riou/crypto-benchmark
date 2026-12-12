include("${CMAKE_CURRENT_LIST_DIR}/../rv32y-cerise.cmake")
set(TARGET_NAME rv32y-cerise)
set(TARGET_DIR ${CMAKE_CURRENT_SOURCE_DIR}/target/${TARGET_NAME})

# no start-up code nor linker script here: the Cerise run time's (target/rv32y-cerise.cmake)
set(target_SRCS
	${TARGET_DIR}/hal.c
)

# integer arithmetic that loses a pointer's capability is an error
set(cpu_PARAMS ${cpu_PARAMS}
	-Wcheri-provenance
	-Werror=cheri-provenance
)

set(linker_OPTS
	-Wl,-Map=${CMAKE_PROJECT_NAME}.map
	-Wl,--gc-sections
)
