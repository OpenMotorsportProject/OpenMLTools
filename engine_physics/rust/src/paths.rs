//! Hardware sweeps assembled independently from the report or the public fixture.
use crate::{
    call, filling,
    profiles::{self, Options},
    spec::Setup,
    Probes,
};
use std::f64::consts::PI;
const IN: f64 = 0.0254;
const RESERVOIR: f64 = 101325.;
type Node = ([f64; 4], [f64; 5]);
struct Grid {
    nodes: Vec<Node>,
    rt: f64,
    metrics: [f64; 10],
}

pub fn demo() -> Setup {
    let (cam, bench) = profiles::demo_spec();
    Setup {
        cam,
        bench,
        bore: 3.8,
        stroke: 3.5,
        rod: 6.,
        compression: 10.,
        clearance_cc: 72.3,
        runner_f: 100.,
        induction_cfm: 750.,
        induction_inhg: 1.5,
        taper: 2.,
        runner_length: 11.,
        intake_min: 2.5,
        intake_max: 3.8,
        exhaust_min: 2.,
        primary_d: 1.875,
        primary_l: 32.,
        collector_d: 3.,
        collector_l: 18.,
    }
}

fn pipe(d: f64, len: f64) -> f64 {
    PI * d.powi(2) / 4. * len
}

fn ticks(degrees: f64) -> Result<i16, String> {
    let n = 10. * degrees;
    if n.fract() != 0. || n < i16::MIN as f64 || n > i16::MAX as f64 {
        return Err("timing requires exact signed tenths of a degree".into());
    }
    Ok(n as i16)
}

