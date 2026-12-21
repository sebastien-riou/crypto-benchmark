/* The Arm Cortex-M3 on the Arty (m3-arty-bench, fpga/build.tcl): the code RAM (128 KiB at 0, the Code region, read
   through the I-Code and D-Code buses: code and constants, as in the flash of an MCU) and the SRAM (256 KiB at
   0x20000000, on the system bus: data, heap and stack). Both have no wait state and are written over the UART by
   the bitstream's loader (tools/m3_load.py), .data in place. */
ENTRY(Reset_Handler)

MEMORY
{
  CODE (rx)  : ORIGIN = 0x00000000, LENGTH = 128K
  SRAM (rwx) : ORIGIN = 0x20000000, LENGTH = 256K
}

_estack = ORIGIN(SRAM) + LENGTH(SRAM);
_Min_Heap_Size = 0x200;      /* required amount of heap */
_Min_Stack_Size = 64*1024;   /* required amount of stack, as rv32imcb */

SECTIONS
{
  .isr_vector :
  {
    KEEP(*(.isr_vector))
  } >CODE

  .text : ALIGN(4)
  {
    *(.text)
    *(.text*)
    *(.glue_7)
    *(.glue_7t)
    KEEP (*(.init))
    KEEP (*(.fini))
    . = ALIGN(4);
    _etext = .;
  } >CODE

  .rodata : ALIGN(4)
  {
    *(.rodata)
    *(.rodata*)
    . = ALIGN(4);
    _erodata = .;
  } >CODE

  .ARM.extab : { *(.ARM.extab* .gnu.linkonce.armextab.*) } >CODE
  .ARM.exidx : { __exidx_start = .; *(.ARM.exidx*) __exidx_end = .; } >CODE

  .data : ALIGN(4)
  {
    _sdata = .;
    *(.data)
    *(.data*)
    *(.RamFunc)
    *(.RamFunc*)
    . = ALIGN(4);
    _edata = .;
  } >SRAM
  _sidata = LOADADDR(.data);   /* = _sdata: the loader writes .data in place */

  .bss (NOLOAD) : ALIGN(4)
  {
    _sbss = .;
    __bss_start__ = _sbss;
    *(.bss)
    *(.bss*)
    *(COMMON)
    . = ALIGN(4);
    _ebss = .;
    __bss_end__ = _ebss;
  } >SRAM

  ._user_heap_stack (NOLOAD) :
  {
    . = ALIGN(8);
    PROVIDE ( end = . );
    PROVIDE ( _end = . );
    . = . + _Min_Heap_Size;
    . = . + _Min_Stack_Size;
    . = ALIGN(8);
  } >SRAM

  /DISCARD/ :
  {
    libc.a ( * )
    libm.a ( * )
    libgcc.a ( * )
  }
}
