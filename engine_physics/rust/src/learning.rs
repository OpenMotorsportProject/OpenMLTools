//! Independent evaluations of the six ML studies' Lean examples.
//! Scope is limited to the examples in the proof modules.
use crate::call;
use std::f64::consts::PI;

type Probe = (f64, String);

fn mix(weight: f64, left: f64, right: f64) -> f64 {
    (1.0 - weight) * left + weight * right
}

fn bsfc(rpm: f64, torque_nm: f64, fuel_g_s: f64) -> f64 {
    let shaft_w = torque_nm * (rpm / 60.0) * (2.0 * PI);
    fuel_g_s * 3_600_000.0 / shaft_w // g/kWh
}

// A displayed t tenths of a percent admits integer count k out of n iff
// (2t−1)n ≤ 2000k ≤ (2t+1)n. Include both ties to avoid assuming a rounding rule.
fn possible_share(tenths: u32, count: u32) -> bool {
    if count == 0 || tenths > 1000 {
        return false;
    }
    let t = 2 * u64::from(tenths);
    let n = u64::from(count);
    (t.saturating_sub(1) * n).div_ceil(2000) <= (t + 1) * n / 2000
}

type FuelPoint = (f64, f64, f64); // rpm, torque (N·m), fuel flow (g/s)

fn checked_loads(points: &mut [FuelPoint], expected: (usize, usize, usize)) -> &[FuelPoint] {
    points.sort_by(|a, b| a.0.total_cmp(&b.0).then(a.1.total_cmp(&b.1)));
    let speeds: Vec<_> = points.chunk_by(|a, b| a.0 == b.0).collect();
    assert!(!speeds.is_empty(), "empty EPA map");
    for loads in &speeds {
        assert!(
            loads.windows(2).all(|p| p[0].1 < p[1].1),
            "duplicate EPA speed and load"
        );
    }
    // Exact intersection of printed torque levels across every speed.
    let common = speeds[0]
        .iter()
        .filter(|point| {
            speeds[1..]
                .iter()
                .all(|loads| loads.iter().any(|p| p.1 == point.1))
        })
        .count();
    assert_eq!(
        (points.len(), speeds.len(), common),
        expected,
        "EPA map coverage"
    );
    let distance = |loads: &[FuelPoint]| (loads[0].0 - 3000.0).abs();
    speeds
        .into_iter()
        .min_by(|a, b| distance(a).total_cmp(&distance(b)))
        .unwrap()
}

// These checked-in maps have four numeric columns. Use the printed BSFC
// only as a consistency check. Recompute every probe from speed, load and flow.
fn fuel_map(csv: &str, coverage: (usize, usize, usize)) -> Vec<Probe> {
    let mut rows = csv.lines();
    assert_eq!(rows.next(), Some("rpm,torque_Nm,fuel_g_s,bsfc_g_kWh"));
    let mut points: Vec<_> = rows
        .map(|line| {
            let mut fields = line
                .split(',')
                .map(|s| s.parse::<f64>().expect("numeric EPA row"));
            let [rpm, torque, fuel, published] =
                std::array::from_fn(|_| fields.next().expect("short EPA row"));
            assert!(
                fields.next().is_none()
                    && [rpm, torque, fuel, published]
                        .iter()
                        .all(|&x| x.is_finite() && x > 0.0)
            );
            assert!(
                (bsfc(rpm, torque, fuel) / published - 1.0).abs() <= 1e-12,
                "EPA BSFC mismatch"
            );
            (rpm, torque, fuel)
        })
        .collect();
    let loads = checked_loads(&mut points, coverage);
    let rpm = loads[0].0;
    let mut out = Vec::new();
    for &(_, torque, fuel) in &loads[3..6] {
        out.push((
            bsfc(rpm, torque, fuel),
            call("Fuel.bsfc", &[PI, rpm, torque, fuel]),
        ));
    }
    let (_, a, left) = loads[3];
    let (_, b, right) = loads[5];
    let w = (loads[4].1 - a) / (b - a);
    out.push((mix(w, left, right), call("Fuel.mix", &[w, left, right])));
    out
}

