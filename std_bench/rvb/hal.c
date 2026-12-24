// std_bench.py's RISC-V targets in rv-arty-bench: the UART and the cycle counter of its peripherals (rtl/rvb_periph.sv)
// at 0x10000000: UART data at +0 (a write sends a byte), status at +4 (bit 0: sending), the system's 64-bit cycle
// counter at +0x10 (low) and +0x14 (high). The same counter on every core, whatever its CSRs.
#include <stdint.h>

#define RVB_UART_DATA   (*(volatile uint32_t *)0x10000000u)
#define RVB_UART_STATUS (*(volatile uint32_t *)0x10000004u)
#define RVB_CYCLES_LO   (*(volatile uint32_t *)0x10000010u)
#define RVB_CYCLES_HI   (*(volatile uint32_t *)0x10000014u)
#define RVB_UART_BUSY   1u

void init(int argc, const char *argv[])
{
    (void)argc;
    (void)argv;
}
void com_tx(const void *const buf, unsigned int size)
{
    const uint8_t *const buf8 = (const uint8_t *)buf;
    for (unsigned int i = 0; i < size; i++) {
        while (RVB_UART_STATUS & RVB_UART_BUSY);
        RVB_UART_DATA = buf8[i];
    }
}
// read the high word again until it has not changed
uint64_t LBMK_get_cpu_timestamp(void)
{
    uint32_t hi, lo, hi2;
    do {
        hi = RVB_CYCLES_HI;
        lo = RVB_CYCLES_LO;
        hi2 = RVB_CYCLES_HI;
    } while (hi != hi2);
    return ((uint64_t)hi << 32) | lo;
}
