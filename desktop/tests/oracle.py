"""Compare expected.tsv to the offline Python examples. Use --write to regenerate."""

import argparse
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
TABLE = Path(__file__).with_name("expected.tsv")
sys.dont_write_bytecode = True
# The standalone studies import sibling helpers by name. Load the same local
# sources here without invoking the desktop application or any compilers.
sys.path[:0] = [str(ROOT / directory) for directory in
                (".", "core", "studies/signals", "studies/classical", "studies/neural", "studies/edge")]
import models
import checks
import examples
import attention
import layers
import optimize
import representation
from studies.edge.run import steps
from studies.rl.kernels import evaluate as rl_steps


# Three distinct inputs per group, all inside its verified grid. Every result
# changes at least once, including each channel of paired neural outputs.
CASES = {
    "core": ((4, 2, 2), (-3, 3, -1), (-4, -3, -3)),
    "signals": ((0, 2, 2, 4), (3, 0, 7, 0), (7, 7, 1, 2)),
    "classical": ((2, 2, 1), (-1, -1, 2), (0, -2, -2)),
    "neural": ((2, 1, -1), (1, -2, 2), (-2, 2, -2)),
    "rl": ((14, 3, -1, 2), (4, -5, 7, -8), (-10, 1, 0, 4)),
    "edge": ((1, -8, 1, -8), (127, -17, 8, 8), (-8, -128, -8, -128)),
}
PAIRED = {"depthwise_conv", "multihead", "patching"}


def evaluate(group, inputs, ids):
    if group == "core":
        return {"core_" + name: (v,) for name, v in models.evaluate(*inputs).items()}
    if group == "signals":
        return {name: (v,) for name, v in checks.project(inputs).items()}
    if group == "classical":
        return {name: (v,) for name, v in examples.evaluate(*inputs).items()}
    if group == "rl":
        return {name: (v,) for name, v in zip(ids, rl_steps(inputs), strict=True)}
    if group == "edge":
        return {name: (v,) for name, v in zip(ids, steps(inputs), strict=True)}
    if group != "neural":
        raise ValueError(f"Unknown group {group}")
    # Same four blocks as the training-independent probes in neural/ports.py.
    values = [v for mod in (optimize, layers, representation, attention)
              for v in mod.probes(*map(float, inputs))]
    result = {}
    offset = 0
    for name in ids:
        width = 2 if name in PAIRED else 1
        result[name] = tuple(values[offset:offset+width])
        offset += width
    if offset != len(values):
        raise ValueError("Neural output shape changed")
    return result


def generate():
    catalog = json.loads((ROOT / "studies/catalog.json").read_text(encoding="utf-8"))
    names = {group: [] for group in CASES}
    names["core"] = ["core_" + key for key in models.evaluate(0, 0, 0)]
    for group, _, tools in catalog:
        names[group].extend(tools.split())
    all_ids = [name for group in names.values() for name in group]
    if len(all_ids) != 159 or len(set(all_ids)) != 159 or len(names["core"]) != 42:
        raise ValueError("Expected 42 core and 117 distinct study identifiers")
    for group, cases in CASES.items():
        ids = names[group]
        results = [evaluate(group, case, ids) for case in cases]
        if any(set(row) != set(ids) for row in results):
            raise ValueError(f"Reference identifiers changed in {group}")
        for name in ids:
            for column in zip(*(r[name] for r in results), strict=True):
                if not all(map(math.isfinite, column)) or len(set(column)) < 2:
                    raise ValueError(f"Nonfinite or constant reference for {name}")
            for case, result in zip(cases, results, strict=True):
                # Use zero for the unused fourth input of a triple.
                coords = (*case, 0) if len(case) == 3 else case
                yield [name, *map(str, coords), *(repr(float(v)) for v in result[name])]


def check(path, expected):
    actual = path.read_text(encoding="ascii").splitlines()
    if len(actual) != len(expected):
        raise ValueError(f"Expected {len(expected)} rows, got {len(actual)}")
    for i, (line, reference) in enumerate(zip(actual, expected, strict=True), 1):
        row = line.split("\t")
        if (row[:5] != reference[:5] or len(row) != len(reference) or
                any(not field or field.strip() != field for field in row)):
            raise ValueError(f"Wrong ID, input or width at row {i}")
        # Permit small platform differences in libm. Never accept nonfinite scores.
        for got, want in zip(row[5:], reference[5:], strict=True):
            if not math.isclose(float(got), float(want), rel_tol=2e-12, abs_tol=1e-13):
                raise ValueError(f"Wrong {row[0]} output at row {i}: {got} vs {want}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the retained table")
    args = parser.parse_args()
    rows = list(generate())
    if args.write:
        TABLE.write_bytes("".join("\t".join(row)+"\n" for row in rows).encode("ascii"))
    check(TABLE, rows)
    print(f"Desktop oracle verified {len(rows)} rows for 159 examples")


if __name__ == "__main__":
    main()
