set(LIB mlkem-lbmk-core)

add_library(${LIB} STATIC
    ${CMAKE_CURRENT_SOURCE_DIR}/source/core.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../common/sha-256.c
)

#OPTION(PSET "MLKEM parameter set [512,768,1024]" 512)
if(NOT DEFINED PSET)
set(PSET 512)
ENDIF()
MESSAGE("PSET=" ${PSET})
ADD_DEFINITIONS(-DPSET=${PSET})

if(NOT DEFINED MLKEM_LIB)
MESSAGE( FATAL_ERROR "CRYPTO_LIB=${CRYPTO_LIB} has no ML-KEM implementation. Supported: MLKEM_NATIVE, PQM4, PQSHIELD, PQRV, STUB, STM32PQC, WOLFSSL, or an external library with an mlkem.cmake" )
ENDIF()
MESSAGE("MLKEM_LIB=" ${MLKEM_LIB})
ADD_DEFINITIONS(-DMLKEM_LIB=${MLKEM_LIB})
# a board with little RAM (a hardware platform's build_params): the stream harness (source/core_stream.h) and a
# smaller stack window
if(DEFINED KEM_STREAM)
ADD_DEFINITIONS(-DKEM_STREAM=${KEM_STREAM})
endif()
if(DEFINED KEM_MAX_STACK_SIZE)
ADD_DEFINITIONS(-DKEM_MAX_STACK_SIZE=${KEM_MAX_STACK_SIZE})
endif()

set( EXTRA_INCLUDES "" )

get_filename_component(TARGET_CPU ${TARGET_DIR} NAME)

# build-all-targets and buildit do not build external libraries, only benchmark.py does
IF ( ${MLKEM_LIB} STREQUAL "PQCLE" )
	IF ( NOT EXISTS ${GOAL_DIR}/pqcle/libumlkem.a )
		MESSAGE( FATAL_ERROR "pqcle is not built for ${TARGET_CPU} (${GOAL_DIR}/pqcle/libumlkem.a is missing). Build it in the pqmicrolib-library repo then run 'python3 link_ext.py'" )
	ENDIF()
ENDIF()

IF ( ${MLKEM_LIB} STREQUAL "STM32PQC" )
	include(${CMAKE_SOURCE_DIR}/cmake/stm32_cryptographic.cmake)
	set( EXTRA_INCLUDES
        ${TARGET_DIR}/stm32pqc/include
    )
	# size of the working buffer given to the library, see source/impl_stm32pqc.h
	IF ( DEFINED STM32PQC_MLKEM_MEMBUF_SIZE )
		MESSAGE("STM32PQC_MLKEM_MEMBUF_SIZE=" ${STM32PQC_MLKEM_MEMBUF_SIZE})
		ADD_DEFINITIONS(-DSTM32PQC_MLKEM_MEMBUF_SIZE=${STM32PQC_MLKEM_MEMBUF_SIZE})
	ENDIF()
ENDIF()

IF ( ${MLKEM_LIB} STREQUAL "WOLFSSL" )
	IF ( NOT EXISTS ${GOAL_DIR}/wolfssl/options.h )
		MESSAGE( FATAL_ERROR "wolfssl is not built for ${TARGET_CPU} with goal ${GOAL} (${GOAL_DIR}/wolfssl/options.h is missing). Build it with 'python3 goals.py build WOLFSSL ${TARGET_CPU} ${ALGO} ${PSET} ${GOAL}' then 'python3 link_ext.py'" )
	ENDIF()
ENDIF()

IF ( ${MLKEM_LIB} STREQUAL "PQRV" )
	IF ( NOT EXISTS ${TARGET_DIR}/pqrv/libpqrv.a )
		MESSAGE( FATAL_ERROR "PQRV is not built for ${TARGET_CPU} (${TARGET_DIR}/pqrv/libpqrv.a is missing). Run '(cd ../PQRV/libpqrv && ./buildit ${TARGET_CPU})' then 'python3 link_ext.py'" )
	ENDIF()
ENDIF()

