// One scalar example per index.json entry.
#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>

double vote(double x) { return x > 0.0 ? 1.0 : 0.0; }
double bell(double x) { return std::exp(-0.5*x*x); }

std::array<double, 36> evaluate(double x, double y, double z) {
    const double ax = std::abs(x);
    const double ay = std::abs(y);
    const double az = std::abs(z);
    const double wx = 1.0 / std::max(1.0, ax);
    const double wy = 1.0 / std::max(1.0, ay);
    const double wz = 1.0 / std::max(1.0, az);
    const double minimum = std::min(x, std::min(y, z));
    const double maximum = std::max(x, std::max(y, z));
    const double r = z - x*y;
    const double qr = (z - x) / 2.0;
    const double svd = 2.0*(x + y + z) / 15.0;
    const double elastic_net = (std::max(z - x - 1.0, 0.0) - std::max(x - z - 1.0, 0.0)) / 3.0;
    const double irls = (wx*x + wy*y + wz*z) / (wx + wy + wz);
    const double quantile_regression = x + y + z - minimum - maximum;
    const double rls = y + x*r / (0.85 + x*x);
    const double lms = y + 0.2*x*r;
    const double robust_regression = std::min(1.0, std::max(-1.0, r));

    const double vx = vote(x);
    const double vy = vote(y);
    const double vz = vote(z);
    const double plus = bell(x - 1.0);
    const double minus = bell(x + 1.0);
    const double bern_count = vx + vy + vz;
    const double bernoulli_nb = (bern_count + 1.0) / 5.0;
    const double multinomial_nb = (ax + 1.0) / (ax + ay + az + 3.0);
    const double bayesian_regression = z*x*y / (1.0 + x*x);
    const double gmm = (plus + minus) / (2.0*std::sqrt(6.283185307179586));
    const double em = plus / (plus + minus);
    const double gaussian_process = y*bell(z - x) / 1.25;
    const double kde = (bell(z - x) + bell(z - y)) / (2.0*std::sqrt(6.283185307179586));

    const double delta = 2.0*x - y - z;
    const double cart = delta*delta / 6.0;
    const double pruning_tree = vote(cart - 0.5);
    const double bagging = (3.0*x + 4.0*y + 2.0*z) / 9.0;
    const double random_forest = vote(bern_count - 1.0);
    const double adaboost = 4.0*vx + 2.0*vy + 2.0*vz - 4.0;
    const double gradient_boosting = x + 0.25*((y + z)/2.0 - x);
    const double stacking = 0.25*x + 0.75*y;

    const double pca = (3.0*x + 4.0*y) / 5.0;
    const double whitening = pca / 2.0;
    const double ica = x*x*x*y;
    const double nmf = (ax + 2.0*ay) / 5.0;
    const double sparse_coding = std::max(0.0, x - 0.2) - std::max(0.0, -x - 0.2);
    const double kernel_pca = (plus - minus) / std::sqrt(2.0*(1.0 - bell(2.0)));
    const double manifold = std::min(ax, ay + az);

    const double cx = 1.0 - vote(x - 0.5);
    const double cy = 1.0 - vote(y - 0.5);
    const double cz = 1.0 - vote(z - 0.5);
    const double lloyd = (cx*x + cy*y + cz*z) / std::max(1.0, cx + cy + cz);
    const double kmedoids = maximum - minimum;
    const double hierarchical = std::min(std::abs(x - y), std::abs(x - z));
    const double dbscan = 3.0 - vote(std::abs(x - y) - 1.0) - vote(std::abs(x - z) - 1.0);
    const double isolation_forest = std::exp2(-6.0*(1.0 + ax) / 13.0);
    const double one_class_svm = (plus + minus - 1.0 - bell(2.0)) / 2.0;
    const double lof = (1.0 + ax)*(1.0/(1.0 + ay) + 1.0/(1.0 + az)) / 2.0;

    return {
        qr, svd, elastic_net, irls,
        quantile_regression, rls, lms, robust_regression,
        bernoulli_nb, multinomial_nb, bayesian_regression, gmm,
        em, gaussian_process, kde, cart,
        pruning_tree, bagging, random_forest, adaboost,
        gradient_boosting, stacking, pca, whitening,
        ica, nmf, sparse_coding, kernel_pca,
        manifold, lloyd, kmedoids, hierarchical,
        dbscan, isolation_forest, one_class_svm, lof
    };
}

int main() {
    double x, y, z;
    std::cout << std::setprecision(17);
    while (std::cin >> x) {
        if (!(std::cin >> y >> z)) return 1;
        const auto scores = evaluate(x, y, z);
        for (size_t i = 0; i < scores.size(); ++i) {
            std::cout << (i ? " " : "") << scores[i];
        }
        std::cout << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
