//! Deterministic live experiments. Every edit replays the same observations.
use serde_json::Value;
pub const SAMPLES: usize = 241;
pub const FILTERS: [&str; 3] = ["Kalman filter", "Exponential smoothing", "Moving average"];

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Filter {
    pub method: usize,
    pub process: f64,
    pub sensor: f64,
    pub gain: f64,
    pub window: usize,
}
impl Default for Filter {
    fn default() -> Self {
        Self {
            method: 0,
            process: 0.12,
            sensor: 1.0,
            gain: 0.26,
            window: 8,
        }
    }
}
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Scenario {
    pub profile: usize,
    pub noise: f64,
    pub impulse: f64,
}
impl Default for Scenario {
    fn default() -> Self {
        Self {
            profile: 0,
            noise: 0.72,
            impulse: 1.0,
        }
    }
}

pub struct Trace {
    pub truth: Vec<f64>,
    pub observed: Vec<f64>,
    pub estimate: Vec<f64>,
    pub baseline: Vec<f64>,
}

fn estimate(f: Filter, samples: &[f64]) -> Vec<f64> {
    let (mut mean, mut variance) = (samples[0], 1.);
    let mut out = Vec::with_capacity(samples.len());
    for (i, &value) in samples.iter().enumerate() {
        if f.method == 2 {
            let slice = &samples[(i + 1).saturating_sub(f.window.max(1))..=i];
            mean = slice.iter().sum::<f64>() / slice.len() as f64;
        } else {
            let gain = if f.method == 0 {
                variance += f.process;
                let k = variance / (variance + f.sensor);
                variance *= 1. - k;
                k
            } else {
                f.gain
            };
            mean += gain * (value - mean);
        }
        out.push(mean);
    }
    out
}

pub fn trace(s: Scenario, current: Filter, baseline: Filter) -> Trace {
    let mut truth = Vec::new();
    let mut observed = Vec::new();
    let mut seed = 4567_u32;
    let mut random = || {
        seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
        seed as f64 / u32::MAX as f64 - 0.5
    };
    for i in 0..SAMPLES {
        let t = i as f64 / 20.;
        let clean = match s.profile {
            1 => {
                if (2.0..5.0).contains(&t) {
                    8.
                } else if (7.5..10.5).contains(&t) {
                    2.
                } else {
                    4.
                }
            }
            2 => 5. + (0.45 * t * t).sin() * 2.8,
            _ => 5. + (t * 1.45).sin() * 2.2 + (t * 3.1).cos() * 0.56 + 0.65 * (t * 0.68).sin(),
        };
        let disturbance = match i {
            96 | 97 => s.impulse * 3.5,
            159 => -s.impulse * 3.,
            _ => 0.,
        };
        observed.push(
            clean
                + (random() + random() + random() + random()) * s.noise * 3_f64.sqrt()
                + disturbance,
        );
        truth.push(clean);
    }
    Trace {
        truth,
        estimate: estimate(current, &observed),
        baseline: estimate(baseline, &observed),
        observed,
    }
}

pub fn rmse(a: &[f64], b: &[f64]) -> f64 {
    (a.iter().zip(b).map(|(x, y)| (x - y).powi(2)).sum::<f64>() / a.len() as f64).sqrt()
}

pub struct Trial {
    pub pattern: String,
    pub query: i32,
    pub events: Vec<f64>,
    pub label: i32,
}

