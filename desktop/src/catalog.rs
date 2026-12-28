//! The catalog and port metadata are trusted, compile-time repository inputs.
use serde_json::Value;

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Group {
    Core,
    Signals,
    Classical,
    Neural,
    Edge,
    Rl,
}

#[derive(Debug)]
pub struct Tool {
    pub id: String,
    pub module: String,
    pub name: String,
    pub family: String,
    pub operation: String,
    pub test: String,
    pub reference: String,
    pub group: Group,
    index: usize,
    width: usize,
}

impl Tool {
    pub fn limits(&self) -> (i32, i32, usize) {
        match self.group {
            Group::Signals => (0, 7, 4),
            Group::Rl | Group::Edge => (-128, 127, 4),
            Group::Core => (-8, 8, 3),
            _ => (-2, 2, 3),
        }
    }

    pub fn defaults(&self) -> [i32; 4] {
        match self.group {
            Group::Signals => [1, 5, 3, 6],
            Group::Rl => [14, 3, -1, 2],
            Group::Edge => [0, 0, -69, 119],
            _ => [-1, 2, 1, 0],
        }
    }

    pub fn values(&self, input: [i32; 4]) -> Vec<f64> {
        let (lo, hi, _) = self.limits();
        let v = input.map(|n| n.clamp(lo, hi));
        let [x, y, z, _] = v.map(f64::from);
        let span = self.index..self.index + self.width;
        match self.group {
            Group::Core => super::scalar::run(x, y, z)[span].to_vec(),
            Group::Signals => super::signal::run(v.map(f64::from))[span].to_vec(),
            Group::Classical => super::classical::run(x, y, z)[span].to_vec(),
            Group::Neural => super::neural::run(x, y, z)[span].to_vec(),
            Group::Rl => vec![f64::from(super::rl::run(v)[self.index])],
            Group::Edge => super::edge::run(v)[span]
                .iter()
                .copied()
                .map(f64::from)
                .collect(),
        }
    }

    pub fn sweep(&self, mut input: [i32; 4], axis: usize) -> Vec<f64> {
        let (lo, hi, dim) = self.limits();
        (lo..=hi)
            .map(|n| {
                input[axis.min(dim - 1)] = n;
                self.values(input)[0]
            })
            .collect()
    }
}

const CORE: &[(&str, &str, &str)] = &[
    ("total", "Sum", "x + y + z"),
    ("dot", "Dot product", "Dot with (1, −2, 1)"),
    ("energy", "Signal energy", "Sum of three squared readings"),
    ("mean", "Arithmetic mean", "Average of x, y and z"),
    ("variance", "Population variance", "Mean squared deviation"),
    ("low", "Minimum", "Smallest input"),
    ("high", "Maximum", "Largest input"),
    ("median", "Median", "Middle order statistic"),
    ("minmax", "Min–max scaling", "Locate z in the input range"),
    ("standard", "Standard score", "Center and standardize z"),
    (
        "ema",
        "Exponential smoothing",
        "Smooth three samples with gain 0.5",
    ),
    ("mae", "Mean absolute error", "Average absolute residual"),
    (
        "rmse",
        "Root mean square error",
        "Square root of mean energy",
    ),
    ("huber", "Huber loss", "Unit threshold on z"),
    ("hinge", "Hinge loss", "Positive label with margin z"),
    ("relu", "ReLU", "Positive part of z"),
    ("sigmoid", "Sigmoid", "Logistic curve at z"),
    ("softmax", "Softmax", "Probability of the third logit"),
    (
        "cross_entropy",
        "Cross-entropy",
        "Negative log probability of z",
    ),
    ("ols", "Least squares", "Fitted slope on locations −1, 0, 1"),
    ("ridge", "Ridge slope", "Unit ridge penalty"),
    ("lasso", "Lasso slope", "Unit soft threshold"),
    (
        "gradient_step",
        "Gradient descent",
        "One squared-error update of x",
    ),
    (
        "hinge_step",
        "Hinge update",
        "One update when x times y is below one",
    ),
    (
        "perceptron",
        "Perceptron",
        "Update x for a nonpositive signed margin",
    ),
    ("logistic", "Logistic score", "Sigmoid of x − 2y + 1"),
    (
        "centroid",
        "Nearest centroid",
        "Positive class if 3x − 2y + 1 exceeds zero",
    ),
    (
        "rbf",
        "Radial basis kernel",
        "Similarity of (x, y) and (y, z)",
    ),
    (
        "knn",
        "Nearest neighbor",
        "Class of nearest point in {−2, 1}",
    ),
    (
        "naive_bayes",
        "Naive Bayes",
        "Posterior from two signed features",
    ),
    (
        "kernel_svm",
        "Kernel SVM",
        "Difference of two radial basis scores",
    ),
    (
        "pca",
        "PCA projection",
        "Project onto the diagonal unit vector",
    ),
    ("stump", "Decision stump", "Split x at zero"),
    ("tree", "Decision tree", "Use x to choose a split on y or z"),
    (
        "forest",
        "Majority vote",
        "Vote of three zero-threshold stumps",
    ),
    ("boost", "Weighted vote", "Give x twice the voting weight"),
    (
        "kmeans",
        "Online k-means",
        "Update the left center when x is assigned to it",
    ),
    ("neuron", "Rectified neuron", "Positive part of x − 2y + 1"),
    (
        "mlp",
        "Two-unit MLP",
        "Sum of opposite rectified differences",
    ),
    ("convolution", "Convolution", "Apply weights (1, 2, 1) / 4"),
    (
        "rnn",
        "Recurrent state",
        "Three tanh steps with feedback 0.5",
    ),
    (
        "attention",
        "Scalar attention",
        "Softmax-weighted mean of the inputs",
    ),
];

