/* RAM entry point for original Xtensa ESP32 in serial download mode. */
#include <stdint.h>
extern int uart_tx_one_char(unsigned char byte);
static void put_byte(unsigned char b) { uart_tx_one_char(b); }
static uint32_t ticks(void) {
    uint32_t count;
    __asm__ volatile("rsr.ccount %0" : "=a"(count) : : "memory");
    return count;
}
#include "board.h"

void app(void) {
    benchmark();
    for (;;) __asm__ volatile("nop"); /* Host pulses RTS immediately after capture. */
}
