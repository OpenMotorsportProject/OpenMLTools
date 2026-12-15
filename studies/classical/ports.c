/* One scalar example per index.json entry. Inputs are the signed integer grid. */
#include <math.h>
#include <stdio.h>

static double vote(double x) { return x > 0.0 ? 1.0 : 0.0; }
static double bell(double x) { return exp(-0.5*x*x); }

static void evaluate(double x, double y, double z) {
    const double ax = fabs(x);
    const double ay = fabs(y);
    const double az = fabs(z);
    const double wx = 1.0 / fmax(1.0, ax);
    const double wy = 1.0 / fmax(1.0, ay);
    const double wz = 1.0 / fmax(1.0, az);
    const double minimum = fmin(x, fmin(y, z));
    const double maximum = fmax(x, fmax(y, z));
    const double r = z - x*y;
    const double qr = (z - x) / 2.0;
    const double svd = 2.0*(x + y + z) / 15.0;
    const double elastic_net = (fmax(z - x - 1.0, 0.0) - fmax(x - z - 1.0, 0.0)) / 3.0;
    const double irls = (wx*x + wy*y + wz*z) / (wx + wy + wz);
    const double quantile_regression = x + y + z - minimum - maximum;
    const double rls = y + x*r / (0.85 + x*x);
    const double lms = y + 0.2*x*r;
    const double robust_regression = fmin(1.0, fmax(-1.0, r));

    const double vx = vote(x);
    const double vy = vote(y);
    const double vz = vote(z);
    const double plus = bell(x - 1.0);
    const double minus = bell(x + 1.0);
    const double bern_count = vx + vy + vz;
    const double bernoulli_nb = (bern_count + 1.0) / 5.0;
    const double multinomial_nb = (ax + 1.0) / (ax + ay + az + 3.0);
    const double bayesian_regression = z*x*y / (1.0 + x*x);
    const double gmm = (plus + minus) / (2.0*sqrt(6.283185307179586));
    const double em = plus / (plus + minus);
    const double gaussian_process = y*bell(z - x) / 1.25;
    const double kde = (bell(z - x) + bell(z - y)) / (2.0*sqrt(6.283185307179586));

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
    const double sparse_coding = fmax(0.0, x - 0.2) - fmax(0.0, -x - 0.2);
    const double kernel_pca = (plus - minus) / sqrt(2.0*(1.0 - bell(2.0)));
    const double manifold = fmin(ax, ay + az);

    const double cx = 1.0 - vote(x - 0.5);
    const double cy = 1.0 - vote(y - 0.5);
    const double cz = 1.0 - vote(z - 0.5);
    const double lloyd = (cx*x + cy*y + cz*z) / fmax(1.0, cx + cy + cz);
    const double kmedoids = maximum - minimum;
    const double hierarchical = fmin(fabs(x - y), fabs(x - z));
    const double dbscan = 3.0 - vote(fabs(x - y) - 1.0) - vote(fabs(x - z) - 1.0);
    const double isolation_forest = exp2(-6.0*(1.0 + ax) / 13.0);
    const double one_class_svm = (plus + minus - 1.0 - bell(2.0)) / 2.0;
    const double lof = (1.0 + ax)*(1.0/(1.0 + ay) + 1.0/(1.0 + az)) / 2.0;

    const double scores[] = {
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
    for (size_t i = 0; i < sizeof scores / sizeof scores[0]; ++i) {
        printf("%s%.17g", i ? " " : "", scores[i]);
    }
    putchar('\n');
}

int main(void) {
    double x, y, z;
    int fields;
    while ((fields = scanf("%lf %lf %lf", &x, &y, &z)) == 3) {
        evaluate(x, y, z);
    }
    return fields != EOF || ferror(stdin);
}
