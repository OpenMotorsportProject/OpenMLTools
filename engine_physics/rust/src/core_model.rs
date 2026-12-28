//! Independent numerical inputs to Mechanics, Valves, Cycle and Exchange.
//! The report branch uses printed centers. Agreement on a proposed relation
//! such as BASE or fuel-derived loss does not establish the vendor's model.

use crate::{call, rat};
use std::f64::consts::PI;

type Checks = Vec<(f64, String)>;
type Modules = Vec<(&'static str, Checks)>;

pub fn probes(report: Option<&str>) -> Result<Modules, String> {
    let mut mechanics = Vec::new();
    for rpm in [900., 3500., 6000.] {
        let hp = shaft_hp(&mut mechanics, 123.4, rpm);
        let displacement_in3 = 345.;
        let mep_psi = hp * HP_FACTOR / (rpm * displacement_in3);
        mechanics.push((
            mep_psi,
            call("Mechanics.hpMEP", &[hp, displacement_in3, rpm]),
        ));
    }
    if let Some(text) = report {
        report_checks(text, &mut mechanics)?;
    }
    Ok(vec![
        ("Mechanics", mechanics),
        ("Valves", valves()),
        ("Cycle", cycle(0.85)?),
        ("Exchange", exchange()),
    ])
}

// Mechanical hp in ft·lbf/min, inches per foot, two turns per four-stroke cycle.
const HP_FACTOR: f64 = 33_000. * 12. * 2.;

fn shaft_hp(out: &mut Checks, torque_lb_ft: f64, rpm: f64) -> f64 {
    let hp = 2. * PI * torque_lb_ft * rpm / 33_000.;
    out.push((hp, call("Mechanics.shaftHP", &[PI, torque_lb_ft, rpm])));
    hp
}

fn number(token: &str) -> Result<f64, String> {
    token
        .parse::<f64>()
        .ok()
        .filter(|x| x.is_finite())
        .ok_or_else(|| "Invalid number in engine report".to_owned())
}

fn field(text: &str, label: &str, unit: Option<&str>) -> Result<f64, String> {
    let error = || format!("Invalid or missing report field {label}");
    let (_, tail) = text.split_once(label).ok_or_else(error)?;
    let mut fields = tail.split_whitespace();
    let x = number(fields.next().ok_or_else(error)?)?;
    if tail.contains(label) || x <= 0. || unit.is_some_and(|u| fields.next() != Some(u)) {
        return Err(error());
    }
    Ok(x)
}

// The hash-pinned report prints 28 speeds. The configured finish is exclusive.
const ROWS: usize = 28;
fn rpm_at(i: usize) -> usize {
    1600 + 200 * i
}

fn table(page: usize, text: &str, units: &[&str]) -> Result<Vec<Vec<f64>>, String> {
    let mut rows = Vec::new();
    for line in text.lines() {
        let mut words = line.split_whitespace();
        let Some(speed) = words.next() else { continue };
        if speed.len() != 4 || !speed.bytes().all(|b| b.is_ascii_digit()) {
            continue;
        }
        let rpm = rpm_at(rows.len());
        if speed.parse::<usize>() != Ok(rpm) || rows.len() >= ROWS {
            return Err(format!("Unexpected speed sequence on report page {page}"));
        }
        let error = || format!("Invalid columns on page {page} at {rpm} rpm");
        let mut values = Vec::new();
        for (column, &unit) in units.iter().enumerate() {
            // Exhaust is blank at this speed. Validate the trailing spoilage
            // column, retaining only the common prefix of the loss table.
            if page == 12 && rpm == 4800 && column == 4 {
                continue;
            }
            let value = number(words.next().ok_or_else(error)?)?;
            if words.next() != Some(unit) {
                return Err(error());
            }
            if page != 12 || column < 4 {
                values.push(value);
            }
        }
        if words.next().is_some() {
            return Err(error());
        }
        rows.push(values);
    }
    if rows.len() != ROWS {
        return Err(format!("Incomplete speed grid on report page {page}"));
    }
    Ok(rows)
}

fn report_checks(text: &str, out: &mut Checks) -> Result<(), String> {
    let pages: Vec<_> = text.split('\x0c').collect();
    if pages.len() != 17
        || !pages[0].contains("6.03.43_CD-DL")
        || !pages[2].contains("FE Wave Model")
    {
        return Err("Unrecognized engine report".into());
    }
    let cylinders = field(pages[2], "Number Of Cylinders:", None)?;
    let stroke = field(pages[2], "Stroke:", Some("in"))?;
    let afr = field(pages[5], "Air/Fuel Ratio:", None)?;
    if cylinders.fract() != 0.
        || field(pages[2], "Start RPM:", None)? != rpm_at(0) as f64
        || field(pages[2], "Finish RPM:", None)? != rpm_at(ROWS) as f64
        || field(pages[2], "Step RPM:", None)? != (rpm_at(1) - rpm_at(0)) as f64
    {
        return Err("Unexpected cylinder count or RPM settings".into());
    }
    let power = table(8, pages[7], &["HP", "Lb-ft", "HP", "HP", "HP"])?;
    let piston = table(9, pages[8], &["LbF", "Ft/m", "%", "%", "%"])?;
    let flow = table(11, pages[10], &["Cfm", "Psi", "Psi", "Lb/HP-Hr", "Lb/Hr"])?;
    let losses = table(12, pages[11], &["Lb/m", "grains", "%", "%", "%", "%"])?;
    for i in 0..ROWS {
        let rpm = rpm_at(i) as f64;
        let torque = power[i][1];
        let indicated = power[i][2];
        let friction = power[i][3];
        let pumping = power[i][4];
        let force = piston[i][0];
        let fuel = flow[i][4];
        let loss = losses[i][2] / 100.;
        let base_hp = force * stroke * cylinders * rpm / HP_FACTOR - friction - pumping;
        if !(0.0..=1.).contains(&loss) || fuel <= 0. || !base_hp.is_finite() || base_hp <= 0. {
            return Err(format!("Invalid report inputs at {rpm} rpm"));
        }
        shaft_hp(out, torque, rpm);
        out.push((
            indicated - friction - pumping,
            call("Mechanics.brake", &[indicated, friction, pumping]),
        ));
        // 7,000 grains/lb, rpm/2 events per cylinder per minute.
        let charge_grains = fuel * afr / 60. * 7000. / (cylinders * rpm / 2.);
        out.push((
            charge_grains * loss * (1. + loss),
            call("Mechanics.proxyGrains", &[fuel, afr, rpm, cylinders, loss]),
        ));
        let base = call(
            "Mechanics.forceBrake",
            &[force, stroke, cylinders, rpm, friction, pumping],
        );
        out.push((
            fuel / base_hp,
            format!("Mechanics.bsfc {} {base}", rat(fuel)),
        ));
    }
    Ok(())
}

fn valves() -> Checks {
    let mut out = Vec::new();
    for (lobe, rocker, lash) in [(0.2, 1.5, 0.01), (0.05, 1., 0.08)] {
        let gross: f64 = lobe * rocker;
        out.push((gross, call("Valves.grossLift", &[lobe, rocker])));
        out.push((
            (gross - lash).max(0.),
            call("Valves.netLift", &[lobe, rocker, lash]),
        ));
    }
    let (lower, upper) = (120., 250.);
    let fraction = (0.35 - 0.2) / (0.5 - 0.2);
    out.push((
        (1. - fraction) * lower + fraction * upper,
        call("Valves.blend", &[lower, upper, 0.5]),
    ));
    for [io, ic, eo, ec] in [[10., 42., 51., 15.], [-3., 22., 35., -4.]] {
        let events = format!("⟨{},{},{},{}⟩", rat(io), rat(ic), rat(eo), rat(ec));
        // Signed offsets from TDC and BDC, in crank degrees. Cam rotation
        // covers half the crank angle between the two lobe centers.
        let intake = 180. + ic + io;
        let exhaust = 180. + ec + eo;
        let separation = (intake / 2. - io + exhaust / 2. - ec) / 2.;
        for (name, value) in [
            ("intakeDuration", intake),
            ("exhaustDuration", exhaust),
            ("overlap", io + ec),
            ("separation", separation),
        ] {
            out.push((value, format!("Valves.{name} {events}")));
        }
    }
    out
}

const BORE_M: f64 = 0.086;
const STROKE_M: f64 = 0.086;
const ROD_M: f64 = 0.143;
const COMPRESSION_RATIO: f64 = 10.;
const AIR_R: f64 = 287.; // J/(kg·K)

fn volume_m3(angle_deg: f64, area: f64, clearance: f64) -> f64 {
    let (sin, cos) = angle_deg.to_radians().sin_cos();
    let r = STROKE_M / 2.;
    let lateral = r * sin;
    let axial = ((ROD_M - lateral) * (ROD_M + lateral)).sqrt();
    // Rationalize the rod shortening near the dead centers.
    let travel = r * (1. - cos) + lateral * lateral / (ROD_M + axial);
    clearance + area * travel
}

/// Air-standard compression and expansion in SI units. Fuel contributes
/// heat only. Integrate every half degree, retaining five steps for Lean.
fn cycle(release_fraction: f64) -> Result<Checks, String> {
    let (cylinders, rpm) = (4., 3000.);
    let (reference_pa, reference_k, ve) = (100_000., 300., 0.90);
    let (afr, lhv_j_kg) = (14.7, 43e6);
    let (pmep_pa, fmep_pa) = (30_000., 100_000.);
    let k = 1.35 - 1.; // gamma - 1
    let area = PI * BORE_M * BORE_M / 4.;
    let swept = area * STROKE_M;
    let clearance = swept / (COMPRESSION_RATIO - 1.);
    let air = reference_pa / (AIR_R * reference_k) * swept * ve;
    let fuel = air / afr;
    let heat = fuel * lhv_j_kg * release_fraction;
    let initial_u = air * AIR_R * reference_k / k;
    let mut u = initial_u;
    let mut v = volume_m3(-180., area, clearance);
    let mut burned = 0.;
    let mut gross = 0.;
    let mut samples = Vec::new();
    for step in 1..=720 {
        let deg = f64::from(step) / 2. - 180.;
        let x = ((deg + 15.) / 50.).clamp(0., 1.);
        let fraction = x * x * (3. - 2. * x);
        let q = heat * (fraction - burned);
        let next_v = volume_m3(deg, area, clearance);
        let half_dv = (next_v - v) / 2.;
        let a = k / v * half_dv;
        let b = k / next_v * half_dv;
        if 1. - a <= 0. || 1. + b <= 0. {
            return Err(format!("Excessive volume change at cycle step {step}"));
        }
        // Solve ΔU = Q - (P + P') ΔV/2 for the energy increment, then
        // integrate work from the two pressures independently.
        let next_u = u + (q - (a + b) * u) / (1. + b);
        let pressure = k * next_u / next_v;
        let work = (k * u / v + pressure) * half_dv;
        if !pressure.is_finite() || pressure <= 0. || next_u <= 0. || fraction < burned {
            return Err(format!("Invalid thermodynamic state at cycle step {step}"));
        }
        if matches!(step, 1 | 342 | 360 | 380 | 720) {
            samples.push((next_u, call("Cycle.advance", &[u, q, a, b])));
            samples.push((pressure, call("Cycle.pressure", &[next_u, k, next_v])));
            samples.push((work, call("Cycle.work", &[u, next_u, a, b])));
            samples.push((fraction, call("Cycle.smooth", &[x])));
        }
        gross += work;
        (u, v, burned) = (next_u, next_v, fraction);
    }
    if !gross.is_finite() || (u - initial_u + gross - heat).abs() > 1e-9 {
        return Err("Closed cycle violates the first law".into());
    }
    let brake = gross - swept * (pmep_pa + fmep_pa);
    let torque = brake * cylinders / (4. * PI);
    let power = brake * cylinders * rpm / 120.;
    let mut out = vec![
        (
            air,
            call("Cycle.air", &[reference_pa, swept, ve, AIR_R, reference_k]),
        ),
        (fuel, call("Cycle.fuel", &[air, afr])),
        (
            heat,
            call("Cycle.released", &[fuel, lhv_j_kg, release_fraction]),
        ),
        (
            brake,
            call("Cycle.brake", &[gross, swept, pmep_pa, fmep_pa]),
        ),
        (torque, call("Cycle.torque", &[brake, cylinders, PI])),
        (power, call("Cycle.power", &[brake, cylinders, rpm])),
    ];
    out.extend(samples);
    Ok(out)
}

/// Shared stream between rigid gas volumes. Derive the enthalpy in Rust,
/// and use the exact 300 K fixture in Lean.
fn exchange() -> Checks {
    let donor = (0.002, 430.8); // kg, J
    let receiver = (0.0015, 323.1);
    let cv = 718.;
    let donor_k = donor.1 / (donor.0 * cv);
    let h_j_kg = (cv + AIR_R) * donor_k;
    let (rate_kg_s, dt_s) = (0.01, 0.01);
    let transfer_kg = rate_kg_s * dt_s;
    let stream = format!("⟨{}, 301500⟩", rat(rate_kg_s));
    let closed = "Exchange.closed".to_owned();
    let mut out = Vec::new();
    for ((mass, energy), dm, inlet, outlet) in [
        (donor, -transfer_kg, &closed, &stream),
        (receiver, transfer_kg, &stream, &closed),
    ] {
        let state = format!(
            "(Exchange.step ⟨{}, {}⟩ {} {inlet} {outlet} 0 0)",
            rat(mass),
            rat(energy),
            rat(dt_s)
        );
        out.push((mass + dm, format!("{state}.m")));
        out.push((energy + dm * h_j_kg, format!("{state}.u")));
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn fixture_coverage_and_valve_limits() {
        let modules = probes(None).unwrap();
        let counts: Vec<_> = modules
            .iter()
            .map(|(name, checks)| (*name, checks.len()))
            .collect();
        assert_eq!(
            counts,
            [
                ("Mechanics", 6),
                ("Valves", 13),
                ("Cycle", 26),
                ("Exchange", 4)
            ]
        );
        let timing = &modules[1].1;
        assert_eq!(timing[3].0, 0.); // lash exceeds gross lift
        assert_eq!(timing[11].0, -7.); // negative overlap is a closed interval
    }

    #[test]
    fn geometry_motoring_and_power_balance() {
        let area = PI * BORE_M * BORE_M / 4.;
        let swept = area * STROKE_M;
        let clearance = swept / (COMPRESSION_RATIO - 1.);
        let tdc = volume_m3(0., area, clearance);
        let bdc = volume_m3(180., area, clearance);
        assert!((bdc / tdc - COMPRESSION_RATIO).abs() < 1e-12);
        assert_eq!(
            volume_m3(70., area, clearance),
            volume_m3(-70., area, clearance)
        );
        let cold = cycle(0.).unwrap();
        assert!((cold[3].0 + 130_000. * swept).abs() < 1e-9);
        let fired = cycle(0.85).unwrap();
        assert!(fired[3].0 > 0.);
        assert!((fired[4].0 * 2. * PI * 3000. / 60. - fired[5].0).abs() < 1e-9);
    }

    #[test]
    fn rigid_exchange_conserves_mass_and_energy() {
        let states = exchange();
        assert!((states[0].0 + states[2].0 - 0.0035).abs() < 1e-15);
        assert!((states[1].0 + states[3].0 - 753.9).abs() < 1e-12);
        assert!((states[1].0 - 400.65).abs() < 1e-12);
    }

    #[test]
    fn synthetic_report_checks_alignment_and_units() {
        let mut pages = vec![String::new(); 17];
        pages[0] = "6.03.43_CD-DL".into();
        pages[2] = "FE Wave Model\nStart RPM: 1600 Finish RPM: 7200 Step RPM: 200\n\
                    Number Of Cylinders: 4 Stroke: 3.5 in"
            .into();
        pages[5] = "Air/Fuel Ratio: 14".into();
        for rpm in (1600..7200).step_by(200) {
            pages[7].push_str(&format!("{rpm} 20 HP 100 Lb-ft 50 HP 2 HP 3 HP\n"));
            pages[8].push_str(&format!("{rpm} 1500 LbF 1000 Ft/m 80 % 90 % 20 %\n"));
            pages[10].push_str(&format!(
                "{rpm} 100 Cfm 10 Psi 12 Psi 0.5 Lb/HP-Hr 25 Lb/Hr\n"
            ));
            let exhaust = if rpm == 4800 { "" } else { "2 % " };
            pages[11].push_str(&format!("{rpm} 6 Lb/m 1 grains 10 % 8 % {exhaust}1 %\n"));
        }
        let report = pages.join("\x0c");
        let modules = probes(Some(&report)).unwrap();
        let mech = &modules[0].1;
        assert_eq!(mech.len(), 6 + 112);
        assert_eq!(mech[7].0, 45.);
        let base = 1500. * 3.5 * 4. * 1600. / 792_000. - 5.;
        assert!((mech[9].0 - 25. / base).abs() < 1e-12);
        for (from, to) in [
            ("3.5 in", "3.5 mm"),
            ("100 Lb-ft", "100 Nm"),
            ("1800 20 HP", "1600 20 HP"),
            ("25 Lb/Hr", "NaN Lb/Hr"),
            ("8 % 1 %", "8 % 0 % 1 %"),
            ("1500 LbF", "0 LbF"),
        ] {
            assert!(
                probes(Some(&report.replacen(from, to, 1))).is_err(),
                "accepted {to}"
            );
        }
    }
}
