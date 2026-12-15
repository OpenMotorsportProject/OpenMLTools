"""On the host, compare the Fortran classifier with every signed-byte oracle decision."""

from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import matrix

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tools"))
from fortran import compile_fortran


def check(report):
    labels = bytearray()
    for x, row in zip(matrix.FEATURES, report.splitlines(), strict=True):
        for y, symbol in zip(matrix.FEATURES, row, strict=True):
            expected = matrix.expected(x, y)
            if symbol != str(expected):
                raise ValueError(f"Fortran ({x}, {y}) predicted {symbol!r}, expected {expected}")
            labels.append(int(symbol))
    matrix.require(len(labels) == 65536 and matrix.digest(labels) == matrix.OUTPUT_HASH,
                   "unexpected class sequence")
    print(f"Fortran host matched {len(labels):,} signed-byte predictions, {sum(labels):,} ones")


if __name__ == "__main__":
    with TemporaryDirectory() as scratch:
        binary = Path(scratch) / "classify"
        compile_fortran(HERE / "classify.f90", binary)
        check(subprocess.check_output([binary], cwd=scratch, text=True, timeout=60))
