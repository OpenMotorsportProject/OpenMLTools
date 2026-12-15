/* C11. Mode 0 runs the worked steps. Mode 1 reads four padded events. */
#include <math.h>
#include <stdio.h>

static double sigmoid(double x) { return 1.0 / (1.0 + exp(-x)); }
static double sq(double x) { return x*x; }

typedef struct { double value, tangent; } Dual;
static Dual product(Dual a, Dual b) {
    return (Dual){a.value*b.value, a.value*b.tangent + a.tangent*b.value};
}

static double context(const double *keys, const double *values, int n, double q) {
    double total = 0, output = 0;
    for (int i = 0; i < n; ++i) {
        double w = exp(q*keys[i]);
        total += w;
        output += w*values[i];
    }
    return output/total;
}

static void steps(double x, double y, double z) {
    double momentum = z, ada = z, rms = z, adam = z, decay = z, clip = z;
    double v = 0, s = 0, r = 0, m = 0, u = 0;
    for (int t = 1; t <= 2; ++t) {
        double g = t == 1 ? x : y;
        v = 0.9*v + g;
        s += g*g;
        r = 0.9*r + 0.1*g*g;
        m = 0.9*m + 0.1*g;
        u = 0.99*u + 0.01*g*g;
        momentum -= 0.1*v;
        ada -= 0.1*g/(sqrt(s) + 1e-8);
        rms -= 0.1*g/(sqrt(r) + 1e-8);
        adam -= 0.1*m/(1-pow(0.9,t))/(sqrt(u/(1-pow(0.99,t))) + 1e-8);
        decay -= 0.1*g/t;
        clip -= 0.1*fmax(-1, fmin(1, g));
    }
    double d = 1.0/1024;
    double finite = (sq((z+d)*x-y) - sq((z-d)*x-y))/(4*d);
    Dual error = product((Dual){z, 1}, (Dual){x, 0});
    error.value -= y;
    double derivative = product(error, error).tangent/2;

    double h = tanh(x*z), mean = (x+y+z)/3;
    double var = (sq(x-mean)+sq(y-mean)+sq(z-mean))/3;
    double gate = sigmoid(x+y), reset = sigmoid(x-y);
    double gru = gate*y + (1-gate)*tanh(x+reset*y);
    double cell = sigmoid(y)*z + sigmoid(x)*tanh(x-y);
    double encoded = (x+y)/2, feature = tanh(x*y);

    double values[] = {x, y, z}, keys[] = {x, y+sin(1), z+sin(2)};
    double cache[3] = {x, y+sin(1)};
    double masked = context(cache, values, 2, y);
    cache[2] = z + sin(2);
    double out[] = {
        (x+y)/2, momentum, ada, rms, adam, decay, clip, finite, derivative,
        z-0.1*(h-y)*(1-h*h)*x, (z-mean)/sqrt(var+1e-5), y>0 ? 2*x : 0,
        x+tanh(y*x+z), x-y, 2*y+z, z-0.5*y+0.25*x, gru, gate*tanh(cell),
        (sq(x-encoded)+sq(y-encoded))/2, tanh(y+(x+z)/2),
        log1p(exp(x*(z-y))), sq((x+z)/2-y), 0.9*x+0.1*y,
        z-0.1*(z*feature-x)*feature, sq(z*(x+y)-x),
        context(keys, values, 3, z), context(keys, values, 3, -z), keys[2],
        masked, context(cache, values, 3, z), (x+y)/2, z/2,
        x+z*tanh(y*x), 2*(sigmoid(x/2)-sigmoid(y/2))
    };
    for (size_t i = 0; i < sizeof(out)/sizeof(out[0]); ++i)
        printf("%s%.17g", i ? " " : "", out[i]);
    putchar('\n');
}

static double vote(double gain, double sign, double query, const double *events) {
    double total = exp(3), sum = 0;
    for (int i = 0; i < 4; ++i) {
        if (!events[i]) continue;
        double w = fabs(events[i]) == query ? exp(gain) : 1;
        if (sign*events[i] > 0) sum += w;
        total += w;
    }
    return sum/total;
}

int main(void) {
    int mode;
    double x, y, z;
    while (scanf("%d", &mode) == 1) {
        if (scanf("%lf%lf%lf", &x, &y, &z) != 3) return 1;
        if (mode == 0) {
            steps(x, y, z);
        } else if (mode == 1) {
            double q, e[4];
            if (scanf("%lf%lf%lf%lf%lf", &q, e, e+1, e+2, e+3) != 5) return 1;
            double p = vote(x/1e6, 1, q, e), n = vote(y/1e6, -1, q, e);
            double score = 10*(p-n), bias = z/1e6;
            int label = fabs(score) <= bias || score == 0 ? 0 : (score>0 ? 1 : -1);
            printf("%.17g %.17g %.17g %d\n", -score, bias, score, label);
        } else return 1;
    }
    return ferror(stdin) || !feof(stdin);
}