fn grid(input: &Setup, rpm: f64, variant: &str) -> Result<Grid, String> {
    let mut s = input.clone();
    let mut cam = Options {
        requested: true,
        ..Default::default()
    };
    let mut subdiv = 1;
    match variant {
        "reference" | "taper-angle" | "printed-cc" | "clearance+5cc" => (),
        "both+4" | "both-4" => {
            cam.intake_advance = if variant == "both+4" { 4. } else { -4. };
            cam.exhaust_advance = cam.intake_advance;
        }
        "intake+4" => cam.intake_advance = 4.,
        "exhaust+4" => cam.exhaust_advance = 4.,
        "duration+8" => cam.duration_delta = 8.,
        "duration-8" => cam.duration_delta = -8.,
        "lift+5%" => cam.lift_scale = 1.05,
        "lift-5%" => cam.lift_scale = 0.95,
        "linear" => cam.linear = true,
        "block-exhaust" => cam.block_exhaust = true,
        "true-events" => cam.requested = false,
        "runner+20%" => s.runner_length *= 1.2,
        "throat-20%" => s.intake_min *= 0.8,
        "induction-20%" => s.induction_cfm *= 0.8,
        "primary+20%" => s.primary_l *= 1.2,
        "collector-20%" => s.collector_l *= 0.8,
        "half-step" => subdiv = 2,
        "quarter-step" => subdiv = 4,
        _ => return Err("unknown hardware sweep".into()),
    }
    let rt = 287.05 * ((s.runner_f - 32.) * 5. / 9. + 273.15);
    if [
        rpm,
        rt,
        s.bore,
        s.stroke,
        s.rod,
        s.compression - 1.,
        s.clearance_cc,
        s.runner_length,
        s.intake_min,
        s.intake_max,
        s.exhaust_min,
        s.primary_d,
        s.primary_l,
        s.collector_d,
        s.collector_l,
        s.induction_cfm,
        s.induction_inhg,
    ]
    .iter()
    .any(|&v| v <= 0. || !v.is_finite())
        || !(0.0..90.0).contains(&s.taper)
        || s.rod <= s.stroke / 2.
    {
        return Err("invalid geometry or state".into());
    }
    let (iv, ev) = profiles::pair(&s.cam, &s.bench, cam)?;
    // Use the extracted crate directly, independently of the spline's floating point anchors.
    let ia = ticks(cam.intake_advance)?;
    let ea = ticks(cam.exhaust_advance)?;
    let check = |[io, ic, eo, ec]: [f64; 4], knot: usize| -> Result<(f64, f64), String> {
        let half = cam.duration_delta / 2.;
        let a = ticks(360. - io - half)?;
        let b = ticks(540. + ic + half)?;
        let d = ticks(180. - eo - half)?;
        let e = ticks(360. + ec + half)?;
        let overlap = cam_timing::overlap(a, e, ia, ea);
        let duration = cam_timing::duration(a, b, ia);
        let expected = [
            (cam_timing::advance(a, ia), iv.knots[knot].0),
            (cam_timing::advance(b, ia), iv.knots[6 - knot].0),
            (cam_timing::advance(d, ea), ev.knots[knot].0),
            (cam_timing::advance(e, ea), ev.knots[6 - knot].0),
            (duration, iv.knots[6 - knot].0 - iv.knots[knot].0),
            (
                cam_timing::duration(d, e, ea),
                ev.knots[6 - knot].0 - ev.knots[knot].0,
            ),
            (overlap, ev.knots[6 - knot].0 - iv.knots[knot].0),
        ];
        if expected
            .iter()
            .any(|&(n, x)| (n as f64 / 10. - x).abs() > 1e-12)
        {
            return Err("fixed point timing disagrees with profile knots".into());
        }
        Ok((overlap as f64 / 10., duration as f64 / 10.))
    };
    let (low, high) = if cam.requested {
        (s.cam.primary, s.cam.secondary)
    } else {
        (s.cam.actual, s.cam.actual050)
    };
    let (overlap, duration) = check(low, 1)?;
    check(high, 2)?;
    let swept = pipe(s.bore * IN, s.stroke * IN);
    let clearance = match variant {
        "printed-cc" => s.clearance_cc * 1e-6,
        "clearance+5cc" => swept / (s.compression - 1.) + 5e-6,
        _ => swept / (s.compression - 1.),
    };
    let lo = s.intake_min * IN.powi(2);
    let len = s.runner_length * IN;
    let hi = if variant == "taper-angle" {
        PI * ((lo / PI).sqrt() + len * (s.taper / 2.).to_radians().tan()).powi(2)
    } else {
        s.intake_max * IN.powi(2)
    };
    if hi < lo {
        return Err("invalid intake end areas".into());
    }
    let runner = (lo + hi + (lo * hi).sqrt()) * len / 3.;
    let primary = pipe(s.primary_d * IN, s.primary_l * IN);
    let collector = pipe(s.collector_d * IN, s.collector_l * IN);
    let port = s.exhaust_min * IN.powi(2);
    let dt = 1. / (6. * rpm * subdiv as f64);
    let scale = 0.65 * rt.sqrt() * dt;
    let feed =
        dt * RESERVOIR * s.induction_cfm * 0.3048_f64.powi(3) / (60. * 3386.389 * s.induction_inhg);
    let hp = scale * pipe(s.primary_d * IN, 1.);
    let hx = scale * pipe(s.collector_d * IN, 1.);
    let radius = s.stroke / 2.;
    let mut nodes = Vec::with_capacity(720 * subdiv);
    let (mut ai_sum, mut ae_sum) = (0., 0.);
    for j in 1..=720 * subdiv {
        let deg = iv.close_deg + j as f64 / subdiv as f64;
        let mid = deg - 0.5 / subdiv as f64;
        let (sin, cos) = deg.rem_euclid(360.).to_radians().sin_cos();
        let travel = radius * (1. - cos) + s.rod - (s.rod.powi(2) - (radius * sin).powi(2)).sqrt();
        let cyl = clearance + swept * travel / s.stroke;
        let ai = iv.area_m2(mid);
        let ae = ev.area_m2(mid);
        ai_sum += ai * dt;
        ae_sum += ae * dt;
        let h = |area: f64, throat: f64| scale * area * throat / area.hypot(throat);
        nodes.push((
            [runner, cyl, primary, collector],
            [feed, h(ai, lo), h(ae, port), hp, hx],
        ));
    }
    let ratio = nodes.last().unwrap().0[1] / clearance;
    Ok(Grid {
        nodes,
        rt,
        metrics: [
            rpm, overlap, ratio, ai_sum, ae_sum, runner, primary, collector, clearance, duration,
        ],
    })
}

