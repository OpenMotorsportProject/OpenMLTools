use std::io::{self, BufRead};

fn positive(v: f64) -> f64 { if v > 0.0 { 1.0 } else { 0.0 } }

fn evaluate(x: f64, y: f64, z: f64) -> [f64; 42] {
    let total = x + y + z;
    let dot = x - 2.0*y + z;
    let energy = x*x + y*y + z*z;
    let mean = total / 3.0;
    let variance = ((x-mean)*(x-mean) + (y-mean)*(y-mean) + (z-mean)*(z-mean)) / 3.0;
    let low = f64::min(x, f64::min(y, z));
    let high = f64::max(x, f64::max(y, z));
    let median = total - low - high;
    let minmax = if high > low { (z-low) / (high-low) } else { 0.0 };
    let standard = if variance > 0.0 { (z-mean) / f64::sqrt(variance) } else { 0.0 };
    let ema = ((x+y) / 2.0 + z) / 2.0;

    let mae = (f64::abs(x) + f64::abs(y) + f64::abs(z)) / 3.0;
    let rmse = f64::sqrt(energy / 3.0);
    let huber = if f64::abs(z) <= 1.0 { z*z / 2.0 } else { f64::abs(z) - 0.5 };
    let hinge = f64::max(0.0, 1.0-z);
    let relu = f64::max(0.0, z);
    let sigmoid = 1.0 / (1.0 + f64::exp(-z));
    let softmax = f64::exp(z-high) / (f64::exp(x-high) + f64::exp(y-high) + f64::exp(z-high));
    let cross_entropy = (high-z) + f64::ln(f64::exp(x-high) + f64::exp(y-high) + f64::exp(z-high));

    let ols = (z-x) / 2.0;
    let ridge = (z-x) / 3.0;
    let lasso = (f64::max(0.0, z-x-1.0) - f64::max(0.0, x-z-1.0)) / 2.0;
    let gradient_step = x - 0.125*(x*y-z)*y;
    let hinge_step = if x*y < 1.0 { x + 0.125*y } else { x };
    let perceptron = if x*y <= 0.0 { x+y } else { x };

    let logistic = 1.0 / (1.0 + f64::exp(-(x - 2.0*y + 1.0)));
    let centroid = if 3.0*x - 2.0*y + 1.0 > 0.0 { 1.0 } else { 0.0 };
    let rbf = f64::exp(-0.5*((x-y)*(x-y) + (y-z)*(y-z)));
    let knn = if f64::abs(x+2.0) <= f64::abs(x-1.0) { 0.0 } else { 1.0 };
    let naive_bayes = 1.0 / (1.0 + f64::exp(-(2.0*x + 2.0*y)));
    let kernel_svm = f64::exp(-0.5*(x-1.0)*(x-1.0)) - f64::exp(-0.5*(x+1.0)*(x+1.0));
    let pca = (x+y) / f64::sqrt(2.0);

    let stump = if x > 0.0 { 1.0 } else { 0.0 };
    let tree = if x > 0.0 { positive(y) } else { positive(z) };
    let forest = positive(stump + positive(y) + positive(z) - 1.0);
    let boost = positive(2.0*stump + positive(y) + positive(z) - 2.0);
    let kmeans = if x <= 0.0 { (-2.0+x) / 2.0 } else { -2.0 };

    let neuron = f64::max(0.0, x - 2.0*y + 1.0);
    let mlp = f64::max(0.0, x-y) + f64::max(0.0, y-x);
    let convolution = (x + 2.0*y + z) / 4.0;
    let rnn = f64::tanh(z + 0.5*f64::tanh(y + 0.5*f64::tanh(x)));
    let attention = (x*f64::exp(x-high) + y*f64::exp(y-high) + z*f64::exp(z-high)) / (f64::exp(x-high) + f64::exp(y-high) + f64::exp(z-high));

    [
        total, dot, energy, mean, variance, low,
        high, median, minmax, standard, ema, mae,
        rmse, huber, hinge, relu, sigmoid, softmax,
        cross_entropy, ols, ridge, lasso, gradient_step, hinge_step,
        perceptron, logistic, centroid, rbf, knn, naive_bayes,
        kernel_svm, pca, stump, tree, forest, boost,
        kmeans, neuron, mlp, convolution, rnn, attention
    ]
}

fn main() {
    for line in io::stdin().lock().lines() {
        let values: Vec<f64> = line.unwrap().split_whitespace()
            .map(|s| s.parse().unwrap()).collect();
        let [x, y, z] = values.try_into().expect("expected three inputs");
        for v in evaluate(x, y, z) { print!("{v} "); }
        println!();
    }
}
