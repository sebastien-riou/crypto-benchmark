# FN-DSA-512 verify of pqs-fw-fortress-rot (CRYPTO_LIB=FORTRESS, crypto-libraries/fortress.py).
# The library is prebuilt by ../fndsa-fortress (FNDSA_FORTRESS_DIR): out/<FNDSA_TC>/libfndsa-fortress.a, with
# FNDSA_TC gcc for rv32-ibex-arty and rv32-el2-arty, arm for cortex-m3-arty and llvm otherwise, unless the
# environment sets it (gcc on Cerise: the code the Ibex and EL2 run). Its headers come from the firmware tree (FORTRESS_SRC).
set(LIB fndsa-lbmk-core)

if(NOT DEFINED PSET)
set(PSET 512)
ENDIF()
ADD_DEFINITIONS(-DPSET=${PSET})

if(DEFINED ENV{FNDSA_FORTRESS_DIR})
  set(FNDSA_FORTRESS_DIR $ENV{FNDSA_FORTRESS_DIR})
else()
  get_filename_component(FNDSA_FORTRESS_DIR ${CMAKE_SOURCE_DIR}/../fndsa-fortress ABSOLUTE)
endif()
if(DEFINED ENV{FORTRESS_SRC})
  set(FORTRESS_SRC $ENV{FORTRESS_SRC})
else()
  get_filename_component(FORTRESS_SRC ${CMAKE_SOURCE_DIR}/../fortress-rot ABSOLUTE)
endif()
if(DEFINED ENV{FNDSA_TC} AND NOT "$ENV{FNDSA_TC}" STREQUAL "")
  set(FNDSA_TC $ENV{FNDSA_TC})
elseif(TARGET_CPU STREQUAL "rv32-ibex-arty" OR TARGET_CPU STREQUAL "rv32-el2-arty")
  set(FNDSA_TC gcc)
elseif(TARGET_CPU STREQUAL "cortex-m3-arty")
  set(FNDSA_TC arm)
else()
  set(FNDSA_TC llvm)
endif()
IF ( FNDSA_LIB STREQUAL "EXTERNAL" )
	# an external library (EXTERNAL_LIBRARIES.md) with fndsa_verify() of fndsa.h (mlkem-fable5.2's API): its
	# fndsa.cmake sets EXTERNAL_FNDSA_ARCHIVES (members *.obj) and EXTERNAL_INCLUDE_DIRS. The vector is the
	# firmware's known-answer vector all the same.
	include(${EXTERNAL_LIB_DIR}/fndsa.cmake)
	set(FNDSA_LIB_A ${EXTERNAL_FNDSA_ARCHIVES})
	IF ( NOT EXISTS ${FNDSA_LIB_A} )
		MESSAGE( FATAL_ERROR "${CRYPTO_LIB} is not built for ${TARGET_CPU} (${FNDSA_LIB_A} is missing)" )
	ENDIF()
ELSE()
	set(FNDSA_LIB_A ${FNDSA_FORTRESS_DIR}/out/${FNDSA_TC}/libfndsa-fortress.a)
ENDIF()
MESSAGE("FNDSA library: " ${FNDSA_LIB_A})

