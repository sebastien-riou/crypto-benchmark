// crypto-benchmark's hardware abstraction on the Ibex demo system (ibex-arty-bench, Arty A7-100T): its UART at
// 0x80001000 (transmit only, RAW_COM=1 builds) and Ibex's 64-bit mcycle counter. Start-up code and linker script in
// this folder; malloc on _sbrk.
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <errno.h>

#define UART_BASE 0x80001000u
#define UART_TX_REG 4
#define UART_STATUS_REG 8
#define UART_STATUS_TX_FULL 2

static inline uint32_t reg_read(uint32_t addr){
  return *(volatile uint32_t *)addr;
}
static inline void reg_write(uint32_t addr, uint32_t v){
  *(volatile uint32_t *)addr = v;
}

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
    while(reg_read(UART_BASE + UART_STATUS_REG) & UART_STATUS_TX_FULL);
    reg_write(UART_BASE + UART_TX_REG, buf8[i]);
  }
}
//there is no receive path, but the compiler must not know it (see target/rv32imcb/hal.c)
void com_rx(void *const buf, unsigned int size){
  __asm__ volatile("" : : "r"(buf), "r"(size) : "memory");
}
void delay_ms(unsigned int ms){
  (void)ms;
}

//mcycle and mcycleh: read the high word again until it has not changed
uint64_t LBMK_get_cpu_timestamp(void){
  uint32_t hi, lo, hi2;
  do{
    __asm__ volatile("csrr %0, mcycleh" : "=r"(hi));
    __asm__ volatile("csrr %0, mcycle" : "=r"(lo));
    __asm__ volatile("csrr %0, mcycleh" : "=r"(hi2));
  }while(hi != hi2);
  return ((uint64_t)hi << 32) | lo;
}
unsigned int LBMK_cpu_timestamp_bits(void){
  return 64;
}
//the core's clock, which mcycle counts: -DIBEX_CLK_HZ=<Hz>, the clock of the bitstream (its top_artya7.version)
#ifndef IBEX_CLK_HZ
#define IBEX_CLK_HZ 50000000u
#endif
uint64_t LBMK_cpu_timestamp_hz(void){
  return IBEX_CLK_HZ;
}

//newlib's malloc gets its memory from _sbrk (libnosys is not linked because of -nostdlib)
//the heap starts at _end and must not grow into the stack reserved by _Min_Stack_Size (see link.ld)
void *_sbrk(ptrdiff_t incr){
  extern uint8_t _end;
  extern uint8_t _estack;
  extern uint8_t _Min_Stack_Size;
  static uint8_t *heap_end = NULL;
  const uintptr_t max_heap = (uintptr_t)&_estack - (uintptr_t)&_Min_Stack_Size;

  if(NULL == heap_end){
    heap_end = &_end;
  }
  if((uintptr_t)(heap_end + incr) > max_heap){
    errno = ENOMEM;
    return (void *)-1;
  }
  uint8_t *const prev_heap_end = heap_end;
  heap_end += incr;
  return prev_heap_end;
}
