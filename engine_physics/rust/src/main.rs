//! Standalone Rust → Lean verifier. All source expressions come from this crate.
mod core_model;
mod filling;
mod learning;
mod paths;
#[path = "../../hardware/profiles.rs"]
mod profiles;
mod spec;

use std::env;
use std::fs;
use std::io::{Read, Write};
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::thread;
use std::time::{Duration, Instant};

const HERE: &str = env!("CARGO_MANIFEST_DIR");
const IMPORTS: &str =
    "import Lean.Elab.Command\nimport Lean.DeclarationRange\nimport Lean.Util.CollectAxioms";
const AUDIT: &str = include_str!("../Audit.lean");
type Probes = Vec<(f64, String)>;

// Use shortest round-trip decimal literals, never a Lean Float or a decimal parser in Lean.
fn rat(n: f64) -> String {
    assert!(n.is_finite());
    let decimal = n.to_string();
    let (whole, tail) = decimal.split_once('.').unwrap_or((&decimal, ""));
    format!("(({whole}{tail} : Rat) / 1{})", "0".repeat(tail.len()))
}

fn call(name: &str, args: &[f64]) -> String {
    format!(
        "({name} {})",
        args.iter().copied().map(rat).collect::<Vec<_>>().join(" ")
    )
}

fn read(mut pipe: impl Read) -> std::io::Result<String> {
    let mut out = String::new();
    pipe.read_to_string(&mut out)?;
    Ok(out)
}

fn invoke(cmd: &mut Command, source: String) -> Result<(bool, String, String), String> {
    let mut task = cmd
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|e| format!("could not start {:?}: {e}", cmd.get_program()))?;
    let mut stdin = task.stdin.take().unwrap();
    let stdout = task.stdout.take().unwrap();
    let stderr = task.stderr.take().unwrap();
    let send = thread::spawn(move || stdin.write_all(source.as_bytes()));
    let out = thread::spawn(move || read(stdout));
    let err = thread::spawn(move || read(stderr));
    let start = Instant::now();
    let status = loop {
        match task.try_wait() {
            Ok(Some(s)) => break Ok(s),
            Ok(None) if start.elapsed() < Duration::from_secs(120) => {
                thread::sleep(Duration::from_millis(15))
            }
            _ => {
                let _ = task.kill();
                let _ = task.wait();
                break Err("command failed or exceeded 120 seconds".to_string());
            }
        }
    };
    let sent = send.join().unwrap();
    let stdout = out.join().unwrap().map_err(|e| e.to_string())?;
    let stderr = err.join().unwrap().map_err(|e| e.to_string())?;
    let ok = status?.success();
    if ok {
        sent.map_err(|e| e.to_string())?;
    }
    Ok((ok, stdout, stderr))
}

fn elaborate(
    lean: &Path,
    source: &str,
    checks: &[(f64, String)],
) -> Result<(bool, String, String), String> {
    let mut program = format!("{IMPORTS}\n{source}\n{AUDIT}\n");
    for (i, (_, expr)) in checks.iter().enumerate() {
        program.push_str(&format!("#eval emitProbe {i} ({expr})\n"));
    }
    invoke(
        Command::new(lean)
            .current_dir(HERE)
            .args(["-DwarningAsError=true", "--stdin"]),
        program,
    )
}

