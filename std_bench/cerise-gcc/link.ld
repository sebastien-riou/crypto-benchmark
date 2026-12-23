/* std_bench.py's cerise-gcc target: Cerise's reference SoC in the benchmark configuration, code RAM 128 KiB at 0
   and data RAM 256 KiB at 0x20000000, as Cerise's sw/crt/cerise.ld lays them out: code, read-only data and the load
   image of .data in code RAM (the core reads it through its data port), .data, .bss, heap and stack in data RAM. */
OUTPUT_ARCH( "riscv" )
ENTRY(_start)

MEMORY
{
  CODE (rx)  : ORIGIN = 0x00000000, LENGTH = 128K
  DATA (rw)  : ORIGIN = 0x20000000, LENGTH = 256K
}

_estack = ORIGIN(DATA) + LENGTH(DATA);
_Min_Heap_Size = 0x200;
_Min_Stack_Size = 64*1024;

SECTIONS
{
  .text : ALIGN(8)
  {
    KEEP(*(.text.start))
    *(.text)
    *(.text*)
    *(.eh_frame)
    KEEP (*(.init))
    KEEP (*(.fini))
    . = ALIGN(8);
  } >CODE

  .rodata : ALIGN(8)
  {
    *(.rodata)
    *(.rodata*)
    *(.srodata*)
    . = ALIGN(8);
  } >CODE

  .init_array : ALIGN(8)
  {
    PROVIDE_HIDDEN (__init_array_start = .);
    KEEP (*(SORT(.init_array.*)))
    KEEP (*(.init_array))
    PROVIDE_HIDDEN (__init_array_end = .);
  } >CODE
  .fini_array : ALIGN(8)
  {
    PROVIDE_HIDDEN (__fini_array_start = .);
    KEEP (*(SORT(.fini_array.*)))
    KEEP (*(.fini_array))
    PROVIDE_HIDDEN (__fini_array_end = .);
  } >CODE

  .data : ALIGN(8)
  {
    _sdata = .;
    __global_pointer$ = . + 0x800;
    *(.data)
    *(.data*)
    *(.sdata*)
    . = ALIGN(4);
    _edata = .;
  } >DATA AT> CODE
  _sidata = LOADADDR(.data);

  .bss (NOLOAD) : ALIGN(8)
  {
    _sbss = .;
    *(.bss)
    *(.bss*)
    *(.sbss*)
    *(COMMON)
    . = ALIGN(4);
    _ebss = .;
  } >DATA

  ._user_heap_stack (NOLOAD) :
  {
    . = ALIGN(8);
    PROVIDE ( end = . );
    PROVIDE ( _end = . );
    . = . + _Min_Heap_Size;
    . = . + _Min_Stack_Size;
    . = ALIGN(8);
  } >DATA
}
