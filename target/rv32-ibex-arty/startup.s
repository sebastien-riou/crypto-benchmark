# Start-up code of the Ibex demo system (target rv32-ibex-arty): Ibex resets to boot address + 0x80, entry 32 of
# the vector table below (mtvec is vectored, at the boot address). Every trap stops in a loop: the benchmark uses no
# interrupt.
.section .vectors, "ax"
.option push
.option norvc
.global _vectors_start
_vectors_start:
	.rept 32
	j trap_handler
	.endr
	j _start               # 0x80: reset
.option pop

.section .text
.global _start
_start:
	.option push
	.option norelax
	la gp, __global_pointer$
	.option pop
	la sp, _estack

	# .data is loaded in place (_sidata = _sdata): no copy. Clear .bss
	la a0, _sbss
	la a1, _ebss
	bgeu a0, a1, 2f
1:
	sw zero, (a0)
	addi a0, a0, 4
	bltu a0, a1, 1b
2:
	call main
3:
	j 3b

.align 2
trap_handler:
	j trap_handler
