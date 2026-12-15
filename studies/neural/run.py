"""Run all four studies. Evidence is checked by default and written only on request."""

import argparse
import csv
import hashlib
import io
import json

import attention
import layers
import optimize
import ports
import representation
from attention import require


def serialized(rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["seed", "assignment", "missing", "pattern", "query", "events", "label",
                     "lookup", "majority", "uniform", "learned"])
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-only", action="store_true", help="skip non-Python compilers")
    parser.add_argument("--record", action="store_true", help="replace both evidence files after replay")
    args = parser.parse_args()
    if args.record and args.python_only:
        parser.error("record requires full replay")
    ports.negative_controls()
    trials, predictions, cases = attention.experiment()
    for trial in trials.values():
        errors = {key: item["all"]["errors"] for key, item in trial["results"].items()}
        require(errors["lookup"] == errors["learned"] == 0, "lookup or trained reader regressed")
        require(errors["uniform"] > 0 and errors["majority"] > 0, "weak controls solved task")
    table = serialized(predictions)
    rows = list(ports.fixtures()) + cases
    summary = {
        "optimizer": optimize.experiment(),
        "network": layers.experiment(),
        "frozen_features": representation.experiment(),
        "sensor_distillation": attention.sensor_student(),
        "causal_prefix": attention.cache_checks(),
        "reader": {"trials": trials, "train_count": len(list(attention.examples(False))),
                   "parameters": 3, "predictions_sha256": hashlib.sha256(table).hexdigest()},
        "port_inputs": {"step_rows": 125, "step_outputs_per_row": 34,
                        "ties": 4, "held_out_predictions": len(cases)}
    }
    require(len(rows) == 125+4+3*1920, "replay case count")
    if not args.python_only:
        ports.replay(rows)
    report = (json.dumps(summary, indent=2, sort_keys=True, allow_nan=False)+"\n").encode("utf-8")
    for name, data in [("predictions.csv", table), ("results.json", report)]:
        path = ports.HERE / name
        if args.record:
            path.write_bytes(data)
        require(path.read_bytes() == data, f"evidence drift in {name}")
    print("Neural studies passed, 31 steps, 4 ties, 5760 predictions and evidence match")


if __name__ == "__main__":
    main()
