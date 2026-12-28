//! Isothermal implicit filling between fixed pressure reservoirs. Node order
//! is runner, cylinder, primary, collector. Each h is conductance × RT × Δt
//! in m³. Positive flow is from the intake toward the exhaust.

const AMBIENT_PA: f64 = 101_325.;
const MAX_CYCLES: usize = 40;
const PERIODIC_PA: f64 = 1e-5;

/// Solve the tridiagonal system for pressure departures from ambient.
/// Both boundary departures are zero, so uniform equilibrium is exact.
pub fn step(
    old: [f64; 4],
    old_v: [f64; 4],
    new_v: [f64; 4],
    h: [f64; 5],
) -> Result<[f64; 4], String> {
    if old
        .iter()
        .chain(&old_v)
        .chain(&new_v)
        .any(|&x| !x.is_finite() || x <= 0.)
        || h.iter().any(|&x| !x.is_finite() || x < 0.)
    {
        return Err("Expected positive pressures and volumes and nonnegative finite links".into());
    }
    // Eliminate from left to right. Each reduced equation is
    // δp[i] = offset[i] + gain[i] * δp[i+1].
    let mut offset = [0.; 4];
    let mut gain = [0.; 4];
    let mut left = h[0];
    let mut prior = 0.;
    for i in 0..4 {
        let base = new_v[i] + left;
        let pivot = base + h[i + 1];
        if !pivot.is_finite() || pivot <= 0. {
            return Err("Invalid pressure pivot".into());
        }
        let rhs = old_v[i] * (old[i] - AMBIENT_PA) + AMBIENT_PA * (old_v[i] - new_v[i]);
        offset[i] = (rhs + h[i] * prior) / pivot;
        gain[i] = h[i + 1] / pivot;
        // Equivalent to h[i+1] * (1 - gain[i]), avoiding cancellation
        // when the next link has a much larger conductance.
        left = base * gain[i];
        prior = offset[i];
    }
    let mut pressure = [0.; 4];
    let mut right = 0.;
    for i in (0..4).rev() {
        right = offset[i] + gain[i] * right;
        pressure[i] = AMBIENT_PA + right;
        if !pressure[i].is_finite() || pressure[i] <= 0. {
            return Err("Nonphysical pressure after filling".into());
        }
    }
    Ok(pressure)
}

/// The last volumes are also the initial volumes at intake valve closing.
/// Return cylinder mass (mg), indicated work (J), peak pressure (Pa), then
/// net intake, reverse intake magnitude and net exhaust (all in mg).
pub fn solve(nodes: &[([f64; 4], [f64; 5])], rt: f64) -> Result<[f64; 6], String> {
    if !rt.is_finite() || rt <= 0. {
        return Err("RT must be positive and finite".into());
    }
    let &(start_v, _) = nodes.last().ok_or("Empty filling cycle")?;
    let mut p = [AMBIENT_PA; 4];
    for _ in 0..MAX_CYCLES {
        let start_p = p;
        let mut v = start_v;
        let mut work = 0.;
        let mut peak = 0_f64;
        let mut reverse = 0.;
        // Accumulate signed transfers as mass × RT in joules.
        let mut net = [0.; 5];
        for &(new_v, h) in nodes {
            let next = step(p, v, new_v, h)?;
            let pressure = [AMBIENT_PA, next[0], next[1], next[2], next[3], AMBIENT_PA];
            for j in 0..5 {
                let transfer = h[j] * (pressure[j] - pressure[j + 1]);
                net[j] += transfer;
                if j == 1 && transfer < 0. {
                    reverse -= transfer;
                }
            }
            work += 0.5 * (p[1] + next[1]) * (new_v[1] - v[1]);
            peak = peak.max(next[1]);
            (p, v) = (next, new_v);
        }
        // Check all four inventories, including any drift before periodicity.
        let mut drift = 0_f64;
        for j in 0..4 {
            let change = (p[j] - start_p[j]) * start_v[j];
            let residual = change - (net[j] - net[j + 1]);
            let scale = start_v[j] * p[j].max(start_p[j]) + net[j].abs() + net[j + 1].abs();
            if !scale.is_finite() || !residual.is_finite() || residual.abs() > 1e-10 * scale {
                return Err(format!("Filling mass imbalance at node {j}"));
            }
            drift = drift.max((p[j] - start_p[j]).abs());
        }
        if drift < PERIODIC_PA {
            let mg = |pv: f64| pv / rt * 1e6;
            let result = [
                mg(p[1] * v[1]),
                work,
                peak,
                mg(net[1]),
                mg(reverse),
                mg(net[2]),
            ];
            if result.iter().any(|x| !x.is_finite()) || result[0] <= 0. {
                return Err("Invalid filling cycle outputs".into());
            }
            return Ok(result);
        }
    }
    Err(format!(
        "Filling did not reach a periodic state in {MAX_CYCLES} cycles"
    ))
}

