// Rust 2021, host program for run.py's bounded batches.
use std::io::{self, Read};
use std::str::SplitWhitespace;

type Point = [i64; 4];

fn point(tokens: &mut SplitWhitespace<'_>) -> Point {
    std::array::from_fn(|_| i64::from(tokens.next().unwrap().parse::<u8>().unwrap()))
}

fn distance(q: Point, sum: Point, count: i64) -> i64 {
    q.into_iter()
        .zip(sum)
        .map(|(x, s)| (count * x - s).pow(2))
        .sum()
}

fn fit(training: &[(Point, usize)]) -> impl Fn(Point) -> (usize, usize, usize) + '_ {
    let mut sums = [[0_i64; 4]; 3];
    let mut counts = [0_i64; 3];
    for &(p, label) in training {
        counts[label] += 1;
        for (s, feature) in sums[label].iter_mut().zip(p) {
            *s += feature;
        }
    }
    assert!(counts.iter().all(|&n| n > 0));

    move |q| {
        let center = (0..3)
            .min_by(|&a, &b| {
                let left = distance(q, sums[a], counts[a]) * counts[b].pow(2);
                let right = distance(q, sums[b], counts[b]) * counts[a].pow(2);
                left.cmp(&right)
            })
            .unwrap();

        let mut neighbors: Vec<_> = training
            .iter()
            .map(|&(p, y)| (distance(q, p, 1), y))
            .collect();
        neighbors.sort_by_key(|&(d, _)| d); // Stable on equal distances.
        let mut votes = [0_i32; 3];
        for &(_, y) in &neighbors[..3] {
            votes[y] += 1;
        }
        let winner = (0..3).min_by_key(|&c| -votes[c]).unwrap();
        (center, neighbors[0].1, winner)
    }
}

fn main() {
    let mut stream = String::new();
    io::stdin().read_to_string(&mut stream).unwrap();
    let mut tokens = stream.split_whitespace();
    while let Some(size) = tokens.next() {
        let n: usize = size.parse().unwrap();
        let tests: usize = tokens.next().unwrap().parse().unwrap();
        assert!((3..=150).contains(&n) && (1..=150).contains(&tests));
        let train: Vec<_> = (0..n)
            .map(|_| (point(&mut tokens), tokens.next().unwrap().parse().unwrap()))
            .collect();
        let predict = fit(&train);
        for _ in 0..tests {
            let (center, one, three) = predict(point(&mut tokens));
            println!("{center} {one} {three}");
        }
    }
}
