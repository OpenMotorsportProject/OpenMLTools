"""Render the pinned private report as an offline holdout explorer. No HTTP server."""

import argparse
import json
import os
from pathlib import Path
import sys
from uuid import uuid4

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from engine_physics.ml.bridge.run import inputs, metrics, predictions, readout, scenario_spec

HERE = Path(__file__).resolve().parent
DEST = HERE.parents[1]/"local"/"power.html"


def payload(path):
    spec,_,table = readout.load(path)
    rows = [(inputs(scenario_spec(spec,r)),r.brake) for r in table]
    result = {"rpm":[x.rpm for x,_ in rows], "actual":[y for _,y in rows], "fits":{}}
    for length in (400,800,1200):
        estimate = predictions(rows,length)
        result["fits"][length] = {
            "values":[estimate[x.rpm] for x,_ in rows],
            "scores":metrics(rows,estimate),
        }
    return result


def render(path):
    template = (HERE/"plot.html.in").read_text(encoding="utf8")
    if template.count("__STUDY_DATA__") != 1:
        raise ValueError("missing data slot")
    data = json.dumps(payload(path),allow_nan=False,separators=(",",":"))
    page = template.replace("__STUDY_DATA__",data)
    DEST.parent.mkdir(mode=0o700, exist_ok=True)
    # Only replace an earlier generated view. Preserve personal files.
    if DEST.exists() and not DEST.read_bytes().startswith(b"<!doctype html><!-- engine holdout v1 -->"):
        raise ValueError("power.html already exists and is not a generated report")
    staging = DEST.with_name(uuid4().hex+".new")
    # Restrict access before writing the first byte, including on regeneration.
    fd = os.open(staging, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as output:
            output.write(page)
        os.replace(staging,DEST)
    finally:
        staging.unlink(missing_ok=True)
    return DEST


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    try:
        print(render(parser.parse_args().report))
    except (OSError,ValueError) as exc:
        sys.exit(f"View generation stopped. {exc}")
