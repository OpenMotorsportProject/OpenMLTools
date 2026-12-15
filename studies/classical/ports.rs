// One scalar example per index.json entry.
use std::io::{self, BufRead};

fn vote(x: f64) -> f64 { if x > 0.0 { 1.0 } else { 0.0 } }
fn bell(x: f64) -> f64 { (-0.5*x*x).exp() }

fn evaluate(x: f64, y: f64, z: f64) -> [f64; 36] {
    let ax = f64::abs(x);
    let ay = f64::abs(y);
    let az = f64::abs(z);
    let wx = 1.0 / f64::max(1.0, ax);
    let wy = 1.0 / f64::max(1.0, ay);
    let wz = 1.0 / f64::max(1.0, az);
    let minimum = f64::min(x, f64::min(y, z));
    let maximum = f64::max(x, f64::max(y, z));
    let r = z - x*y;
    let qr = (z - x) / 2.0;
    let svd = 2.0*(x + y + z) / 15.0;
    let elastic_net = (f64::max(z - x - 1.0, 0.0) - f64::max(x - z - 1.0, 0.0)) / 3.0;
    let irls = (wx*x + wy*y + wz*z) / (wx + wy + wz);
    let quantile_regression = x + y + z - minimum - maximum;
    let rls = y + x*r / (0.85 + x*x);
    let lms = y + 0.2*x*r;
    let robust_regression = f64::min(1.0, f64::max(-1.0, r));

    let vx = vote(x);
    let vy = vote(y);
    let vz = vote(z);
    let plus = bell(x - 1.0);
    let minus = bell(x + 1.0);
    let bern_count = vx + vy + vz;
    let bernoulli_nb = (bern_count + 1.0) / 5.0;
    let multinomial_nb = (ax + 1.0) / (ax + ay + az + 3.0);
    let bayesian_regression = z*x*y / (1.0 + x*x);
    let gmm = (plus + minus) / (2.0*f64::sqrt(6.283185307179586));
    let em = plus / (plus + minus);
    let gaussian_process = y*bell(z - x) / 1.25;
    let kde = (bell(z - x) + bell(z - y)) / (2.0*f64::sqrt(6.283185307179586));

    let delta = 2.0*x - y - z;
    let cart = delta*delta / 6.0;
    let pruning_tree = vote(cart - 0.5);
    let bagging = (3.0*x + 4.0*y + 2.0*z) / 9.0;
    let random_forest = vote(bern_count - 1.0);
    let adaboost = 4.0*vx + 2.0*vy + 2.0*vz - 4.0;
    let gradient_boosting = x + 0.25*((y + z)/2.0 - x);
    let stacking = 0.25*x + 0.75*y;

    let pca = (3.0*x + 4.0*y) / 5.0;
    let whitening = pca / 2.0;
    let ica = x*x*x*y;
    let nmf = (ax + 2.0*ay) / 5.0;
    let sparse_coding = f64::max(0.0, x - 0.2) - f64::max(0.0, -x - 0.2);
    let kernel_pca = (plus - minus) / f64::sqrt(2.0*(1.0 - bell(2.0)));
    let manifold = f64::min(ax, ay + az);

    let cx = 1.0 - vote(x - 0.5);
    let cy = 1.0 - vote(y - 0.5);
    let cz = 1.0 - vote(z - 0.5);
    let lloyd = (cx*x + cy*y + cz*z) / f64::max(1.0, cx + cy + cz);
    let kmedoids = maximum - minimum;
    let hierarchical = f64::min(f64::abs(x - y), f64::abs(x - z));
    let dbscan = 3.0 - vote(f64::abs(x - y) - 1.0) - vote(f64::abs(x - z) - 1.0);
    let isolation_forest = f64::exp2(-6.0*(1.0 + ax) / 13.0);
    let one_class_svm = (plus + minus - 1.0 - bell(2.0)) / 2.0;
    let lof = (1.0 + ax)*(1.0/(1.0 + ay) + 1.0/(1.0 + az)) / 2.0;

    [
        qr, svd, elastic_net, irls,
        quantile_regression, rls, lms, robust_regression,
        bernoulli_nb, multinomial_nb, bayesian_regression, gmm,
        em, gaussian_process, kde, cart,
        pruning_tree, bagging, random_forest, adaboost,
        gradient_boosting, stacking, pca, whitening,
        ica, nmf, sparse_coding, kernel_pca,
        manifold, lloyd, kmedoids, hierarchical,
        dbscan, isolation_forest, one_class_svm, lof
    ]
}

fn main() {
    for line in io::stdin().lock().lines() {
        let fields: Vec<f64> = line.unwrap().split_whitespace()
            .map(|s| s.parse().expect("expected number")).collect();
        let [x, y, z]: [f64; 3] = fields.try_into().expect("expected triple");
        let values = evaluate(x, y, z);
        println!("{}", values.iter().map(f64::to_string).collect::<Vec<_>>().join(" "));
    }
}
