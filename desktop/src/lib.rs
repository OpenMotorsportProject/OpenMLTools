//! Native calculations use the exact same Rust kernels as the language comparisons.
pub mod catalog;
pub mod lab;

#[allow(dead_code, clippy::all)]
mod scalar {
    include!("../../core/models.rs");
    pub(super) fn run(x: f64, y: f64, z: f64) -> [f64; 42] {
        evaluate(x, y, z)
    }
}
#[allow(dead_code, clippy::all)]
mod signal {
    include!("../../studies/signals/example.rs");
    pub(super) fn run(x: [f64; 4]) -> [f64; 33] {
        evaluate(x)
    }
}
#[allow(dead_code, clippy::all)]
mod classical {
    include!("../../studies/classical/ports.rs");
    pub(super) fn run(x: f64, y: f64, z: f64) -> [f64; 36] {
        evaluate(x, y, z)
    }
}
#[allow(dead_code, clippy::all)]
mod neural {
    include!("../../studies/neural/ports.rs");
    pub(super) fn run(x: f64, y: f64, z: f64) -> Vec<f64> {
        probes(x, y, z)
    }
    pub(super) fn infer(w: [f64; 3], q: f64, tokens: &[f64]) -> Vec<f64> {
        reader(w[0], w[1], w[2], q, tokens)
    }
}
#[allow(dead_code, clippy::all)]
mod edge {
    include!("../../studies/edge/kernels.rs");
    pub(super) fn run(x: [i32; 4]) -> [i32; 11] {
        evaluate(x)
    }
}
#[allow(dead_code, clippy::all)]
mod rl {
    include!("../../studies/rl/kernels.rs");
    pub(super) fn run(x: [i32; 4]) -> [i32; 6] {
        evaluate(x)
    }
}
