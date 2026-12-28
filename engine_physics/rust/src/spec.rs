//! Hardware inputs from the form-feed-separated text produced by pdf.swift.
//! The extractor checks the source PDF hash. These checks pin units and layout.
use crate::profiles::CamSpec;

#[derive(Clone, Debug)]
pub struct Setup {
    pub cam: CamSpec,
    pub bench: Vec<[f64; 6]>,
    pub bore: f64,
    pub stroke: f64,
    pub rod: f64,
    pub compression: f64,
    pub clearance_cc: f64,
    pub runner_f: f64,
    pub induction_cfm: f64,
    pub induction_inhg: f64,
    pub taper: f64,
    pub runner_length: f64,
    pub intake_min: f64,
    pub intake_max: f64,
    pub exhaust_min: f64,
    pub primary_d: f64,
    pub primary_l: f64,
    pub collector_d: f64,
    pub collector_l: f64,
}

fn after<'a>(text: &'a str, label: &str) -> Result<&'a str, String> {
    let (_, rest) = text
        .split_once(label)
        .ok_or_else(|| format!("missing {label}"))?;
    if rest.contains(label) {
        return Err(format!("repeated {label}"));
    }
    Ok(rest)
}

fn section<'a>(text: &'a str, start: &str, end: &str) -> Result<&'a str, String> {
    after(text, start)?
        .split_once(end)
        .map(|(s, _)| s)
        .ok_or_else(|| format!("missing {end}"))
}

fn numbers<const N: usize>(line: &str, label: &str, units: [&str; N]) -> Result<[f64; N], String> {
    let invalid = || format!("invalid number or unit at {label}");
    let mut words = line.split_whitespace();
    let mut values = [0.; N];
    for (v, unit) in values.iter_mut().zip(units) {
        *v = words
            .next()
            .and_then(|s| s.parse::<f64>().ok())
            .filter(|x| x.is_finite())
            .ok_or_else(invalid)?;
        for u in unit.split_whitespace() {
            if words.next() != Some(u) {
                return Err(invalid());
            }
        }
    }
    // An adjacent field may follow on the same line, beginning with its label.
    if words.next().is_some_and(|s| s.parse::<f64>().is_ok()) {
        return Err(format!("unexpected extra value at {label}"));
    }
    Ok(values)
}

fn field<const N: usize>(page: &str, label: &str, units: [&str; N]) -> Result<[f64; N], String> {
    let mut lines = after(page, label)?.lines();
    let mut line = lines.next().unwrap_or("");
    // PDFKit may wrap the last cell of the compression row.
    if label == "Combustion Vol:" && line.trim().is_empty() {
        line = lines.next().unwrap_or("");
    }
    numbers(line, label, units)
}

fn bench(head: &str) -> Result<Vec<[f64; 6]>, String> {
    let [intake] = field(head, "Int Test Pressure Drop:", ["inH2O"])?;
    let [exhaust] = field(head, "Exh Test Pressure Drop:", ["inH2O"])?;
    if intake <= 0. || intake != exhaust {
        return Err("missing common bench depression".into());
    }
    // The printed header spells "Exhuast". PDFKit alternates the two sides
    // on separate lines. Match complete lift/flow/CD pairs in reading order.
    let table = section(
        head,
        "Exhaust Lift Exhuast Flow Exhaust CD",
        "Cylinder Head Airflow Notes",
    )?;
    let words: Vec<_> = table.split_whitespace().collect();
    if words.len() != 8 * 10 {
        return Err("expected eight paired bench rows".into());
    }
    let mut rows = Vec::new();
    let mut last = 0.;
    for pair in words.chunks_exact(10) {
        let row = numbers(
            &pair.join(" "),
            "flow bench",
            ["in", "CFM", "", "in", "CFM", ""],
        )?;
        if row.iter().any(|x| *x <= 0.) || row[0] != row[3] || row[0] <= last {
            return Err("invalid paired bench data or lift sequence".into());
        }
        last = row[0];
        rows.push(row);
    }
    Ok(rows)
}

fn cam_spec(block: &str, head: &str, cam: &str) -> Result<CamSpec, String> {
    let count = |a, b| {
        let [n] = field(block, a, [""])?;
        let [m] = field(head, b, [""])?;
        if n == 1. && n == m {
            Ok(1_usize)
        } else {
            Err(String::from("expected one valve per port on both pages"))
        }
    };
    let equal = |label, unit| {
        let [a, b] = field(cam, label, [unit; 2])?;
        if a != b {
            return Err(format!("unequal intake and exhaust values for {label}"));
        }
        Ok(a)
    };
    let spec = CamSpec {
        intake_count: count("Intake Valves Per Port:", "Valves Per Intake Port:")?,
        exhaust_count: count("Exhaust Valves Per Port:", "Valves Per Exhaust Port:")?,
        running_intake: field(head, "Int Running Diameter:", ["in"])?[0],
        running_exhaust: field(head, "Exh Running Diameter:", ["in"])?[0],
        exhaust_in: field(block, "Exhaust Valve Diameter:", ["in"])?[0],
        lobe_in: equal("Gross Lobe Lift:", "in")?,
        rocker: equal("Rocker Ratio:", "")?,
        lash_in: equal("Valve Lash:", "in")?,
        primary: field(cam, "(Valve) Primary 0.006-in Timing:", ["Deg"; 4])?,
        secondary: field(cam, "(LOBE) Sec. 0.050-in -Lift Timing:", ["Deg"; 4])?,
        actual: field(cam, "(Valve) True Timing @ 0.006-in Lift:", ["Deg"; 4])?,
        actual050: field(cam, "(LOBE) True Timing @ 0.050-in Lift:", ["Deg"; 4])?,
    };
    if spec.running_intake <= 0.
        || spec.running_exhaust <= 0.
        || spec.exhaust_in <= 0.
        || spec.lobe_in <= 0.
        || spec.rocker <= 0.
        || spec.lash_in < 0.
    {
        return Err("invalid valve geometry".into());
    }
    Ok(spec)
}

