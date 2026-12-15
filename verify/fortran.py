"""Fast, offline numerical probes for the nine GNU Fortran programs."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from dataclasses import dataclass
from decimal import Decimal
from math import exp, isclose, isfinite
from pathlib import Path
from runpy import run_path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Probe:
    source: str
    data: str
    widths: tuple[int, ...]
    # Zero-based output row, column and expected value. The first is the fault witness.
    samples: tuple[tuple[int, int, float], ...]
    before: str
    after: str
    invalid: str = ""


def historical_input():
    base = ROOT / "experiments"
    constants = run_path(str(base / "validate.py"))
    lines = [" ".join(map(str, constants["NORRIS_SUMS"]))]
    with (base / "data/iris.csv").open() as data, (base / "predictions.csv").open() as results:
        measurements = csv.reader(data)
        next(measurements)
        for i, (row, info) in enumerate(zip(measurements, csv.DictReader(results), strict=True), 1):
            if i != int(info["row"]) or row[4] != info["true"]:
                raise ValueError("misaligned Iris fixture")
            mm = [int(Decimal(v)*10) for v in row[:4]]
            label = constants["SPECIES"].index(row[4])+1
            lines.append(" ".join(map(str, (*mm, label, info["fold"]))))
    return "\n".join(lines)+"\n"


def probes():
    yield Probe("core/models.f90", "1 2 3\n-128 127 -128\n-1 -1 0\n", (42,)*3,
                ((0, 19, 1), (1, 17, exp(-255)/(1+2*exp(-255))), (2, 26, 0)),
                "ols = (z-x)/2", "ols = (z-x)/3", "1 2\n")

    yield Probe("iris/classify.f90", "3 1\n4 0 0 0 2\n6 0 0 0 1\n9 0 0 0 0\n5 0 0 0\n", (3,),
                ((0, 2, 0), (0, 0, 1), (0, 1, 2)),
                "winners(3) = maxloc(votes, dim=1)-1", "winners(3) = winners(2)", "151 1\n")

    # Softmax scores 1001, 1000, 1000, 1000. One residual ReLU is active.
    weights = [2_000_000_000]*16 + [0]*16
    weights[6] += 2_000_000
    weights[17] = 500_000
    weights[21], weights[24], weights[25] = 1_000_000, 1_000_000, 2_000_000
    header = " ".join(map(str, weights))+"\n"
    z = (exp(1)-3)/(exp(1)+3) + 0.5
    yield Probe("transformer/predict.f90", header+"1 2 1 1 -1 0 -1 3 -1\n", (1,),
                ((0, 0, 3*z+2),), "scores = w(4*q+key)/2", "scores = w(4*q+key)/4",
                header+"1 2 1 2 -1 0 -1 3 -1\n")

    yield Probe("experiments/reference.f90", historical_input(), (10,)+(4,)*7+(13,)*150,
                ((0, 1, 1.002116818), (1, 0, 5.006), (5, 2, 12.2978), (78, 8, 3)),
                "slope = sxy/sxx", "slope = sxy/sxx+0.1_dp", "1 2\n")

    # The emitted grid starts at (-128,-128). Row 127 and column 127 are (-1,-1).
    yield Probe("embedded/classify.f90", "", (256,)*256, ((127, 127, 0), (128, 127, 1)),
                "margin > 0", "margin >= 0")

    yield Probe("studies/signals/example.f90", "1 2 3 7\n4 4 4 4\n", (33, 33),
                ((0, 1, 13), (0, 9, 3), (1, 22, 0.5)),
                "total = total + correction", "total = total + 0", "1 2 3 8\n")

    yield Probe("studies/classical/ports.f90", "2 1 0\n", (36,),
                ((0, 5, 1-4/4.85), (0, 1, 0.4), (0, 0, -1)),
                "0.85_dp + x*x", "1.0_dp + x*x", "3 1 0\n")

    yield Probe("studies/neural/ports.f90", "0 -2 1 2\n1 0 0 0 1 1 -1 0 0\n", (34, 4),
                ((1, 3, 0), (0, 7, 10), (0, 8, 10)),
                "scores(3) > max(scores(1), scores(2))", "scores(3) >= max(scores(1), scores(2))",
                "1 0 0 0 5 1 2 3 4\n")

    yield Probe("studies/edge/kernels.f90", "-8 1 0 0\n0 0 -69 119\n", (11, 11),
                ((1, 1, 1), (0, 0, -1), (0, 1, -654), (1, 5, 1)),
                "bias = -161", "bias = -160", "0 0 0 128\n")


def edit(path, folder, before, after):
    source = path.read_text(encoding="utf-8")
    if source.count(before) != 1:
        raise ValueError(f"{path.name} fault location changed")
    copy = folder / path.name
    copy.write_text(source.replace(before, after), encoding="utf-8")
    return copy


def exercise(probe, compiler, mutate):
    with TemporaryDirectory(prefix="fortran-") as tmp:
        folder = Path(tmp)
        source = ROOT / probe.source
        if mutate:
            source = edit(source, folder, probe.before, probe.after)
        binary = folder / "probe"
        compiler(source, binary)
        lines = subprocess.check_output([binary], cwd=folder, input=probe.data,
                                        text=True, timeout=15).splitlines()
        rows = [line.split() if probe.data else list(line) for line in lines]
        if tuple(map(len, rows)) != probe.widths:
            raise ValueError(f"{probe.source} wrong output dimensions")
        if not all(isfinite(float(cell)) for row in rows for cell in row):
            raise ValueError(f"{probe.source} nonfinite output")
        for i, (row, column, expected) in enumerate(probe.samples):
            actual = float(rows[row][column])
            # The published Norris slope is rounded. Use no absolute tolerance
            # so an implementation that erases a tiny probability cannot pass.
            match = isclose(actual, expected, rel_tol=1e-10 if probe.source.startswith("experiments/") else 2e-12)
            if mutate:
                if i == 0 and match:
                    raise ValueError(f"{probe.source} defect escaped its numerical check")
                break
            if not match:
                raise ValueError(f"{probe.source} [{row},{column}] got {actual}, expected {expected}")
        if probe.invalid and not mutate:
            rejected = subprocess.run([binary], cwd=folder, input=probe.invalid, text=True,
                                      capture_output=True, timeout=15)
            if rejected.returncode <= 0 or rejected.stdout:
                raise ValueError(f"{probe.source} did not reject invalid input cleanly")
    return probe.source


def probe_compiler(mutate):
    # Inspect the actual compiler invocation without triggering undefined behavior.
    with TemporaryDirectory(prefix="fortran-flags-") as tmp:
        folder = Path(tmp)
        helper = ROOT / "tools/fortran.py"
        if mutate:
            helper = edit(helper, folder, '"-fcheck=all",', "")
        compiler = run_path(str(helper))["compile_fortran"]
        source = folder / "options.f90"
        source.write_text('program flags\nuse iso_fortran_env, only: compiler_options\n'
                          'implicit none\nprint "(a)", compiler_options()\nend program\n')
        binary = folder / "flags"
        compiler(source, binary)
        options = subprocess.check_output([binary], cwd=folder, timeout=15, text=True).split()
        if ("-fcheck=all" in options) == mutate:
            raise ValueError("unexpected Fortran runtime check configuration")
        if "-ffpe-trap=invalid,zero,overflow" not in options:
            raise ValueError("Fortran floating-point traps missing")
    return compiler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mutate", action="store_true", help="also detect ten isolated defects")
    args = parser.parse_args()
    cases = list(probes())
    if len({p.source for p in cases}) != 9:
        raise ValueError("expected nine distinct Fortran programs")
    compiler = probe_compiler(False)
    with ThreadPoolExecutor(max_workers=2) as pool:
        for mutate in ([False, True] if args.mutate else [False]):
            action = "caught defect" if mutate else "passed"
            if mutate:
                probe_compiler(True)
            print(action, "tools/fortran.py", flush=True)
            for source in pool.map(lambda p: exercise(p, compiler, mutate), cases):
                print(action, source, flush=True)


if __name__ == "__main__":
    main()
