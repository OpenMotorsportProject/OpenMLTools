"""Charge proxies on EPA steady points and sparse identification on a synthetic plenum."""

from collections import namedtuple
from math import exp, fsum, isfinite, sqrt, tanh
from pathlib import Path
from random import Random
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from applied.math_tools import dot, qr_fit
from engine_physics import exchange
from engine_physics.ml.air.source import TABLE, verified
from studies.classical.algebra import near, rejects, require

HASH = "9d88757fef8605bf55a60354c7da5cc3fde499d437746d47935e7690f82a51da"
R = exchange.R
VD = 0.0015   # nominal total swept volume, m³
Point = namedtuple("Point", "row rpm fuel_g_s p_pa t_k lam")


def positive(*values):
    if not all(isfinite(x) and x > 0 for x in values):
        raise ValueError("expected finite positive inputs")


def capacity(p, n, t, vd=VD):
    """Four-stroke kg/s for unit filling at intake conditions."""
    positive(p, n, t, vd)
    return p * n * vd / (120 * R * t)


def fuel_proxy(row, afr=14.0):
    positive(row.fuel_g_s, row.lam, afr)
    return row.fuel_g_s * row.lam * afr / 1000


def label(row, afr=14.0):
    return fuel_proxy(row, afr) / capacity(row.p_pa, row.rpm, row.t_k)


def records():
    data = verified(TABLE.read_bytes(), HASH).decode("ascii").splitlines()
    result = []
    for line in data[1:]:
        i, n, f, p, t, lam = line.split(",")
        row = Point(int(i), float(n), float(f), 1000*float(p), float(t)+273.15, float(lam))
        positive(*row)
        result.append(row)
    return result


def band(r):
    # Keep all nominal speed offsets together, including 2999 and 3000 rpm.
    return 250 * round(r.rpm / 250)


def features(row, method):
    p, n = row.p_pa/100000, row.rpm/2500
    if method == "mean":
        return (1.,)
    if method == "roots":
        return (1., sqrt(p), sqrt(n))
    if method == "network":
        # Fixed hidden units and a fitted linear head. No optimizer or tuning on test.
        return (1., p, n, *(tanh(a*(p-1)+b*(n-1)+c) for a,b,c in HIDDEN))
    raise ValueError("unknown map")


def hidden():
    rng = Random(81)
    return [tuple(rng.uniform(-2., 2.) for _ in range(3)) for _ in range(16)]


HIDDEN = hidden()


def fit(train, method):
    design = [features(r, method) for r in train]
    targets = [label(r) for r in train]
    if method == "network":
        # Augment with sqrt(lambda) I for the penalized (non-intercept) coefficients.
        size = len(design[0])
        for j in range(1, size):
            design.append([0.1 if i == j else 0. for i in range(size)])
            targets.append(0.)
    weights = qr_fit(zip(*design), targets)
    return lambda r: dot(features(r, method), weights)


def steady(rows):
    groups = sorted(set(map(band, rows)))
    require(len(groups) == 11 and len(rows) == 169, "incomplete speed groups")
    result = {}
    for method in ("mean","roots","network"):
        errors = {}
        for g in groups:
            train = [r for r in rows if band(r) != g]
            test = [r for r in rows if band(r) == g]
            predict = fit(train, method)
            for r in test:
                # Engine speed, pressure and temperature stay visible. No held fuel input.
                masked = r._replace(lam=None, fuel_g_s=None)
                q = predict(masked)
                positive(q)
                flow = q * capacity(r.p_pa, r.rpm, r.t_k)
                require(r.row not in errors, "duplicate test row")
                errors[r.row] = (abs(q-label(r)), 1000*abs(flow-fuel_proxy(r)), g)
        require(len(errors) == len(rows), "missing held predictions")
        result[method] = tuple(fsum(x[i] for x in errors.values()) / len(rows) for i in (0,1))
        at3 = [e for _,e,g in errors.values() if g == 3000]
        require(len(at3) == 15, "nominal 3000 rpm split")
        print(f"{method:9}  {result[method][0]:.6f}   {result[method][1]:.6f}   "
              f"{fsum(at3)/len(at3):.6f}")
    return result


# Synthetic manifold. q and z are normalized total and recirculated partial pressures.
VOLUME, TEMP, PRESS, FLOW, DT = .003, 320., 100000., .03, .005
GAIN = R*TEMP*FLOW/(VOLUME*PRESS)
SINK = .85 * VD * 2000 / (120 * VOLUME)
NAMES = ("1", "q", "z", "fresh", "egr", "speed", "q*speed", "z*speed", "q*z", "q²", "speed²")


def dictionary(state, inputs):
    q,z = state
    f,e,n = inputs
    return (1.,q,z,f,e,n,q*n,z*n,q*z,q*q,n*n)


def advance(state, inputs, exact):
    """Held inputs for one sample. Perfect mixing and equal gas properties."""
    q,z = state
    f,e,n = inputs
    positive(q, n)
    require(0 <= z <= q and 0 <= e and 0 <= f, "invalid mixture")
    loss = SINK*n
    interval = (1-exp(-loss*DT))/loss if exact else DT
    return q + interval*(GAIN*(f+e)-loss*q), z + interval*(GAIN*e-loss*z)


