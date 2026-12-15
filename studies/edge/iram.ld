/* Original ESP32 only. ROM UART address from ESP-IDF esp32.rom.ld. */
ENTRY(app)
PROVIDE(uart_tx_one_char = 0x40009200);
SECTIONS {
    .text 0x40090000 : ALIGN(4) {
        *(.literal .literal.* .text .text.*)
        . = ALIGN(4);
    }
    ASSERT(SIZEOF(.text) < 0x4000, "RAM program too large")
    .data : { *(.data* .bss* .rodata*) }
    ASSERT(SIZEOF(.data) == 0, "unexpected data section")
}
