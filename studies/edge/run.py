"""Host checks for compression, deployment and tabular decision examples."""
import argparse
from itertools import product
import os
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import compression as comp
import decisions
import boards
import targets

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from fortran import compile_fortran


def steps(x):
    a, b, c, d = x
    w = (65, 27, 127, 75)
    fixed = (abs(a*b)+8)//16 * (-1 if a*b < 0 else 1)
    margin = comp.dot(x, w)-161
    pruned = sum(u*v for u, v in zip(x, w) if abs(v) >= 32)-161
    sparse = sum(x[i]*v for i, v in ((0, 65), (2, 127), (3, 75)))-161
    lanes = [u*v for u, v in zip(x, w)]
    target = max(c+b, c+d)
    return (fixed, margin, max(map(abs, x)), pruned, sparse, comp.tiled(x, w)-161,
            sum(lanes)-161, a+b, a+target, target, 4*b if a >= 0 else 0)


def oracle(x, w, bias):
    a,b,c,d = x
    scaled = abs(a*b)/16
    rounded = int(scaled) + int(scaled-int(scaled) >= .5)
    score = sum(xi*wi for xi, wi in zip(x, w)) + bias
    cut = score-b*w[1]
    td = c+max(b,d)-a
    return (rounded if a*b >= 0 else -rounded, score, max(max(x), -min(x)), cut, cut,
            score, score, 2*a+(b-a), 2*a+td, a+td, int(b/.25) if a >= 0 else 0)


def ports(build):
    for name, tool, flags in (
        ("C", os.getenv("CC","cc"), ["-std=c11","-Wall","-Werror","kernels.c","classify.c"]),
        ("C++", os.getenv("CXX","c++"), ["-std=c++17","-Wall","-Werror","kernels.cpp"]),
        ("Rust", os.getenv("RUSTC","rustc"), ["--edition=2021","-Dwarnings","kernels.rs"]),
    ):
        subprocess.run([tool, "-O", *flags, "-o", build/name], cwd=HERE, check=True, timeout=90)
        yield name, [build/name]
    compile_fortran(HERE / "kernels.f90", build / "Fortran")
    yield "Fortran", [build / "Fortran"]
    lean = os.getenv("LEAN") or shutil.which("lean") or str(Path.home()/".elan/bin/lean")
    yield "Lean", [lean, "-DwarningAsError=true", "--run", "Kernels.lean"]


def check_port(name, command, cases, reference):
    content = "".join(" ".join(map(str, x))+"\n" for x in cases)
    rows = subprocess.check_output(command, input=content, cwd=HERE, text=True,
                                   timeout=90).splitlines()
    for expected, row, x in zip(reference, rows, cases, strict=True):
        comp.require(tuple(map(int, row.split())) == expected, f"{name} mismatch at {x}")
    print(f"{name} matched 11 steps on {len(cases)} inputs")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-only", action="store_true")
    args = parser.parse_args()
    comp.experiment()
    decisions.experiment()
    cases = list(product((-128,-17,-8,-1,0,1,8,127), repeat=4))
    w, bias = comp.model()
    reference = [oracle(x, w, bias) for x in cases]
    comp.require(list(map(steps, cases)) == reference, "Python step mismatch")
    if not args.python_only:
        with TemporaryDirectory() as scratch:
            for name, cmd in ports(Path(scratch)):
                check_port(name, cmd, cases, reference)
                if name == "Fortran":
                    # Compare the host calculation on every row in the target workload.
                    workload = list(comp.board_cases())
                    comp.require(len(workload) == 65572, "incomplete deployment workload")
                    check_port("Fortran host deployment", cmd, workload,
                               (oracle(x, w, bias) for x in workload))
                    for bad in ["-129 0 0 0", "0 0 0 128", "1 2 3", "1 2 3 0.1",
                                "1 2 3 4 5", "1 2 3 " + "1"*150]:
                        failure = subprocess.run(cmd, cwd=HERE, input=bad+"\n", text=True,
                                                 capture_output=True, timeout=15)
                        comp.require(failure.returncode > 0 and not failure.stdout,
                                     f"invalid Fortran fixture accepted: {bad}")
    targets.process("check")
    for board in ("esp32", "nano-r4"):
        boards.validate(board, json.loads((HERE / f"{board}.json").read_text()))


if __name__ == "__main__":
    main()
