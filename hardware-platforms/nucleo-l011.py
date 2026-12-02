# the lean-bsp board nucleo-l011 (../lean-bsp-nucleo-l011): see leanbsp_platform.py. STM32L011K4: Cortex-M0+,
# 16 KiB flash, 2 KiB RAM, no cache (its target lacks the cache_clear primitive because there is nothing to clear).
# Only AES fits (ML-KEM and ML-DSA keys alone exceed its RAM), and not with every library and goal (CYCLE_COUNTS.md,
# results/).
#
# The AES harness's stack window (libaes-lbmk/source/core.c, 40 KiB by default) must fit below the stack pointer at
# the time lean-benchmark paints it: data and bss take 476 to 484 bytes of the 2 KiB (lean-bsp-nucleo-l011 e60ebf2,
# which links no stdio), and the call chain down to the painting (main, app_main, lean_benchmark, LBMK_benchmarkit,
# LBMK_init_stack) 390 to 410, so 1024 bytes leaves 130 to 155 to spare. An operation that uses more reads as "more
# than 1024 bytes": too small a window shows, too large a one would silently overwrite the data below it.
from leanbsp_platform import LeanBspPlatform

# ML-KEM: the stream harness (libmlkem-lbmk/source/core_stream.h), the keys and the ciphertext in flash, the
# ciphertext through callbacks. Its window: with lean-bsp-nucleo-l011 34436fc, data and bss end at 416 bytes and the
# call chain down to the painting takes about 488 (main 96, app_main 40, lean_benchmark 184, LBMK_benchmarkit 88 and
# about 64 of arrays, LBMK_init_stack 16), so 1,072 bytes leave about 72 above the data, and cover the 1,024 bytes a
# decapsulation of the streamed variant needs (Renode) with 48 to spare.
helper = LeanBspPlatform('nucleo-l011', cacheless=True,
                         build_params=['AES_MAX_STACK_SIZE=1024', 'KEM_STREAM=1', 'KEM_MAX_STACK_SIZE=1072'])
