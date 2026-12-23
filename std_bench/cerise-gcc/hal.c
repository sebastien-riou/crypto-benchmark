// std_bench.py's cerise-gcc target: the UART and the cycle counter of Cerise's reference SoC (Cerise built without
// CHERI), for GCC builds, as the Cerise run time's cerise.h: the UART at 0x40000000, its data register at +0 (a
// write sends a byte) and status at +4 (bit 0: can send); the cycle and cycleh counters.
#include <stdint.h>

#define CERISE_UART_DATA   (*(volatile uint32_t *)0x40000000u)
#define CERISE_UART_STATUS (*(volatile uint32_t *)0x40000004u)
#define CERISE_UART_CAN_SEND 1u

void init(int argc, const char *argv[])
{
    (void)argc;
    (void)argv;
}
void com_tx(const void *const buf, unsigned int size)
{
    const uint8_t *const buf8 = (const uint8_t *)buf;
    for (unsigned int i = 0; i < size; i++) {
        while (!(CERISE_UART_STATUS & CERISE_UART_CAN_SEND));
        CERISE_UART_DATA = buf8[i];
    }
}
// cycle and cycleh: read the high word again until it has not changed
uint64_t LBMK_get_cpu_timestamp(void)
{
    uint32_t hi, lo, hi2;
    do {
        __asm__ volatile("csrr %0, cycleh" : "=r"(hi));
        __asm__ volatile("csrr %0, cycle" : "=r"(lo));
        __asm__ volatile("csrr %0, cycleh" : "=r"(hi2));
    } while (hi != hi2);
    return ((uint64_t)hi << 32) | lo;
}
