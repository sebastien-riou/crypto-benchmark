/* The Ibex demo system (ibex-arty-bench, bench/build_arty.tcl): one RAM of 256 KiB at 0x00100000 for code and data,
   loaded over JTAG. Ibex starts at boot address + 0x80 (0x00100080) after a reset: .vectors holds the trap vector
   table there, whose entry 32 jumps to _start. */
OUTPUT_ARCH( "riscv" )
LD_FEATURE("SANE_EXPR")
ENTRY(_start)

MEMORY
{
  RAM (xrw) : ORIGIN = 0x00100000, LENGTH = 256K
}

_estack = ORIGIN(RAM) + LENGTH(RAM);
_Min_Heap_Size = 0x200;      /* required amount of heap */
_Min_Stack_Size = 64*1024;   /* required amount of stack, as rv32imcb */

SECTIONS
{
  .vectors : ALIGN(256)
  {
    KEEP(*(.vectors))
  } >RAM

  .text : ALIGN(8)
  {
    *(.text)
    *(.text*)
    *(.eh_frame)
    KEEP (*(.init))
    KEEP (*(.fini))
    . = ALIGN(8);
    _etext = .;
  } >RAM

  .rodata : ALIGN(8)
  {
    *(.rodata)
    *(.rodata*)
    *(.srodata*)
    . = ALIGN(8);
    _erodata = .;
  } >RAM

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
  } >RAM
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
  } >RAM

  ._user_heap_stack (NOLOAD) :
  {
    . = ALIGN(8);
    PROVIDE ( end = . );
    PROVIDE ( _end = . );
    . = . + _Min_Heap_Size;
    . = . + _Min_Stack_Size;
    . = ALIGN(8);
  } >RAM

  /DISCARD/ :
  {
    libc.a ( * )
    libm.a ( * )
    libgcc.a ( * )
  }
}
