//! Cam reconstruction in 720 crank degrees. See Profiles.md for assumptions.
use std::f64::consts::PI;

const SEAT_RAMP_DEG: f64 = 6.0;
const INCH_M: f64 = 0.0254;

#[derive(Clone, Copy, Debug)]
pub struct CamSpec {
    pub lobe_in: f64,
    pub rocker: f64,
    pub lash_in: f64,
    pub running_intake: f64,
    pub running_exhaust: f64,
    pub exhaust_in: f64,
    pub intake_count: usize,
    pub exhaust_count: usize,
    // Signed crank offsets, in the order BTDC, ABDC, BBDC, ATDC.
    pub primary: [f64; 4],
    pub secondary: [f64; 4],
    pub actual: [f64; 4],
    pub actual050: [f64; 4],
}

#[derive(Clone, Copy, Debug)]
pub struct Options {
    pub requested: bool,
    pub intake_advance: f64,
    pub exhaust_advance: f64,
    pub duration_delta: f64,
    pub lift_scale: f64,
    pub linear: bool,
    pub block_exhaust: bool,
}

impl Default for Options {
    fn default() -> Self {
        Self {
            requested: false,
            intake_advance: 0.,
            exhaust_advance: 0.,
            duration_delta: 0.,
            lift_scale: 1.,
            linear: false,
            block_exhaust: false,
        }
    }
}

#[derive(Clone, Debug)]
pub struct Profile {
    pub open_deg: f64,
    pub close_deg: f64,
    pub knots: [(f64, f64); 7],
    slopes: [f64; 7],
    coefficients: Vec<(f64, f64)>,
    diameter_in: f64,
    linear: bool,
}

fn blend(left: f64, right: f64, t: f64) -> f64 {
    left + t * (right - left)
}

fn curve(left: f64, right: f64, m: f64, n: f64, t: f64) -> f64 {
    blend(left, right, t * t * (3. - 2. * t)) + t * (1. - t) * ((1. - t) * m - t * n)
}

fn area(circumference_in: f64, lift_in: f64, cd: f64) -> f64 {
    circumference_in * lift_in * cd * (INCH_M * INCH_M)
}

impl Profile {
    pub fn lift_in(&self, deg: f64) -> f64 {
        assert!(deg.is_finite(), "need a finite crank angle");
        let x = self.open_deg + (deg - self.open_deg).rem_euclid(720.);
        if x <= self.open_deg || x >= self.close_deg {
            return 0.;
        }
        for (i, interval) in self.knots.windows(2).enumerate() {
            let (b, right) = interval[1];
            if x <= b {
                let (a, left) = interval[0];
                let width = b - a;
                let t = (x - a) / width;
                let m = width * self.slopes[i];
                let n = width * self.slopes[i + 1];
                // Start at the nearer endpoint to avoid cancellation near the seat.
                let (left, right, m, n, t) = if t > 0.5 {
                    (right, left, -n, -m, (b - x) / width)
                } else {
                    (left, right, m, n, t)
                };
                return if self.linear {
                    blend(left, right, t)
                } else {
                    curve(left, right, m, n, t)
                };
            }
        }
        unreachable!("ordered lift knots cover the valve event")
    }

    pub fn area_m2(&self, deg: f64) -> f64 {
        let lift = self.lift_in(deg);
        let cd = if lift <= self.coefficients[0].0 {
            self.coefficients[0].1
        } else {
            let row = self
                .coefficients
                .windows(2)
                .find(|row| lift <= row[1].0)
                .expect("peak cannot exceed the bench range");
            let (a, left) = row[0];
            let (b, right) = row[1];
            blend(left, right, (lift - a) / (b - a))
        };
        area(PI * self.diameter_in, lift, cd)
    }
}

fn timing([io, ic, eo, ec]: [f64; 4]) -> Result<[f64; 4], String> {
    let cycle = [360. - io, 540. + ic, 180. - eo, 360. + ec];
    if cycle.iter().any(|x| !x.is_finite())
        || [180. + io + ic, 180. + eo + ec]
            .iter()
            .any(|&d| !(0. < d && d < 720.))
    {
        return Err("invalid event angles or duration".into());
    }
    Ok(cycle)
}

