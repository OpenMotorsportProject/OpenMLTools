"""Read the specific DM6 6.03.43 printout locally. No general PDF layout inference."""

from hashlib import sha256
from io import BytesIO
import re
from typing import NamedTuple

DIGEST = "d15c67c3325766d67f79f02fbe79a87d8a7ddf49f111a3a403a8ae0ebe93a970"
NUMBER = r"-?\d+(?:\.\d+)?"
UNITS = (
    "HP Lb-ft HP HP HP",
    "LbF Ft/m % % %",
    "Psi Psi Psi Psi BTDC",
    "Cfm Psi Psi Lb/HP-Hr Lb/Hr",
    "Lb/m grains % % % %",
    "HP HP Lb-Ft Lb-ft",
)


class Row(NamedTuple):
    rpm: int
    brake: float
    torque: float
    indicated: float
    friction: float
    pumping: float
    force: float
    speed: float
    ve: float
    mechanical: float
    efficiency: float
    imep: float
    bmep: float
    fmep: float
    pmep: float
    spark: float
    cfm: float
    manifold: float
    port: float
    bsfc: float
    fuel: float
    retained: float
    grains: float
    loss: float
    reversion: float
    exhaust: float | None
    spoilage: float
    base_hp: float
    nitrous_hp: float
    base_torque: float
    nitrous_torque: float


def fields(text, label, count=1, *, unit=""):
    """Require a unique line and only read values following its label."""
    hits = [line.split(label, 1)[1].strip() for line in text.splitlines() if label in line]
    if len(hits) != 1:
        raise ValueError(f"missing or repeated field {label}")
    matches = re.findall(rf"({NUMBER})\s*{re.escape(unit)}", hits[0])
    if len(matches) < count:
        raise ValueError(f"expected {count} value(s) after {label}")
    values = tuple(map(float, matches[:count]))
    return values[0] if count == 1 else values