IF ( ${MLKEM_LIB} STREQUAL "EXTERNAL" )
	# sets EXTERNAL_MLKEM_ARCHIVES and optionally EXTERNAL_INCLUDE_DIRS
	include(${EXTERNAL_LIB_DIR}/mlkem.cmake)
	foreach( ARCHIVE ${EXTERNAL_MLKEM_ARCHIVES} )
		IF ( NOT EXISTS ${ARCHIVE} )
			MESSAGE( FATAL_ERROR "${CRYPTO_LIB} is not built for ${TARGET_CPU} (${ARCHIVE} is missing)" )
		ENDIF()
	endforeach()
	# impl_mlkem.h is in EXTERNAL_LIB_DIR
	set( EXTRA_INCLUDES
        ${EXTERNAL_LIB_DIR}
        ${EXTERNAL_INCLUDE_DIRS}
    )
ENDIF()

IF ( ${MLKEM_LIB} STREQUAL "MLKEM_NATIVE" )
	# upstream mlkem-native (see setup_manifest.py), unmodified: compiled here from its single-file sources, with
	# the flags of the firmware
	if(NOT DEFINED MLKEM_NATIVE_DIR)
	set(MLKEM_NATIVE_DIR ${CMAKE_SOURCE_DIR}/../mlkem-native)
	ENDIF()
	IF ( NOT EXISTS ${MLKEM_NATIVE_DIR}/mlkem/mlkem_native.c )
		MESSAGE( FATAL_ERROR "mlkem-native is missing (${MLKEM_NATIVE_DIR}/mlkem/mlkem_native.c). Run './initial-setup --addons mlkem-native'" )
	ENDIF()
	# a single goal, fast: one Keccak state at a time (MLK_CONFIG_SERIAL_FIPS202_ONLY) and -Os. On the pico2 (both
	# cores) and the STM32U5A5 (2026-11-21), the serial Keccak was 2 to 7 % faster than the default 4-way one, with
	# 2.9 KiB less stack, and -Os was 3 to 11 % faster than -O3 (-O2 was the slowest)
	IF ( NOT ${GOAL} STREQUAL "fast" )
		MESSAGE( FATAL_ERROR "mlkem-native supports GOAL fast only, not '${GOAL}'" )
	ENDIF()
	# the options of crypto-libraries/mlkem-native.py
	IF ( ${TARGET_CPU} STREQUAL "native" )
		# the host (on/native): mlkem-native's x86-64 backends (arithmetic and Keccak-f1600 four at a time, AVX2)
		# need the instruction set of x86-64-v3, which the target's flags do not give. The 4-way Keccak and -O3 are
		# mlkem-native's own choices (the serial Keccak and -Os above were measured on microcontrollers, which have
		# no backend)
		goal_opt( MLKEM_NATIVE_SERIAL_FIPS202 serial_fips202 0 )
		goal_opt( MLKEM_NATIVE_MARCH march x86-64-v3 )
		goal_opt( MLKEM_NATIVE_OPT opt -O3 )
		set( MLKEM_NATIVE_HOST_OPTS -march=${MLKEM_NATIVE_MARCH} )
		set( MLKEM_NATIVE_HOST_DEFS MLK_CONFIG_USE_NATIVE_BACKEND_FIPS202 )
	ELSE()
		goal_opt( MLKEM_NATIVE_SERIAL_FIPS202 serial_fips202 1 )
		goal_opt( MLKEM_NATIVE_OPT opt -Os )
		set( MLKEM_NATIVE_HOST_OPTS "" )
		set( MLKEM_NATIVE_HOST_DEFS "" )
	ENDIF()
	IF ( "${MLKEM_NATIVE_SERIAL_FIPS202}" STREQUAL "1" )
		set( MLKEM_NATIVE_GOAL_DEFS MLK_CONFIG_SERIAL_FIPS202_ONLY )
	ELSEIF ( "${MLKEM_NATIVE_SERIAL_FIPS202}" STREQUAL "0" )
		set( MLKEM_NATIVE_GOAL_DEFS "" )
	ELSE()
		MESSAGE( FATAL_ERROR "mlkem-native: option serial_fips202 is 0 or 1, not '${MLKEM_NATIVE_SERIAL_FIPS202}'" )
	ENDIF()
	# cmake/generic_binary.cmake enables ASM only after this directory is processed
	enable_language(ASM)
	add_library(mlkem-native STATIC
		${MLKEM_NATIVE_DIR}/mlkem/mlkem_native.c
		# empty on our microcontrollers, which mlkem-native has no backend for; the AVX2 backend on the host
		${MLKEM_NATIVE_DIR}/mlkem/mlkem_native_asm.S
	)
	target_compile_definitions(mlkem-native
	  PUBLIC
		MLK_CONFIG_PARAMETER_SET=${PSET}
		MLK_CONFIG_NAMESPACE_PREFIX=mlkem_native
		# key generation and encapsulation from given seeds only: no randombytes()
		MLK_CONFIG_NO_RANDOMIZED_API
		${MLKEM_NATIVE_GOAL_DEFS}
	  PRIVATE
		# single compilation unit
		MLK_CONFIG_INTERNAL_API_QUALIFIER=static
		# a native backend where one matches the CPU (the host's x86-64 AVX2 one), C otherwise
		MLK_CONFIG_USE_NATIVE_BACKEND_ARITH
		${MLKEM_NATIVE_HOST_DEFS}
	)
	target_include_directories(mlkem-native PUBLIC ${MLKEM_NATIVE_DIR}/mlkem)
	target_compile_options(mlkem-native PRIVATE
		${cpu_PARAMS}
		${compiler_OPTS}
		${MLKEM_NATIVE_HOST_OPTS}
		$<$<CONFIG:Debug>:-Og -g3 -ggdb>
		$<$<NOT:$<CONFIG:Debug>>:${MLKEM_NATIVE_OPT}>
	)
	target_link_libraries(${LIB} PRIVATE mlkem-native)
