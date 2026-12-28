"""Recreate the credited four-signal ETRF extract from a local Zenodo ZIP."""
import argparse
import csv
import hashlib
import io
import math
from pathlib import Path
from zipfile import ZipFile


ARCHIVE = "7baddc246bf4971e5be31cc972c0553d8b69c0a5ec8f5207f985abe7c7de28eb"
EXTRACT = Path(__file__).with_name("etrf.csv")
SIGNALS = ("RS_CKS", "P_AVG_IR01_AV", "ECU__ZUWI", "CKA_XQR_50_CY_TAV")


def extract(archive):
    if hashlib.sha256(archive).hexdigest() != ARCHIVE:
        raise ValueError("expected the unmodified ZIP from DOI 10.5281/zenodo.21408734")
    import h5py  # Optional, used only to audit the conversion from MATLAB 7.3.

    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(("fuel", "file", "row", "rpm", "runner_bar", "spark_btdc_deg", "q50_atdc_deg"))
    with ZipFile(io.BytesIO(archive)) as z:
        for path in sorted(z.namelist()):
            if not path.endswith(".mat") or path.split("/")[1] != "RON95E10 calibration":
                continue
            # Resolve the name and column reference vectors in this specific release.
            with h5py.File(io.BytesIO(z.read(path)), "r") as f:
                labels = ["".join(map(chr, f[ref][:, 0])) for ref in f["#refs#/q"][:, 0]]
                refs = f["#refs#/c"][:, 0]
                if len(labels) != len(refs) or len(set(labels)) != len(labels):
                    raise ValueError("unexpected MATLAB table schema")
                columns = [f[refs[labels.index(name)]][0, :] for name in SIGNALS]
                for row, values in enumerate(zip(*columns, strict=True), 1):
                    if not all(map(math.isfinite, values)):
                        raise ValueError(f"missing data in {path} row {row}")
                    writer.writerow((path.split("/")[0], Path(path).stem, row,
                                     *(repr(float(x)) for x in values)))
    return out.getvalue().encode("utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--create", action="store_true", help="create a missing extract")
    args = parser.parse_args()
    try:
        contents = extract(args.archive.read_bytes())
        if args.create:
            with EXTRACT.open("xb") as f:
                f.write(contents)
        if EXTRACT.read_bytes() != contents:
            raise ValueError("ETRF extract differs from the published input")
    except ImportError:
        raise SystemExit("ETRF extraction needs h5py. Use a Python environment with h5py or run burn/run.py for the included extract.")
    except FileExistsError:
        raise SystemExit("ETRF extract already exists. Omit --create to check it without overwriting.")
    except (ValueError, OSError) as exc:
        raise SystemExit(f"ETRF extraction stopped. {exc}. Check the path and use the original Zenodo ZIP.")
    print("Verified ETRF extract", hashlib.sha256(contents).hexdigest())
