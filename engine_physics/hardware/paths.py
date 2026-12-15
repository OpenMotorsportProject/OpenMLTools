"""Four isothermal volumes coupled by signed linear flow. See README.md for limits."""

from math import cos, isclose, isfinite, pi, radians, sin, sqrt, tan

from engine_physics import proofs
from . import profiles

INCH = .0254
P0 = 101325.
CASES = {
    "reference": {},
    "both+4": dict(intake_advance=4, exhaust_advance=4),
    "both-4": dict(intake_advance=-4, exhaust_advance=-4),
    "intake+4": dict(intake_advance=4),
    "exhaust+4": dict(exhaust_advance=4),
    "duration+8": dict(duration_delta=8),
    "duration-8": dict(duration_delta=-8),
    "lift+5%": dict(lift_scale=1.05),
    "lift-5%": dict(lift_scale=.95),
    "linear": dict(shape="linear"),
    "block-exhaust": dict(exhaust_diameter="block"),
    "true-events": dict(basis="actual"),
    "taper-angle": dict(use_taper=True),
    "runner+20%": dict(runner=1.2),
    "throat-20%": dict(throat=.8),
    "induction-20%": dict(induction=.8),
    "primary+20%": dict(primary=1.2),
    "collector-20%": dict(collector=.8),
    "clearance+5cc": dict(add_cc=5),
    "printed-cc": dict(printed=True),
    "half-step": dict(subdiv=2),
    "quarter-step": dict(subdiv=4),
}


def demo():
    s, bench = profiles.demo_spec()
    s.update(bore=3.8, stroke=3.5, rod=6., compression=10., clearance_cc=72.3,
             runner_f=100., induction_cfm=750., induction_inhg=1.5, taper=2.,
             runner_length=11., intake_min=2.5, intake_max=3.8, exhaust_min=2.,
             primary_d=1.875, primary_l=32., collector_d=3., collector_l=18.)
    return s, bench


def _check_node(v, h):
    if (len(v)!=4 or len(h)!=5 or not all(isfinite(x) and x>0 for x in v)
            or not all(isfinite(x) and x>=0 for x in h)):
        raise ValueError("expected four positive volumes and five nonnegative links")


def step(p, old, new, h):
    _check_node(old, h)
    _check_node(new, h)
    if len(p)!=4 or not all(isfinite(x) and x>0 for x in p):
        raise ValueError("expected four absolute pressures")
    return _advance(p, old, new, h)


def _advance(p, old, new, h):
    # Eliminate the runner and collector, then the primary. The only remaining
    # unknown is cylinder pressure. All factors h include RT*dt.
    a, b, c, d, e = h
    r = new[0] + a + b
    x = new[3] + d + e
    rin = old[0]*p[0] + a*P0
    xout = old[3]*p[3] + e*P0
    y = new[2] + c + d - d*d/x
    yout = old[2]*p[2] + d*xout/x
    pc = (old[1]*p[1] + b*rin/r + c*yout/y) / (new[1]+b+c - b*b/r - c*c/y)
    pp = (yout + c*pc)/y
    q = (rin + b*pc)/r, pc, pp, (xout + d*pp)/x
    if not all(isfinite(x) and x>0 for x in q):
        raise ValueError("nonphysical pressure")
    return q


def solve(nodes, rt):
    if not nodes or not isfinite(rt) or rt <= 0:
        raise ValueError("invalid time grid or gas temperature")
    for v,h in nodes:
        _check_node(v,h)
    p = (P0,)*4
    old = nodes[-1][0]
    for _ in range(40):
        start = p
        work = inlet = reverse = outlet = peak = 0.
        for new, h in nodes:
            q = _advance(p, old, new, h)
            work += (p[1]+q[1])/2*(new[1]-old[1])
            dm = h[1]*(q[0]-q[1])/rt*1e6
            inlet += dm
            reverse += max(0., -dm)
            outlet += h[2]*(q[1]-q[2])/rt*1e6
            peak = max(peak, q[1])
            p, old = q, new
        if max(abs(x-y) for x,y in zip(start,p)) < 1e-5:
            stored = (p[1]-start[1])*old[1]/rt*1e6
            if abs(inlet-outlet-stored) > 1e-6:
                raise ValueError("unbalanced cylinder mass")
            return p[1]*old[1]/rt*1e6, work, peak, inlet, reverse, outlet
    raise ValueError("periodicity failed in 40 cycles")