ENDIF()

IF ( ${MLKEM_LIB} STREQUAL "PQM4" )
	include(${CMAKE_SOURCE_DIR}/cmake/pqm4.cmake)
	target_link_libraries(${LIB} PRIVATE pqm4)
ENDIF()

target_include_directories(${LIB}
  PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/include
    ${CMAKE_CURRENT_SOURCE_DIR}/../common
    ${GOAL_DIR}
    ${TARGET_DIR}
    ${EXTRA_INCLUDES}
)

# Compiler options
target_compile_options(${LIB} PRIVATE
    ${cpu_PARAMS}
    ${compiler_OPTS}
    -Wall
    -Wextra
    -Wpedantic
    -Wno-unused-parameter
    $<$<COMPILE_LANGUAGE:C>: >
    $<$<COMPILE_LANGUAGE:CXX>:

    # -Wno-volatile
    # -Wold-style-cast
    # -Wuseless-cast
    # -Wsuggest-override
    >
    $<$<COMPILE_LANGUAGE:ASM>:-x assembler-with-cpp -MMD -MP>
    $<$<CONFIG:Debug>:-Og -g3 -ggdb>
    $<$<CONFIG:Release>:-Os -g0>
)

include("${CMAKE_CURRENT_LIST_DIR}/../cmake/git_version.cmake")
add_definitions( -DGIT_VERSION=${GIT_VERSION} )
add_definitions( -DVERSION_TIMESTAMP=${VERSION_TIMESTAMP} )
add_definitions( -DBUILD_TYPE=${CMAKE_BUILD_TYPE})

SET(LIB_NAME mlkem-lbmk)
SET(LIB_FILE ${CMAKE_BINARY_DIR}/lib${LIB_NAME}/lib${LIB_NAME}.a)
SET(LIB_HEADER_FOLDER ${CMAKE_CURRENT_SOURCE_DIR}/include)

IF(${MLKEM_LIB} STREQUAL "STUB")
MESSAGE("MLKEM_LIB is STUB")
add_custom_target(combined_target
        COMMAND ${CMAKE_AR} -x $<TARGET_FILE:mlkem-lbmk-core>
        COMMAND ${CMAKE_AR} -x ${TARGET_DIR}/lean-benchmark/liblean-benchmark.a

        #build combined lib
        COMMAND ${CMAKE_AR} -qcs ${LIB_FILE} *.${CMAKE_AR_O_EXT}
        WORKING_DIRECTORY ${CMAKE_BINARY_DIR}/lib${LIB_NAME}
        )
ELSE()
MESSAGE("MLKEM_LIB is NOT STUB (it is '" ${MLKEM_LIB} "')")
ENDIF()

