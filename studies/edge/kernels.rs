use std::io::{self, BufRead};

fn main() {
    for line in io::stdin().lock().lines() {
        let x: [i32; 4] = line
            .unwrap()
            .split_whitespace()
            .map(|s| i32::from(s.parse::<i8>().unwrap()))
            .collect::<Vec<_>>()
            .try_into()
            .unwrap();
        let scores = evaluate(x);
        println!(
            "{}",
            scores
                .iter()
                .map(i32::to_string)
                .collect::<Vec<_>>()
                .join(" ")
        );
    }
}

fn evaluate([a, b, c, d]: [i32; 4]) -> [i32; 11] {
    let x = [a, b, c, d];
    let weights = [65, 27, 127, 75];
    let fixed = (a * b).signum() * (((a * b).abs() + 8) / 16);
    let peak = x.iter().map(|v| v.abs()).max().unwrap();
    let dot = |idx: &[usize]| idx.iter().fold(0, |sum, &i| sum + x[i] * weights[i]);
    let full = dot(&[0, 1, 2, 3]) - 161;
    let cut = (0..4)
        .filter(|&i| weights[i] >= 32)
        .map(|i| x[i] * weights[i])
        .sum::<i32>()
        - 161;
    let sparse = dot(&[0, 2, 3]) - 161;
    let tiles = [0, 1, 2, 3].chunks(3).map(dot).sum::<i32>() - 161;
    let lanes: [i32; 4] = std::array::from_fn(|i| x[i] * weights[i]);
    let target = c + b.max(d);
    [
        fixed,
        full,
        peak,
        cut,
        sparse,
        tiles,
        lanes.iter().sum::<i32>() - 161,
        a + b,
        a + target,
        target,
        if a >= 0 { 4 * b } else { 0 },
    ]
}
