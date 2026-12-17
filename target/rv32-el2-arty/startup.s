# Start-up code of VeeR EL2 on the Arty (target rv32-el2-arty): the core starts at the ICCM's base (its reset
# vector), where .text.start is linked. Every trap stops in a loop: the benchmark uses no interrupt.
.section .text.start, "ax"
.global _start
_start:
	.option push
	.option norelax
	la gp, __global_pointer$
	.option pop
	la sp, _estack
	la t0, trap_handler
	csrw mtvec, t0
	# mrac (0x7c0), EL2's region access control, as its testbench's programs set it: the 256 MiB regions 0xc and
	# 0xd (the UART is at 0xd0580000) have side effects, the others none
	li t0, 0x5f555555
	csrw 0x7c0, t0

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
