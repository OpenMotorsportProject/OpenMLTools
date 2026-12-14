// Compile with --crate-type lib --cfg bare to use the kernel without std.
#![cfg_attr(bare, no_std)]

/// One event per channel. Caller supplies exponential, e.g. a target libm.
pub fn predict(
    w: &[f64; 32],
    q: usize,
    events: &[(usize, i32); 4],
    exp: impl Fn(f64) -> f64,
) -> f64 {
    let scores = events.map(|(k, _)| w[4 * q + k] / 2.0);
    let peak = scores.into_iter().fold(f64::NEG_INFINITY, f64::max);
    let weights = scores.map(|s| exp(s - peak));
    let total = weights.iter().sum::<f64>();
    let mut z = w[16 + q];
    for (a, &(_, v)) in weights.into_iter().zip(events) {
        z += a / total * f64::from(v);
    }
    let mut logit = z;
    for j in [20, 26] {
        logit += w[j + 5] * (w[j + q] + z * w[j + 4]).max(0.0);
    }
    logit
}

#[cfg(not(bare))]
fn main() -> Result<(), Box<dyn std::error::Error>> {
    use std::io::{self, BufRead};
    let mut lines = io::stdin().lock().lines();
    let weights = lines.next().ok_or("missing weights")??;
    let mut numbers = weights.split_whitespace();
    let mut w = [0.0; 32];
    for x in &mut w {
        *x = numbers.next().ok_or("missing weight")?.parse::<f64>()? / 1e6;
    }
    for line in lines {
        let line = line?;
        let mut row = line.split_whitespace();
        let q: usize = row.next().ok_or("missing query")?.parse()?;
        let mut events = [(0, 0); 4];
        let mut seen = [false; 4];
        for (k, v) in &mut events {
            *k = row.next().ok_or("missing key")?.parse()?;
            *v = row.next().ok_or("missing value")?.parse()?;
            if q >= 4 || *k >= 4 || seen[*k] || !matches!(*v, -1 | 1) {
                return Err("invalid event or query".into());
            }
            seen[*k] = true;
        }
        println!("{}", predict(&w, q, &events, f64::exp));
    }
    Ok(())
}
