// crypto-benchmark's hardware abstraction on Cerise (the reference SoC of the cerise repository, its RTL model or
// its Arty bitstream), through the Cerise run time (cerise.h): the UART and the 64-bit cycle counter. Start-up
// code, linker script, stack and heap (malloc on sbrk) are the run time's; returning from main ends the run, with
// its status. RAW_COM=1 builds only: there is no receive path.
#include <stdbool.h>
#include <stdint.h>
#include "cerise.h"

void init(int argc, const char*argv[]){
  (void)argc;
  (void)argv;
}
void led1(bool on){
  (void)on;
}
bool button(void){
  return false;
}
void com_tx(const void *const buf, unsigned int size){
  const uint8_t*const buf8 = (const uint8_t*)buf;
  for(unsigned int i=0;i<size;i++){
    cerise_putc((char)buf8[i]);
  }
}
//there is no receive path, but the compiler must not know it (see target/rv32imc/hal.c)
volatile unsigned int cerise_com_rx_sink;
void com_rx(void *const buf, unsigned int size){
  __asm__ volatile("" : : : "memory");
  cerise_com_rx_sink = size + (buf != 0);
}
void delay_ms(unsigned int ms){
  (void)ms;
}

//cycle and cycleh: read the high word again until it has not changed. On the core with 64-bit integers
//(rv64y-cerise) cycle is the whole counter, and there is no cycleh
uint64_t LBMK_get_cpu_timestamp(void){
#if __riscv_xlen == 64
  uint64_t c;
  __asm__ volatile("csrr %0, cycle" : "=r"(c));
  return c;
#else
  uint32_t hi, lo, hi2;
  do{
    __asm__ volatile("csrr %0, cycleh" : "=r"(hi));
    __asm__ volatile("csrr %0, cycle" : "=r"(lo));
    __asm__ volatile("csrr %0, cycleh" : "=r"(hi2));
  }while(hi != hi2);
  return ((uint64_t)hi << 32) | lo;
#endif
}
unsigned int LBMK_cpu_timestamp_bits(void){
  return 64;
}
//the core's clock, which the cycle counter counts: 50 MHz on the Arty A7 (cerise's fpga/arty); on the RTL model the
//figure is only what the board would take. -DCERISE_CLK_HZ=<Hz> for a bitstream built at another clock.
#ifndef CERISE_CLK_HZ
#define CERISE_CLK_HZ 50000000u
#endif
uint64_t LBMK_cpu_timestamp_hz(void){
  return CERISE_CLK_HZ;
}
