# Nearest centroid, from two coordinates to machine code

Read the [C function](classify.c) or the [bare-metal Rust function](classify.rs), then follow a byte count to the exact assembly that produced it. Each number measures the ELF `classify` function alone. It excludes alignment outside the symbol, startup, stack, the caller and any board support.

| Family votes | Representative device | CPU | C · GCC | C · Clang | Rust · rustc |
| --- | --- | --- | ---: | ---: | ---: |
| STM32 · 726 | [STM32F103C8](https://www.st.com/resource/en/datasheet/stm32f103c8.pdf) | Cortex-M3 | [16](asm/cortex-m3/gcc.s) | [24](asm/cortex-m3/clang.s) | [28](asm/cortex-m3/rustc.s) |
| ESP32 · 652 | [ESP32-C3](https://www.espressif.com/sites/default/files/documentation/esp32-c3_datasheet_en.pdf) | RISC-V RV32IMC | [18](asm/rv32imc/gcc.s) | [16](asm/rv32imc/clang.s) | [16](asm/rv32imc/rustc.s) |
| RP2xxx · 615 | [RP2040](https://www.raspberrypi.com/products/rp2040/) | Cortex-M0+ | [16](asm/cortex-m0plus/gcc.s) | [28](asm/cortex-m0plus/clang.s) | [32](asm/cortex-m0plus/rustc.s) |
| nRF · 318 | [nRF52840](https://www.nordicsemi.com/Products/nRF52840) | Cortex-M4F | [16](asm/cortex-m4/gcc.s) | [24](asm/cortex-m4/clang.s) | [28](asm/cortex-m4/rustc.s) |
| ATSAM · 104 | [ATSAMD21G18A](https://www.microchip.com/en-us/product/ATSAMD21G18) | Cortex-M0+ | [16](asm/cortex-m0plus/gcc.s) | [28](asm/cortex-m0plus/clang.s) | [32](asm/cortex-m0plus/rustc.s) |

**Why these five?** We ranked named chip families by intended use over the next year among 1,257 respondents to this question in the Rust Embedded Devices Working Group’s 2024 community survey. Multiple answers were possible. We excluded “Other” and chose one example part per family. ATSAM led the next option, NXP LPC or i.MX RT, by just one response. This convenience sample measures developer interest. It cannot establish global shipment rankings or rank individual parts. See the [OneVariable tabulation, 9 April 2025, Survey Results](https://onevariable.com/blog/embedded-rust-production/), accessed 14 December 2026.

## Work a prediction by hand

Each input is a signed 8-bit integer. Class 0 has prototype `(-4, 1)` and class 1 has prototype `(2, -3)`. The oracle computes squared distances independently.

```text
d0 = (x + 4)² + (y - 1)²
d1 = (x - 2)² + (y + 3)²
d0 - d1 = 4 (3x - 2y + 1)
```

At `(-1, -1)` both distances are 13. The tie goes to class 0. At `(0, 0)` the distances are 17 and 13, so class 1 wins. Widening the coordinates before multiplication gives a margin in [−637, 638], easily represented by a signed 32-bit integer.

The [Lean proof](../core/Centroid.lean) covers the identity, decision and tie rule for all mathematical integers. The [six-language checks](../core/check.py) compare the same decision with an independent distance formula. The experiment here follows that decision through two integer implementations to real machine instructions.

Run `python3 -B embedded/check_fortran.py` for a separate [Fortran 2008 host calculation](classify.f90). The [test](check_fortran.py) compiles it with GNU Fortran (`FC` overrides `gfortran`), checks every one of the 65,536 predictions against squared distances, and compares the output digest to the target reference. It runs without a device or emulator. The compiler listings below cover C and Rust.

Why does [RISC-V Rust](asm/rv32imc/rustc.s) compare against **638**? The shifts, add and subtraction form `3x - 2y`, whose maximum is 637. The classifier accepts exactly 0 through 637. An unsigned comparison with 638 rejects every negative value too, because its bit pattern represents a large unsigned number. The compiler uses `sltiu` to make this comparison without branching.

Compare the [Cortex-M3 Rust listing](asm/cortex-m3/rustc.s). It also loads 638. The `push` saves the frame pointer and return address, and the matching `pop` restores the frame pointer and branches back to the caller. This is why even a tiny isolated function can need a stack.

For an application of nearest-centroid classification with learned prototypes, see I. Levner (2005), [“Feature selection and nearest centroid classification for protein mass spectrometry”](https://pmc.ncbi.nlm.nih.gov/articles/PMC1274262/), *BMC Bioinformatics* 6, 68, [doi:10.1186/1471-2105-6-68](https://doi.org/10.1186/1471-2105-6-68). We chose the two prototypes for this arithmetic exercise. We did not train on the paper’s data or replicate its accuracy experiment.

## What was measured

[The experiment](matrix.py) compiles freestanding C11 and `#![no_std]` Rust libraries with optimization level 2. It assembles each emitted listing, extracts the function bytes from a little-endian 32-bit ELF object and rejects relocations in the code section. GCC uses its own assembler driver. Clang assembles both Clang and rustc output. Clang and rustc both use LLVM.

For each of 15 builds, Unicorn executes all **65,536 input pairs** in increasing signed order, x outermost. The harness sign-extends the inputs into the C argument registers and provides a stack and return address. It checks return within 64 instructions, stack pointer restoration and exact class agreement. Each run yielded 32,768 ones and 32,768 zeros, including 85 ties assigned to zero. Together these make **983,040 emulated calls**. Two devices share a Cortex-M0+ profile, so the two identical sets of assembly listings are stored once.

**Negative control.** We changed `margin > 0` to `margin >= 0` in disposable copies of both kernels and rebuilt for Cortex-M3 with GCC and rustc. The emulator rejected both at the first tie, `(-85, -127)`. Both returned 1 where the oracle required 0.

These are instruction-level checks of a particular build and calling convention. The emulator uses Cortex-M0 for the M0+ instruction subset, Cortex-M3 and M4 for those cores, and generic RV32 for ESP32-C3. The test does not cover every register state, MCU peripherals, boot, real boards, latency, power or performance on unseen data. These functions need a board-specific caller before deployment. This is an engineering example, not for submission. It has not been peer reviewed.

## Repeat the experiment

From the repository root, check recorded hashes, flags, coverage and the independent oracle using only the Python standard library.

```sh
python3 embedded/matrix.py check
```

To rerun the saved machine code without cross-compilers, install [Unicorn](https://www.unicorn-engine.org/) in an isolated Python environment. We used Python 3.13. The commands below assume an activated environment.

```sh
python3 -m pip install unicorn==2.1.4
python3 embedded/matrix.py replay
```

For a fresh build, put `arm-none-eabi-gcc`, `riscv32-esp-elf-gcc`, upstream LLVM `clang` with Arm and RISC-V targets and `rustc` on PATH. See [the ESP-IDF tools](https://docs.espressif.com/projects/esp-idf/en/latest/esp32c3/api-guides/tools/idf-tools.html) for Espressif’s compiler. Use your selected rustup toolchain.

```sh
python3 -m pip install pyelftools==0.32
rustup target add thumbv6m-none-eabi thumbv7m-none-eabi thumbv7em-none-eabihf riscv32imc-unknown-none-elf
python3 embedded/matrix.py build
```

The [manifest](matrix.json) records compiler versions, command argument arrays, source and listing hashes, exact function bytes and the SHA-256 of each output stream (one byte per class). In each command, substitute temporary paths ending in `.s` and `.o` for `{asm}` and `{obj}` and use `embedded/` as the working directory. The script handles this automatically.

- `check` checks consistency without running machine code.
- `replay` runs the archived function bytes against the distance oracle.
- `build` recompiles and emulates without touching the evidence. Different compiler versions may change sizes or require a different calling harness.
- `reproduce` also checks the fresh build against the committed manifest, including version strings and assembly hashes.
- `record` replaces the evidence after every build passes. Review the diff and update this table before publishing a new set.
