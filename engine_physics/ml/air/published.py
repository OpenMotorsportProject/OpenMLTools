"""Independent checks of selected numbers in the two diesel simulation papers."""

import sys
from math import comb, exp, expm1, isclose, isfinite, log1p, sqrt


def check(test, message):
    if not test:
        raise ValueError(message)


def peak_cooling(ratio):
    """Maximum drop in normalized exhaust temperature when h is overestimated."""
    check(isfinite(ratio) and ratio > 1, "this bound requires h_est > h_true > 0")
    delta = ratio - 1
    x = log1p(delta) / delta
    return x, -exp(-x) * expm1(-delta * x)


def nath():
    # Table 5, selected columns. EGR maximum area in 10^-4 m², h in W/(m² K).
    true_area, true_h = 4., 96.28
    for case, area, h, area_error, peak in (
        (3, 3.61, 113., -9.75, .0588446462),
        (5, 2.28, 140., -43., .1369281689),
    ):
        signed = 100 * (area / true_area - 1)
        r = h / true_h
        x, bound = peak_cooling(r)
        check(isclose(signed, area_error, abs_tol=1e-10), "area bias")
        check(isclose(bound, peak, abs_tol=1e-9), "heat attenuation bound")
        # Check a direct temperature calculation separately on a fine grid.
        sweep = max(exp(-k/1000) - exp(-r*k/1000) for k in range(5001))
        check(0 <= bound-sweep < 1e-7, "direct cooling sweep")
        print(f"Nath case {case} · EGR area {signed:+.2f}% · h {100*(r-1):+.2f}%"
              f" · isolated maximum drop {100*bound:.4f}% of exit excess at x={x:.6f}")
    for bad in (1., .5, float("nan")):
        try:
            peak_cooling(bad)
        except ValueError:
            continue
        raise ValueError("overestimate bound used outside its domain")


def yahagi():
    # §§3.2 and 5.1. Two state outputs. Include the degree-zero monomial.
    inputs = 2 + 2 + 2
    capacity = 2 * sum(comb(inputs+d-1, d) for d in range(3))
    check(capacity == 56, "candidate count")
    # Table 3 pressure column for the stable fits, keyed by lambda in units of 10^-5.
    r2 = {1: .9278, 2: .9384, 3: .9205, 4: -12.03}
    best = max(r2, key=r2.get)
    check(best == 2, "unexpected pressure ranking")
    # Table 4, the corresponding counts at lambda = 2 and 4 times 10^-5.
    selected, sparse = 43, 35
    relative_sse = (1-r2[4]) / (1-r2[best])
    check(isclose(relative_sse, 211.525974, abs_tol=1e-6), "residual ratio")
    # Nearest rounding at the respective precision of the two printed R² values.
    low = (1-r2[4]-.005) / (1-r2[best]+.00005)
    high = (1-r2[4]+.005) / (1-r2[best]-.00005)
    check(211 < low < relative_sse < high < 212, "rounded R² interval")
    print(f"Yahagi pressure · λ={best}e-5 · {selected}/{capacity} coefficients"
          f" · fit with {selected-sparse} fewer at λ=4e-5 has"
          f" {relative_sse:.3f}× SSE and {sqrt(relative_sse):.3f}× RMSE"
          f" on the same rollout")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    nath()
    yahagi()