IF(${MLKEM_LIB} STREQUAL "PQCLE")
MESSAGE("MLKEM_LIB is PQCLE")
add_custom_target(combined_target
        COMMAND ${CMAKE_AR} -x $<TARGET_FILE:mlkem-lbmk-core>
        COMMAND ${CMAKE_AR} -x ${TARGET_DIR}/lean-benchmark/liblean-benchmark.a
        COMMAND ${CMAKE_AR} -x ${GOAL_DIR}/pqcle/libumlkem.a
        COMMAND ${CMAKE_AR} -x ${GOAL_DIR}/pqcle/libhash.a
        COMMAND ${CMAKE_AR} -x ${GOAL_DIR}/pqcle/libsha2.a
        COMMAND ${CMAKE_AR} -x ${GOAL_DIR}/pqcle/libsha3.a
        COMMAND ${CMAKE_AR} -x ${GOAL_DIR}/pqcle/libprng.a
        COMMAND ${CMAKE_AR} -x ${GOAL_DIR}/pqcle/libcommon.a
        #build combined lib
        COMMAND ${CMAKE_AR} -qcs ${LIB_FILE} *.${CMAKE_AR_O_EXT}
        WORKING_DIRECTORY ${CMAKE_BINARY_DIR}/lib${LIB_NAME}
        )
ELSE()
MESSAGE("MLKEM_LIB is NOT PQCLE (it is '" ${MLKEM_LIB} "')")
ENDIF()

IF(${MLKEM_LIB} STREQUAL "STM32PQC")
MESSAGE("MLKEM_LIB is STM32PQC")
add_custom_target(combined_target
        COMMAND ${CMAKE_AR} -x $<TARGET_FILE:mlkem-lbmk-core>
        COMMAND ${CMAKE_AR} -x ${TARGET_DIR}/lean-benchmark/liblean-benchmark.a
        COMMAND ${CMAKE_AR} -x ${STM32_CRYPTO_LIB}

        #build combined lib
        # the STM32 Cryptographic archives (V5) contain only .obj members, so there is no *.o to add
        COMMAND ${CMAKE_AR} -qcs ${LIB_FILE} *.${CMAKE_AR_O_EXT}
        WORKING_DIRECTORY ${CMAKE_BINARY_DIR}/lib${LIB_NAME}
        )
ELSE()
MESSAGE("MLKEM_LIB is NOT STM32PQC (it is '" ${MLKEM_LIB} "')")
ENDIF()

IF(${MLKEM_LIB} STREQUAL "WOLFSSL")
MESSAGE("MLKEM_LIB is WOLFSSL")
add_custom_target(combined_target
        COMMAND ${CMAKE_AR} -x $<TARGET_FILE:mlkem-lbmk-core>
        COMMAND ${CMAKE_AR} -x ${TARGET_DIR}/lean-benchmark/liblean-benchmark.a
        COMMAND ${CMAKE_AR} -x ${GOAL_DIR}/wolfssl/libwolfssl.a

        #build combined lib
        COMMAND ${CMAKE_AR} -qcs ${LIB_FILE} *.${CMAKE_AR_O_EXT} *.o
        WORKING_DIRECTORY ${CMAKE_BINARY_DIR}/lib${LIB_NAME}
        )
ELSE()
MESSAGE("MLKEM_LIB is NOT WOLFSSL (it is '" ${MLKEM_LIB} "')")
ENDIF()

IF(${MLKEM_LIB} STREQUAL "PQRV")
MESSAGE("MLKEM_LIB is PQRV")
add_custom_target(combined_target
        COMMAND ${CMAKE_AR} -x $<TARGET_FILE:mlkem-lbmk-core>
        COMMAND ${CMAKE_AR} -x ${TARGET_DIR}/lean-benchmark/liblean-benchmark.a
        COMMAND ${CMAKE_AR} -x ${TARGET_DIR}/pqrv/libpqrv.a

        #build combined lib
        # libpqrv contains only .obj members (one per parameter set)
        COMMAND ${CMAKE_AR} -qcs ${LIB_FILE} *.${CMAKE_AR_O_EXT}
        WORKING_DIRECTORY ${CMAKE_BINARY_DIR}/lib${LIB_NAME}
        )
ELSE()
MESSAGE("MLKEM_LIB is NOT PQRV (it is '" ${MLKEM_LIB} "')")
ENDIF()