fn fuel() -> Vec<Probe> {
    let mut out = Vec::new();
    // Lou et al., Table 4. Test the equal-weight hypothesis separately
    // from summing the printed percentages. Only 33.1% fails at n = 115.
    let bins = [[331, 322, 157], [339, 348, 183]];
    let count = 62 + 24 + 29;
    let impossible: Vec<_> = bins
        .iter()
        .flatten()
        .copied()
        .filter(|&t| !possible_share(t, count))
        .collect();
    assert_eq!(
        impossible,
        [331],
        "unexpected Lou percentage denominator check"
    );
    for row in bins {
        out.push((
            f64::from(row.iter().sum::<u32>()) / 10.0,
            call("Fuel.share", &row.map(f64::from)),
        ));
    }
    out.extend(fuel_map(
        include_str!("../../../applied/data/toyota-tier2.csv"),
        (269, 15, 8),
    ));
    out.extend(fuel_map(
        include_str!("../../../applied/data/mazda-tier2.csv"),
        (322, 17, 9),
    ));
    let (beta, delta) = (-0.5_f64, 0.25_f64);
    let residuals = [(1.0, 2.0), (-2.0, 3.0)];
    let loss = residuals
        .iter()
        .map(|(e, h)| (e + delta * h).powi(2))
        .sum::<f64>()
        + (beta + delta).powi(2) / 10.0;
    out.push((loss, "Fuel.loss [(1,2),(-2,3)] (-1/2) (1/4)".into()));
    out
}

// Solve [[d,c],[c,d]] x = y along its symmetric and antisymmetric axes.
// Both kernel probes use this specialization.
fn solve_pair(d: f64, c: f64, [a, b]: [f64; 2]) -> [f64; 2] {
    assert!(d > c.abs(), "nonpositive kernel eigenvalue");
    let sum = (a + b) / (d + c);
    let diff = (a - b) / (d - c);
    [(sum + diff) / 2.0, (sum - diff) / 2.0]
}

fn prediction(x: f64, y: f64, query: f64, values: [f64; 2], ridge: f64) -> Probe {
    let gaussian = |s: f64, t: f64| (-0.5 * (s - t).powi(2)).exp();
    let (rho, k0, k1) = (gaussian(x, y), gaussian(x, query), gaussian(y, query));
    let mean = (values[0] + values[1]) / 2.0;
    let [a, b] = solve_pair(1.0 + ridge, rho, values.map(|value| value - mean));
    (
        mean + k0 * a + k1 * b,
        call(
            "Burn.prediction",
            &[values[0], values[1], rho, ridge, k0, k1],
        ),
    )
}

// Reconstruct the first step after TDC by integrating pressure from BDC.
// The Lean probe checks that final rational step, conditional on its inputs.
fn firing_step(release_fraction: f64) -> Probe {
    let (bore, stroke, rod, compression, gamma) = (0.086_f64, 0.086, 0.143, 10.0, 1.35);
    let area = PI * (bore / 2.0).powi(2);
    let swept = area * stroke;
    let volume = |degrees: f64| {
        let (sin, cos) = degrees.to_radians().sin_cos();
        let radial = (stroke / 2.0 * sin).powi(2);
        let travel = stroke / 2.0 * (1.0 - cos) + radial / (rod + (rod * rod - radial).sqrt());
        swept / (compression - 1.0) + area * travel
    };
    let fraction = |degrees: f64| {
        let x = ((degrees + 15.0) / 50.0).clamp(0.0, 1.0);
        x * x * (3.0 - 2.0 * x)
    };
    let rt = 287.0 * 300.0;
    let air_kg = 100_000.0 * swept * 0.9 / rt;
    let heat_j = air_kg / 14.7 * 43e6 * release_fraction;
    let mut pressure = air_kg * rt / volume(-180.0);
    let step = |degrees: f64| {
        let (v0, v1) = (volume(degrees), volume(degrees + 0.5));
        let d = (v1 - v0) / 2.0;
        let q = heat_j * (fraction(degrees + 0.5) - fraction(degrees));
        (q, v0 / (gamma - 1.0) - d, v1 / (gamma - 1.0) + d)
    };
    for i in -360..0 {
        let (q, a, b) = step(f64::from(i) / 2.0);
        pressure = (pressure * a + q) / b;
    }
    let (q, a, b) = step(0.0);
    (
        (pressure * a + q) / b,
        call("Burn.advance", &[pressure, q, a, b]),
    )
}

