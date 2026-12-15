"""Align a synthetic IMU attitude stream with an event on the same clock."""

import argparse
from math import acos, asin, atan2, cos, degrees, dist, hypot, isfinite, radians, sin
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studies.classical.algebra import dot, near, rejects, require


def unit(q):
    """Accept only scalar-first unit quaternions, allowing small roundoff."""
    require(len(q) == 4 and all(map(isfinite, q)), "expected four finite components")
    norm = hypot(*q)
    require(abs(norm-1) < 1e-9, "expected a unit quaternion")
    return tuple(x/norm for x in q)


def slerp(q0, q1, fraction):
    """Interpolate by shortest rotation. A relative half-turn needs more information."""
    require(0 <= fraction <= 1, "fraction outside [0, 1]")
    p, q = unit(q0), unit(q1)
    if fraction == 0 or fraction == 1:
        return p if fraction == 0 else q
    cosine = dot(p, q)
    require(abs(cosine) > 1e-14, "ambiguous relative half-turn")
    if cosine < 0:
        q = tuple(-x for x in q)
        cosine = -cosine
    a, b = 1-fraction, fraction
    if cosine < 1-1e-12:
        angle = acos(cosine)
        a, b = sin(a*angle)/sin(angle), sin(b*angle)/sin(angle)
    return unit(tuple(a*x+b*y for x, y in zip(p, q)))


def attitude(samples, t):
    """Match time t to sorted (time, quaternion) samples. Never extrapolate."""
    require(len(samples) >= 2 and all(isfinite(time) for time, _ in samples),
            "need at least two finite timestamps")
    poses = [(time, unit(q)) for time, q in samples]
    gaps = [b[0]-a[0] for a, b in zip(poses, poses[1:])]
    require(all(isfinite(gap) and gap > 0 for gap in gaps), "invalid time spacing")
    require(poses[0][0] <= t <= poses[-1][0], "time outside recorded interval")
    for i, gap in enumerate(gaps):
        start, p = poses[i]
        end, q = poses[i+1]
        if t <= end:
            return slerp(p, q, (t-start)/gap)


def error(p, q):
    """Angular separation in degrees from the shorter quaternion chord."""
    p, q = unit(p), unit(q)
    chord = min(dist(p, q), dist(p, tuple(-x for x in q)))
    return degrees(4*asin(chord/2))


def yaw(angle):
    half = radians(angle)/2
    return cos(half), 0, 0, sin(half)


def crossing(ms):
    p, q = yaw(179), yaw(-179)
    w, _, _, z = attitude([(0, p), (100, q)], ms)
    naive = 179 - 358*ms/100
    exact = yaw(179 + 2*ms/100)
    return degrees(2*atan2(z, w)) % 360, naive, error(yaw(naive), exact), error((w, 0, 0, z), exact)


def check():
    near(crossing(50)[2], 180)
    for ms in range(101):
        heading, _, _, miss = crossing(ms)
        near(heading, 179+ms/50, 1e-12)
        near(miss, 0, 1e-10)

    # A 3D constant-rate rotation about (1, 2, 2)/3. Samples at irregular times.
    def truth(t):
        half = radians(15+60*t)/2
        s = sin(half)/3
        return cos(half), s, 2*s, 2*s

    poses = [(0, truth(0)), (2, truth(2)), (2.5, truth(2.5))]
    flipped = [(t, tuple(-v for v in q) if t == 2 else q) for t, q in poses]
    for i in range(251):
        t = i/100
        for series in (poses, flipped):
            near(error(attitude(series, t), truth(t)), 0, 1e-10)
    chord = tuple(0.75*x+0.25*y for x, y in zip(truth(0), truth(2)))
    baseline = error(tuple(x/hypot(*chord) for x in chord), truth(0.5))
    require(2 < baseline < 3, "normalized linear control")

    p = yaw(0)
    near(error(slerp(p, tuple(-v for v in p), 0.5), p), 0)
    near(error(slerp(p, yaw(1e-6), 0.5), yaw(5e-7)), 0, 1e-12)
    near(error(slerp(p, yaw(270), 0.5), yaw(135)), 180)  # long path is ambiguous
    for q in [(0, 0, 0, 0), (1, 2, 3), (1, 0, 0, float("nan")), yaw(180)]:
        rejects(slerp, p, q, 0.5)
    rejects(attitude, [(0, p), (0, p)], 0)
    rejects(attitude, poses[::-1], 1)
    rejects(attitude, poses, 3)
    rejects(attitude, poses, float("nan"))
    return (f"Attitude     101 yaw times, 251 tilted-axis times per sign. "
            f"Normalized linear error at 0.5 s {baseline:.6f}°")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ms", type=float, default=50, help="event time in [0, 100] ms")
    args = parser.parse_args()
    if not 0 <= args.ms <= 100:
        parser.error("event must be within 0–100 ms")
    print(check())
    heading, naive, wrong, miss = crossing(args.ms)
    print(f"{args.ms:g} ms   SLERP {heading:.4f}° (error {miss:.4f}°)"
          f"   Linear signed yaw {naive:.4f}° (error {wrong:.4f}°)")
