#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>

static double positive(double v) { return v > 0.0 ? 1.0 : 0.0; }

std::array<double, 42> evaluate(double x, double y, double z) {
    const double total = x + y + z;
    const double dot = x - 2.0*y + z;
    const double energy = x*x + y*y + z*z;
    const double mean = total / 3.0;
    const double variance = ((x-mean)*(x-mean) + (y-mean)*(y-mean) + (z-mean)*(z-mean)) / 3.0;
    const double low = std::min(x, std::min(y, z));
    const double high = std::max(x, std::max(y, z));
    const double median = total - low - high;
    const double minmax = high > low ? (z-low) / (high-low) : 0.0;
    const double standard = variance > 0.0 ? (z-mean) / std::sqrt(variance) : 0.0;
    const double ema = ((x+y) / 2.0 + z) / 2.0;

    const double mae = (std::abs(x) + std::abs(y) + std::abs(z)) / 3.0;
    const double rmse = std::sqrt(energy / 3.0);
    const double huber = std::abs(z) <= 1.0 ? z*z / 2.0 : std::abs(z) - 0.5;
    const double hinge = std::max(0.0, 1.0-z);
    const double relu = std::max(0.0, z);
    const double sigmoid = 1.0 / (1.0 + std::exp(-z));
    const double softmax = std::exp(z-high) / (std::exp(x-high) + std::exp(y-high) + std::exp(z-high));
    const double cross_entropy = (high-z) + std::log(std::exp(x-high) + std::exp(y-high) + std::exp(z-high));

    const double ols = (z-x) / 2.0;
    const double ridge = (z-x) / 3.0;
    const double lasso = (std::max(0.0, z-x-1.0) - std::max(0.0, x-z-1.0)) / 2.0;
    const double gradient_step = x - 0.125*(x*y-z)*y;
    const double hinge_step = x*y < 1.0 ? x + 0.125*y : x;
    const double perceptron = x*y <= 0.0 ? x+y : x;

    const double logistic = 1.0 / (1.0 + std::exp(-(x - 2.0*y + 1.0)));
    const double centroid = 3.0*x - 2.0*y + 1.0 > 0.0 ? 1.0 : 0.0;
    const double rbf = std::exp(-0.5*((x-y)*(x-y) + (y-z)*(y-z)));
    const double knn = std::abs(x+2.0) <= std::abs(x-1.0) ? 0.0 : 1.0;
    const double naive_bayes = 1.0 / (1.0 + std::exp(-(2.0*x + 2.0*y)));
    const double kernel_svm = std::exp(-0.5*(x-1.0)*(x-1.0)) - std::exp(-0.5*(x+1.0)*(x+1.0));
    const double pca = (x+y) / std::sqrt(2.0);

    const double stump = x > 0.0 ? 1.0 : 0.0;
    const double tree = x > 0.0 ? positive(y) : positive(z);
    const double forest = positive(stump + positive(y) + positive(z) - 1.0);
    const double boost = positive(2.0*stump + positive(y) + positive(z) - 2.0);
    const double kmeans = x <= 0.0 ? (-2.0+x) / 2.0 : -2.0;

    const double neuron = std::max(0.0, x - 2.0*y + 1.0);
    const double mlp = std::max(0.0, x-y) + std::max(0.0, y-x);
    const double convolution = (x + 2.0*y + z) / 4.0;
    const double rnn = std::tanh(z + 0.5*std::tanh(y + 0.5*std::tanh(x)));
    const double attention = (x*std::exp(x-high) + y*std::exp(y-high) + z*std::exp(z-high)) / (std::exp(x-high) + std::exp(y-high) + std::exp(z-high));

    return {
        total, dot, energy, mean, variance, low,
        high, median, minmax, standard, ema, mae,
        rmse, huber, hinge, relu, sigmoid, softmax,
        cross_entropy, ols, ridge, lasso, gradient_step, hinge_step,
        perceptron, logistic, centroid, rbf, knn, naive_bayes,
        kernel_svm, pca, stump, tree, forest, boost,
        kmeans, neuron, mlp, convolution, rnn, attention
    };
}

int main(void) {
    double x, y, z;
    std::cout << std::setprecision(17);
    while (std::cin >> x >> y >> z) {
        for (double v : evaluate(x, y, z)) std::cout << v << ' ';
        std::cout << '\n';
    }
    return 0;
}
