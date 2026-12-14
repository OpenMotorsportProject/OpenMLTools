/* C11. The kernel assumes one event per channel and a valid query. */
#include <math.h>
#include <stdio.h>

typedef struct { int key, value; } Event;

static double predict(const double w[32], int q, const Event events[4]) {
    double score[4], top = -INFINITY;
    for (int i = 0; i < 4; ++i) {
        score[i] = w[4*q + events[i].key] / 2;
        top = fmax(top, score[i]);
    }
    double numerator = 0, denominator = 0;
    for (int i = 0; i < 4; ++i) {
        double weight = exp(score[i] - top);
        numerator += weight * events[i].value;
        denominator += weight;
    }
    double z = numerator / denominator + w[16 + q];
    double logit = z;
    for (int j = 20; j < 32; j += 6)
        logit += w[j+5] * fmax(0, w[j+q] + w[j+4]*z);
    return logit;
}

/* Host harness for run.py's integer stream. */
int main(void) {
    double w[32];
    for (int i = 0; i < 32; ++i) {
        if (scanf("%lf", &w[i]) != 1) return 1;
        w[i] /= 1000000;
    }
    int q, status;
    while ((status = scanf("%d", &q)) == 1) {
        if (q < 0 || q >= 4) return 1;
        Event events[4];
        int seen = 0;
        for (int i = 0; i < 4; ++i) {
            int k, v;
            if (scanf("%d%d", &k, &v) != 2 || k < 0 || k >= 4 ||
                (seen & (1 << k)) || (v != -1 && v != 1)) return 1;
            seen |= 1 << k;
            events[i] = (Event){k, v};
        }
        printf("%.17g\n", predict(w, q, events));
    }
    return status == EOF && !ferror(stdin) ? 0 : 1;
}