def pipe(d, length):
    return pi*d*d*length/4


def grid(s, bench, rpm, *, basis="requested", runner=1., throat=1., induction=1.,
         primary=1., collector=1., add_cc=0., printed=False, use_taper=False,
         subdiv=1, **cam):
    positive = [s[k] for k in ("bore", "stroke", "rod", "runner_length", "intake_min",
                "intake_max", "exhaust_min", "induction_cfm", "induction_inhg",
                "primary_d", "primary_l", "collector_d", "collector_l", "clearance_cc")]
    rt = 287.05*((s["runner_f"]-32)*5/9+273.15)
    if (not all(isfinite(x) and x > 0 for x in (*positive, rpm, rt, runner, throat,
                                                induction, primary, collector))
            or not 1 < s["compression"] < float("inf") or not 0 <= s["taper"] < 90
            or s["rod"] <= s["stroke"]/2 or subdiv not in (1,2,4)
            or s.get("offset", 0) != 0):
        raise ValueError("unsupported geometry, mesh or state")
    iv, ev = profiles.pair(s, bench, basis=basis, **cam)
    swept = pipe(s["bore"]*INCH, s["stroke"]*INCH)
    vc = (s["clearance_cc"]*1e-6 if printed else swept/(s["compression"]-1)) + add_cc*1e-6
    lo = s["intake_min"]*INCH**2*throat
    length = s["runner_length"]*INCH*runner
    hi = (pi*(sqrt(lo/pi)+length*tan(radians(s["taper"]/2)))**2
          if use_taper else s["intake_max"]*INCH**2)
    if not 0 < vc < float("inf") or not lo <= hi < float("inf"):
        raise ValueError("invalid clearance or runner")
    vr = length*(lo+sqrt(lo*hi)+hi)/3
    vp = pipe(s["primary_d"]*INCH, s["primary_l"]*INCH*primary)
    vx = pipe(s["collector_d"]*INCH, s["collector_l"]*INCH*collector)
    dt = 1/(6*rpm*subdiv)
    k = .65*sqrt(rt)*dt
    rated = s["induction_cfm"]*induction*.3048**3/60
    feed = P0*rated*dt/(s["induction_inhg"]*3386.389)
    outlet = k*pipe(s["collector_d"]*INCH, 1.)
    header = k*pipe(s["primary_d"]*INCH, 1.)
    port = s["exhaust_min"]*INCH**2
    radius = s["stroke"]/2
    rod = s["rod"]
    nodes = []
    integral_i = integral_e = 0.
    for i in range(1,720*subdiv+1):
        deg = iv.close_deg+i/subdiv
        mid = deg-.5/subdiv
        angle = radians(deg % 360)
        travel = radius*(1-cos(angle)) + rod - sqrt(rod*rod - (radius*sin(angle))**2)
        volume = vc + swept*travel/s["stroke"]
        ai, ae = iv.area_m2(mid), ev.area_m2(mid)
        integral_i += ai*dt
        integral_e += ae*dt
        # Quadratic series-area approximation, applied once per port.
        h = (feed, k*ai*lo/sqrt(ai*ai+lo*lo), k*ae*port/sqrt(ae*ae+port*port), header, outlet)
        nodes.append(((vr, volume, vp, vx), h))
    metrics = (rpm, ev.knots[5][0]-iv.knots[1][0], nodes[-1][0][1]/vc,
               integral_i, integral_e, vr, vp, vx, vc, iv.knots[5][0]-iv.knots[1][0])
    return nodes, rt, metrics


