/*
 * Start-up code of std_bench.py's cerise-gcc target: Cerise built without CHERI (the reference SoC of the cerise
 * repository), for GCC and newlib-nano. The same steps as Cerise's run time (its sw/crt/crt0-nocheri.S), without
 * its trap handling: Cerise resets to 0 (OpenOCD resumes there), every trap stops in a loop, .data is copied from
 * code RAM and .bss cleared, then main; returning from it loops.
 */
        .section .text.start, "ax", @progbits
        .globl _start
        .type _start, @function
_start:
        .option push
        .option norelax
        lla     gp, __global_pointer$
        .option pop
        lla     t0, trap
        csrw    mtvec, t0
        csrci   mstatus, 8              # interrupts off
        lla     sp, _estack
        lla     a0, _sidata
        lla     a1, _sdata
        lla     a2, _edata
1:      bgeu    a1, a2, 2f
        lw      t1, 0(a0)
        sw      t1, 0(a1)
        addi    a0, a0, 4
        addi    a1, a1, 4
        j       1b
2:      lla     a1, _sbss
        lla     a2, _ebss
3:      bgeu    a1, a2, 4f
        sw      zero, 0(a1)
        addi    a1, a1, 4
        j       3b
4:      call    main
5:      j       5b
        .size _start, .-_start

        .align 2
trap:   j       trap
