// crypto-benchmark's hardware abstraction on VeeR EL2 (veer-arty-bench, Arty A7-100T): the bitstream's UART at
// 0xd0580000 (transmit only, RAW_COM=1 builds) and EL2's 64-bit mcycle counter. Start-up code and linker script in
// this folder; malloc on _sbrk.
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <errno.h>

//bench/rtl/el2_axi_uart.sv: a byte written to TX is sent; STATUS bit 0 is set while a byte is being sent
#define UART_TX 0xd0580000u
#define UART_STATUS 0xd0580004u
#define UART_STATUS_BUSY 1

static inline uint32_t reg_read(uint32_t addr){
  return *(volatile uint32_t *)addr;
}
static inline void reg_write(uint32_t addr, uint32_t v){
  *(volatile uint32_t *)addr = v;
}

void init(int argc, const char*argv[]){
  (void)argc;
  (void)argv;
#ifdef EL2_MFDC_SET
  //-DEL2_MFDC_SET=<mask>: set these bits of mfdc (0x7f9), EL2's feature-disable register; bit 3 disables all
  //branch prediction (design/dec/el2_dec_tlu_ctl.sv: dec_tlu_bpred_disable = mfdc[3])
  __asm__ volatile("csrs 0x7f9, %0" : : "r"((uint32_t)(EL2_MFDC_SET)));
#endif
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
    while(reg_read(UART_STATUS) & UART_STATUS_BUSY);
    reg_write(UART_TX, buf8[i]);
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
//the core's clock, which mcycle counts: -DEL2_CLK_HZ=<Hz>, the clock of the bitstream (its top_arty_el2.version)
#ifndef EL2_CLK_HZ
#define EL2_CLK_HZ 20000000u
#endif
uint64_t LBMK_cpu_timestamp_hz(void){
  return EL2_CLK_HZ;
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