pub struct Reader {
    pub trials: Vec<Trial>,
    pub fitted: [f64; 3],
    pub weights: [f64; 3],
    pub index: usize,
    pub errors: usize,
    pub loss: f64,
    pub trained_loss: f64,
}
impl Default for Reader {
    fn default() -> Self {
        let results: Value =
            serde_json::from_str(include_str!("../../studies/neural/results.json")).unwrap();
        let weights = std::array::from_fn(|i| {
            results["reader"]["trials"]["7"]["weights_millionths"][i]
                .as_f64()
                .unwrap()
                / 1e6
        });
        let trials = include_str!("../../studies/neural/predictions.csv")
            .lines()
            .skip(1)
            .filter(|l| l.starts_with("7,"))
            .map(|l| {
                let f: Vec<_> = l.split(',').collect();
                Trial {
                    pattern: f[3].into(),
                    query: f[4].parse().unwrap(),
                    events: f[5]
                        .split_whitespace()
                        .map(|v| v.parse().unwrap())
                        .collect(),
                    label: f[6].parse().unwrap(),
                }
            })
            .collect();
        let mut reader = Self {
            trials,
            fitted: weights,
            weights,
            index: 0,
            errors: 0,
            loss: 0.,
            trained_loss: 0.,
        };
        reader.select("missing");
        reader.update();
        reader.trained_loss = reader.loss;
        reader
    }
}
impl Reader {
    pub fn trial_loss(weights: [f64; 3], t: &Trial) -> f64 {
        let out = super::neural::infer(weights, t.query as f64, &t.events);
        Self::loss_for(&out, t.label)
    }
    fn loss_for(out: &[f64], label: i32) -> f64 {
        let k = out[..3].iter().map(|n| n.exp()).sum::<f64>();
        k.ln() - out[(label + 1) as usize]
    }
    pub fn update(&mut self) {
        self.loss = 0.;
        self.errors = 0;
        for trial in &self.trials {
            let out = super::neural::infer(self.weights, trial.query as f64, &trial.events);
            self.loss += Self::loss_for(&out, trial.label);
            self.errors += usize::from(out[3] as i32 != trial.label);
        }
        self.loss /= self.trials.len() as f64;
    }
    pub fn predict(&self) -> Vec<f64> {
        let t = &self.trials[self.index];
        super::neural::infer(self.weights, t.query as f64, &t.events)
    }
    pub fn select(&mut self, pattern: &str) {
        if let Some(i) = self.trials.iter().position(|t| {
            let hits = t
                .events
                .iter()
                .filter(|n| n.abs() == t.query as f64)
                .count();
            t.pattern == pattern && hits == if pattern == "missing" { 0 } else { 2 }
        }) {
            self.index = i;
        }
    }
}

pub fn margin(input: [i32; 4]) -> (f64, i32) {
    let q = input.map(|v| v.clamp(-128, 127));
    let [a, b, c, d] = q.map(f64::from);
    let real = 6.575 * a + 2.7 * b + 12.8 * c + 7.55 * d - 52073. / 3200.;
    (real, super::edge::run(q)[1])
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn replay_and_reset() {
        let s = Scenario::default();
        let f = Filter::default();
        let t = trace(s, f, f);
        let changed = trace(s, Filter { method: 1, ..f }, f);
        assert_eq!(t.observed, changed.observed);
        assert_eq!(t.estimate, changed.baseline);
        assert_ne!(t.estimate, changed.estimate);
        assert_eq!(t.estimate, trace(s, f, f).estimate);
        assert!(rmse(&t.truth, &t.estimate) < rmse(&t.truth, &t.observed));
    }
    #[test]
    fn trained_reader_and_ablation() {
        let mut r = Reader::default();
        assert_eq!(r.trials.len(), 1920);
        let first = &r.trials[r.index];
        assert_eq!(first.label, 0);
        assert!(first.events.iter().all(|n| n.abs() != first.query as f64));
        for (pattern, conflicting) in [("repeat", false), ("conflict", true)] {
            r.select(pattern);
            let t = &r.trials[r.index];
            let hits: Vec<_> = t
                .events
                .iter()
                .filter(|n| n.abs() == t.query as f64)
                .collect();
            assert_eq!(hits.len(), 2);
            assert_eq!(hits[0] != hits[1], conflicting);
            assert_eq!(t.label == 0, conflicting);
        }
        assert_eq!(r.errors, 0);
        assert!((0.0339..0.0346).contains(&r.loss));
        r.weights = [0., 0., 10.];
        r.update();
        assert!(r.errors > 500 && r.loss > r.trained_loss);
        r.weights = r.fitted;
        r.update();
        assert_eq!(r.loss, r.trained_loss);
    }
    #[test]
    fn boundary_slice() {
        let mut changes = Vec::new();
        let mut checksum = 2166136261u32;
        for z in -128..=127 {
            for w in -128..=127 {
                let (real, score) = margin([0, 0, z, w]);
                if (real > 0.) != (score > 0) {
                    changes.push((z, w));
                }
                checksum = (checksum ^ score as u32).wrapping_mul(16777619);
            }
        }
        assert_eq!(changes.len(), 12);
        assert_eq!(changes[0], (-69, 119));
        assert_eq!(checksum, 0xa9ad5fc5);
    }
}