fn burn() -> Vec<Probe> {
    let clipped = [-2.0_f64, 3.0, 7.0].map(|q| q.max(0.0));
    let total: f64 = clipped.iter().sum();
    let budget = 500.0;
    let (start, left, right) = (5.0, 0.32, 0.62);
    let q50 = mix((0.5 - left) / (right - left), start, start + 10.0);
    let (first, second) = (0.73, 0.58);
    // Equal weights and a decreasing pair imply a single pooled block.
    let pooled = mix(0.5, first, second);
    vec![
        firing_step(0.85),
        (
            clipped[1] / total * budget,
            call("Burn.rescale", &[clipped[1], budget, total]),
        ),
        (q50, call("Burn.crossing", &[start, left, right])),
        (pooled, call("Burn.pool", &[first, second])),
        prediction(0.0, 1.0, 0.25, [7.0, 12.0], 0.03),
    ]
}

const GAS_R: f64 = 287.0;
const SWEPT_M3: f64 = 0.0015;

// Normalized total pressure, explicit Euler update over 5 ms.
fn manifold(q: f64, fresh: f64, egr: f64, speed: f64) -> f64 {
    let volume = 0.003;
    let inflow_kg_s = 0.03 * (fresh + egr);
    let density = q * 100_000.0 / (GAS_R * 320.0);
    let outflow_kg_s = density * 0.85 * SWEPT_M3 * (2000.0 * speed / 120.0);
    let delta_kg = (inflow_kg_s - outflow_kg_s) * 0.005;
    q + delta_kg * GAS_R * 320.0 / (volume * 100_000.0)
}

fn air() -> Vec<Probe> {
    let (pressure_pa, rpm, temp_k) = (123_990.0, 2500.0, 309.15);
    let capacity = pressure_pa / (GAS_R * temp_k) * SWEPT_M3 * (rpm / 120.0);
    let proxy = 2.957e-3 * 0.99 * 14.0;
    let cap_expr = call("Air.capacity", &[pressure_pa, rpm, SWEPT_M3, GAS_R, temp_k]);
    let proxy_expr = call("Air.proxy", &[2.957, 0.99, 14.0]);
    let inverse = format!("Air.inverse ({proxy_expr}) ({cap_expr})");
    vec![
        (capacity, cap_expr),
        (proxy, proxy_expr),
        (proxy / capacity, inverse),
        (
            manifold(1.12, 0.8, 0.15, 1.1),
            "Air.advance (112/100) (8/10+15/100) (11/10) (9184/1000) (85/12) (5/1000)".into(),
        ),
    ]
}

fn gain(target: f64, estimate: f64, correction: f64) -> Probe {
    let err = target - estimate;
    (
        err.powi(2) - (err - correction).powi(2),
        call("Flow.gain", &[target, estimate, correction]),
    )
}

fn flow() -> Vec<Probe> {
    let baseline = (mix(0.25, -3.0, 7.0) + mix(0.5, 1.0, 5.0)) / 2.0;
    vec![
        (baseline, "Flow.baseline (-3) 7 1 5 (1/4) (1/2)".into()),
        (2.5 - 7.0, "Flow.centered (5/2) 7".into()),
        gain(5.0, 1.0, 3.0),
        gain(1.0, 3.0, 2.0),
    ]
}

fn compressor() -> Vec<Probe> {
    let [a, b] = solve_pair(1.001, 0.25, [1.0, -1.0]);
    let weight = call("Compressor.weight", &[1.001, 0.25, 1.0]);
    let mean = format!("Compressor.mean 2 (3/4) (1/4) ({weight})");
    vec![
        ((7.0 - 2.0) / (12.0 - 2.0), "Compressor.scale 7 2 10".into()),
        (a, weight),
        (2.0 + 0.75 * a + 0.25 * b, mean),
        (
            100.0 * (0.68 - 0.72),
            "Compressor.points (68/100) (72/100)".into(),
        ),
    ]
}

fn bridge(rpm: f64, cylinders: f64) -> Vec<Probe> {
    let (base, gain, scale, target) = (-22.0, 380.0, 0.6, 206.0);
    let watts_per_hp = 745.699871582;
    let cycles_per_second = rpm / 120.0 * cylinders;
    let shaft = |name: &str, value: f64| call(name, &[value, watts_per_hp, rpm, cylinders]);
    vec![
        (
            base + gain * scale,
            call("Bridge.output", &[base, gain, scale]),
        ),
        (
            (target - base) / gain,
            call("Bridge.infer", &[base, gain, target]),
        ),
        (
            123.0 * watts_per_hp / cycles_per_second,
            shaft("Bridge.work", 123.0),
        ),
        (
            450.0 * cycles_per_second / watts_per_hp,
            shaft("Bridge.hp", 450.0),
        ),
    ]
}