def read_specs(pages):
    block, head, cam, fuel = pages[2:6]
    spec = {}
    for text, labels in (
        (block, {
            "start": "Start RPM:", "finish": "Finish RPM:", "step": "Step RPM:",
            "cylinders": "Number Of Cylinders:", "bore": "Bore:", "stroke": "Stroke:",
            "rod": "Rod Length:", "rod_ratio": "Rod Ratio:", "offset": "Pin Offset:",
            "displacement": "Total Displaced Volume:", "density": "Air Density:",
            "barometer": "Barometer:", "temp_f": "Air Temp:", "humidity": "Humidity:",
            "correction": "Correction Factor:", "exhaust_in": "Exhaust Valve Diameter:",
            "boost_limit": "Maximum Boost Pressure:", "ic_drop": "IC Pressure Drop",
        }),
        (head, {
            "test_intake_in": "Int Flow-Test Diameter:", "test_exhaust_in": "Exh Flow-Test Diameter",
            "running_exhaust": "Exh Running Diameter:", "bench_inh2o": "Int Test Pressure Drop:",
        }),
        (cam, {"overlap": "Valve Overlap:", "separation": "Lobe CenterLine:"}),
        (fuel, {
            "compression": "Compression Ratio:", "bdc_cc": "Max Trapped Volume:",
            "clearance_cc": "Combustion Vol:", "afr": "Air/Fuel Ratio:",
            "phi": "Fuel Equivalence Ratio:", "nitrous": "Nitrous Power Requested:",
            "evaporation": "Evaporative Cooling (LHV):",
        }),
    ):
        spec.update({key: fields(text, label) for key, label in labels.items()})
    for key, label in {
        "lobe_in": "Gross Lobe Lift:", "rocker": "Rocker Ratio:", "lash_in": "Valve Lash:",
        "gross_in": "Gross Valve Lift:", "true_in": "True Lift @ Valve:",
    }.items():
        left, right = fields(cam, label, 2)
        if left != right:
            raise ValueError(f"this configuration needs equal {key} values")
        spec[key] = left
    for key, label in {
        "primary": "Primary 0.006-in Timing:", "primary720": "Primary 720-Based Timing:",
        "secondary": "Sec. 0.050-in -Lift Timing:", "secondary720": "Sec. 720-Based Timing",
        "actual": "True Timing @ 0.006-in Lift:", "actual050": "True Timing @ 0.050-in Lift:",
        "durations": "Duration @ 0.006-in Lift:", "durations050": "Duration @ 0.050-in Lift:",
        "centers": "True Centerline Angle:",
    }.items():
        spec[key] = fields(cam, label, 2 if key in ("durations", "durations050", "centers") else 4, unit="Deg")
    if spec["bench_inh2o"] != fields(head, "Exh Test Pressure Drop:"):
        raise ValueError("mixed flow-bench pressure references")
    bench = [tuple(map(float, re.findall(NUMBER, s))) for s in head.splitlines() if s.count("CFM") == 2]
    if len(bench) != 8 or any(len(row) != 6 for row in bench):
        raise ValueError("incomplete flow-bench data")
    # Keep the FE log estimates separate from the empty WA fields on pp. 3 & 6.
    for text, units, labels in (
        (block, "", {"intake_count": "Intake Valves Per Port:", "exhaust_count": "Exhaust Valves Per Port:"}),
        (block, "in", {"intake_in": "Intake Valve Diameter:"}),
        (head, "in", {"running_intake": "Int Running Diameter:"}),
        (block, "deg F", {"runner_f": "Runner Temp:"}),
        (block, "Deg", {"taper": "FE Runner Taper Angle:"}),
        (fuel, "in", {"primary_l": "FE Primary Length:", "primary_d": "FE Primary Diameter:",
                      "collector_l": "FE Collector Length:", "collector_d": "FE Collector Diameter:"}),
        (fuel, "%", {"vaporization": "Vaporization (Before IVC):"}),
        (fuel, "Deg", {"chamber_advance": "Typical Chamber Advance:"}),
        (pages[6], "Sqin", {"intake_min": "Intake Port Minimum Port Area:",
                            "intake_max": "Intake Port Maximum Port Area:",
                            "exhaust_min": "Exhaust Port Minimum Port Area:"}),
        (pages[6], "In", {"runner_length": "Intake Runner Length:"}),
    ):
        for key, label in labels.items():
            spec[key] = fields(text, label, unit=units)
    ratings = re.findall(rf"Overall Induction Flow:\s*({NUMBER})\s*CFM\s*@\s*({NUMBER})\s*inHg\b", block)
    if len(ratings) != 1:
        raise ValueError("expected one induction flow and depression rating")
    spec["induction_cfm"], spec["induction_inhg"] = map(float, ratings[0])
    if (spec["intake_count"] != fields(head, "Valves Per Intake Port:") or
            spec["exhaust_count"] != fields(head, "Valves Per Exhaust Port:")):
        raise ValueError("inconsistent valve counts")
    spec["acceleration_indices"] = fields(cam, "Lobe Acceleration Rates:", 2)
    spec["cam_index"] = fields(cam, "Cam Acceleration Rate:")
    return spec, bench


def table(page, text, expected):
    rows = {}
    for line in text.splitlines():
        if not re.match(r"^\s*\d{4}\s", line):
            continue
        parts = line.split()
        n = int(parts[0])
        units = UNITS[page - 8].split()
        # Visually confirmed on this exact PDF. Do not shift spoilage into the blank cell.
        blank = page == 12 and n == 4800
        if blank:
            units.pop(4)
        if n in rows or parts[2::2] != units or len(parts) != 1 + 2*len(units):
            raise ValueError(f"duplicate speed or unexpected columns on page {page} at {n}")
        values = list(map(float, parts[1::2]))
        if blank:
            values.insert(4, None)
        rows[n] = values
    if list(rows) != list(expected):
        raise ValueError(f"speed grid changed on page {page}")
    return rows


def load(path):
    """Verify identity before parsing. Leave both the original and its directory untouched."""
    data = path.expanduser().read_bytes()
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError("different PDF revision. Check its units, column alignment and missing cells first.")
    try:
        from pypdf import PdfReader
    except ImportError as e:
        raise ValueError("Only private PDF replay needs pypdf. Tested with pypdf 7.3.1.") from e
    pages = [p.extract_text() for p in PdfReader(BytesIO(data)).pages]
    if len(pages) != 17 or "6.03.43_CD-DL" not in pages[0] or "FE Wave Model" not in pages[2]:
        raise ValueError("unrecognized report")
    spec, bench = read_specs(pages)
    grid = range(int(spec["start"]), int(spec["finish"]), int(spec["step"]))
    if (len(grid), grid[-1]) != (28, 7000):
        raise ValueError("expected 28 printed speeds through 7000 rpm")
    tables = [table(i, pages[i-1], grid) for i in range(8, 14)]
    rows = [Row(n, *(value for tab in tables for value in tab[n])) for n in grid]
    return spec, bench, rows
