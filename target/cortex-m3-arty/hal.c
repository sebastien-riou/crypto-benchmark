// crypto-benchmark's hardware abstraction on the Arm Cortex-M3 on the Arty A7-100T (m3-arty-bench): the system's UART
// at 0x40000000 (transmit only, RAW_COM=1 builds) and the DWT's 32-bit cycle counter, CYCCNT. Start-up code and
// linker script in this folder; malloc on _sbrk.
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <errno.h>

//rtl/m3_periph.sv: a byte written to UART_DATA is sent; STATUS bit 0 is set while a byte is being sent. CLK_HZ holds
//the bitstream's clock, which CYCCNT counts
#define UART_DATA 0x40000000u
#define UART_STATUS 0x40000004u
#define UART_STATUS_BUSY 1
#define SYS_CLK_HZ 0x40000018u
//the DWT (ARMv7-M Architecture Reference Manual, C1.8): DEMCR.TRCENA enables it, DWT_CTRL.CYCCNTENA the counter
#define DEMCR 0xe000edfcu
#define DEMCR_TRCENA (1u << 24)
#define DWT_CTRL 0xe0001000u
#define DWT_CYCCNT 0xe0001004u

static inline uint32_t reg_read(uint32_t addr){
  return *(volatile uint32_t *)addr;
}
static inline void reg_write(uint32_t addr, uint32_t v){
  *(volatile uint32_t *)addr = v;
}

void init(int argc, const char*argv[]){
  (void)argc;
  (void)argv;
  reg_write(DEMCR, reg_read(DEMCR) | DEMCR_TRCENA);
  reg_write(DWT_CYCCNT, 0);
  reg_write(DWT_CTRL, reg_read(DWT_CTRL) | 1u);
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
    reg_write(UART_DATA, buf8[i]);
  }
}
//the receive path is not used, but the compiler must not know it (see target/rv32imcb/hal.c)
void com_rx(void *const buf, unsigned int size){
  __asm__ volatile("" : : "r"(buf), "r"(size) : "memory");
}
void delay_ms(unsigned int ms){
  (void)ms;
}

//CYCCNT is 32 bits wide (lean-benchmark's default width): a call of up to 2^32 cycles, 76 s at 55.944 MHz, is
//measured right
uint64_t LBMK_get_cpu_timestamp(void){
  return reg_read(DWT_CYCCNT);
}
unsigned int LBMK_cpu_timestamp_bits(void){
  return 32;
}
uint64_t LBMK_cpu_timestamp_hz(void){
  return reg_read(SYS_CLK_HZ);
}

//every exception of the vector table (startup.s), with the frame the core stacked: one line of text on the UART (the
//exception number, the fault status and address registers, the stacked pc and lr), then a loop. The host sees it in
//the UART log
#define SCB_CFSR 0xe000ed28u
#define SCB_HFSR 0xe000ed2cu
#define SCB_MMFAR 0xe000ed34u
#define SCB_BFAR 0xe000ed38u
static void fault_hex(const char *name, uint32_t v){
  char s[16];
  unsigned int n = 0;
  while(*name){
    s[n++] = *name++;
  }
  s[n++] = '=';
  for(int i = 28; i >= 0; i -= 4){
    s[n++] = "0123456789abcdef"[(v >> i) & 0xf];
  }
  s[n++] = ' ';
  com_tx(s, n);
}
__attribute__((noreturn, used)) void m3_fault(const uint32_t *frame){
  uint32_t ipsr;
  __asm__ volatile("mrs %0, ipsr" : "=r"(ipsr));
  com_tx("\nM3 FAULT ", 10);
  fault_hex("ipsr", ipsr);
  fault_hex("cfsr", reg_read(SCB_CFSR));
  fault_hex("hfsr", reg_read(SCB_HFSR));
  fault_hex("mmfar", reg_read(SCB_MMFAR));
  fault_hex("bfar", reg_read(SCB_BFAR));
  fault_hex("pc", frame[6]);
  fault_hex("lr", frame[5]);
  fault_hex("sp", (uint32_t)(uintptr_t)frame);
  com_tx("\n", 1);
  for(;;){
  }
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