def drive(seed, count, exact):
    rng = Random(seed)
    state = (1.12,.08)
    for i in range(count):
        if i % 16 == 0:
            controls = rng.uniform(.55,1.65), rng.uniform(.02,.31), rng.uniform(.60,1.7)
        after = advance(state, controls, exact)
        yield state, controls, after
        state = after


def stlsq(rows, axis, linear=False):
    """Fit derivatives in fixed engineering scales. Refit after deleting weak terms."""
    x = [dictionary(s,u) for s,u,_ in rows]
    y = [(t[axis]-s[axis])/DT for s,_,t in rows]
    indices = list(range(6 if linear else len(NAMES)))
    while indices:
        weights = qr_fit(([r[i] for r in x] for i in indices), y)
        kept = [i for i,w in zip(indices,weights) if linear or abs(w) >= .1]
        if kept == indices:
            out = [0.]*len(NAMES)
            for i,w in zip(kept,weights):
                out[i] = w
            return tuple(out)
        indices = kept
    raise ValueError("threshold removed all terms")


def score(model, rows):
    one, rollout = [], []
    def predict(s,u):
        x = dictionary(s,u)
        return tuple(v+DT*dot(w,x) for v,w in zip(s,model))
    current = rows[0][0]
    for s,u,t in rows:
        current = predict(current,u)
        one.append(abs(predict(s,u)[0]-t[0])*100)
        rollout.append(abs(current[0]-t[0])*100)
        require(0 <= current[1] <= current[0] and isfinite(current[0]), "nonphysical rollout")
    return fsum(one)/len(one), fsum(rollout)/len(rollout)


def dynamics():
    train = list(drive(29, 960, False))
    learned = tuple(stlsq(train,i) for i in range(2))
    affine = tuple(stlsq(train,i,True) for i in range(2))
    for axis, wanted in enumerate(({3:GAIN,4:GAIN,6:-SINK}, {4:GAIN,7:-SINK})):
        for i,w in enumerate(learned[axis]):
            near(w,wanted.get(i,0),1e-10)
    test = list(drive(74,480,True))
    near(score(learned,list(drive(74,480,False)))[1],0.,1e-11)
    for name, model in (("affine",affine), ("sparse",learned)):
        single, free = score(model,test)
        print(f"{name:9}  {single:.6f}   {free:.6f}")
    altered = [list(row) for row in learned]
    altered[0][6] *= .5   # deliberately lose a factor of two in the cylinder sink
    require(score(altered,test)[1] > score(learned,test)[1]+1, "sink fault undetected")
    return score(learned,test)


def cross_check():
    q,z,f,e,n = 1.12,.08,.8,.15,1.1
    mass = q*PRESS*VOLUME/(R*TEMP)
    inlet = (f+e)*FLOW
    outlet = capacity(q*PRESS,n*2000,TEMP)*.85
    enthalpy = (R+exchange.CV)*TEMP
    updated = exchange.step(exchange.State(mass,mass*exchange.CV*TEMP,VOLUME),DT,
                            inlet=exchange.Stream(inlet,enthalpy),
                            outlet=exchange.Stream(outlet,enthalpy),
                            heat_j=-R*TEMP*(inlet-outlet)*DT)
    near(updated.temperature_k,TEMP)
    near(updated.pressure_pa/PRESS,advance((q,z),(f,e,n),False)[0],1e-12)


def probes():
    r = Point(112,2500.,2.957,123990.,309.15,.99)
    c = capacity(r.p_pa,r.rpm,r.t_k)
    return [(c, "Air.capacity 123990 2500 (15/10000) 287 (30915/100)"),
            (fuel_proxy(r), "Air.proxy (2957/1000) (99/100) 14"),
            (label(r), "Air.inverse (Air.proxy (2957/1000) (99/100) 14) "
                       "(Air.capacity 123990 2500 (15/10000) 287 (30915/100))"),
            (advance((1.12,.08),(.8,.15,1.1),False)[0],
             "Air.advance (112/100) (8/10+15/100) (11/10) (9184/1000) (85/12) (5/1000)")]


def main():
    rows = records()
    anchor = next(r for r in rows if r.row == 112)
    require(anchor == Point(112,2500.,2.957,123990.,309.15,.99), "row 112 moved")
    near(fuel_proxy(anchor),.04098402,1e-10)
    near(label(anchor,14.5)/label(anchor),14.5/14)
    rejects(capacity, -1, 2500, 320)
    rejects(capacity, 120000, 0, 320)
    rejects(advance,(1.,1.1),(.3,.3,1.),False)
    rejects(verified, TABLE.read_bytes()+b" ", HASH)
    cross_check()
    print("EPA L15B7 · 169 rows · 11 held speed bands · inferred fresh air")
    print("Model      η MAE      flow g/s   3000 rpm g/s")
    stats = steady(rows)
    print(f"Row 112 · {fuel_proxy(anchor)*1000:.4f} g/s · apparent filling {label(anchor):.6f}")
    print("Simulated · 480 unseen steps · pressure MAE kPa")
    print("Model      one step   free run")
    dyn = dynamics()
    for key, ref in (("mean", (0.096779, 2.591228)), ("roots", (0.076932, 2.322599)),
                     ("network", (0.054353, 1.422447))):
        for got, expected in zip(stats[key], ref, strict=True):
            near(got, expected, 1e-6)
    near(dyn[0], .037625, 1e-6)
    near(dyn[1], .403745, 1e-6)
    return stats,dyn


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    main()