/// Each row is intake then exhaust, each with lift in inches, flow in CFM and Cd.
pub fn pair(
    spec: &CamSpec,
    bench: &[[f64; 6]],
    opts: Options,
) -> Result<(Profile, Profile), String> {
    if ![
        opts.intake_advance,
        opts.exhaust_advance,
        opts.duration_delta,
        opts.lift_scale,
        spec.rocker,
        spec.lobe_in,
        spec.lash_in,
    ]
    .iter()
    .all(|x| x.is_finite())
        || spec.rocker <= 0.
        || spec.lobe_in < 0.
        || spec.lash_in < 0.
    {
        return Err("invalid cam inputs".into());
    }
    if spec.intake_count != 1 || spec.exhaust_count != 1 {
        return Err("one valve per port required".into());
    }
    if bench.len() < 2 || bench.iter().flatten().any(|x| !x.is_finite() || *x <= 0.) {
        return Err("invalid paired flow table".into());
    }
    let inner = (0.050 * spec.rocker - spec.lash_in).max(0.);
    let peak = opts.lift_scale * (spec.lobe_in * spec.rocker - spec.lash_in).max(0.);
    if !(peak.is_finite() && 0.006 < inner && inner < peak) {
        return Err("timing heights must lie below peak lift".into());
    }
    let (low, high) = if opts.requested {
        (timing(spec.primary)?, timing(spec.secondary)?)
    } else {
        (timing(spec.actual)?, timing(spec.actual050)?)
    };
    let one = |side: usize, advance: f64, diameter_in: f64| -> Result<Profile, String> {
        if !(diameter_in.is_finite() && diameter_in > 0.) {
            return Err("invalid running diameter".into());
        }
        let k = 3 * side;
        let coefficients: Vec<_> = bench.iter().map(|r| (r[k], r[k + 2])).collect();
        if coefficients.windows(2).any(|p| p[0].0 >= p[1].0) {
            return Err("bench lifts must increase".into());
        }
        if peak > coefficients[coefficients.len() - 1].0 {
            return Err("peak lift above bench range".into());
        }
        let i = 2 * side;
        let start = low[i] - advance - opts.duration_delta / 2.;
        let end = low[i + 1] - advance + opts.duration_delta / 2.;
        let knots = [
            (start - SEAT_RAMP_DEG, 0.),
            (start, 0.006),
            (high[i] - advance - opts.duration_delta / 2., inner),
            ((low[i] + low[i + 1]) / 2. - advance, peak),
            (high[i + 1] - advance + opts.duration_delta / 2., inner),
            (end, 0.006),
            (end + SEAT_RAMP_DEG, 0.),
        ];
        let open_deg = knots[0].0;
        let close_deg = knots[6].0;
        if close_deg - open_deg >= 720. || knots.windows(2).any(|p| p[0].0 >= p[1].0) {
            return Err("crossed or overlapping lift knots".into());
        }
        let s: [f64; 6] =
            std::array::from_fn(|j| (knots[j + 1].1 - knots[j].1) / (knots[j + 1].0 - knots[j].0));
        if s.iter().any(|x| !x.is_finite()) {
            return Err("invalid profile slopes".into());
        }
        let slopes = [
            0.,
            s[0].min(s[1]),
            s[1].min(s[2]),
            0.,
            s[3].max(s[4]),
            s[4].max(s[5]),
            0.,
        ];
        Ok(Profile {
            open_deg,
            close_deg,
            knots,
            slopes,
            coefficients,
            diameter_in,
            linear: opts.linear,
        })
    };
    let exhaust = if opts.block_exhaust {
        spec.exhaust_in
    } else {
        spec.running_exhaust
    };
    Ok((
        one(0, opts.intake_advance, spec.running_intake)?,
        one(1, opts.exhaust_advance, exhaust)?,
    ))
}

pub fn demo_spec() -> (CamSpec, Vec<[f64; 6]>) {
    let spec = CamSpec {
        lobe_in: 0.35,
        rocker: 1.5,
        lash_in: 0.,
        intake_count: 1,
        exhaust_count: 1,
        running_intake: 2.,
        exhaust_in: 1.57,
        running_exhaust: 1.6,
        primary: [24., 68., 64., 24.],
        actual: [26., 70., 66., 26.],
        secondary: [4., 42., 46., 2.],
        actual050: [4., 42., 46., 2.],
    };
    let ci = [0.80, 0.79, 0.74, 0.68, 0.60, 0.54, 0.49, 0.45];
    let ce = [0.85, 0.82, 0.76, 0.67, 0.58, 0.51, 0.46, 0.42];
    let speed = (2. * 28. * (1000. * 9.80665 * INCH_M) / 1.2).sqrt();
    let mps_per_cfm_in2 = 0.3048_f64.powi(3) / (60. * INCH_M.powi(2));
    let bench = (0..ci.len())
        .map(|i| {
            let lift = (i + 1) as f64 / 10.;
            let flow = |d: f64, cd: f64| cd * PI * d * lift * speed / mps_per_cfm_in2;
            [lift, flow(2., ci[i]), ci[i], lift, flow(1.6, ce[i]), ce[i]]
        })
        .collect();
    (spec, bench)
}

