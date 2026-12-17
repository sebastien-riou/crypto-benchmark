/* VeeR EL2 on the Arty (veer-arty-bench, bench/build_arty.tcl): the code in the ICCM (128 KiB at 0xee000000, where
   the core starts after a reset), everything else in the DCCM (256 KiB at 0xf0040000). Both are loaded over JTAG,
   through the debug module's abstract commands. The core's loads and stores do not reach the ICCM: constants
   (.rodata) are in the DCCM. The debugger writes the ICCM in words only: .text starts and ends on 8 bytes. */
OUTPUT_ARCH( "riscv" )
LD_FEATURE("SANE_EXPR")
ENTRY(_start)

MEMORY
{
  ICCM (rx) : ORIGIN = 0xee000000, LENGTH = 128K
  DCCM (rw) : ORIGIN = 0xf0040000, LENGTH = 256K
}

_estack = ORIGIN(DCCM) + LENGTH(DCCM);
_Min_Heap_Size = 0x200;      /* required amount of heap */
_Min_Stack_Size = 64*1024;   /* required amount of stack, as rv32imcb */

SECTIONS
{
  .text : ALIGN(8)
  {
    KEEP(*(.text.start))
    *(.text)
    *(.text*)
    KEEP (*(.init))
    KEEP (*(.fini))
    . = ALIGN(8);
    _etext = .;
  } >ICCM

  .rodata : ALIGN(8)
  {
    *(.rodata)
    *(.rodata*)
    *(.srodata*)
    *(.eh_frame)
    . = ALIGN(8);
    _erodata = .;
  } >DCCM

  .data : ALIGN(8)
  {
    _sdata = .;
    __global_pointer$ = . + 0x800;
    *(.data)
    *(.data*)
    *(.sdata*)
    *(.RamFunc)
    *(.RamFunc*)
    . = ALIGN(4);
    _edata = .;
  } >DCCM
  _sidata = LOADADDR(.data);   /* = _sdata: the loader writes .data in place */

  .bss (NOLOAD) : ALIGN(8)
  {
    _sbss = .;
    __bss_start = _sbss;
    *(.bss)
    *(.bss*)
    *(.sbss*)
    *(COMMON)
    . = ALIGN(4);
    _ebss = .;
    __bss_end = _ebss;
  } >DCCM

  ._user_heap_stack (NOLOAD) :
  {
    . = ALIGN(8);
    PROVIDE ( end = . );
    PROVIDE ( _end = . );
    . = . + _Min_Heap_Size;
    . = . + _Min_Stack_Size;
    . = ALIGN(8);
  } >DCCM

  /DISCARD/ :
  {
    libc.a ( * )
    libm.a ( * )
    libgcc.a ( * )
  }
}
