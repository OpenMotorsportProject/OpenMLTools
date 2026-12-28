//! Compile-time guides for the experimental controls and source selection.
use openmltools::catalog::{Group, Tool};
use std::collections::HashMap;

pub struct Guide {
    pub inputs: [&'static str; 4],
    pub output: &'static str,
    pub lines: [usize; 6],
}

impl Guide {
    pub fn first_axis(&self) -> usize {
        self.inputs.iter().position(|s| *s != "-").unwrap()
    }
}

pub fn load() -> HashMap<&'static str, Guide> {
    let mut guides = HashMap::new();
    for file in [
        include_str!("../guide/core.tsv"),
        include_str!("../guide/signals.tsv"),
        include_str!("../guide/classical.tsv"),
        include_str!("../guide/neural.tsv"),
        include_str!("../guide/edge.tsv"),
        include_str!("../guide/rl.tsv"),
    ] {
        for row in file.lines() {
            let fields: Vec<_> = row.split('\t').collect();
            assert_eq!(fields.len(), 9);
            let mut inputs = ["-"; 4];
            for (i, label) in fields[1].split('|').enumerate() {
                inputs[i] = label;
            }
            let guide = Guide {
                inputs,
                output: fields[2],
                lines: std::array::from_fn(|i| fields[i + 3].parse().unwrap()),
            };
            assert!(guides.insert(fields[0], guide).is_none());
        }
    }
    guides
}

pub const LANGS: [&str; 6] = ["Rust", "Python", "Fortran", "Lean", "C", "C++"];

// Only literals from this checkout can reach the source viewer.
pub fn listing(t: &Tool, lang: usize) -> (&'static str, &'static str) {
    macro_rules! file {
        ($dir:literal,$stem:literal,$suffix:literal) => {
            (
                concat!($dir, "/", $stem, $suffix),
                include_str!(concat!("../../", $dir, "/", $stem, $suffix)),
            )
        };
    }
    macro_rules! files {
        ($dir:literal,$stem:literal,$py:literal,$lean:literal) => {
            [
                file!($dir, $stem, ".rs"),
                file!($dir, $py, ".py"),
                file!($dir, $stem, ".f90"),
                file!($dir, $lean, ".lean"),
                file!($dir, $stem, ".c"),
                file!($dir, $stem, ".cpp"),
            ][lang]
        };
    }
    match t.group {
        Group::Core => files!("core", "models", "models", "Models"),
        Group::Signals => files!("studies/signals", "example", "checks", "Example"),
        Group::Classical => files!("studies/classical", "ports", "examples", "Ports"),
        Group::Neural if lang == 1 => match t.module.as_str() {
            "optimize.py" => file!("studies/neural", "optimize", ".py"),
            "layers.py" => file!("studies/neural", "layers", ".py"),
            "representation.py" => file!("studies/neural", "representation", ".py"),
            "attention.py" => file!("studies/neural", "attention", ".py"),
            _ => unreachable!("unknown neural probe"),
        },
        Group::Neural => files!("studies/neural", "ports", "ports", "Ports"),
        Group::Rl => files!("studies/rl", "kernels", "kernels", "Kernels"),
        Group::Edge => files!("studies/edge", "kernels", "run", "Kernels"),
    }
}

// These example files use one-line signatures. Show the enclosing declaration
// alongside the line number, including when the expression lives in a helper.
pub fn function_name(source: &str, lang: usize, line: usize) -> &str {
    source
        .lines()
        .take(line)
        .filter_map(|s| {
            let signature = match lang {
                0 => s
                    .strip_prefix("fn ")
                    .or_else(|| s.strip_prefix("pub fn "))?,
                1 | 3 => s.strip_prefix("def ")?,
                2 => {
                    let trimmed = s.trim_start();
                    trimmed
                        .strip_prefix("pure function ")
                        .or_else(|| trimmed.strip_prefix("pure subroutine "))
                        .or_else(|| trimmed.strip_prefix("function "))
                        .or_else(|| trimmed.strip_prefix("subroutine "))?
                }
                4 | 5 if !s.starts_with(char::is_whitespace) && s.contains('{') => {
                    return s.split_once('(')?.0.split_whitespace().last();
                }
                _ => return None,
            };
            signature.split(['(', ' ']).next()
        })
        .last()
        .unwrap_or("")
}

pub fn python_module(tool: &Tool) -> Option<&'static str> {
    macro_rules! study {
        ($dir:literal, $file:literal) => {
            Some(include_str!(concat!("../../studies/", $dir, "/", $file)))
        };
    }
    match tool.module.as_str() {
        "stream.py" => study!("signals", "stream.py"),
        "evaluation.py" => study!("signals", "evaluation.py"),
        "temporal.py" => study!("signals", "temporal.py"),
        "linear.py" => study!("classical", "linear.py"),
        "geometry.py" => study!("classical", "geometry.py"),
        "probability.py" => study!("classical", "probability.py"),
        "tree.py" => study!("classical", "tree.py"),
        "clusters.py" => study!("classical", "clusters.py"),
        "compression.py" => study!("edge", "compression.py"),
        "agents.py" => study!("rl", "agents.py"),
        "decisions.py" => study!("edge", "decisions.py"),
        _ => None,
    }
}

#[test]
fn labels_and_formula_locations_cover_the_catalog() {
    let guides = load();
    let tools = openmltools::catalog::tools();
    assert_eq!(guides.len(), tools.len());
    for tool in tools {
        let g = &guides[tool.id.as_str()];
        let (lo, hi, dim) = tool.limits();
        assert!(g.first_axis() < dim && !g.output.is_empty());
        for (i, label) in g.inputs.iter().enumerate().take(dim) {
            assert!(!label.is_empty());
            if *label == "-" {
                // A hidden control must not influence any output.
                for mut input in [tool.defaults(), [hi; 4], [lo; 4], [0; 4], [1, 0, 1, 0]] {
                    let original = tool.values(input);
                    for value in [lo, 0, hi] {
                        input[i] = value;
                        assert_eq!(tool.values(input), original, "{} input {i}", tool.id);
                    }
                }
            }
        }
        for (lang, line) in g.lines.iter().enumerate() {
            let (path, source) = listing(&tool, lang);
            assert!(
                !function_name(source, lang, *line).is_empty(),
                "{} {path} line {line}",
                tool.id
            );
            if lang == 1 && !path.ends_with(&tool.module) {
                assert!(python_module(&tool).is_some(), "{}", tool.module);
            }
            let text = source.lines().nth(line - 1).unwrap_or("").trim();
            assert!(
                text.chars().any(char::is_alphanumeric),
                "{} {path} line {line}",
                tool.id
            );
        }
    }
}
