/* Four readings in [0,7]. Output order matches checks.project. */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

static double sq(double x) { return x*x; }

static int compare(const void *l, const void *r) {
    double x = *(const double *)l, y = *(const double *)r;
    return (x > y) - (x < y);
}

static double mad(const double x[4]) {
    double v[] = {x[0], x[1], x[2], x[3]};
    qsort(v, 4, sizeof(double), compare);
    double middle = (v[1]+v[2])/2;
    for (int i = 0; i < 4; ++i) v[i] = fabs(v[i]-middle);
    qsort(v, 4, sizeof(double), compare);
    return (v[1]+v[2])/2;
}

static double compensated(const double x[4]) {
    double total = 0, correction = 0;
    const double seq[] = {1e18, x[0], x[1], x[2], x[3], -1e18};
    for (int i = 0; i < 6; ++i) {
        double v = seq[i], updated = total+v;
        correction += fabs(total) >= fabs(v) ? (total-updated)+v : (v-updated)+total;
        total = updated;
    }
    return total+correction;
}

static double warp(const double x[4]) {
    double cost[4][4] = {{0}};
    for (int k = 1; k < 4; ++k) cost[0][k] = cost[k][0] = INFINITY;
    for (int i = 1; i < 4; ++i)
        for (int j = 1; j < 4; ++j)
            cost[i][j] = fabs(x[i-1]-x[j]) +
                fmin(cost[i-1][j-1], fmin(cost[i-1][j], cost[i][j-1]));
    return cost[3][3];
}

static void evaluate(const double x[4]) {
    double a = x[0], b = x[1], c = x[2], d = x[3];
    double mean = 0, m2 = 0, cov = 0, high = 0.5;
    double residuals[2] = {0}, correct = 0;
    int hist[8] = {0}, sketch[2][3] = {{0}}, hot[8] = {0};
    hot[(int)a] = 1;
    for (int i = 0; i < 4; ++i) {
        double v = x[i], delta = v-mean;
        mean += delta/(i+1);
        m2 += delta*(v-mean);
        cov += delta*(i-i/2.0);  /* running time mean = i/2 */
        ++hist[(int)v];
        ++sketch[0][(int)v%3];
        ++sketch[1][(int)v/3];
        int bit = v >= 4;
        correct += bit == i%2;
        residuals[bit] += v/7-i%2;
        double prior = 0.25+0.5*high, yes = prior*(bit ? 3 : 1);
        high = yes/(yes+(1-prior)*(bit ? 1 : 3));
    }
    double count = fmin(sketch[0][(int)a%3], sketch[1][(int)a/3]);
    double lo = fmin(a, fmin(b,c)), hi = fmax(a, fmax(b,c));
    double range = fmax(b, fmax(c,d))-fmin(b, fmin(c,d));
    double inner = fabs(2*b-c-d)+fabs(2*c-b-d)+fabs(2*d-b-c);
    double observed = fabs(a+b-c-d);
    double p = (1+(fabs(a+c-b-d) >= observed)+(fabs(a+d-b-c) >= observed))/3.0;

    double ap = 0, auc = 0;
    for (int i = 1; i < 4; i += 2) {
        double top = 0, tp = 0;
        for (int j = 0; j < 4; ++j) {
            if (x[j] >= x[i]) { ++top; tp += j%2; }
            if (!(j%2)) auc += (x[i] > x[j]) + 0.5*(x[i] == x[j]);
        }
        ap += tp/top;
    }

    double mx = (a+b+c)/3, my = (b+c+d)/3;
    double xx = 0, xy = 0, innovation = 0, state = a, var = 1;
    double mass = 0, weighted = 0, left = 0, best = -1, split = 0;
    for (int i = 0; i < 3; ++i) {
        double v = x[i], next = x[i+1];
        xx += sq(v-mx);
        xy += (v-mx)*(next-my);
        innovation = next-v-innovation/2;
        double gain = (var+1)/(var+2);
        state += gain*(next-state);
        var = gain;  /* posterior variance with R = 1 */
        double weight = 1/(1+sq(v-d));
        mass += weight;
        weighted += weight*v;
        left += v;
        double score = sq(4*left-(i+1)*(a+b+c+d))/((i+1)*(3-i));
        if (score > best) { best = score; split = i+1; }
    }
    double level = (a+b)/2, trend = 0, season[] = {a-level, b-level};
    for (int i = 0; i < 2; ++i) {
        double old = level;
        level = (x[i+2]-season[i]+old+trend)/2;
        trend = (level-old+trend)/2;
        season[i] = (x[i+2]-level+season[i])/2;
    }
    const double out[] = {
        m2/4, compensated(x), mad(x), range, cov/4, hist[(int)a], count,
        hist[7], hot[(int)b], hi > lo ? (d-lo)/(hi-lo) : d/7,
        b+2*c, c-b, sq(a-c)+sq(d-b), (a+b-c-d)/2, (c-d)/sqrt(2),
        (c+d)/2, inner < 2*(b+c+d) ? my : 0, (fabs(c-b)+fabs(d-c))/2,
        sq(a-b)/8, p, correct, ap/2, auc/4,
        (fabs(residuals[0])+fabs(residuals[1]))/4, d+(a+b+c-lo-hi),
        xx ? my+xy/xx*(d-mx) : my, d+innovation/2, level+trend+season[0],
        state, weighted/mass, high, split, warp(x)
    };
    for (size_t i = 0; i < sizeof(out)/sizeof(*out); ++i)
        printf("%s%.17g", i ? " " : "", out[i]);
    putchar('\n');
}

int main(void) {
    double x[4];
    int n;
    while ((n = scanf("%lf%lf%lf%lf", x, x+1, x+2, x+3)) != EOF) {
        if (n != 4) return 1;
        for (int i = 0; i < 4; ++i)
            if (!(x[i] >= 0 && x[i] <= 7 && x[i] == floor(x[i]))) return 1;
        evaluate(x);
    }
    return 0;
}
