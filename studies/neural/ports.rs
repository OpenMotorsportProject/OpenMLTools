use std::io::{self, BufRead};
use std::ops::Mul;

#[derive(Clone, Copy)]
struct Dual(f64, f64);
impl Mul for Dual {
    type Output = Self;
    fn mul(self, rhs: Self) -> Self {
        Self(self.0 * rhs.0, self.1 * rhs.0 + self.0 * rhs.1)
    }
}

fn sigmoid(x: f64) -> f64 {
    1.0 / (1.0 + (-x).exp())
}

fn context(q: f64, cache: &[(f64, f64)]) -> f64 {
    let mut total = 0.0;
    let mut output = 0.0;
    for &(k, v) in cache {
        let a = (k * q).exp();
        output += a * v;
        total += a;
    }
    output / total
}

fn probes(x: f64, y: f64, z: f64) -> Vec<f64> {
    let mut momentum = z;
    let mut ada = z;
    let mut rms = z;
    let mut adam = z;
    let mut schedule = z;
    let mut clipped = z;
    let (mut velocity, mut acc, mut avg, mut first, mut second) = (0., 0., 0., 0., 0.);
    for (t, g) in (1..=2).zip([x, y]) {
        velocity = 0.9 * velocity + g;
        acc += g * g;
        avg = 0.9 * avg + 0.1 * g * g;
        first = 0.9 * first + 0.1 * g;
        second = 0.99 * second + 0.01 * g * g;
        momentum -= 0.1 * velocity;
        ada -= 0.1 * g / (acc.sqrt() + 1e-8);
        rms -= 0.1 * g / (avg.sqrt() + 1e-8);
        let corrected = first / (1. - 0.9_f64.powi(t));
        let variance = second / (1. - 0.99_f64.powi(t));
        adam -= 0.1 * corrected / (variance.sqrt() + 1e-8);
        schedule -= 0.1 * g / f64::from(t);
        clipped -= 0.1 * g.clamp(-1., 1.);
    }
    let loss = |w: f64| (w*x-y).powi(2) / 2.;
    let d = 1. / 1024.;
    let derivative = (loss(z+d)-loss(z-d)) / (2.*d);
    let mut error = Dual(z, 1.) * Dual(x, 0.);
    error.0 -= y;

    let h = (x*z).tanh();
    let mean = (x+y+z)/3.;
    let var = [x,y,z].iter().map(|v| (v-mean).powi(2)).sum::<f64>() / 3.;
    let gate = sigmoid(x+y);
    let gru = gate*y + (1.-gate)*(x+sigmoid(x-y)*y).tanh();
    let cell = sigmoid(y)*z + sigmoid(x)*(x-y).tanh();
    let encoded = (x+y)/2.;
    let feature = (x*y).tanh();

    let full = [(x,x), (y+1_f64.sin(),y), (z+2_f64.sin(),z)];
    let mut cache = full[..2].to_vec();
    let prefix = context(y, &cache);
    cache.push(full[2]);
    vec![
        (x+y)/2., momentum, ada, rms, adam, schedule, clipped, derivative, (error*error).1/2.,
        z-0.1*(h-y)*(1.-h*h)*x, (z-mean)/(var+1e-5).sqrt(), if y>0. {2.*x} else {0.},
        x+(y*x+z).tanh(), x-y, 2.*y+z, z-0.5*y+0.25*x, gru, gate*cell.tanh(),
        ((x-encoded).powi(2)+(y-encoded).powi(2))/2., (y+(x+z)/2.).tanh(),
        (x*(z-y)).exp().ln_1p(), ((x+z)/2.-y).powi(2), 0.9*x+0.1*y,
        z-0.1*(z*feature-x)*feature, (z*(x+y)-x).powi(2),
        context(z,&full), context(-z,&full), full[2].0, prefix, context(z,&cache),
        (x+y)/2., z/2., x+z*feature, 2.*(sigmoid(x/2.)-sigmoid(y/2.))
    ]
}

fn reader(gp: f64, gn: f64, bias: f64, q: f64, events: &[f64]) -> Vec<f64> {
    let head = |gain: f64, sign: f64| {
        let mut total = 3_f64.exp();
        let mut sum = 0.;
        for &event in events {
            if event == 0. { continue; }
            let w = if event.abs() == q { gain.exp() } else { 1. };
            total += w;
            if event*sign > 0. { sum += w; }
        }
        sum / total
    };
    let s = 10. * (head(gp, 1.) - head(gn, -1.));
    let label = if s == 0. || s.abs() <= bias { 0. } else { s.signum() };
    vec![-s, bias, s, label]
}

fn main() {
    for line in io::stdin().lock().lines() {
        let row: Vec<f64> = line.unwrap().split_whitespace()
            .map(|s| s.parse().unwrap()).collect();
        let output = match row[..] {
            [0., x, y, z] => probes(x, y, z),
            [1., p, n, b, q, ..] if row.len() == 9 => reader(p/1e6, n/1e6, b/1e6, q, &row[5..]),
            _ => panic!("invalid fixture"),
        };
        for value in output { print!("{value:.17e} "); }
        println!();
    }
}
