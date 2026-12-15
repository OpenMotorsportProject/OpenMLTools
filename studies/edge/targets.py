"""Build, archive or replay four-register Iris margins on ARM and RV32."""
import argparse
import importlib.metadata
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

from compression import board_cases, model, dot, require

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE / "targets.json"
sys.path.insert(0, str(HERE.parents[1] / "embedded"))
import matrix

PROFILES = {**matrix.TARGETS,
            "Nano-R4": ("cortex-m4", "thumbv7em-none-eabihf"),
            "Teensy-4.1": ("cortex-m7", "thumbv7em-none-eabi")}


def oracle():
    weights, bias = model()
    cases = [(x, dot(x, weights) + bias) for x in board_cases()]
    digest = matrix.digest(b"".join(struct.pack("<i", score) for x, score in cases))
    require(len(cases) == 65572, "slice, 16 corners and 20 held-out samples required")
    return cases, {"calls": len(cases), "sha256": digest}


def replay(cpu, code, cases):
    import unicorn as uc
    from unicorn import arm_const as arm, riscv_const as rv
    thumb = cpu != "rv32imc"
    if thumb:
        vm = uc.Uc(uc.UC_ARCH_ARM, uc.UC_MODE_THUMB | uc.UC_MODE_MCLASS)
        model_name = cpu.upper().replace("-", "_").replace("PLUS", "")
        vm.ctl_set_cpu_model(getattr(arm, "UC_CPU_ARM_" + model_name))
        args = [getattr(arm, f"UC_ARM_REG_R{i}") for i in range(4)]
        link, pc, sp = arm.UC_ARM_REG_LR, arm.UC_ARM_REG_PC, arm.UC_ARM_REG_SP
    else:
        vm = uc.Uc(uc.UC_ARCH_RISCV, uc.UC_MODE_RISCV32)
        args = [getattr(rv, f"UC_RISCV_REG_A{i}") for i in range(4)]
        link, pc, sp = rv.UC_RISCV_REG_RA, rv.UC_RISCV_REG_PC, rv.UC_RISCV_REG_SP
    start, stop, stack = 0x10000, 0x10800, 0x21000
    require(0 < len(code) < stop - start, "code size")
    vm.mem_map(start, 4096, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    vm.mem_write(start, code)
    vm.mem_map(stack - 4096, 4096, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    vm.reg_write(sp, stack)
    for x, score in cases:
        for reg, value in zip(args, x, strict=True):
            vm.reg_write(reg, value & 0xffffffff)
        vm.reg_write(link, stop | int(thumb))
        vm.emu_start(start | int(thumb), stop, count=64)
        if vm.reg_read(pc) != stop or vm.reg_read(sp) != stack:
            raise ValueError(f"bad return on {cpu}, {x}")
        if vm.reg_read(args[0]) & 0xffffffff != score & 0xffffffff:
            raise ValueError(f"wrong margin on {cpu}, {x}, expected {score}")


def process(mode):
    build = mode in ("record", "reproduce")
    data = {} if build else json.loads(ARCHIVE.read_text())
    cases, stats = oracle()
    versions = ({p: importlib.metadata.version(p) for p in ("unicorn", "pyelftools")}
                if build else data["versions"])
    sources = {p: matrix.digest((HERE / p).read_bytes()) for p in
               ("classify.c", "classify.rs", "targets.py", "compression.py", "../../embedded/matrix.py")}
    rows, listings = {}, {}
    with TemporaryDirectory() as temp:
        paths = {"asm": Path(temp) / "iris.s", "obj": Path(temp) / "iris.o"}
        for board, (cpu, triple) in PROFILES.items():
            for tool in matrix.COMPILERS:
                key = f"{board}/{tool}"
                commands = list(matrix.instructions(cpu, triple, tool))
                name = f"asm/{cpu}/{tool}.s"
                if build:
                    for cmd in commands:
                        if cmd[0] not in versions:
                            version = subprocess.check_output([cmd[0], "--version"], text=True, timeout=30)
                            versions[cmd[0]] = version.splitlines()[0]
                        subprocess.run([arg.format(**paths) for arg in cmd], cwd=HERE,
                                       check=True, timeout=60)
                    asm = paths["asm"].read_bytes()
                    code = matrix.extract(paths["obj"], cpu)
                else:
                    asm = (HERE / name).read_bytes()
                    code = bytes.fromhex(data["builds"][key]["function_hex"])
                require(code and listings.setdefault(name, asm) == asm, f"listing mismatch {key}")
                rows[key] = dict(commands=commands, assembly=name, assembly_sha256=matrix.digest(asm),
                                 function_hex=code.hex(), function_sha256=matrix.digest(code),
                                 function_bytes=len(code), outputs=stats)
                if mode != "check":
                    replay(cpu, code, cases)
                    print(f"{key:<22} {len(code):3} bytes, {len(cases)} margins matched", flush=True)
    require(set(versions) == {"unicorn", "pyelftools", "arm-none-eabi-gcc",
                              "riscv32-esp-elf-gcc", "rustc", "clang"} and
            all(isinstance(v, str) and v for v in versions.values()), "missing version")
    result = dict(versions=versions, sources=sources, builds=rows)
    if mode == "record":
        for name, asm in listings.items():
            path = HERE / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(asm)
        ARCHIVE.write_text(json.dumps(result, indent=2) + "\n")
    else:
        require(result == json.loads(ARCHIVE.read_text()), "Iris target archive mismatch")
    print(f"{len(rows)} builds, {len(listings)} listings. Mode {mode}.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", nargs="?", default="check",
                     choices=["check", "replay", "record", "reproduce"])
    process(cli.parse_args().mode)
