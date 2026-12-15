"""Build one local Fortran program entirely inside its runner's temporary directory."""
import os
from pathlib import Path
import subprocess
import sys


def compile_fortran(source, binary):
    source, binary = Path(source).resolve(), Path(binary).resolve()
    env = os.environ.copy()
    if sys.platform == "darwin" and not env.get("SDKROOT"):
        env["SDKROOT"] = subprocess.check_output(
            ["xcrun", "--show-sdk-path"], text=True, timeout=30
        ).strip()
    subprocess.run([env.get("FC") or "gfortran", "-std=f2008", "-O2", "-fcheck=all",
                    "-ffpe-trap=invalid,zero,overflow", "-J", binary.parent,
                    source, "-o", binary], cwd=binary.parent, env=env, check=True, timeout=120)
