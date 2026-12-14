"""Compile to assembly, extract classify from the assembled ELF, test all i8 pairs."""

import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
MANIFEST = ROOT / "matrix.json"
TARGETS = {
    "STM32F103C8": ("cortex-m3", "thumbv7m-none-eabi"),
    "ESP32-C3": ("rv32imc", "riscv32imc-unknown-none-elf"),
    "RP2040": ("cortex-m0plus", "thumbv6m-none-eabi"),
    "nRF52840": ("cortex-m4", "thumbv7em-none-eabihf"),
    "ATSAMD21G18A": ("cortex-m0plus", "thumbv6m-none-eabi"),
}
COMPILERS = ("gcc", "clang", "rustc")
FEATURES = range(-128, 128)
OUTPUT_HASH = "9a1c628f93afcdab708b11ec58c8cc429f1a10b53a9e8d2102dab691cff662ef"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def expected(x, y):
    """Compute actual squared distances, independently of the linear kernel."""
    d0 = (x + 4) ** 2 + (y - 1) ** 2
    d1 = (x - 2) ** 2 + (y + 3) ** 2
    return int(d1 < d0)


def instructions(cpu, triple, compiler):
    """Return reproducible commands relative to embedded/. Outputs go to scratch."""
    if cpu == "rv32imc":
        gcc = "riscv32-esp-elf-gcc"
        clang_target = "riscv32-unknown-elf"
        arch = ["-march=rv32imc", "-mabi=ilp32", "-mno-relax"]
    else:
        gcc = "arm-none-eabi-gcc"
        clang_target = "arm-none-eabi"
        arch = [f"-mcpu={cpu}", "-mthumb"]
        if cpu == "cortex-m4":
            arch += ["-mfpu=fpv4-sp-d16", "-mfloat-abi=hard"]
        else:
            arch += ["-mfloat-abi=soft"]
    clang = ["clang", "--no-default-config", f"--target={clang_target}"]
    driver = ([gcc] if compiler == "gcc" else clang) + arch
    if compiler == "rustc":
        compile_cmd = ["rustc", "--edition=2024", "--target", triple, "--crate-type=lib",
                       "-C", "panic=abort", "-C", "opt-level=2"]
        if cpu != "rv32imc":
            compile_cmd += ["-C", f"target-cpu={cpu}"]
        compile_cmd += ["--emit=asm", "classify.rs"]
    else:
        compile_cmd = driver + ["-std=c11", "-ffreestanding", "-O2", "-S", "classify.c"]
    return compile_cmd + ["-o", "{asm}"], driver + ["-c", "{asm}", "-o", "{obj}"]


def extract(obj, cpu):
    """Reject unresolved code or a function built for the wrong architecture."""
    from elftools.elf.elffile import ELFFile

    with obj.open("rb") as stream:
        elf = ELFFile(stream)
        arm = cpu != "rv32imc"
        machine = "EM_ARM" if arm else "EM_RISCV"
        require(elf["e_machine"] == machine and elf.little_endian and elf.elfclass == 32,
                f"expected little-endian ELF32 {machine}")
        symbol, = elf.get_section_by_name(".symtab").get_symbol_by_name("classify")
        section = elf.get_section(symbol["st_shndx"])
        require(symbol["st_info"]["type"] == "STT_FUNC" and section["sh_flags"] & 4,
                "classify must be executable")
        for entry in elf.iter_sections():
            if entry["sh_type"] in ("SHT_REL", "SHT_RELA"):
                require(entry["sh_info"] != symbol["st_shndx"], "code needs relocation")
        # ARM Thumb function symbols have the low bit set.
        start = symbol["st_value"] - int(arm)
        end = start + symbol["st_size"]
        require(0 <= start < end <= section.data_size and start % 2 == 0,
                "invalid function boundaries")
        return section.data()[start:end]


