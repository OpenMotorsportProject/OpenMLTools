"""Hide whole compressor speed lines and a band of the native flow coordinate."""

import argparse
import csv
from hashlib import sha256
import json
from math import exp, fsum, isfinite, sqrt
from pathlib import Path
import sys

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from applied.math_tools import dot, qr_fit
from studies.classical.algebra import factor, near, rejects, require, solve

HERE = Path(__file__).resolve().parent
COMMIT = "db8efd937ae11e4d4ffb5aac2e9192997ca38a8e"
URL = ("https://raw.githubusercontent.com/buseskorkmaz/"
       f"data-driven-modelling-of-centrifugal-compressor-maps/{COMMIT}/data/")
MAPS = (
    ("EFR 91S74", "etas_speed.csv", "etas_import_scaled_full.txt"),
    ("GT 3076R", "gt 3076r speed.csv", "garret 3076R.csv"),
    ("GT 1544", "garrett 1544 speed.csv", "garret 1544.csv"),
    ("TO4B", "to4b-h3-speed.csv", "garret to4b.csv"),
)
ALT = "etas_full_speed.csv"
PINS = json.loads((HERE/"pins.json").read_text(encoding="ascii"))
AUTHOR = json.loads((HERE/"author-pins.json").read_text(encoding="ascii"))
PREDICTIONS = ("gt 3076r speed", "garrett 1544 speed", "to4b-h3-speed",
               "etas_full", "garrett_full1", "garrett_full2", "garrett_to4b")


def read_bytes(name, directory):
    if directory is None:
        from urllib.parse import quote
        from urllib.request import urlopen
        with urlopen(URL+quote(name),timeout=30) as response:
            content = response.read(100000)
    else:
        content = (directory/name).read_bytes()
    return content


def read_source(name, directory):
    return decode(name, read_bytes(name, directory))


def published(directory):
    """Score the archived estimates without refitting or guessing the train split."""
    results = {}
    for label in PREDICTIONS:
        name = label + "_predictions.csv"
        raw = read_bytes(name, directory)
        require(sha256(raw).hexdigest() == AUTHOR[name], "author estimates changed")
        data = csv.reader(raw.decode("ascii").splitlines())
        header = next(data)
        require(header[:2] == ["true_val","gaussian_pred"] and header[2] in
                ("polynomial_pred","paraboloid_pred"), "unexpected comparison columns")
        scale = 1 if "speed" in label else 100
        errors = []
        for obs,gp,poly in data:
            if poly.startswith("[[") and poly.endswith("]]"):
                poly = poly[2:-2]
            errors.append(((float(poly)-float(obs))*scale,(float(gp)-float(obs))*scale))
        results[label] = summary(errors)
    return results


def decode(name, content):
    require(sha256(content).hexdigest() == PINS[name], "map hash changed · "+name)
    # All nine files start with a numeric observation. There is no header.
    rows = [tuple(map(float, line.replace(",", " ").split()))
            for line in content.decode("ascii").splitlines() if line.strip()]
    require(rows and all(len(r)==3 and all(isfinite(v) and v>0 for v in r) for r in rows),
            "expected positive finite map triples")
    require(all(r[2] >= 1 if "speed" in name else r[2] <= 1 for r in rows), "map role")
    return rows


def standardize(points):
    # Fit bounding box only on the training coordinates.
    axes = list(zip(*points))
    limits = [(min(a),max(a)-min(a)) for a in axes]
    require(len(limits) == 2 and all(width > 0 for _,width in limits), "degenerate coordinates")
    return lambda x: tuple((v-lo)/width for v,(lo,width) in zip(x,limits,strict=True))


def design(p):
    x,y = p
    return (1.,x,y,x*x,x*y,y*y)


def matern(p,q):
    """Isotropic Matérn 3/2 kernel in the unit training box."""
    r = sqrt(3 * fsum((a-b)**2 for a,b in zip(p,q,strict=True))) / .38
    return (1+r) * exp(-r)


def fit(rows):
    xy = [(a,b) for a,b,_ in rows]
    scale = standardize(xy)
    points = [scale(p) for p in xy]
    values = [v for _,_,v in rows]
    avg = fsum(values)/len(values)
    beta = qr_fit(zip(*map(design,points)),values)
    k = [[matern(p,q) for q in points] for p in points]
    for i,row in enumerate(k):
        row[i] += .001
    alpha = solve(factor(k),[v-avg for v in values])

    def predict(a,b):
        x = scale((a,b))
        return dot(design(x),beta), avg+dot([matern(x,p) for p in points],alpha)
    return predict