IF(${MLKEM_LIB} STREQUAL "MLKEM_NATIVE")
MESSAGE("MLKEM_LIB is MLKEM_NATIVE")
add_custom_target(combined_target
        COMMAND ${CMAKE_AR} -x $<TARGET_FILE:mlkem-lbmk-core>
        COMMAND ${CMAKE_AR} -x ${TARGET_DIR}/lean-benchmark/liblean-benchmark.a
        COMMAND ${CMAKE_AR} -x $<TARGET_FILE:mlkem-native>

        #build combined lib
        COMMAND ${CMAKE_AR} -qcs ${LIB_FILE} *.${CMAKE_AR_O_EXT}
        WORKING_DIRECTORY ${CMAKE_BINARY_DIR}/lib${LIB_NAME}
        )
ELSE()
MESSAGE("MLKEM_LIB is NOT MLKEM_NATIVE (it is '" ${MLKEM_LIB} "')")
ENDIF()

IF(${MLKEM_LIB} STREQUAL "PQM4")
MESSAGE("MLKEM_LIB is PQM4")
add_custom_target(combined_target
        COMMAND ${CMAKE_AR} -x $<TARGET_FILE:mlkem-lbmk-core>
        COMMAND ${CMAKE_AR} -x ${TARGET_DIR}/lean-benchmark/liblean-benchmark.a
        COMMAND ${CMAKE_AR} -x $<TARGET_FILE:pqm4>

        #build combined lib
        COMMAND ${CMAKE_AR} -qcs ${LIB_FILE} *.${CMAKE_AR_O_EXT}
        WORKING_DIRECTORY ${CMAKE_BINARY_DIR}/lib${LIB_NAME}
        )
ELSE()
MESSAGE("MLKEM_LIB is NOT PQM4 (it is '" ${MLKEM_LIB} "')")
ENDIF()

IF(${MLKEM_LIB} STREQUAL "EXTERNAL")
MESSAGE("MLKEM_LIB is EXTERNAL")
set( EXTERNAL_EXTRACT_COMMANDS "" )
foreach( ARCHIVE ${EXTERNAL_MLKEM_ARCHIVES} )
	list( APPEND EXTERNAL_EXTRACT_COMMANDS COMMAND ${CMAKE_AR} -x ${ARCHIVE} )
endforeach()
add_custom_target(combined_target
        COMMAND ${CMAKE_AR} -x $<TARGET_FILE:mlkem-lbmk-core>
        COMMAND ${CMAKE_AR} -x ${TARGET_DIR}/lean-benchmark/liblean-benchmark.a
        ${EXTERNAL_EXTRACT_COMMANDS}

        #build combined lib
        # like libpqrv, the external archives must contain only .obj members
        COMMAND ${CMAKE_AR} -qcs ${LIB_FILE} *.${CMAKE_AR_O_EXT}
        WORKING_DIRECTORY ${CMAKE_BINARY_DIR}/lib${LIB_NAME}
        )
ELSE()
MESSAGE("MLKEM_LIB is NOT EXTERNAL (it is '" ${MLKEM_LIB} "')")
ENDIF()

add_library(${LIB_NAME} STATIC IMPORTED GLOBAL)
add_dependencies(${LIB_NAME} combined_target)

# specify where the library is and where to find the headers
set_target_properties(${LIB_NAME}
    PROPERTIES
    IMPORTED_LOCATION ${LIB_FILE}
    INTERFACE_INCLUDE_DIRECTORIES ${LIB_HEADER_FOLDER})

# Execute post-build copy the lib with most generic name and most specific name
add_custom_command(TARGET combined_target POST_BUILD
    COMMAND cp ${CMAKE_BINARY_DIR}/lib${LIB_NAME}/lib${LIB_NAME}.a ${CMAKE_BINARY_DIR}/libcrypto-benchmark.a
    COMMAND cp ${CMAKE_BINARY_DIR}/lib${LIB_NAME}/lib${LIB_NAME}.a ${CMAKE_BINARY_DIR}/../../libcrypto-benchmark.a
    COMMAND cp ${CMAKE_BINARY_DIR}/lib${LIB_NAME}/lib${LIB_NAME}.a ${CMAKE_BINARY_DIR}/../../libcrypto-benchmark-${MLKEM_LIB}-${ALGO}-${PSET}.a
)