def emulate(cpu, code):
    """Return from each call to a sentinel, with a strict instruction budget."""
    import unicorn as uc
    from unicorn import arm_const as a, riscv_const as r

    arm = cpu != "rv32imc"
    if arm:
        vm = uc.Uc(uc.UC_ARCH_ARM, uc.UC_MODE_THUMB | uc.UC_MODE_MCLASS)
        models = {"cortex-m0plus": a.UC_CPU_ARM_CORTEX_M0,
                  "cortex-m3": a.UC_CPU_ARM_CORTEX_M3,
                  "cortex-m4": a.UC_CPU_ARM_CORTEX_M4}
        vm.ctl_set_cpu_model(models[cpu])
        arg0, arg1 = a.UC_ARM_REG_R0, a.UC_ARM_REG_R1
        link, pc = a.UC_ARM_REG_LR, a.UC_ARM_REG_PC
    else:
        vm = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
        arg0, arg1 = r.UC_RISCV_REG_A0, r.UC_RISCV_REG_A1
        link, pc = r.UC_RISCV_REG_RA, r.UC_RISCV_REG_PC
    start, stop = 0x10000, 0x10800
    require(0 < len(code) < stop - start, "bad machine code size")
    vm.mem_map(start, 4096, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    vm.mem_write(start, code)
    sp = a.UC_ARM_REG_SP if arm else r.UC_RISCV_REG_SP
    stack = 0x21000
    vm.mem_map(stack - 4096, 4096, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    vm.reg_write(sp, stack)
    outputs = bytearray()
    for x in FEATURES:
        for y in FEATURES:
            # The C ABI sign-extends these 8-bit arguments to 32 bits.
            vm.reg_write(arg0, x & 0xFFFFFFFF)
            vm.reg_write(arg1, y & 0xFFFFFFFF)
            vm.reg_write(link, stop | int(arm))
            vm.emu_start(start | int(arm), stop, count=64)
            if vm.reg_read(pc) != stop:
                raise ValueError(f"{cpu} failed to return for ({x}, {y})")
            if vm.reg_read(sp) != stack:
                raise ValueError(f"{cpu} did not restore SP for ({x}, {y})")
            value = vm.reg_read(arg0)
            if value != expected(x, y):
                raise ValueError(f"{cpu} ({x}, {y}) predicted {value}, expected {expected(x, y)}")
            outputs.append(value)
    require(digest(outputs) == OUTPUT_HASH, "unexpected class sequence")
    return {"calls": len(outputs), "class_1": sum(outputs), "sha256": digest(outputs)}


def run(command):
    return subprocess.check_output(command, cwd=ROOT, timeout=60)


def build():
    evidence = {"versions": {}, "sources": sources(), "builds": {}}
    versions = evidence["versions"]
    for package in ("unicorn", "pyelftools"):
        versions[package] = importlib.metadata.version(package)
    listings = {}
    with TemporaryDirectory() as scratch:
        files = {"asm": Path(scratch) / "classify.s", "obj": Path(scratch) / "classify.o"}
        for target, (cpu, triple) in TARGETS.items():
            for compiler in COMPILERS:
                key = f"{target}/{compiler}"
                commands = instructions(cpu, triple, compiler)
                for cmd in commands:
                    tool = cmd[0]
                    if tool not in versions:
                        versions[tool] = run([tool, "--version"]).decode().splitlines()[0]
                    run([arg.format(**files) for arg in cmd])
                assembly = files["asm"].read_bytes()
                name = f"asm/{cpu}/{compiler}.s"
                require(listings.setdefault(name, assembly) == assembly, "same CPU, different listing")
                code = extract(files["obj"], cpu)
                result = emulate(cpu, code)
                evidence["builds"][key] = {
                    "commands": commands, "assembly": name, "assembly_sha256": digest(assembly),
                    "function_hex": code.hex(), "function_bytes": len(code),
                    "function_sha256": digest(code), "outputs": result,
                }
                print(f"{key:21s} {len(code):2d} bytes   {result['calls']:,} calls passed", flush=True)
    return evidence, listings


def sources():
    return {name: digest((ROOT / name).read_bytes())
            for name in ("classify.c", "classify.rs", "matrix.py")}


def inspect(replay):
    data = json.loads(MANIFEST.read_text())
    require(data["sources"] == sources(), "sources changed, rebuild before publishing evidence")
    expected_keys = {f"{target}/{tool}" for target in TARGETS for tool in COMPILERS}
    require(set(data["builds"]) == expected_keys, "incomplete build matrix")
    oracle = bytes(expected(x, y) for x in FEATURES for y in FEATURES)
    require(digest(oracle) == OUTPUT_HASH, "oracle changed")
    stats = {"calls": len(oracle), "class_1": sum(oracle), "sha256": digest(oracle)}
    for key, row in data["builds"].items():
        target, compiler = key.split("/")
        cpu, triple = TARGETS[target]
        name = f"asm/{cpu}/{compiler}.s"
        require(row["commands"] == list(instructions(cpu, triple, compiler)), f"{key} flags")
        require(row["assembly"] == name and row["assembly_sha256"] == digest((ROOT / name).read_bytes()),
                f"{key} listing changed")
        code = bytes.fromhex(row["function_hex"])
        require(len(code) == row["function_bytes"] > 0, f"{key} code size")
        require(digest(code) == row["function_sha256"], f"{key} machine code changed")
        require(row["outputs"] == stats, f"{key} results differ from oracle")
        if replay:
            require(emulate(cpu, code) == stats, f"{key} replay mismatch")
            print(f"{key:21s} {stats['calls']:,} calls passed", flush=True)
    if not replay:
        print(f"Checked {len(expected_keys)} records against sources, listings and oracle. No emulation.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", nargs="?", default="check",
                        choices=["check", "replay", "build", "record", "reproduce"])
    mode = parser.parse_args().mode
    if mode in ("check", "replay"):
        inspect(mode == "replay")
        return
    data, listings = build()
    if mode == "build":
        return
    if mode == "record":
        for name, content in listings.items():
            path = ROOT / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(content)
        MANIFEST.write_text(json.dumps(data, indent=2) + "\n")
    else:
        # JSON converts the tuples of commands to arrays.
        require(json.loads(json.dumps(data)) == json.loads(MANIFEST.read_text()),
                "rebuild differs from evidence, compare tool versions and flags")
    inspect(False)


if __name__ == "__main__":
    main()