pub fn read(report: &str) -> Result<Setup, String> {
    let pages: Vec<_> = report.split('\x0c').collect();
    if pages.len() != 17
        || !pages[0].contains("6.03.43_CD-DL")
        || !pages[2].contains("Simulation Model Used: FE Wave Model")
    {
        return Err("expected the 17-page DM6 FE report".into());
    }
    let (block, head, cam, fuel) = (pages[2], pages[3], pages[4], pages[5]);
    let [induction_cfm, induction_inhg] =
        field(block, "Overall Induction Flow:", ["CFM @", "inHg"])?;
    // Keep the FE settings at their original precision on page 6. Page 7
    // rounds the collector length and separately estimates optimum port areas.
    let fe = section(
        pages[6],
        "Best FE Simulation Approximations Of Intake/Exhaust Dimensions",
        "Estimate Optimum Intake Area",
    )?;
    let area = |label| field(fe, label, ["Sqin,", "Sqmm"]).map(|[inch, _]| inch);
    let setup = Setup {
        cam: cam_spec(block, head, cam)?,
        bench: bench(head)?,
        bore: field(block, "Bore:", ["in"])?[0],
        stroke: field(block, "Stroke:", ["in"])?[0],
        rod: field(block, "Rod Length:", ["in"])?[0],
        compression: field(fuel, "Compression Ratio:", [""])?[0],
        clearance_cc: field(fuel, "Combustion Vol:", ["cc"])?[0],
        runner_f: field(block, "Runner Temp:", ["deg F"])?[0],
        induction_cfm,
        induction_inhg,
        taper: field(block, "FE Runner Taper Angle:", ["Deg"])?[0],
        runner_length: field(fe, "Intake Runner Length:", ["In,", "mm"])?[0],
        intake_min: area("Intake Port Minimum Port Area:")?,
        intake_max: area("Intake Port Maximum Port Area:")?,
        exhaust_min: area("Exhaust Port Minimum Port Area:")?,
        primary_d: field(fuel, "FE Primary Diameter:", ["in"])?[0],
        primary_l: field(fuel, "FE Primary Length:", ["in"])?[0],
        collector_d: field(fuel, "FE Collector Diameter:", ["in"])?[0],
        collector_l: field(fuel, "FE Collector Length:", ["in"])?[0],
    };
    if [
        setup.bore,
        setup.stroke,
        setup.clearance_cc,
        induction_cfm,
        induction_inhg,
        setup.runner_length,
        setup.intake_min,
        setup.exhaust_min,
        setup.primary_d,
        setup.primary_l,
        setup.collector_d,
        setup.collector_l,
    ]
    .iter()
    .any(|x| *x <= 0.)
        || setup.rod <= setup.stroke / 2.
        || setup.compression <= 1.
        || setup.intake_max < setup.intake_min
        || setup.runner_f <= -459.67
    {
        return Err("invalid FE geometry or operating condition".into());
    }
    Ok(setup)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn preserve_units_and_signed_events() {
        let clear = "Combustion Vol:\n55.0 cc";
        assert_eq!(field(clear, "Combustion Vol:", ["cc"]).unwrap(), [55.]);
        assert_eq!(
            field("cam: -3 Deg 5 Deg", "cam:", ["Deg"; 2]).unwrap(),
            [-3., 5.]
        );
        for bad in ["b: 8 mm", "b: NaN in", "b: 3 in b: 7 in", "b:\n4 in"] {
            assert!(field(bad, "b:", ["in"]).is_err());
        }
        assert!(read("wrong revision").is_err());
    }

    #[test]
    fn keep_bench_sides_aligned() {
        let mut text = String::from("Int Test Pressure Drop: 20 inH2O Exh Test Pressure Drop: 20 inH2O\nExhaust Lift Exhuast Flow Exhaust CD\n");
        for i in 1..=8 {
            text.push_str(&format!("0.{i} in 50 CFM 0.7\n0.{i} in 35 CFM 0.6\n"));
        }
        text.push_str("Cylinder Head Airflow Notes");
        assert_eq!(bench(&text).unwrap()[0], [0.1, 50., 0.7, 0.1, 35., 0.6]);
        for bad in [
            text.replacen("0.1 in", "0.2 in", 1),
            text.replacen("20 inH2O", "15 inH2O", 1),
            text.replacen("35 CFM", "35 L/s", 1),
            text.replacen("50 CFM", "", 1),
        ] {
            assert!(bench(&bad).is_err());
        }
    }
}