const CASES: [&str; 22] = [
    "reference",
    "both+4",
    "both-4",
    "intake+4",
    "exhaust+4",
    "duration+8",
    "duration-8",
    "lift+5%",
    "lift-5%",
    "linear",
    "block-exhaust",
    "true-events",
    "taper-angle",
    "runner+20%",
    "throat-20%",
    "induction-20%",
    "primary+20%",
    "collector-20%",
    "clearance+5cc",
    "printed-cc",
    "half-step",
    "quarter-step",
];

pub fn sweep(s: &Setup) -> Result<Vec<(String, Vec<f64>)>, String> {
    let mut rows = Vec::new();
    for variant in CASES {
        for rpm in if variant == "reference" {
            &[1800., 3600., 6000.][..]
        } else {
            &[3600.][..]
        } {
            let g = grid(s, *rpm, variant)?;
            let state = filling::solve(&g.nodes, g.rt)?;
            let values = [&g.metrics[..3], &state, &g.metrics[3..]].concat();
            if values.iter().any(|v| !v.is_finite()) {
                return Err("nonfinite sweep".into());
            }
            rows.push((format!("{variant}@{rpm}"), values));
        }
    }
    Ok(rows)
}

pub fn probes(s: &Setup) -> Result<Probes, String> {
    let g = grid(s, 3600., "reference")?;
    let m = g.metrics;
    let mut checks = Vec::new();
    let mut add = |v, name, args: &[f64]| checks.push((v, call(&format!("Paths.{name}"), args)));
    let lo = s.intake_min * IN.powi(2);
    let hi = s.intake_max * IN.powi(2);
    add(
        m[8],
        "clearance",
        &[pipe(s.bore * IN, s.stroke * IN), s.compression],
    );
    add(
        m[5],
        "frustum",
        &[lo, (lo * hi).sqrt(), hi, s.runner_length * IN],
    );
    add(m[6], "pipe", &[PI, s.primary_d * IN, s.primary_l * IN]);
    add(m[7], "pipe", &[PI, s.collector_d * IN, s.collector_l * IN]);
    for i in [145, 300, 445, 553] {
        let old = g.nodes[i - 1].0;
        let (v, h) = g.nodes[i];
        let p = [
            99500.,
            if i == 553 { 90000. } else { 110000. },
            102000.,
            101500.,
        ];
        let q = filling::step(p, old, v, h)?;
        let all = [RESERVOIR, q[0], q[1], q[2], q[3], RESERVOIR];
        for j in 0..4 {
            add(
                q[j],
                "pressure",
                &[old[j] * p[j], h[j], all[j], h[j + 1], all[j + 2], v[j]],
            );
        }
        for j in 1..=2 {
            add(h[j] * (q[j - 1] - q[j]), "flux", &[h[j], q[j - 1], q[j]]);
        }
        let mean = (p[1] + q[1]) / 2.;
        add(mean * (v[1] - old[1]), "work", &[mean, old[1], v[1]]);
    }
    Ok(checks)
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn timing_and_mesh() {
        let rows = sweep(&demo()).unwrap();
        let row = |case: &str| &rows.iter().find(|(n, _)| n == case).unwrap().1;
        let nominal = row("reference@3600");
        assert_eq!(rows.len(), 24);
        assert_eq!(nominal[1], 48.);
        assert_eq!(row("both+4@3600")[1], nominal[1]);
        assert_eq!(row("exhaust+4@3600")[1], 44.);
        assert_eq!(row("intake+4@3600")[1], 52.);
        assert_eq!(row("duration+8@3600")[15], nominal[15] + 8.);
        for j in [3, 4] {
            let half = row("half-step@3600")[j];
            let quarter = row("quarter-step@3600")[j];
            assert!((quarter - half).abs() < (half - nominal[j]).abs());
        }
        assert!(ticks(0.01).is_err() && ticks(4096.).is_err());
        assert!(grid(&demo(), 0., "reference").is_err());
        let mut bad = demo();
        bad.compression = 1.;
        assert!(grid(&bad, 3600., "reference").is_err());
    }
}
