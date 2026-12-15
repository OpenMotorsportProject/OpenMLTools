/* Copy board.h and classify.c next to this file before building.
 * Send '?' over USB serial for one report. Cortex-M4 and M7 only. */
#include <Arduino.h>

static void put_byte(unsigned char b) { Serial.write(b); }

static uint32_t ticks(void) {
    __asm__ volatile("" ::: "memory");
    return *(volatile uint32_t *)0xE0001004u; // DWT CYCCNT
}

#include "board.h"

void setup() {
    Serial.begin(115200);
    *(volatile uint32_t *)0xE000EDFCu |= 1u << 24; // DEMCR.TRCENA
    *(volatile uint32_t *)0xE0001000u |= 1u;       // DWT_CTRL.CYCCNTENA
}

void loop() {
    if (Serial.available() && Serial.read() == '?') {
        benchmark();
        Serial.flush();
    }
}