fn verify(log: &str, checks: &[(f64, String)]) -> Result<(usize, Vec<f64>), String> {
    let mut lines = log.lines().filter(|line| !line.is_empty());
    let count = lines
        .next()
        .and_then(|s| s.strip_prefix("checked "))
        .and_then(|s| s.parse::<usize>().ok())
        .filter(|&n| n > 0)
        .ok_or("missing theorem inventory")?;
    if checks.is_empty() {
        return Err("no numerical checks".into());
    }
    let mut values = Vec::new();
    for (i, (want, expr)) in checks.iter().enumerate() {
        let row = lines.next().ok_or("missing Lean result")?;
        let fields: Vec<_> = row.split_whitespace().collect();
        if fields.len() != 4 || fields[0] != "probe" || fields[1] != i.to_string() {
            return Err(format!("wrong probe index or malformed response {row}"));
        }
        for token in [fields[2].strip_prefix('-').unwrap_or(fields[2]), fields[3]] {
            if token.is_empty() || !token.bytes().all(|b| b.is_ascii_digit()) {
                return Err(format!("expected integer fraction: {row}"));
            }
        }
        let num: f64 = fields[2].parse().map_err(|_| "invalid numerator")?;
        let den: f64 = fields[3].parse().map_err(|_| "invalid denominator")?;
        let got = num / den;
        if !want.is_finite()
            || !got.is_finite()
            || !den.is_finite()
            || den <= 0.
            || (got - want).abs() > 2e-13_f64.max(2e-12 * want.abs().max(got.abs()))
        {
            return Err(format!(
                "probe {i} failed: Rust {want}, Lean {got} for {expr}"
            ));
        }
        values.push(got);
    }
    if lines.next().is_some() {
        return Err("unexpected extra Lean output".into());
    }
    Ok((count, values))
}

fn private_text(file: PathBuf) -> Result<String, String> {
    if !cfg!(target_os = "macos") {
        return Err("Private report extraction requires macOS PDFKit".into());
    }
    let mut swift = Command::new("/usr/bin/swift");
    if let Some(root) = env::var_os("WORKFLOW_SCRATCH_DIR") {
        swift
            .arg("-module-cache-path")
            .arg(PathBuf::from(root).join("swift-modules"));
    }
    let (ok, text, err) = invoke(
        swift.arg(Path::new(HERE).join("src/pdf.swift")).arg(file),
        String::new(),
    )?;
    if ok && text.split('\x0c').count() == 17 {
        Ok(text)
    } else {
        Err(format!("PDFKit failed: {err}"))
    }
}

