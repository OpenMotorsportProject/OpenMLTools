"""Run the engine learning studies and check their exact algebra in Lean."""

import argparse
import importlib
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if not __package__:
    sys.path.insert(0, str(ROOT))

from engine_physics import proofs

TOPICS = {
    "fuel": "Printed bins, EPA torque gaps and transfer learning",
    "burn": "Heat release, pressure and measured combustion phasing",
    "air": "Fresh-air estimates and sparse manifold dynamics",
    "flow": "Velocity reconstruction in the optical cylinder",
    "compressor": "Speed lines and efficiency contours",
    "bridge": "Four-speed power gaps and conditional heat inference",
}
LOCAL = HERE.parent / "local"
PRIVATE = {
    "fuel": ["--bosch"],
    "flow": ["--file", str(LOCAL/"flow"/"LSP_r1300_p40_small.h5")],
    "compressor": ["--directory", str(LOCAL/"compressor")],
}


def preflight(selected):
    """List all missing inputs for the chosen studies before starting an expensive fit."""
    folders = {}
    if "flow" in selected:
        folders["flow"] = [Path(PRIVATE["flow"][1])]
    if "fuel" in selected:
        from engine_physics.ml.fuel import bosch
        folders["fuel"] = [bosch.FOLDER/Path(file).name for file in bosch.HASHES]
    if "compressor" in selected:
        from engine_physics.ml.compressor.run import AUTHOR, PINS
        folders["compressor"] = [LOCAL/"compressor"/file for file in (*PINS,*AUTHOR)]
    missing = []
    for study,paths in folders.items():
        absent = [str(path.relative_to(ROOT)) for path in paths if not path.is_file()]
        if absent:
            missing.append(f"See engine_physics/ml/{study}/README.md for " + ", ".join(absent))
    if missing:
        raise ValueError("Missing local inputs. Run without --local for public controls.\n"
                         + "\n".join(missing))


def study_script(path, *extra, timeout=240):
    try:
        subprocess.run([sys.executable, "-B", str(path), *extra],
                       cwd=ROOT, check=True, timeout=timeout)
    except subprocess.CalledProcessError as error:
        # The study already gave its own diagnostic on stderr.
        sys.exit(error.returncode)


def run(args):
    if args.report and not args.report.expanduser().is_file():
        raise ValueError(f"Report file not found at {args.report}. Omit --report for the public controls.")
    selected = [args.study] if args.study else list(TOPICS)
    if args.local:
        preflight(selected)
    names = {"fuel": "Bosch", "flow": "EngineBench", "compressor": "compressor maps"}
    inputs = [names[t] for t in selected if args.local and t in names]
    if args.report:
        inputs.append("Dynomation 6 report")
    if inputs:
        print("Local replay · " + ", ".join(inputs) + " · no network", flush=True)
    else:
        print("Offline library · public inputs only", flush=True)
    if "bridge" in selected and not args.report:
        print("Synthetic power controls only. Use --report PATH for the original simulation.", flush=True)
    for topic in selected:
        extra = PRIVATE.get(topic, []) if args.local else []
        print(f"\n{topic.upper()}   {TOPICS[topic]}", flush=True)
        if topic == "bridge" and args.report:
            extra = ["--report", str(args.report.expanduser().resolve())]
        if topic == "air":
            study_script(HERE/"air"/"published.py", timeout=30)
        study_script(HERE/topic/"run.py", *extra)
    if not args.python_only:
        modules = []
        for topic in selected:
            study = importlib.import_module("engine_physics.ml." + topic + ".run")
            modules.append((HERE/topic/(topic.capitalize() + ".lean"), study.probes()))
        print("\nExact algebra and numerical comparisons", flush=True)
        proofs.check_modules(modules)
    noun = "group" if len(selected) == 1 else "groups"
    print(f"\nPassed {len(selected)} study {noun}. "
          + ("Python only." if args.python_only else "Lean checks included."))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study", choices=TOPICS, help="run only the selected study group")
    parser.add_argument("--local", action="store_true",
                        help="also require local Bosch, EngineBench and compressor files for selected studies")
    parser.add_argument("--python-only", action="store_true", help="skip Lean")
    parser.add_argument("--report", type=Path, help="also score the original DM6 PDF in the bridge study")
    options = parser.parse_args()
    if options.report and options.study not in (None, "bridge"):
        parser.error("--report requires bridge or the full run")
    if not __debug__:
        parser.error("run without Python optimization")
    try:
        run(options)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"Study checks stopped. {error}")
