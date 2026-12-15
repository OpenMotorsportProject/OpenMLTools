#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <vector>

using Row = std::vector<double>;

struct Dual {
    double value, derivative;
    Dual operator*(Dual other) const {
        return {value*other.value, derivative*other.value + value*other.derivative};
    }
};

struct KeyValue { double key, value; };

double attend(double query, const std::vector<KeyValue>& cache) {
    double weight = 0, output = 0;
    for (auto [key, value] : cache) {
        double a = std::exp(query*key);
        output += a*value;
        weight += a;
    }
    return output/weight;
}

Row probes(double x, double y, double z) {
    auto sigmoid = [](double t) { return 1/(1+std::exp(-t)); };
    auto square = [](double t) { return t*t; };
    auto loss = [&](double w) { return square(w*x-y)/2; };
    auto adapt = [](double g, double s) { return 0.1*g/(std::sqrt(s)+1e-8); };

    // Unroll two gradient steps. The first corrected Adam moments are x and x².
    const double momentum = z-0.1*x-0.1*(0.9*x+y);
    const double ada = z-adapt(x,x*x)-adapt(y,x*x+y*y);
    const double rms = z-adapt(x,0.1*x*x)-adapt(y,0.09*x*x+0.1*y*y);
    const double adam = z-adapt(x,x*x)-adapt((0.9*x+y)/1.9,(0.99*x*x+y*y)/1.99);
    const double schedule = z-0.1*x-0.05*y;
    const double clip = z-0.1*(std::clamp(x,-1.0,1.0)+std::clamp(y,-1.0,1.0));
    const double delta = 1.0/1024;
    Dual err = Dual{z,1}*Dual{x,0};
    err.value -= y;

    const double h = std::tanh(x*z), mean = (x+y+z)/3;
    const double var = (square(x-mean)+square(y-mean)+square(z-mean))/3;
    const double gate = sigmoid(x+y);
    const double gru = gate*y+(1-gate)*std::tanh(x+sigmoid(x-y)*y);
    const double state = sigmoid(y)*z+sigmoid(x)*std::tanh(x-y);
    const double feature = std::tanh(x*y);

    const std::vector<KeyValue> full{{x,x},{y+std::sin(1),y},{z+std::sin(2),z}};
    std::vector<KeyValue> cache{full[0], full[1]};
    double prefix = attend(y,cache);
    cache.push_back(full[2]);
    return {
        (x+y)/2, momentum, ada, rms, adam, schedule, clip,
        (loss(z+delta)-loss(z-delta))/(2*delta), (err*err).derivative/2,
        z-0.1*(h-y)*(1-h*h)*x, (z-mean)/std::sqrt(var+1e-5), y>0 ? 2*x : 0,
        x+std::tanh(y*x+z), x-y, 2*y+z, z-0.5*y+0.25*x, gru, gate*std::tanh(state),
        square(x-y)/4, std::tanh(y+(x+z)/2),
        std::log1p(std::exp(x*(z-y))), square((x+z)/2-y), 0.9*x+0.1*y,
        z-0.1*(z*feature-x)*feature, square(z*(x+y)-x),
        attend(z,full), attend(-z,full), full.back().key,
        prefix, attend(z,cache), (x+y)/2, z/2, x+z*feature,
        2*(sigmoid(x/2)-sigmoid(y/2))
    };
}

Row reader(double pos, double neg, double unknown, int query, std::array<int,4> events) {
    auto head = [&](double gain, int sign) {
        double sum = 0, total = std::exp(3);
        for (int e : events) {
            if (!e) continue;
            double w = std::abs(e) == query ? std::exp(gain) : 1;
            sum += w*(sign*e > 0);
            total += w;
        }
        return sum/total;
    };
    double score = 10*(head(pos,1) - head(neg,-1));
    double outcome = 0;
    if (score > unknown && score > 0) outcome = 1;
    if (-score > unknown && score < 0) outcome = -1;
    return {-score, unknown, score, outcome};
}

int main() {
    std::cout << std::setprecision(17);
    int mode;
    double x, y, z;
    while (std::cin >> mode) {
        if (!(std::cin >> x >> y >> z)) return 1;
        Row result;
        if (mode == 0) {
            result = probes(x,y,z);
        } else if (mode == 1) {
            int q;
            std::array<int,4> e;
            if (!(std::cin >> q >> e[0] >> e[1] >> e[2] >> e[3])) return 1;
            result = reader(x/1e6,y/1e6,z/1e6,q,e);
        } else return 1;
        for (double v : result) std::cout << v << ' ';
        std::cout << '\n';
    }
    return !std::cin.eof();
}