fn run() -> Result<(), String> {
    let mut args = env::args_os().skip(1);
    let mut tsv = false;
    let mut report = None;
    while let Some(arg) = args.next() {
        if arg == "--tsv" && !tsv {
            tsv = true
        } else if arg == "--report" && report.is_none() {
            report = Some(PathBuf::from(args.next().ok_or("missing PDF path")?))
        } else if arg == "--help" {
            println!("engine-check [--report FILE] [--tsv]");
            return Ok(());
        } else {
            return Err("usage: engine-check [--report FILE] [--tsv]".into());
        }
    }
    let lean = env::var_os("LEAN")
        .map(PathBuf::from)
        .or_else(|| {
            env::var_os("HOME")
                .map(|h| PathBuf::from(h).join(".elan/bin/lean"))
                .filter(|p| p.is_file())
        })
        .unwrap_or_else(|| "lean".into());
    let version = include_str!("../../../lean-toolchain")
        .trim()
        .split(":v")
        .last()
        .unwrap();
    let (ok, out, err) = invoke(
        Command::new(&lean).current_dir(HERE).arg("--version"),
        String::new(),
    )?;
    if !ok || !out.contains(&format!("version {version},")) {
        return Err(format!("expected Lean {version}, got {out}{err}"));
    }
    for control in [
        "axiom badAssumption : False",
        "@[simp] theorem invalidNative : (1:Nat)+1 = 2 := by native_decide",
    ] {
        let (ok, log, _) = elaborate(&lean, control, &[])?;
        if ok || !(log.contains("local axiom") || log.contains("unexpected axiom")) {
            return Err(format!("Lean negative control failed: {log}"));
        }
    }
    let raw = report.map(private_text).transpose()?;
    let mut groups = core_model::probes(raw.as_deref())?;
    groups.extend(learning::probes());
    profiles::check();
    groups.push(("Profiles", profiles::probes()));
    let setup = match &raw {
        Some(text) => spec::read(text)?,
        None => paths::demo(),
    };
    let rows = paths::sweep(&setup)?;
    groups.push(("Paths", paths::probes(&setup)?));
    let root = Path::new(HERE).parent().unwrap();
    let mut total = 0;
    let mut n = 0;
    let inventory = [
        ("Mechanics", 24, if raw.is_some() { 118 } else { 6 }),
        ("Valves", 12, 13),
        ("Cycle", 16, 26),
        ("Exchange", 5, 4),
        ("Fuel", 9, 11),
        ("Burn", 8, 5),
        ("Air", 8, 4),
        ("Flow", 5, 4),
        ("Compressor", 6, 4),
        ("Bridge", 5, 4),
        ("Profiles", 15, 8),
        ("Paths", 20, 32),
    ];
    if groups.len() != inventory.len() || rows.len() != 24 {
        return Err("incomplete module or hardware inventory".into());
    }
    for ((name, checks), (module, expected, probes)) in groups.into_iter().zip(inventory) {
        if name != module || checks.len() != probes {
            return Err(format!("expected {probes} probes for {module}"));
        }
        let dir = match name {
            "Profiles" | "Paths" => root.join("hardware"),
            "Mechanics" | "Valves" | "Exchange" | "Cycle" => root.to_path_buf(),
            _ => root.join("ml").join(name.to_ascii_lowercase()),
        };
        let source = fs::read_to_string(dir.join(format!("{name}.lean")))
            .map_err(|e| format!("{name}: {e}"))?;
        let (ok, log, err) = elaborate(&lean, &source, &checks)?;
        if !ok {
            return Err(format!("{name} Lean failed: {log}{err}"));
        }
        let (count, results) = verify(&log, &checks).map_err(|e| format!("{name}: {e}"))?;
        if count != expected {
            return Err(format!(
                "{name} expected {expected} public theorems, got {count}"
            ));
        }
        if tsv {
            for (i, ((want, expr), got)) in checks.iter().zip(results).enumerate() {
                println!("proof\t{name}\t{i}\t{want}\t{got}\t{count}\t{expr}");
            }
        } else {
            println!(
                "{name:12} {count:2} theorems  {:3} Rust/Lean comparisons",
                checks.len()
            );
        }
        total += count;
        n += checks.len();
    }
    if tsv {
        for (name, values) in rows {
            for (i, v) in values.iter().enumerate() {
                println!("sweep\t{name}\t{i}\t{v}");
            }
        }
    } else {
        println!(
            "Passed {total} public theorems, {n} Rust/Lean comparisons, {} hardware cases",
            rows.len()
        );
        println!("case                  rpm   overlap°  IVC ratio  trapped mg  work J");
        for (name, v) in rows {
            println!(
                "{name:21} {:4} {:9.1} {:10.3} {:11.2} {:7.2}",
                v[0], v[1], v[2], v[3], v[4]
            );
        }
    }
    Ok(())
}

fn main() {
    if let Err(e) = run() {
        eprintln!("FAIL  {e}");
        std::process::exit(1)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn refuse_corruption() {
        let reference = [(0.5, "one half".into())];
        let log = "checked 1\nprobe 0 1 2\n";
        assert!(verify(log, &reference).is_ok());
        for other in [
            "checked 1\n",
            "checked 0\nprobe 0 1 2",
            "checked 1\nprobe 0 1 3",
            "checked 1\nprobe 0 0.5 1",
            "checked 1\nprobe 0 5e-1 1",
            "checked 1\nprobe 1 1 2",
            "checked 1\nprobe 0 1 0",
            "checked 1\nprobe 0 NaN 2",
            "checked 1\nprobe 0 1 2\nprobe 0 1 2",
        ] {
            assert!(verify(other, &reference).is_err())
        }
        assert!(verify(log, &[(f64::NAN, "bad".into())]).is_err());
    }
}
