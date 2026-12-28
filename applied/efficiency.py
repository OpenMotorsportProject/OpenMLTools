"""Reproduce a published Auto MPG curve, then withhold later model years."""

import argparse
from hashlib import sha256
from math import comb, isclose, sqrt
from pathlib import Path
from statistics import fmean, linear_regression
from typing import NamedTuple

if __package__:
    from .math_tools import dot, polynomial, qr_fit
else:
    from math_tools import dot, polynomial, qr_fit

PATH = Path(__file__).with_name("data") / "auto-mpg.data"
DIGEST = "48b830e11feee5572525f8f1691ddb9d38d3d7b7063edcd8fca672c2a5e17d8d"


class Car(NamedTuple):
    row: int
    year: int
    hp: float
    mpg: float
    name: str


def rows():
    raw = PATH.read_bytes()
    if sha256(raw).hexdigest() != DIGEST:
        raise ValueError("UCI Auto MPG digest mismatch")
    result = []
    for n, line in enumerate(raw.decode("ascii").splitlines(), 1):
        mpg, _, _, hp, _, _, year, _, name = line.split(maxsplit=8)
        if hp != "?":
            result.append(Car(n, 1900+int(year), float(hp), float(mpg), name.strip('"')))
    return result


def fit(train, degree):
    if type(degree) is not int or degree not in (0, 1, 2, 5):
        raise ValueError("choose degree 0, 1, 2 or 5")
    # Fixed origin and scale do not depend on the test fleet.
    x = [(r.hp-100)/100 for r in train]
    return qr_fit([[u**i for u in x] for i in range(degree+1)], [r.mpg for r in train])


def powers(b):
    """Expand the scaled coefficients in powers of unscaled horsepower."""
    return tuple(sum(b[j]*comb(j, i)*(-1)**(j-i) for j in range(i, len(b)))/100**i
                 for i in range(len(b)))


def predict(b, hp):
    value, slope = polynomial(b, (hp-100)/100)
    return value, slope/100


def evaluate(data, year, degree):
    train = [r for r in data if r.year <= year]
    test = [r for r in data if r.year > year]
    if not train or not test:
        raise ValueError("need records on both sides of the year boundary")
    b = fit(train, degree)
    errors = [predict(b, r.hp)[0]-r.mpg for r in test]
    return b, errors, fmean(map(abs, errors)), sqrt(fmean(e*e for e in errors))


def r2(data, b):
    mean = fmean(r.mpg for r in data)
    return 1 - sum((predict(b, r.hp)[0]-r.mpg)**2 for r in data)/sum((r.mpg-mean)**2 for r in data)


def check():
    data = rows()
    if len(data) != 392 or len({r.row for r in data}) != 392:
        raise ValueError("incomplete Auto MPG observations")
    linear, quadratic = fit(data, 1), fit(data, 2)
    for calc, printed, tol in [
            (r2(data, linear), .606, .0005), (r2(data, quadratic), .688, .0005),
            *[(a, b, .00005) for a,b in zip(powers(quadratic), (56.9001, -.4662, .0012), strict=True)]]:
        if not abs(calc-printed) <= tol:
            raise ValueError(f"Auto regression mismatch: {calc} vs {printed}")
    for year in range(1974, 1982):
        train = [r for r in data if r.year <= year]
        altered = [r if r.year <= year else r._replace(mpg=1e5) for r in data]
        line = linear_regression([r.hp for r in train], [r.mpg for r in train])
        for degree, expected in zip((0, 1, 2, 5), (11.0404, 7.2495, 6.5482, 6.3662)):
            b, errors, mae, _ = evaluate(data, year, degree)
            if b != evaluate(altered, year, degree)[0] or len(errors) != len(data)-len(train):
                raise ValueError("year split leaked or lost test data")
            if year == 1979 and (len(errors) != 85 or abs(mae-expected) > .00005):
                raise ValueError("changed held-out error")
            residual = [predict(b,r.hp)[0]-r.mpg for r in train]
            for i in range(degree+1):
                if abs(dot(residual, [((r.hp-100)/100)**i for r in train])) > 1e-8:
                    raise ValueError("residual is not orthogonal to design")
            value, slope = predict(b, 98)
            if degree == 1 and not isclose(value, line.intercept + 98*line.slope, abs_tol=1e-10):
                raise ValueError("independent linear fit mismatch")
            diff = (predict(b,98.001)[0]-predict(b,97.999)[0])/.002
            if not isclose(slope, diff, abs_tol=1e-8):
                raise ValueError("horsepower scale or derivative mismatch")
    return "Auto MPG   392 cars · Table 3.10 matched · 1980–82 quadratic MAE 6.5482 mpg vs mean 11.0404"


def report(year, hp):
    data = rows()
    for d in (1, 2, 5):
        b = fit(data, d)
        print(f"All 392   degree {d}   R² {r2(data,b):.6f}   coefficients {powers(b)}")
    test = [r for r in data if r.year > year]
    print(f"Fit 1970–{year} ({len(data)-len(test)})   Test {year+1}–1982 ({len(test)})")
    print("Degree   MAE mpg  RMSE mpg  Bias mpg    At query    Slope mpg/hp")
    for d in (0, 1, 2, 5):
        b, errors, mae, rmse = evaluate(data, year, d)
        value, slope = predict(b, hp)
        print(f"{d:6}  {mae:8.4f}  {rmse:8.4f}  {fmean(errors):+8.4f}  {value:7.2f} mpg   {slope:+8.4f}")
    print(f"Query {hp} hp. Bias is predicted minus observed. Slope describes the fitted curve only.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--through", type=int, choices=range(1974, 1982), default=1979)
    parser.add_argument("--hp", type=int, choices=range(46, 231), default=98, metavar="46–230")
    args = parser.parse_args()
    check()
    report(args.through, args.hp)
