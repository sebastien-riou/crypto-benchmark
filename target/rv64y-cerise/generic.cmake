include("${CMAKE_CURRENT_LIST_DIR}/../rv64y-cerise.cmake")
set(TARGET_NAME rv64y-cerise)
set(TARGET_DIR ${CMAKE_CURRENT_SOURCE_DIR}/target/${TARGET_NAME})

# the hardware abstraction of rv32y-cerise (the same SoC); no start-up code nor linker script here: the Cerise run
# time's (target/rv32y-cerise.cmake)
set(target_SRCS
	${CMAKE_CURRENT_SOURCE_DIR}/target/rv32y-cerise/hal.c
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
