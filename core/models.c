#include <math.h>
#include <stdio.h>

static double positive(double v) { return v > 0.0 ? 1.0 : 0.0; }

static void print_row(double x, double y, double z) {
    const double total = x + y + z;
    const double dot = x - 2.0*y + z;
    const double energy = x*x + y*y + z*z;
    const double mean = total / 3.0;
    const double variance = ((x-mean)*(x-mean) + (y-mean)*(y-mean) + (z-mean)*(z-mean)) / 3.0;
    const double low = fmin(x, fmin(y, z));
    const double high = fmax(x, fmax(y, z));
    const double median = total - low - high;
    const double minmax = high > low ? (z-low) / (high-low) : 0.0;
    const double standard = variance > 0.0 ? (z-mean) / sqrt(variance) : 0.0;
    const double ema = ((x+y) / 2.0 + z) / 2.0;

    const double mae = (fabs(x) + fabs(y) + fabs(z)) / 3.0;
    const double rmse = sqrt(energy / 3.0);
    const double huber = fabs(z) <= 1.0 ? z*z / 2.0 : fabs(z) - 0.5;
    const double hinge = fmax(0.0, 1.0-z);
    const double relu = fmax(0.0, z);
    const double sigmoid = 1.0 / (1.0 + exp(-z));
    const double softmax = exp(z-high) / (exp(x-high) + exp(y-high) + exp(z-high));
    const double cross_entropy = (high-z) + log(exp(x-high) + exp(y-high) + exp(z-high));

    const double ols = (z-x) / 2.0;
    const double ridge = (z-x) / 3.0;
    const double lasso = (fmax(0.0, z-x-1.0) - fmax(0.0, x-z-1.0)) / 2.0;
    const double gradient_step = x - 0.125*(x*y-z)*y;
    const double hinge_step = x*y < 1.0 ? x + 0.125*y : x;
    const double perceptron = x*y <= 0.0 ? x+y : x;

    const double logistic = 1.0 / (1.0 + exp(-(x - 2.0*y + 1.0)));
    const double centroid = 3.0*x - 2.0*y + 1.0 > 0.0 ? 1.0 : 0.0;
    const double rbf = exp(-0.5*((x-y)*(x-y) + (y-z)*(y-z)));
    const double knn = fabs(x+2.0) <= fabs(x-1.0) ? 0.0 : 1.0;
    const double naive_bayes = 1.0 / (1.0 + exp(-(2.0*x + 2.0*y)));
    const double kernel_svm = exp(-0.5*(x-1.0)*(x-1.0)) - exp(-0.5*(x+1.0)*(x+1.0));
    const double pca = (x+y) / sqrt(2.0);

    const double stump = x > 0.0 ? 1.0 : 0.0;
    const double tree = x > 0.0 ? positive(y) : positive(z);
    const double forest = positive(stump + positive(y) + positive(z) - 1.0);
    const double boost = positive(2.0*stump + positive(y) + positive(z) - 2.0);
    const double kmeans = x <= 0.0 ? (-2.0+x) / 2.0 : -2.0;

    const double neuron = fmax(0.0, x - 2.0*y + 1.0);
    const double mlp = fmax(0.0, x-y) + fmax(0.0, y-x);
    const double convolution = (x + 2.0*y + z) / 4.0;
    const double rnn = tanh(z + 0.5*tanh(y + 0.5*tanh(x)));
    const double attention = (x*exp(x-high) + y*exp(y-high) + z*exp(z-high)) / (exp(x-high) + exp(y-high) + exp(z-high));

    const double values[] = {
        total, dot, energy, mean, variance, low,
        high, median, minmax, standard, ema, mae,
        rmse, huber, hinge, relu, sigmoid, softmax,
        cross_entropy, ols, ridge, lasso, gradient_step, hinge_step,
        perceptron, logistic, centroid, rbf, knn, naive_bayes,
        kernel_svm, pca, stump, tree, forest, boost,
        kmeans, neuron, mlp, convolution, rnn, attention
    };
    for (size_t i = 0; i < sizeof(values) / sizeof(*values); ++i)
        printf("%s%.17g", i == 0 ? "" : " ", values[i]);
    putchar('\n');
}

int main(void) {
    double x, y, z;
    while (scanf("%lf %lf %lf", &x, &y, &z) == 3) print_row(x, y, z);
    return 0;
}
