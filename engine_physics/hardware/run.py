"""Compare independent engine implementations and their separate Lean evaluations."""

import argparse
from fractions import Fraction
from hashlib import sha256
from importlib import import_module
from math import isclose, isfinite
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
LAB = HERE.parent
ROOT = LAB.parent
if not __package__:
    sys.path.insert(0, str(ROOT))

from engine_physics import proofs, readout
from engine_physics.hardware import paths, profiles
from engine_physics.ml.run import TOPICS


def extraction_record():
    """Check the identity of the extracted sources. Only the replay re-proves them."""
    cargo = LAB/"rust"
    names = {"timing/Cargo.toml", "timing/src/lib.rs", "extracted/Funs.lean",
             "extracted/lake-manifest.json", "TimingProof.lean"}
    for row in (cargo/"extracted/verified.sha256").read_text().splitlines():
        digest, name = row.split("  ")
        if name not in names or sha256((cargo/name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"stale extraction for {name}. Replay verify-extraction.sh.")
        names.remove(name)
    if names:
        raise ValueError("incomplete Rust extraction record")


def modules(case, spec, bench):
    result = [(LAB/(name+".lean"), items) for name, items in proofs.probes(case).items()]
    for topic in TOPICS:
        group = import_module(f"engine_physics.ml.{topic}.run")
        result.append((LAB/"ml"/topic/(topic.capitalize()+".lean"), group.probes()))
    result.append((HERE/"Profiles.lean", profiles.probes()))
    result.append((HERE/"Paths.lean", paths.probes(spec, bench)))
    return result


def cargo_run(report):
    # The Cargo executable also runs on its own, without this caller.
    with TemporaryDirectory(prefix="engine-check-") as target:
        opts = ["--quiet", "--locked", "--offline", "--manifest-path", str(LAB/"rust/Cargo.toml"),
                "--target-dir", target]
        subprocess.run(["cargo", "test", *opts], check=True, timeout=150, cwd=ROOT)
        cmd = ["cargo", "run", *opts, "--", "--tsv"]
        if report:
            cmd += ["--report", str(report.expanduser().resolve())]
        return subprocess.run(cmd, check=True, stdout=subprocess.PIPE, encoding="utf8",
                              timeout=480, cwd=ROOT).stdout


def signature(expr):
    """Read the ordered operation names, projections and literals in our generated calls."""
    simple = re.sub(r"\(\((-?\d+) : Rat\) / (\d+)\)", r" \1/\2 ", expr)
    tokens = re.findall(r"-?\d+(?:/\d+)?|[A-Za-z_][\w.]*|[^\s()]", simple)
    names, inputs = [], []
    for token in tokens:
        if re.fullmatch(r"-?\d+(?:/\d+)?", token):
            inputs.append(float(Fraction(token)))
            names.append("#")
        else:
            names.append(token)
    return names, inputs


def compare(log, groups, observed, rows):
    expected = {}
    expressions = {}
    for path, items in groups:
        name = path.stem
        count, values = observed[name]
        for index, ((want, expr), got) in enumerate(zip(items, values, strict=True)):
            expressions[name,str(index)] = expr
            expected["proof", name, str(index)] = (want, got, count)
    for name, values in rows.items():
        for index, value in enumerate(values):
            expected["sweep", name, str(index)] = (value,)
    if not expected:
        raise ValueError("empty comparison")
    largest = 0.
    for line in log.splitlines():
        fields = line.split("\t")
        key = tuple(fields[:3])
        if key not in expected:
            raise ValueError(f"unexpected or repeated Rust result {key}")
        ref = expected.pop(key)
        if key[0] == "proof":
            if len(fields)!=7:
                raise ValueError(f"missing expression for {key}")
            names, inputs = signature(expressions[key[1:]])
            other, args = signature(fields.pop())
            if names != other or not all(isclose(a,b,rel_tol=2e-12,abs_tol=2e-13)
                                         for a,b in zip(inputs,args,strict=True)):
                raise ValueError(f"different Lean inputs at {key}: {inputs} vs {args}")
        actual = tuple(map(float, fields[3:]))
        if len(actual) != len(ref) or (key[0] == "proof" and actual[2] != ref[2]):
            raise ValueError(f"shape or public theorem count differs for {key}")
        # Compare all four values for a proof, both solver outputs for a sweep.
        values = ref[:2] + actual[:2]
        if not all(map(isfinite,values)) or not isclose(min(values),max(values),
                                                       rel_tol=2e-12,abs_tol=2e-13):
            raise ValueError(f"independent calculations disagree on {key}: {values}")
        largest = max(largest, (max(values)-min(values))/max(1.,*map(abs,values)))
    if expected:
        raise ValueError(f"missing Rust result {next(iter(expected))}")
    return largest


def negative_controls():
    args = ([(Path("Test.lean"), [(1., "Test.id 1")])], {"Test": (2,[1.])}, {"test":[3.]})
    good = "proof\tTest\t0\t1\t1\t2\tTest.id 1\nsweep\ttest\t0\t3\n"
    compare(good,*args)
    for bad in ("", good+good, good[:-2]+"nan", good.replace("1\t1","2\t2"),
                good.replace("1\t1","1\t4"), good.replace("1\t2","1\t7"),
                good.replace("test","other"), good.replace("id 1","id 2"),
                good.replace("Test.id","Test.bad")):
        try:
            compare(bad,*args)
        except ValueError:
            continue
        raise ValueError("accepted damaged Rust results")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, help="local 17-page PDF. Rust extraction needs macOS PDFKit")
    parser.add_argument("--python-only", action="store_true", help="run Python hardware controls only")
    args = parser.parse_args()
    if not __debug__:
        parser.error("run without Python optimization")
    case = readout.load(args.report) if args.report else None
    spec, bench = case[:2] if case else paths.demo()
    extraction_record()
    profiles.check()
    negative_controls()
    rows = paths.sweep(spec, bench)
    paths.check(spec, bench, rows)
    print(("Report geometry and FE estimates" if case else "Synthetic geometry") +
          " · isothermal motoring · 101325 Pa at both boundaries")
    print("case                   overlap°   IVC ratio  trapped mg   work J    net in mg  reverse mg")
    for k,v in rows.items():
        print(f"{k:23} {v[1]:7.1f} {v[2]:11.4f} {v[3]:11.3f} {v[4]:8.3f} {v[6]:12.3f} {v[7]:11.3f}")
    if args.python_only:
        print("Python controls passed. Rust and Lean skipped.")
        return
    groups = modules(case, spec, bench)
    observations = proofs.check_modules(groups)
    sys.stdout.flush()
    delta = compare(cargo_run(args.report), groups, observations, rows)
    print(f"Passed {sum(n for n,_ in observations.values())} public Lean theorems, "
          f"{sum(len(v) for _,v in observations.values())} Python/Rust comparisons with two Lean evaluations "
          f"and {len(rows)} sweeps ({sum(map(len, rows.values()))} fields). Max scaled spread {delta:.3g}.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Hardware checks failed. {error}")
