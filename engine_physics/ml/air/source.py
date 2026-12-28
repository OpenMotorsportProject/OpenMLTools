"""Reconstruct the credited five-channel EPA extract from a pinned workbook."""

from hashlib import sha256
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

URL = "https://www.epa.gov/sites/default/files/2019-02/2016-honda-1-5l-l15b7-engine-tier-3-fuel-test-data-package-02-04-19.zip"
ARCHIVE = "3e3ed6669db3e5f5ea9756f317601aeb6fe34d42e8406bdecc20f852ee5c583e"
BOOK = "4- 2016 Honda 1.5L L15B7 Engine Tier 3 Fuel - Test Data.xlsx"
DIGEST = "a7f0ed7f9d9d3913d0f7bff1dfbb7165c47d67db2c9d5ce31eeb0971ecae4b10"
TABLE = Path(__file__).with_name("honda.csv")
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def verified(data, digest):
    if sha256(data).hexdigest() != digest:
        raise ValueError("EPA input changed, review file and field meanings before use")
    return data


def extract(book):
    with ZipFile(BytesIO(verified(book, DIGEST))) as src:
        def xml(name):
            return ElementTree.fromstring(src.read("xl/" + name + ".xml"))
        strings = ["".join(e.itertext()) for e in xml("sharedStrings")]
        sheet = xml("worksheets/sheet2")
    lines = ["row,rpm,fuel_g_s,map_kpa_absolute,manifold_degC,exhaust_lambda"]
    for row in sheet.iter(NS + "row"):
        index = int(row.get("r"))
        fields = {}
        for cell in row.iter(NS + "c"):
            value = cell.findtext(NS + "v")
            if value:
                key = cell.get("r").rstrip("0123456789")
                fields[key] = strings[int(value)] if cell.get("t") == "s" else value
        if index == 5 and [fields[c] for c in "AHRSX"] != ["rpm","g/s","kPaA","degC","---"]:
            raise ValueError("unexpected units")
        if index >= 6 and "X" in fields:
            lines.append(",".join([str(index), *(fields[c] for c in "AHRSX")]))
    if len(lines) != 170:
        raise ValueError("expected 169 complete observations")
    return ("\n".join(lines) + "\n").encode("ascii")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--book", type=Path)
    src.add_argument("--fetch", action="store_true")
    options = parser.parse_args()
    try:
        if options.fetch:
            from urllib.request import urlopen
            with urlopen(URL, timeout=45) as response:
                data = verified(response.read(32000000), ARCHIVE)
            with ZipFile(BytesIO(data)) as package:
                raw = package.read(BOOK)
        else:
            raw = options.book.read_bytes()
        if extract(raw) != TABLE.read_bytes():
            raise ValueError("EPA extract differs")
    except (ValueError, OSError) as exc:
        raise SystemExit(f"Honda air study stopped. {exc}. Use --book with the original EPA workbook or --fetch.")
    print("All 169 Honda records match the pinned EPA source.")