pub fn tools() -> Vec<Tool> {
    let mut tools: Vec<_> = CORE
        .iter()
        .enumerate()
        .map(|(index, &(key, name, formula))| Tool {
            id: format!("core_{key}"),
            module: "models.py".into(),
            name: name.into(),
            family: "Foundations".into(),
            group: Group::Core,
            operation: formula.into(),
            index,
            width: 1,
            test: "Compare with the independent Python oracle on 743 triples.".into(),
            reference: "core/README.md".into(),
        })
        .collect();
    let families: Vec<[String; 3]> =
        serde_json::from_str(include_str!("../../studies/catalog.json")).unwrap();
    for (tag, group, src, outputs) in [
        (
            "signals",
            Group::Signals,
            include_str!("../../studies/signals/index.json"),
            33,
        ),
        (
            "classical",
            Group::Classical,
            include_str!("../../studies/classical/index.json"),
            36,
        ),
        (
            "neural",
            Group::Neural,
            include_str!("../../studies/neural/index.json"),
            34,
        ),
        (
            "edge",
            Group::Edge,
            include_str!("../../studies/edge/index.json"),
            11,
        ),
        (
            "rl",
            Group::Rl,
            include_str!("../../studies/rl/index.json"),
            6,
        ),
    ] {
        let entries: Value = serde_json::from_str(src).unwrap();
        let mut index = 0;
        for [_, family, ids] in families.iter().filter(|row| row[0] == tag) {
            for key in ids.split_whitespace() {
                let width = if matches!(key, "depthwise_conv" | "multihead" | "patching") {
                    2
                } else {
                    1
                };
                let field = |name: &str| entries[key][name].as_str().unwrap().to_owned();
                tools.push(Tool {
                    id: key.into(),
                    module: field("source"),
                    name: field("name"),
                    operation: field("ports"),
                    test: field("test"),
                    reference: field("reference"),
                    family: family.clone(),
                    group,
                    index,
                    width,
                });
                index += width;
            }
        }
        assert_eq!(index, outputs, "catalog layout differs from Rust outputs");
    }
    tools
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn all_bounds_are_finite_and_sweeps_include_the_point() {
        let list = tools();
        assert_eq!(list.len(), 159);
        for tool in list {
            let (lo, hi, dim) = tool.limits();
            for x in [tool.defaults(), [i32::MAX; 4], [i32::MIN; 4]] {
                let values = tool.values(x);
                assert!(values.iter().all(|v| v.is_finite()), "{}", tool.id);
                for d in 0..dim {
                    let curve = tool.sweep(x, d);
                    assert_eq!(curve.len(), (hi - lo + 1) as usize);
                    assert_eq!(curve[(x[d].clamp(lo, hi) - lo) as usize], values[0]);
                }
            }
        }
    }
}
