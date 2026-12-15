// Rust 2021. The only accepted readings are integers in [0, 7].
use std::io::{self, BufRead};

fn median(mut v: [f64; 4]) -> f64 {
    v.sort_by(f64::total_cmp);
    (v[1] + v[2]) / 2.0
}

fn compensated([a, b, c, d]: [f64; 4]) -> f64 {
    let (mut sum, mut correction): (f64, f64) = (0.0, 0.0);
    for v in [1e18, a, b, c, d, -1e18] {
        let next = sum + v;
        correction += if sum.abs() >= v.abs() {
            (sum - next) + v
        } else {
            (v - next) + sum
        };
        sum = next;
    }
    sum + correction
}

fn warp(x: [f64; 4]) -> f64 {
    let mut costs = [f64::INFINITY; 4];
    costs[0] = 0.0;
    for &v in &x[..3] {
        let mut next = [f64::INFINITY; 4];
        for j in 1..4 {
            next[j] = (v - x[j]).abs() + next[j - 1].min(costs[j]).min(costs[j - 1]);
        }
        costs = next;
    }
    costs[3]
}

fn indicator(v: bool) -> f64 {
    if v {
        1.0
    } else {
        0.0
    }
}

fn evaluate(x: [f64; 4]) -> [f64; 33] {
    let [a, b, c, d] = x;
    let (mut mean, mut m2, mut cov) = (0.0, 0.0, 0.0);
    let mut bins = [0.0; 8];
    let mut counts = [[0.0_f64; 3]; 2];
    let mut hot = [0.0; 8];
    hot[a as usize] = 1.0;
    let (mut correct, mut high) = (0.0, 0.5);
    let mut residuals = [0.0; 2];
    for (i, &v) in x.iter().enumerate() {
        let delta = v - mean;
        mean += delta / (i + 1) as f64;
        m2 += delta * (v - mean);
        cov += delta * i as f64 / 2.0;
        bins[v as usize] += 1.0;
        counts[0][v as usize % 3] += 1.0;
        counts[1][v as usize / 3] += 1.0;
        let on = v >= 4.0;
        correct += indicator(on as usize == i % 2);
        residuals[on as usize] += v / 7.0 - (i % 2) as f64;
        let prior = 0.25 + high / 2.0;
        let yes = prior * if on { 3.0 } else { 1.0 };
        let no = (1.0 - prior) * if on { 1.0 } else { 3.0 };
        high = yes / (yes + no);
    }
    let sketch = counts[0][a as usize % 3].min(counts[1][a as usize / 3]);
    let center = median(x);
    let mad = median(x.map(|v| (v - center).abs()));
    let range = b.max(c).max(d) - b.min(c).min(d);
    let (lo, hi) = (a.min(b).min(c), a.max(b).max(c));
    let scaled = if hi > lo {
        (d - lo) / (hi - lo)
    } else {
        d / 7.0
    };

    let inner = (2.0 * b - c - d).abs() + (2.0 * c - b - d).abs() + (2.0 * d - b - c).abs();
    let total = a + b + c + d;
    let extreme = [b, c, d]
        .iter()
        .filter(|&&v| (2.0 * (a + v) - total).abs() >= (a + b - c - d).abs())
        .count();
    let (mut ap, mut auc) = (0.0, 0.0);
    for pos in [b, d] {
        let selected = x.iter().filter(|&&v| v >= pos).count();
        ap += (indicator(b >= pos) + indicator(d >= pos)) / selected as f64;
        for neg in [a, c] {
            auc += indicator(pos > neg) + 0.5 * indicator(pos == neg);
        }
    }
    let (mx, my) = ((a + b + c) / 3.0, (b + c + d) / 3.0);
    let (mut xx, mut xy, mut innov) = (0.0, 0.0, 0.0);
    let (mut state, mut p, mut mass, mut weighted) = (a, 1.0, 0.0, 0.0);
    let (mut best, mut split, mut left) = (-1.0, 0.0, 0.0);
    for (i, pair) in x.windows(2).enumerate() {
        let (v, y) = (pair[0], pair[1]);
        xx += (v - mx).powi(2);
        xy += (v - mx) * (y - my);
        innov = y - v - innov / 2.0;
        let gain = (p + 1.0) / (p + 2.0);
        state += gain * (y - state);
        p = gain;
        let w = 1.0 / (1.0 + (v - d).powi(2));
        weighted += v * w;
        mass += w;
        left += v;
        let k = i as f64 + 1.0;
        let score = (4.0 * left - k * total).powi(2) / (k * (4.0 - k));
        if score > best {
            best = score;
            split = k;
        }
    }
    let (mut level, mut trend) = ((a + b) / 2.0, 0.0);
    let mut season = [a - level, b - level];
    for (offset, &v) in season.iter_mut().zip(&x[2..]) {
        let prev = level;
        level = (v - *offset + prev + trend) / 2.0;
        trend = (level - prev + trend) / 2.0;
        *offset = (v - level + *offset) / 2.0;
    }
    [
        m2 / 4.0,
        compensated(x),
        mad,
        range,
        cov / 4.0,
        bins[a as usize],
        sketch,
        bins[7],
        hot[b as usize],
        scaled,
        b + 2.0 * c,
        c - b,
        (a - c).powi(2) + (d - b).powi(2),
        (a + b - c - d) / 2.0,
        (c - d) / 2.0_f64.sqrt(),
        (c + d) / 2.0,
        if inner < 2.0 * (b + c + d) { my } else { 0.0 },
        ((c - b).abs() + (d - c).abs()) / 2.0,
        (a - b).powi(2) / 8.0,
        extreme as f64 / 3.0,
        correct,
        ap / 2.0,
        auc / 4.0,
        (residuals[0].abs() + residuals[1].abs()) / 4.0,
        d + (a + b + c - lo - hi),
        if xx > 0.0 {
            my + xy / xx * (d - mx)
        } else {
            my
        },
        d + innov / 2.0,
        level + trend + season[0],
        state,
        weighted / mass,
        high,
        split,
        warp(x),
    ]
}

fn main() {
    for line in io::stdin().lock().lines() {
        let values: Vec<u8> = line
            .unwrap()
            .split_whitespace()
            .map(|s| s.parse().expect("integer reading"))
            .collect();
        let x: [u8; 4] = values.try_into().expect("four readings");
        assert!(x.iter().all(|&v| v < 8));
        let results = evaluate(x.map(f64::from));
        println!("{}", results.map(|v| v.to_string()).join(" "));
    }
}