pub fn probes() -> Vec<(f64, String)> {
    let (spec, bench) = demo_spec();
    let (inlet, outlet) = pair(
        &spec,
        &bench,
        Options {
            intake_advance: 4.,
            exhaust_advance: -2.,
            duration_delta: 10.,
            ..Options::default()
        },
    )
    .unwrap();
    vec![
        (inlet.open_deg, "Profiles.start 334 4 10 6".into()),
        (inlet.close_deg, "Profiles.finish 610 4 10 6".into()),
        (outlet.open_deg, "Profiles.start 114 (-2) 10 6".into()),
        (inlet.knots[2].1, "Profiles.threshold (3/2) 0".into()),
        (inlet.knots[3].1, "Profiles.scaled (7/20) (3/2) 0 1".into()),
        (
            curve(0.1, 0.6, 0.25, 0.125, 0.25),
            "Profiles.curve (1/10) (3/5) (1/4) (1/8) (1/4)".into(),
        ),
        (
            blend(0.1, 0.6, 0.25),
            "Profiles.linear (1/10) (3/5) (1/4)".into(),
        ),
        (
            area(6.25, 0.5, 0.7),
            "Profiles.area (25/4) (1/2) (7/10)".into(),
        ),
    ]
}

pub fn check() {
    let (s, b) = demo_spec();
    let (inlet, exhaust) = pair(&s, &b, Options::default()).unwrap();
    let linear = pair(
        &s,
        &b,
        Options {
            linear: true,
            ..Options::default()
        },
    )
    .unwrap()
    .0;
    assert_eq!(
        (
            inlet.open_deg,
            inlet.close_deg,
            exhaust.open_deg,
            exhaust.close_deg
        ),
        (328., 616., 108., 392.)
    );
    for p in [&inlet, &exhaust, &linear] {
        for (x, y) in p.knots {
            for shift in [-720., 0., 720.] {
                assert!((p.lift_in(x + shift) - y).abs() < 1e-14);
            }
        }
        for seg in p.knots.windows(2) {
            let (a, y0) = seg[0];
            let (c, y1) = seg[1];
            let mut last = y0;
            for i in 1..=32 {
                let y = p.lift_in(a + (c - a) * i as f64 / 32.);
                assert!((y - last) * (y1 - y0) >= 0.);
                last = y;
            }
        }
        assert_eq!(p.area_m2(p.close_deg + 10.), 0.);
    }
    assert!((inlet.lift_in(435.) - linear.lift_in(435.)).abs() > 0.06);
    assert!((inlet.area_m2(334.) - area(PI * 2., 0.006, 0.8)).abs() < 1e-15);
    assert!((inlet.area_m2(472.) - area(PI * 2., 0.525, 0.585)).abs() < 1e-15);
    let block = pair(
        &s,
        &b,
        Options {
            block_exhaust: true,
            ..Options::default()
        },
    )
    .unwrap()
    .1;
    assert!((block.area_m2(250.) / exhaust.area_m2(250.) - 1.57 / 1.6).abs() < 1e-14);
    let changed = pair(
        &s,
        &b,
        Options {
            intake_advance: 4.,
            duration_delta: 10.,
            lift_scale: 1.1,
            ..Options::default()
        },
    )
    .unwrap()
    .0;
    assert_eq!((changed.open_deg, changed.close_deg), (319., 617.));
    assert!((changed.lift_in(468.) - 0.5775).abs() < 1e-14);
    let moved = pair(
        &s,
        &b,
        Options {
            intake_advance: 360.,
            ..Options::default()
        },
    )
    .unwrap()
    .0;
    for x in 0..720 {
        assert_eq!(inlet.lift_in(x as f64), moved.lift_in(x as f64 - 360.));
    }
    for opts in [
        Options {
            lift_scale: 2.,
            ..Options::default()
        },
        Options {
            lift_scale: 0.05,
            ..Options::default()
        },
        Options {
            intake_advance: f64::NAN,
            ..Options::default()
        },
        Options {
            duration_delta: 500.,
            ..Options::default()
        },
        Options {
            duration_delta: -270.,
            ..Options::default()
        },
    ] {
        assert!(pair(&s, &b, opts).is_err());
    }
    assert!(pair(
        &CamSpec {
            intake_count: 2,
            ..s
        },
        &b,
        Options::default()
    )
    .is_err());
    assert!(pair(&CamSpec { lash_in: 0.1, ..s }, &b, Options::default()).is_err());
    assert!(pair(&s, &b[..2], Options::default()).is_err());
    let mut reversed = b;
    reversed.reverse();
    assert!(pair(&s, &reversed, Options::default()).is_err());
}