def sweep(spec, bench):
    rows = {}
    for label, options in CASES.items():
        for rpm in ([1800,3600,6000] if label=="reference" else [3600]):
            nodes, rt, m = grid(spec, bench, rpm, **options)
            rows[f"{label}@{rpm}"] = (*m[:3], *solve(nodes,rt), *m[3:])
    return rows


def probes(s, bench):
    nodes, rt, m = grid(s, bench, 3600)
    lo, hi = (s[key]*INCH**2 for key in ("intake_min", "intake_max"))
    checks = []

    def add(value, name, *args):
        checks.append((value, proofs.call("Paths."+name, *args)))

    add(m[8], "clearance", pipe(s["bore"]*INCH,s["stroke"]*INCH), s["compression"])
    add(m[5], "frustum", lo, sqrt(lo*hi), hi, s["runner_length"]*INCH)
    for value, key in ((m[6],"primary"), (m[7],"collector")):
        add(value, "pipe", pi, s[key+"_d"]*INCH, s[key+"_l"]*INCH)
    for i in [145, 300, 445, 553]:
        old = nodes[i-1][0]
        v, h = nodes[i]
        p = (99500., 90000. if i==553 else 110000., 102000., 101500.)
        q = step(p, old, v, h)
        for j in range(4):
            add(q[j], "pressure", old[j]*p[j], h[j], q[j-1] if j else P0,
                h[j+1], q[j+1] if j<3 else P0, v[j])
        add(h[1]*(q[0]-q[1]), "flux", h[1], q[0], q[1])
        add(h[2]*(q[1]-q[2]), "flux", h[2], q[1], q[2])
        add((p[1]+q[1])/2*(v[1]-old[1]), "work", (p[1]+q[1])/2, old[1], v[1])
    return checks


def check(s, bench, rows):
    def row(name):
        return rows[name+"@3600"]
    ref = row("reference")
    assert len(rows)==len(CASES)+2 and all(all(map(isfinite,r)) for r in rows.values())
    assert row("both+4")[1]==row("both-4")[1]==ref[1]
    assert row("intake+4")[1]==ref[1]+4 and row("exhaust+4")[1]==ref[1]-4
    assert row("duration+8")[-1]==ref[-1]+8
    assert row("both+4")[2]>ref[2]>row("both-4")[2]
    assert row("lift+5%")[9]>ref[9]>row("lift-5%")[9]
    assert isclose(row("block-exhaust")[10]/ref[10],s["exhaust_in"]/s["running_exhaust"])
    assert isclose(row("runner+20%")[11]/ref[11],1.2)
    assert isclose(row("primary+20%")[12]/ref[12],1.2)
    assert isclose(row("collector-20%")[13]/ref[13],.8)
    assert isclose(row("clearance+5cc")[14]-ref[14],5e-6)
    for r in rows.values():
        assert r[3]>0 and r[5]>P0 and r[6]>0 and abs(r[6]-r[8])<1e-5
    for index in (3,4):
        fine, medium = row("quarter-step")[index], row("half-step")[index]
        assert abs(fine-medium)<abs(medium-ref[index])
        assert isclose(ref[index],fine,rel_tol=.05)
    for node in [([1.,-1.,1.,1.],[0.]*5), ([1.]*4,[0.]*4+[-1.]),
                 ([1.]*4,[float("nan")]*5), ([1.]*3,[0.]*5)]:
        try:
            solve([node], 86100.)
        except ValueError:
            continue
        raise AssertionError(f"accepted {node}")
    for update in [dict(rod=.1),dict(compression=1),dict(induction_inhg=0),
                   dict(intake_max=0),dict(runner_f=float("nan")),dict(offset=1)]:
        try:
            grid({**s,**update},bench,3600)
        except ValueError:
            continue
        raise AssertionError(f"accepted {update}")
