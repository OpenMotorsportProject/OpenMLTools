---
tags: [openmltools, hardware, quantization]
---
# Signed Iris margins on physical boards

On 14 December 2026 two boards ran the [same C kernel](../studies/edge/classify.c). Both returned **32,239 positive margins** and checksum **A9AD5FC5** in each of three runs. The board sweep varies both centered petal measurements over every signed-byte pair with centered sepal coordinates fixed at zero. The [host check](../studies/edge/boards.py) refits fold zero and recomputes the two aggregates. A checksum collision is possible. Only the [emulator test](../studies/edge/README.md) checks individual scores against the host.

| Platform | Execution and counter | Cycles per 256 scores, min / median / max | Evidence |
|---|---|---|---|
| ESP32-D0WD-V3 rev 3.1 | Xtensa CCOUNT, 328-byte RAM load, 40 MHz crystal, CPU frequency unmeasured | 10,751 / 10,751 / 10,751 | [Three reports](../studies/edge/esp32.json) |
| Arduino Nano R4 | RA4M1 Cortex-M4, DWT CYCCNT, default core clock settings | 8,708 / 8,708 / 8,844 | [Three reports](../studies/edge/nano-r4.json) |
| Teensy 4.1 | Cortex-M7 firmware compiled. USB data unavailable. | No board measurement | [Emulated GCC](../studies/edge/asm/cortex-m7/gcc.s) · [Clang](../studies/edge/asm/cortex-m7/clang.s) · [Rust](../studies/edge/asm/cortex-m7/rustc.s) |

## How to read the counter

The [benchmark](../studies/edge/board.h) traverses z = −128…127 in order and w = −128…127 inside each row. Initialize a 32-bit accumulator to 2166136261. XOR each signed margin's 32-bit representation into the accumulator, multiply by 16777619 and keep the low 32 bits. This is a word-wise checksum. Each serial line starts with OML1, then the checksum, positive count and 32 unsigned cycle differences in hexadecimal. Capture every eighth row starting at −128 for 96 batches across three runs per board. The evidence files normalize line endings and trailing spaces. Source hashes cover the program used.

Timing includes the C call, loop, checksum, class count and counter overhead. Serial output occurs after sampling. Interrupts were enabled. No timebase calibration, baseline subtraction, independent current measurement or stack watermark was available. Do not interpret a counter tick as a unit of energy or these results as model-only latency, an accuracy estimate or a ranking of boards. To measure energy, record the board supply voltage, timestamped current, sampling interval, shunt calibration and uncertainty, plus an idle trace of identical length. Keep those raw readings with the firmware revision.

## Reproduction

Run `python3 -B studies/edge/boards.py` for an offline check. Live tests require a spare device and an explicit serial port. Host validation and CI never upload code.

- **Original ESP32 only.** Use Espressif's Xtensa GCC 15.2.0 (esp-15.2.0_20251204) and esptool 5.3.1. [The loader](../studies/edge/esp32.py) builds the [entry point](../studies/edge/esp32.c) and [linker script](../studies/edge/iram.ld) for the original ESP32. It checks a single instruction-RAM segment, uses the [ROM RAM upload protocol](https://docs.espressif.com/projects/esptool/en/latest/esp32/esptool/advanced-commands.html), then pulses RTS to restart. No flash writes. This is a different architecture from the ESP32-C3.
- **[Arduino Nano R4](https://docs.arduino.cc/hardware/nano-r4/) and [Teensy 4.1](https://www.pjrc.com/store/teensy41.html).** Build with Arduino CLI 1.4.1. Copy [board.ino](../studies/edge/board/board.ino), [board.h](../studies/edge/board.h) and [classify.c](../studies/edge/classify.c) together into a temporary directory named `board`. Use `arduino:renesas_uno@1.6.0` with `arduino:renesas_uno:nanor4` or `teensy:avr@1.62.0` with `teensy:avr:teensy41`. Keep default build settings. Uploading replaces the application sketch. The sketch waits for a single `?` at 115200 baud over USB serial. The Nano build reported 39,352 program bytes and 3,940 bytes for globals, including framework and USB. The Teensy build reported 10,196 bytes of code, 3,016 bytes of data and 8,288 header bytes. Only the Nano was flashed.

The Nano binary SHA-256 was `010def6a796f4376ed82e15e9781027198dcd089677020193e2271c250d3d6eb`. The Teensy HEX SHA-256 was `edf81fc5e389ca7152582311e1eb74cbcbe17d44c958e46f7807c83965630954`. Different toolchain builds can change these hashes. After connecting the correct device, capture into a separate checkout for comparison. These commands replace that checkout's serial evidence only after validation.

```sh
python3 -B studies/edge/boards.py --capture esp32 --port "$ESP_PORT"
python3 -B studies/edge/boards.py --capture nano-r4 --port "$NANO_PORT"
```

[All tools](Tools.md) · [Progress](Progress.md) · [Home](Home.md)
