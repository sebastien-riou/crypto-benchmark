/*
 * Start-up code of std_bench.py's RISC-V targets in rv-arty-bench (VexiiRiscv, Hazard3), for GCC and newlib-nano,
 * as the cerise-gcc target's: the core resets to 0x80000000, the start of the code RAM, where the linker script puts
 * this code; every trap stops in a loop that writes the exit register (the simulation stops), .data is copied from
 * code RAM and .bss cleared, then main; returning from it writes the exit register with main's value.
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
        li      t0, 0x10000020
        sw      a0, 0(t0)
5:      j       5b
        .size _start, .-_start

        .align 2
trap:   li      t0, 0x10000020
        li      t1, 15
        sw      t1, 0(t0)
        j       trap