add_library(${LIB} STATIC
    ${CMAKE_CURRENT_SOURCE_DIR}/source/core.c
    ${CMAKE_CURRENT_SOURCE_DIR}/../common/sha-256.c
)
IF ( FNDSA_LIB STREQUAL "EXTERNAL" )
target_compile_definitions(${LIB} PRIVATE FNDSA_EXTERNAL)
target_include_directories(${LIB} PRIVATE ${EXTERNAL_INCLUDE_DIRS})
ELSE()
# the firmware's defines for the library's headers (fw/crypto/fndsa/CMakeLists.txt)
target_compile_definitions(${LIB} PRIVATE PQS_FNDSA_EXTERNAL_SHAKE FALCON_PREFIX=pqs_fndsa FALCON_PREFIX_REF=pqs_fndsa_ref)
ENDIF()
target_include_directories(${LIB}
  PUBLIC
    ${CMAKE_CURRENT_SOURCE_DIR}/include
    ${CMAKE_CURRENT_SOURCE_DIR}/../common
    ${GOAL_DIR}
    ${TARGET_DIR}
  PRIVATE
    ${FORTRESS_SRC}/fw/crypto/fndsa/include
    ${FNDSA_FORTRESS_DIR}/inc
    ${FORTRESS_SRC}/fw/crypto/hash_dispatch/include
    ${FORTRESS_SRC}/fw/include
    ${FORTRESS_SRC}/fw/include/config_2
    ${FORTRESS_SRC}/fw/utils/include
    ${FORTRESS_SRC}/tests/fndsa_verify_test/host
)
target_include_directories(${LIB} SYSTEM PRIVATE ${FORTRESS_SRC}/fw/crypto/fndsa/third_party/falconFixed)
target_compile_options(${LIB} PRIVATE
    ${cpu_PARAMS}
    ${compiler_OPTS}
    -Wall
    -Wextra
    -Wno-unused-parameter
    $<$<CONFIG:Debug>:-Og -g3 -ggdb>
    $<$<CONFIG:Release>:-Os -g0>
)

include("${CMAKE_CURRENT_LIST_DIR}/../cmake/git_version.cmake")
add_definitions( -DGIT_VERSION=${GIT_VERSION} )
add_definitions( -DVERSION_TIMESTAMP=${VERSION_TIMESTAMP} )
add_definitions( -DBUILD_TYPE=${CMAKE_BUILD_TYPE})

SET(LIB_NAME fndsa-lbmk)
SET(LIB_FILE ${CMAKE_BINARY_DIR}/lib${LIB_NAME}/lib${LIB_NAME}.a)
SET(LIB_HEADER_FOLDER ${CMAKE_CURRENT_SOURCE_DIR}/include)

IF(${CRYPTO_LIB} STREQUAL "STUB")
add_custom_target(combined_target
        COMMAND ${CMAKE_AR} -x $<TARGET_FILE:fndsa-lbmk-core>
        COMMAND ${CMAKE_AR} -x ${TARGET_DIR}/lean-benchmark/liblean-benchmark.a
        COMMAND ${CMAKE_AR} -x ${FNDSA_LIB_A}
        COMMAND ${CMAKE_AR} -qcs ${LIB_FILE} *.${CMAKE_AR_O_EXT}
        WORKING_DIRECTORY ${CMAKE_BINARY_DIR}/lib${LIB_NAME}
        )
ELSE()
add_custom_target(combined_target
        COMMAND ${CMAKE_AR} -x $<TARGET_FILE:fndsa-lbmk-core>
        COMMAND ${CMAKE_AR} -x ${TARGET_DIR}/lean-benchmark/liblean-benchmark.a
        COMMAND ${CMAKE_AR} -x ${FNDSA_LIB_A}
        COMMAND ${CMAKE_AR} -qcs ${LIB_FILE} *.${CMAKE_AR_O_EXT}
        WORKING_DIRECTORY ${CMAKE_BINARY_DIR}/lib${LIB_NAME}
        )
ENDIF()

add_library(${LIB_NAME} STATIC IMPORTED GLOBAL)
add_dependencies(${LIB_NAME} combined_target)
set_target_properties(${LIB_NAME}
    PROPERTIES
    IMPORTED_LOCATION ${LIB_FILE}
    INTERFACE_INCLUDE_DIRECTORIES ${LIB_HEADER_FOLDER})

add_custom_command(TARGET combined_target POST_BUILD
    COMMAND cp ${CMAKE_BINARY_DIR}/lib${LIB_NAME}/lib${LIB_NAME}.a ${CMAKE_BINARY_DIR}/libcrypto-benchmark.a
    COMMAND cp ${CMAKE_BINARY_DIR}/lib${LIB_NAME}/lib${LIB_NAME}.a ${CMAKE_BINARY_DIR}/../../libcrypto-benchmark.a
    COMMAND cp ${CMAKE_BINARY_DIR}/lib${LIB_NAME}/lib${LIB_NAME}.a ${CMAKE_BINARY_DIR}/../../libcrypto-benchmark-${CRYPTO_LIB}-${ALGO}-${PSET}.a
)
