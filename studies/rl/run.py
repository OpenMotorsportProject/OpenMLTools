"""Check update arithmetic, delayed reward and held-out engine estimates."""
import argparse
from itertools import product
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

import agents
import automotive
import kernels

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from fortran import compile_fortran


def oracle(x):
    a, b, c, d = x
    ratio = abs(a)
    effective = min(ratio, 12) if b > 0 else max(ratio, 8)
    twin = min(c+b, c+d)
    return (2*a + (c+b-a), max(c+b, c+d), effective*b,
            d*c + d*b - d*a, twin-a, twin)


class Delay:
    """Only the first action matters. The reward arrives one step later."""
    actions = (-1., 1.)

    def reset(self, rng):
        self.pending = None
        return (1., 0.)

    def step(self, action):
        if self.pending is None:
            self.pending = action
            return (0., action), 0., False
        return (0., 0.), self.pending, True


def delayed():
    for method in agents.METHODS:
        policy = agents.train(method, Delay(), 42)
        action = policy((1., 0.))
        print(f"{method} delayed return {action:.4f}")
        if not .8 <= action <= 1:
            raise ValueError(f"{method} failed delayed credit assignment")


def ports(build):
    for name, tool, flags in (
        ("C", os.getenv("CC","cc"), ["-std=c11","-Wall","-Werror","kernels.c"]),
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
        if tuple(map(int, row.split())) != expected:
            raise ValueError(f"{name} mismatch at {x}")
    print(f"{name} matched 6 steps on {len(cases)} inputs")



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-only", action="store_true")
    args = parser.parse_args()
    cases = list(product((-128, -13, -8, 0, 7, 8, 10, 12, 13, 127),
                         (-128, -1, 0, 1, 127), (-128, 0, 127), (-128, -1, 0, 1, 127)))
    reference = [oracle(x) for x in cases]
    for x, expected in zip(cases, reference, strict=True):
        if kernels.evaluate(x) != expected:
            raise ValueError(f"Python mismatch at {x}")
    if not args.python_only:
        with TemporaryDirectory() as build:
            for name, command in ports(Path(build)):
                check_port(name, command, cases, reference)
    delayed()
    automotive.run()


if __name__ == "__main__":
    main()