#[cfg(test)]
mod tests {
    use super::*;

    const RT: f64 = 287. * 300.;
    const V: f64 = 0.0005;

    #[test]
    fn unequal_nodes_satisfy_each_original_mass_equation() {
        let p = [96_000., 170_000., 120_500., 98_000.];
        let v = [V, V, 2. * V, 5. * V];
        let next_v = [V, 0.75 * V, 2. * V, 5. * V];
        let h = [V, V / 5., V / 3., 2. * V, V / 2.];
        let q = step(p, v, next_v, h).unwrap();
        for i in 0..4 {
            let left = if i == 0 { AMBIENT_PA } else { q[i - 1] };
            let right = if i == 3 { AMBIENT_PA } else { q[i + 1] };
            let lhs = q[i] * (next_v[i] + h[i] + h[i + 1]);
            let rhs = p[i] * v[i] + h[i] * left + h[i + 1] * right;
            assert!((lhs - rhs).abs() < 1e-12);
        }
    }

    #[test]
    fn balanced_and_sealed_cycles() {
        let small = [V; 4];
        let large = [V, 2. * V, V, V];
        let mass = AMBIENT_PA * V / RT * 1e6;
        let equilibrium = solve(&[(small, [V; 5])], RT).unwrap();
        assert_eq!(equilibrium, [mass, 0., AMBIENT_PA, 0., 0., 0.]);
        let sealed = solve(&[(small, [0.; 5]), (large, [0.; 5])], RT).unwrap();
        assert_eq!(sealed, [2. * mass, 0., 2. * AMBIENT_PA, 0., 0., 0.]);
    }

    #[test]
    fn changing_valve_order_reverses_flow() {
        let small = [V; 4];
        let large = [V, 2. * V, V, V];
        let closed = [V, 0., 0., V, V];
        let intake = [V, V, 0., V, V];
        let exhaust = [V, 0., V, V, V];
        let run = |a, b| {
            solve(
                &[(large, closed), (large, a), (small, closed), (small, b)],
                RT,
            )
            .unwrap()
        };
        let [_, work, _, incoming, reverse, outgoing] = run(intake, exhaust);
        assert!(work < 0. && incoming > 0. && reverse == 0.);
        // The two sealed strokes respectively halve and double pressure.
        // Their trapezoidal work is -3/4 of the intake mass times RT.
        assert!((work + 0.75 * incoming * 1e-6 * RT).abs() < 1e-10);
        assert!((incoming - outgoing).abs() < 1e-7);
        let [_, _, _, incoming, reverse, outgoing] = run(exhaust, intake);
        assert!(incoming < 0. && reverse == -incoming);
        assert!((incoming - outgoing).abs() < 1e-7);
    }

    #[test]
    fn rejects_invalid_inputs_and_nonperiodic_results() {
        let v = [V; 4];
        assert!(solve(&[], RT).is_err());
        assert!(solve(&[(v, [V; 5])], f64::NAN).is_err());
        assert!(solve(&[(v, [-1.; 5])], RT).is_err());
        assert!(solve(&[([0.; 4], [V; 5])], RT).is_err());
        assert!(step([f64::INFINITY; 4], v, v, [V; 5]).is_err());
        let weak = [V, V * 1e-5, 0., V, V];
        let err = solve(&[([V, 2. * V, V, V], weak), (v, [0.; 5])], RT).unwrap_err();
        assert!(err.contains("periodic"));
    }
}
