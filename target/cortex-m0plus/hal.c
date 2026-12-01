#include <stdint.h>
#include <stdbool.h>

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

//****************************************************************************

//the Cortex-M0+ has no DWT cycle counter: SysTick, a 24-bit down counter, counts the core clock's cycles
#define SYST_CSR (*(volatile uint32_t *)0xE000E010u)
#define SYST_RVR (*(volatile uint32_t *)0xE000E014u)
#define SYST_CVR (*(volatile uint32_t *)0xE000E018u)
void EnableTiming(void){
  SYST_RVR = 0xFFFFFFu; //the whole 24 bits
  SYST_CVR = 0;         //any write clears it
  SYST_CSR = 5u;        //the processor clock, counting, no interrupt
}
uint64_t LBMK_get_cpu_timestamp(){
	return 0xFFFFFFu - SYST_CVR; //counting up
}
//a 24-bit counter: lean-benchmark computes durations modulo 2^24
unsigned int LBMK_cpu_timestamp_bits(){
	return 24;
}

void init(int argc, const char*argv[]){
  EnableTiming();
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
