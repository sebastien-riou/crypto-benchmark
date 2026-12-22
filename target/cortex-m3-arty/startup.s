/* Start-up code of the Arm Cortex-M3 on the Arty (target cortex-m3-arty): the vector table at 0, the code RAM's
   base, which the core reads at reset (initial stack pointer, then reset handler). The UART loader of m3-arty-bench
   writes .data in place: no copy. Every exception goes to m3_fault (hal.c), which reports it on the UART and
   stops: the benchmark uses no interrupt. */
	.syntax unified
	.cpu cortex-m3
	.thumb

	.section .isr_vector, "a", %progbits
	.global g_pfnVectors
g_pfnVectors:
	.word _estack
	.word Reset_Handler
	.rept 14
	.word Fault_Handler
	.endr

	.section .text.Reset_Handler, "ax", %progbits
	.global Reset_Handler
	.type Reset_Handler, %function
	.thumb_func
Reset_Handler:
	ldr sp, =_estack
	/* clear .bss */
	ldr r0, =_sbss
	ldr r1, =_ebss
	movs r2, #0
1:
	cmp r0, r1
	bhs 2f
	str r2, [r0], #4
	b 1b
2:
	bl main
3:
	b 3b
	.size Reset_Handler, .-Reset_Handler

	.section .text.Fault_Handler, "ax", %progbits
	.type Fault_Handler, %function
	.thumb_func
Fault_Handler:
	/* the exception frame the core stacked (r0-r3, r12, lr, pc, xPSR), on the main stack: the only one used */
	mrs r0, msp
	b m3_fault
	.size Fault_Handler, .-Fault_Handler