def partition(rows, which, speed=None):
    if which == "efficiency":
        xs = [x for x,_,_ in rows]
        start,span = min(xs),max(xs)-min(xs)
        def hidden(x,y):
            return .4*span <= x-start <= .6*span
    elif which == "ratio" and speed is not None:
        def hidden(x,y):
            return y == speed
    else:
        raise ValueError("expected efficiency or a specific ratio line")
    train, test = [], []
    for row in rows:
        (test if hidden(*row[:2]) else train).append(row)
    require(train and test, "empty partition")
    return train,test


def evaluate(train,test):
    require(set(r[:2] for r in train).isdisjoint(r[:2] for r in test), "coordinate leakage")
    predict = fit(train)
    return [(poly-actual,gp-actual) for a,b,actual in test for poly,gp in [predict(a,b)]]


def summary(errors):
    require(errors and all(isfinite(e) for pair in errors for e in pair), "bad predictions")
    return [len(errors), *(round(fsum(map(abs,col))/len(errors),7) for col in zip(*errors))]


def pressure(rows):
    speeds = sorted({s for _,s,_ in rows})
    require(len(speeds) >= 3, "need interior speed")
    folds = [evaluate(*partition(rows,"ratio",s)) for s in speeds]
    inner = [pair for fold in folds[1:-1] for pair in fold]
    return {"lines":len(speeds), "interior":summary(inner), "ends":summary(folds[0]+folds[-1]),
            "by_speed":[summary(fold) for fold in folds]}


def replay(directory):
    result = {}
    for name,speed,eff in MAPS:
        row = pressure(read_source(speed,directory))
        efficiency = read_source(eff,directory)
        errors = evaluate(*partition(efficiency,"efficiency"))
        row["efficiency"] = summary([(100*a,100*b) for a,b in errors])
        row["efficiency_rows"] = len(efficiency)
        result[name] = row
    result["EFR alternate"] = pressure(read_source(ALT,directory))
    result["author"] = published(directory)
    return result


def show(results):
    print("Held groups · MAE for quadratic and GP · pressure ratio, then efficiency points")
    print("Machine         interior speed lines      endpoints                 central flow band")
    for name, row in results.items():
        if name == "author":
            continue
        def fmt(key):
            count,poly,gp = row[key]
            return f"{count:3}  {poly:8.5f} {gp:8.5f}"
        print(f"{name:15} {fmt('interior')}   {fmt('ends')}   "
              + (fmt("efficiency") if "efficiency" in row else "separate speed table"))


    print("Archived estimates · rows and MAE for polynomial and GP")
    for label,(count,a,b) in results["author"].items():
        print(f"{label:20} {count:4}   {a:9.6f}   {b:9.6f}")


def check_score(row):
    """All errors are finite, nonnegative MAEs over a positive number of points."""
    require(isinstance(row,list) and len(row)==3, "invalid score shape")
    require(type(row[0]) is int and row[0]>0, "invalid sample count")
    for error in row[1:]:
        require(type(error) in (float,int) and 0 <= error < float("inf"), "invalid MAE")


def check_record(result):
    names = {name for name,_,_ in MAPS}
    require(isinstance(result,dict) and set(result)==names|{"author","EFR alternate"},
            "incomplete map scores")
    require(isinstance(result["author"],dict) and set(result["author"]) == set(PREDICTIONS),
            "incomplete archived comparisons")
    for row in result["author"].values():
        check_score(row)
    for name in names|{"EFR alternate"}:
        row = result[name]
        keys = {"lines","by_speed","interior","ends"}
        if name in names:
            keys |= {"efficiency","efficiency_rows"}
        require(isinstance(row,dict) and set(row)==keys, "missing map metrics")
        require(type(row["lines"]) is int and row["lines"]>=3 and isinstance(row["by_speed"],list),
                "invalid speed groups")
        for score in [row["interior"],row["ends"],*row["by_speed"]]:
            check_score(score)
        if name in names:
            check_score(row["efficiency"])
            require(type(row["efficiency_rows"]) is int and
                    row["efficiency"][0] < row["efficiency_rows"],
                    "empty efficiency training set")
    require(all(n > 0 and 0 <= gp < poly for n,poly,gp in result["author"].values()),
            "archived polynomial and GP ranking changed")
    require(sum(row[0] for row in result["author"].values()) == 2008, "archived row count")
    primary = [result[name] for name,_,_ in MAPS]
    require(sum(row["lines"] for row in primary)==27, "primary map speed count")
    for row in primary+[result["EFR alternate"]]:
        lines = row["by_speed"]
        require(len(lines)==row["lines"], "missing speed line")
        for subset, label in ((lines[1:-1],"interior"), ([lines[0],lines[-1]],"ends")):
            n = sum(r[0] for r in subset)
            require(n == row[label][0] and n>0, "incorrect fold denominator")
            for i in (1,2):
                # Both the pooled and per-line MAEs were rounded to seven places.
                pooled = fsum(r[0]*r[i] for r in subset)/n
                require(abs(pooled-row[label][i]) < 1.01e-7, "fold errors disagree")
    require(sum(r["interior"][2] < r["interior"][1] for r in primary)==3,
            "interior speed comparison changed")
    require(all(r["ends"][1] < r["ends"][2] and r["efficiency"][2] < r["efficiency"][1]
                for r in primary), "endpoint or efficiency ranking changed")
    return result


