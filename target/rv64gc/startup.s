

.section .text
.global _start      # Provide program starting address to linker
.global _estack

_start:

	la gp, __global_pointer$ # gp may be used as base for futher 'la' instructions
	
        # setup machine trap vector
1:      auipc   t0, %pcrel_hi(mtvec_interrupt_handler)  # load mtvec_interrupt_handler(hi)
        addi    t0, t0, %pcrel_lo(1b)                   # load mtvec_interrupt_handler(lo)
        csrw   mtvec, t0

        # setup a stack pointer
        la sp, _estack

        # enable the FPU (mstatus.FS = Initial) before any C code: the lp64d C library saves and restores
        # the floating point registers in setjmp/longjmp, which the harness uses for its exceptions
        li t0, 0x2000
        csrs mstatus, t0
        csrw fcsr, zero

 	// Load data section 
	li a0,0
	la a0, _sidata
	la a1, _sdata
	la a2, _edata
	bgeu a1, a2, 2f
1:
	lw t0, (a0)
	sw t0, (a1)
	addi a0, a0, 4
	addi a1, a1, 4
	bltu a1, a2, 1b
2:
	// Clear bss section
	la a0, _sbss
	la a1, _ebss
	bgeu a0, a1, 2f
1:
	sw zero, (a0)
	addi a0, a0, 4
	bltu a0, a1, 1b
2:

	# set mstatus.MIE=1 (enable M mode interrupts in general)
	li      t0, 0b0000000000001000
	csrrs   zero, mstatus, t0

	# set mie.MEIE=1 (enable M mode external interrupts)
	li      t0, 0b0000100000000000
	csrrs   zero, mie, t0

	csrr t0, mcycle
	csrr t1, mcycle



	call main

interrupt_handler:
        j .

wait_for_interrupt:
        wfi
        j wait_for_interrupt

.align 4
mtvec_interrupt_handler:
        j interrupt_handler
.byte 4 # workaround