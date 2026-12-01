#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>
#include <errno.h>

typedef struct
{
    uint32_t RxTx;
    uint32_t TxFull;
    uint32_t RxEmpty;
    uint32_t EventStatus;
    uint32_t EventPending;
    uint32_t EventEnable;
} UART;

const uint32_t TxEvent = 1;
const uint32_t RxEvent = 2;
volatile UART *const uart = (UART *)0x60001800;

void init(int argc, const char*argv[]){

}
void led1(bool on){

}
bool button(){
    return false;
}
void com_tx(const void *const buf, unsigned int size){
    const uint8_t*const buf8 = (const uint8_t*const)buf;
    for(unsigned int i=0;i<size;i++){
        //wait tx buffer ready
        while (uart->TxFull);

        //send the byte
        uart->RxTx = buf8[i];
    }
}
void com_rx(void *const buf, unsigned int size){
  //there is no receive path on this target, but the compiler must not know it:
  //otherwise LTO proves the lean-com synchronization never completes and discards
  //everything after it, including the benchmarked code (RAW_COM=0 builds are used to
  //measure the static memory footprint)
  __asm__ volatile("" : : "r"(buf), "r"(size) : "memory");
}
void delay_ms(unsigned int ms){

}

uint64_t LBMK_get_cpu_timestamp(){
	uint64_t mcycle;

	// RV64: mcycle is 64 bits wide (mcycleh exists only on RV32)
	asm volatile("csrr %0, mcycle" : "=r"(mcycle));

	return mcycle;
}

//the full 64-bit mcycle: lean-benchmark then measures calls longer than 2^32 cycles (by default it takes the counter
//for a 32-bit one and computes durations modulo 2^32)
unsigned int LBMK_cpu_timestamp_bits(){
	return 64;
}

//heap use for lean-benchmark: ../../common/lbmk_heap.c (CMakeLists.txt)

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