pub fn probes() -> Vec<(&'static str, Vec<Probe>)> {
    vec![
        ("Fuel", fuel()),
        ("Burn", burn()),
        ("Air", air()),
        ("Flow", flow()),
        ("Compressor", compressor()),
        ("Bridge", bridge(3000.0, 8.0)),
    ]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn percentage_rounding_matches_integer_counts() {
        for n in [1_u32, 16, 115, 500] {
            for t in 0..=1000 {
                let feasible = (0..=n).any(|k| 2 * (1000 * k).abs_diff(t * n) <= n);
                assert_eq!(possible_share(t, n), feasible, "t={t}, n={n}");
            }
        }
        assert!(!possible_share(331, 115));
        assert!(possible_share(331, 1000));
        assert!(!possible_share(0, 0));
    }

    #[test]
    fn coverage_intersects_loads_and_orders_selected_speed() {
        let mut points = [
            (3001., 40., 0.7),
            (1500., 20., 0.1),
            (1500., 30., 0.2),
            (3001., 20., 0.4),
        ];
        let loads = checked_loads(&mut points, (4, 2, 1));
        assert_eq!(loads, [(3001., 20., 0.4), (3001., 40., 0.7)]);
    }

    #[test]
    #[should_panic(expected = "duplicate EPA speed and load")]
    fn reject_duplicate_away_from_selected_speed() {
        let mut points = [(1500., 20., 0.1), (3000., 20., 0.3), (1500., 20., 0.2)];
        checked_loads(&mut points, (3, 2, 1));
    }

    #[test]
    #[should_panic(expected = "EPA map coverage")]
    fn reject_missing_common_load_with_same_row_count() {
        let mut points = [(1500., 20., 0.1), (3000., 21., 0.3)];
        checked_loads(&mut points, (2, 2, 1));
    }

    #[test]
    #[should_panic(expected = "EPA BSFC mismatch")]
    fn reject_inconsistent_printed_rate() {
        fuel_map(
            "rpm,torque_Nm,fuel_g_s,bsfc_g_kWh\n1500,20,1.0,40.0",
            (1, 1, 1),
        );
    }

    #[test]
    fn flow_overshoot_can_worsen_error() {
        assert!(gain(1.0, 3.0, -2.0).0 > 0.0);
        assert_eq!(gain(1.0, 3.0, -4.0).0, 0.0);
        assert!(gain(1.0, 3.0, -6.0).0 < 0.0);
    }

    #[test]
    fn doubling_speed_halves_work_per_cycle_at_fixed_power() {
        let low = bridge(1200.0, 6.0);
        let high = bridge(2400.0, 6.0);
        assert_eq!(low[2].0, 2.0 * high[2].0);
        assert_eq!(2.0 * low[3].0, high[3].0);
    }

    #[test]
    fn kernel_pair_recovers_noncentered_rhs() {
        let [a, b] = solve_pair(1.05, 0.4, [3.5, -0.5]);
        assert!((1.05 * a + 0.4 * b - 3.5).abs() < 1e-13);
        assert!((0.4 * a + 1.05 * b + 0.5).abs() < 1e-13);
        let mid = prediction(-2.0, 2.0, 0.0, [8.0, 2.0], 0.1);
        assert!((mid.0 - 5.0).abs() < 1e-13);
    }

    #[test]
    #[should_panic(expected = "nonpositive kernel eigenvalue")]
    fn singular_kernel_rejected() {
        solve_pair(1.0, 1.0, [1.0, -1.0]);
    }

    #[test]
    fn pressure_responds_linearly_to_heat() {
        let cold = firing_step(0.0).0;
        let hot = firing_step(1.0).0;
        let mid = firing_step(0.5).0;
        assert!(hot > cold && cold > 100_000.0);
        assert!((mid / ((hot + cold) / 2.0) - 1.0).abs() < 1e-12);
    }

    #[test]
    fn manifold_conserves_total_for_equal_inflow() {
        let q = manifold(0.9, 0.75, 0.25, 1.2);
        assert_eq!(q, manifold(0.9, 1.0, 0.0, 1.2));
        assert!(q > manifold(0.9, 0.75, 0.25, 1.4));
    }

    #[test]
    fn all_examples_are_finite_and_namespaced() {
        let data = probes();
        assert_eq!(
            data.iter().map(|(_, p)| p.len()).collect::<Vec<_>>(),
            [11, 5, 4, 4, 4, 4]
        );
        for (name, examples) in data {
            for (value, expr) in examples {
                assert!(value.is_finite() && expr.contains(&format!("{name}.")));
            }
        }
    }
}