def recorded():
    """Check aggregate arithmetic without distributing the original map coordinates."""
    return check_record(json.loads((HERE/"scores.json").read_text()))


def controls():
    for invalid in ([0,0.,0.], [False,2,1], [4,1.,-1.], [3,float("inf"),1.],
                    [4,1.,float("nan")], [5,"1",1.], [1,2]):
        rejects(check_score,invalid)
    scores = recorded()
    name = MAPS[0][0]
    for change in (dict(efficiency=[0,0,-1],efficiency_rows=0),
                   dict(efficiency_rows=scores[name]["efficiency"][0]),
                   dict(efficiency=[1,1,-1])):
        rejects(check_record,{**scores,name:{**scores[name],**change}})
    require({ALT,*(f for _,a,b in MAPS for f in (a,b))} == set(PINS), "pin list")
    require(set(AUTHOR) == {name+"_predictions.csv" for name in PREDICTIONS}, "prediction list")
    rejects(decode,ALT,b"1,2,3\n")
    rejects(standardize,[(1,1),(1,2)])
    near(matern((1.,0.),(1.,0.)),1.,1e-14)
    near(matern((0.,0.),(.38,0.)),(1+sqrt(3))*exp(-sqrt(3)),1e-14)
    rows = [(x,y,1+.1*x+.2*y+.03*x*y-.005*x*x+.004*y*y)
            for x in range(1,9) for y in range(1,6)]
    tr,te = partition(rows,"ratio",3)
    require(len(te)==8 and {y for _,y,_ in tr}=={1,2,4,5}, "leaking speed")
    rejects(evaluate,tr,[tr[0]])
    rejects(partition,rows,"ratio",9)
    res = evaluate(tr,te)
    near(max(abs(a) for a,_ in res),0.,1e-11)
    require(0 < summary(res)[2] < .03, "kernel prediction shifted")
    shifted = evaluate([(2*x+17,y/100,v+7) for x,y,v in tr],
                       [(2*x+17,y/100,v+7) for x,y,v in te])
    for orig,changed in zip(res,shifted,strict=True):
        for a,b in zip(orig,changed,strict=True):
            near(a,b,1e-10)
    altered = [(x,y,v+1) for x,y,v in te]
    for orig,changed in zip(res,evaluate(tr,altered),strict=True):
        near(changed[1]-orig[1],-1.,1e-11)
    # Two-point posterior with diagonal 1+jitter and off-diagonal correlation.
    w = solve(factor([[1.001,.25],[.25,1.001]]),[1.,-1.])
    near(w[0],1/.751,1e-13)
    near(w[1],-w[0],1e-13)
    return res


def probes():
    pair = solve(factor([[1.001,.25],[.25,1.001]]),[1.,-1.])
    return [((7.-2.)/(12.-2.), "Compressor.scale 7 2 10"),
            (pair[0], "Compressor.weight (1001/1000) (1/4) 1"),
            (2+dot((.75,.25),pair), "Compressor.mean 2 (3/4) (1/4) "
             "(Compressor.weight (1001/1000) (1/4) 1)"),
            (100*(.68-.72),"Compressor.points (68/100) (72/100)")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--directory",type=Path,help="folder with nine map tables and seven archived prediction files")
    src.add_argument("--fetch",action="store_true",help="read the nine map tables and seven prediction files into memory")
    args = parser.parse_args()
    controls()
    print("Compressor controls passed · synthetic surface and excluded speed line")
    expected = recorded()
    print("Recorded results checked · 27 primary speed lines and 2008 archived predictions")
    if args.directory is not None or args.fetch:
        result = replay(args.directory)
        show(result)
        require(result == expected,
                "published-coordinate comparison changed")
        print("All per-speed and efficiency scores match the recorded replay.")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="backslashreplace")
    try:
        main()
    except (ValueError,OSError) as exc:
        sys.exit(f"Compressor replay stopped. {exc}")
