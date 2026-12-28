"""Can a fitted curve fill a four-speed gap in the local Dynomation report?"""

import argparse
from dataclasses import dataclass, replace
from math import isfinite
from pathlib import Path
from statistics import fmean
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from engine_physics import cycle, readout
from engine_physics.run import scenario_spec
from engine_physics.ml.burn.model import fit
from studies.classical.algebra import near, rejects, require

W_PER_HP = 745.699871582
NAMES = ("Linear hp", "GP hp", "GP net work", "Fixed heat scale", "GP heat scale")


@dataclass(frozen=True)
class Inputs:
    rpm: float
    cylinders: int
    low: float   # fixed VE and losses at scale 0, hp
    gain: float  # change from scale 0 to scale 1, hp

    def power(self, scale):
        return self.low + self.gain*scale

    def inferred(self, hp):
        require(self.gain > 0 and isfinite(hp), "unidentifiable heat scale")
        return (hp - self.low)/self.gain


def inputs(spec):
    """No held power or torque labels. Verify the interpolation at a third scale."""
    def evaluate(scale):
        return cycle.simulate(replace(spec,release_fraction=scale)).brake_power_w/W_PER_HP
    zero = evaluate(0.)
    result = Inputs(spec.rpm, spec.cylinders, zero, evaluate(1.)-zero)
    near(evaluate(.85),result.power(.85),1e-10)
    return result


def work(hp, n, cylinders):
    require(n > 0 and cylinders > 0, "positive rpm and cylinder count required")
    return 120 * hp * W_PER_HP / (n*cylinders)


def shaft(joules, n, cylinders):
    return joules * n*cylinders / (120 * W_PER_HP)


def linear(train, rpm):
    j = sum(x.rpm < rpm for x,_ in train)
    j = max(1,min(j,len(train)-1))
    (a,l),(b,h) = train[j-1:j+1]
    return l + (h-l)*(rpm-a.rpm)/(b.rpm-a.rpm)


def train_fold(train, length):
    """Targets share a fixed kernel but solve independently. Training rows only."""
    require(isfinite(length) and length > 0, "bad length scale")
    coords = [(x.rpm/length,) for x,_ in train]
    targets = [(hp,work(hp,x.rpm,x.cylinders),x.inferred(hp)) for x,hp in train]
    gp = fit(coords,targets,1e-3)

    def predict(x):
        direct,energy,scale = gp((x.rpm/length,))
        require(0 <= scale <= 1, "predicted effective scale outside model range")
        return (linear(train,x.rpm),direct,shaft(energy,x.rpm,x.cylinders),
                x.power(.85),x.power(scale))
    return predict


def predictions(rows,length=800.):
    require(len(rows)==28 and [x.rpm for x,_ in rows]==list(range(1600,7001,200)),
            "expected exactly 28 sorted speed rows")
    require(len({x.cylinders for x,_ in rows})==1, "engine changed between rows")
    out = {}
    for start in range(0,len(rows),4):
        fit_one = train_fold(rows[:start] + rows[start+4:],length)
        for x,_ in rows[start:start+4]:
            out[x.rpm] = fit_one(x)
    return out


def metrics(rows,estimates):
    errors = [[abs(value-hp) for value in estimates[x.rpm]] for x,hp in rows]
    return [(fmean(column[4:-4]), fmean(column[:4]+column[-4:]), fmean(column))
            for column in zip(*errors,strict=True)]


def controls():
    # Known varying air charge and losses. The synthetic heat factor is constant.
    rows = []
    for n in range(1600,7001,200):
        point = inputs(cycle.Spec(rpm=n,ve=.75+n/40000,steps_per_stroke=60,
                                  friction_loss_pa=50000+12*n))
        rows.append((point,point.power(.61)))
    result = predictions(rows)
    near(metrics(rows,result)[4][2],0,1e-10)
    # Poison one test block at a time. Its own predictions must not move.
    for start in range(0,len(rows),4):
        block = rows[start:start+4]
        altered = rows[:start]+[(x,y+1) for x,y in block]+rows[start+4:]
        again = predictions(altered)
        for x,_ in block:
            require(result[x.rpm]==again[x.rpm],"test label reached its own training set")
    train = rows[:4]+rows[8:]
    fit_one = train_fold(train,800)
    x = rows[6][0]
    changed = fit_one(replace(x,low=x.low+20))
    require(changed[:3]==result[x.rpm][:3], "conditional feature reached speed-only model")
    near(changed[4]-result[x.rpm][4],20)
    rejects(predictions,rows[1:])
    rejects(predictions,rows,0)
    rejects(Inputs(1000,4,10,0).inferred,12)
    rejects(work,30,0,4)
    near(shaft(work(100.,2000,4),2000,4),100.)
    print("Bridge controls passed · synthetic power, held-label and input isolation")


def probes():
    x = Inputs(3000, 8, -22, 380)
    return [(x.power(.6),"Bridge.output (-22) 380 (3/5)"),
            (x.inferred(206.),"Bridge.infer (-22) 380 206"),
            (work(123,3000,8),"Bridge.work 123 (745699871582/1000000000) 3000 8"),
            (shaft(450,3000,8),"Bridge.hp 450 (745699871582/1000000000) 3000 8")]


def replay(path):
    spec,_,table = readout.load(path)
    rows = [(inputs(scenario_spec(spec,r)),r.brake) for r in table]
    for length in (800,400,1200):
        estimates = predictions(rows,length)
        scores = metrics(rows,estimates)
        print(f"\nDM6 simulation · length {length} rpm · four-speed blocks · MAE hp")
        print("                 interior  endpoints  all 28")
        for method,(a,b,c) in zip(NAMES,scores,strict=True):
            print(f"{method:16}  {a:7.3f}  {b:8.3f}  {c:7.3f}")
        reference = {
            400: (20.495,136.542,71.082,118.137,25.418),
            800: (20.495,48.468,22.397,118.137,22.817),
            1200: (20.495,36.188,33.399,118.137,11.721),
        }
        for score,ref in zip(scores,reference[length],strict=True):
            require(abs(score[2]-ref)<.00051, "DM6 holdout regression")
        if length == 800:
            for score,ref in zip(scores, ((18.548,25.363), (12.120,139.338), (12.997,45.898),
                                          (117.937,118.636), (12.090,49.635)), strict=True):
                require(all(abs(a-b)<.00051 for a,b in zip(score[:2],ref,strict=True)),
                        "Interior and endpoint groups changed")
            require(abs(estimates[3000][1]-274.84)<.0051, "3000 rpm GP prediction changed")
            actual = next(y for x,y in rows if x.rpm==3000)
            print(f"At 3000 rpm · reported {actual:.1f} hp · estimates in listed order")
            print("  ".join(f"{p:.2f}" for p in estimates[3000]))
    print("First three see only query rpm and engine size. Last two also see printed VE and loss MEPs.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report",type=Path,help="original hash-verified DM6 file, requires pypdf")
    args = parser.parse_args()
    try:
        controls()
        if args.report:
            replay(args.report)
    except (OSError,ValueError) as exc:
        sys.exit(f"Bridge study stopped. {exc}")
