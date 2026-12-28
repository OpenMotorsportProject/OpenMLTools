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

fn evaluate([a, b, c, d]: [i32; 4]) -> [i32; 6] {
    let ratio = a.abs();
    let clipped = ratio.clamp(8, 12);
    [
        a + c + b,
        c + b.max(d),
        (ratio * b).min(clipped * b),
        d * (c + b - a),
        c + b.min(d) - a,
        c + b.min(d),
    ]
}
