// C++17, specialized to four integer readings in [0, 7].
#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <limits>
#include <numeric>

using Row = std::array<double, 4>;

double median(Row values) {
    std::sort(values.begin(), values.end());
    return (values[1] + values[2])/2;
}

double compensated(Row x) {
    double total = 0, correction = 0;
    for (double v : {1e18, x[0], x[1], x[2], x[3], -1e18}) {
        if (std::abs(total) < std::abs(v)) std::swap(total, v);
        const double next = total+v;
        correction += (total-next)+v;
        total = next;
    }
    return total+correction;
}

double warp(Row x) {
    const double inf = std::numeric_limits<double>::infinity();
    Row costs{0, inf, inf, inf};
    for (auto v : {x[0], x[1], x[2]}) {
        Row next{inf};
        for (int j = 1; j < 4; ++j)
            next[j] = std::abs(v-x[j])+std::min({costs[j-1], costs[j], next[j-1]});
        costs = next;
    }
    return costs.back();
}

std::array<double, 33> evaluate(Row x) {
    const auto [a,b,c,d] = x;
    const auto abs = [](double u) { return std::abs(u); };
    const auto sq = [](double u) { return u*u; };
    const auto center = median(x);
    Row deviations{};
    std::array<double, 8> bins{}, hot{};
    hot[a] = 1;
    double mean = 0, m2 = 0, covariance = 0, mod = 0, div = 0;
    for (int i = 0; i != 4; ++i) {
        const double v = x[i], delta = v-mean;
        mean += delta/(i+1);
        m2 += delta*(v-mean);
        covariance += delta*i/2;
        deviations[i] = abs(v-center);
        ++bins[v];
        // Only track the sketch counters used by this query.
        mod += int(v)%3 == int(a)%3;
        div += int(v)/3 == int(a)/3;
    }
    auto [lo, hi] = std::minmax({a,b,c});
    auto [low, high] = std::minmax({b,c,d});
    double error = 0, extreme = 0, total = a+b+c+d;
    for (auto v : {b,c,d}) {
        error += abs(v-(b+c+d-v)/2);
        extreme += abs(2*(a+v)-total) >= abs(a+b-c-d);
    }
    const Row draws{a, (a+b)/2, (b+a)/2, b};
    double variance = 0;
    for (auto v : draws) variance += sq(v-(a+b)/2)/4;

    double ap = 0, auc = 0, correct = 0, belief = 0.5;
    std::array<double, 2> residuals{};
    for (int i = 0; i != 4; ++i) {
        const bool on = x[i] >= 4;
        correct += on == (i%2 == 1);
        residuals[on] += x[i]/7-i%2;
        const double prior = 0.25+belief/2;
        const double yes = prior*(on ? 3 : 1);
        belief = yes/(yes+(1-prior)*(on ? 1 : 3));
    }
    for (double pos : {b,d}) {
        const auto selected = [pos](double v) { return v >= pos; };
        const double top = std::count_if(x.begin(), x.end(), selected);
        ap += (selected(b)+selected(d))/top;
        for (double neg : {a,c}) auc += (pos > neg)+0.5*(pos == neg);
    }

    double xx = 0, xy = 0, innov = 0, state = a, p = 1;
    double weights = 0, weighted = 0, best = -1, split = 0;
    const double mx = (a+b+c)/3, my = (b+c+d)/3;
    for (int k = 1; k <= 3; ++k) {
        const double v = x[k-1], y = x[k];
        xx += sq(v-mx);
        xy += (v-mx)*(y-my);
        innov = y-v-innov/2;
        const double gain = (p+1)/(p+2);
        state += gain*(y-state);
        p = gain;
        const double w = 1/(1+sq(v-d));
        weighted += v*w;
        weights += w;
        double left = std::accumulate(x.begin(), x.begin()+k, 0.0);
        double score = sq(4*left-k*total)/(k*(4-k));
        if (score > best) { best = score; split = k; }
    }
    double level = (a+b)/2, trend = 0;
    std::array<double, 2> season{a-level,b-level};
    for (int i = 0; i < 2; ++i) {
        double prev = level;
        level = (x[i+2]-season[i]+prev+trend)/2;
        trend = (level-prev+trend)/2;
        season[i] = (x[i+2]-level+season[i])/2;
    }
    return {
        m2/4, compensated(x), median(deviations), high-low, covariance/4, bins[a],
        std::min(mod,div), bins[7], hot[b], hi > lo ? (d-lo)/(hi-lo) : d/7,
        b+2*c, c-b, sq(a-c)+sq(d-b), (a+b-c-d)/2, (c-d)/std::sqrt(2),
        (c+d)/2, error < b+c+d ? my : 0, (abs(c-b)+abs(d-c))/2, variance,
        extreme/3, correct, ap/2, auc/4, (abs(residuals[0])+abs(residuals[1]))/4,
        d+(a+b+c-lo-hi), xx ? my+xy/xx*(d-mx) : my, d+innov/2,
        level+trend+season[0], state, weighted/weights, belief, split, warp(x)
    };
}

int main() {
    Row x{};
    std::cout << std::setprecision(17);
    while (std::cin >> x[0]) {
        if (!(std::cin >> x[1] >> x[2] >> x[3])) return 1;
        for (double v : x)
            if (!(v >= 0 && v <= 7 && v == std::floor(v))) return 1;
        for (double y : evaluate(x)) std::cout << y << ' ';
        std::cout << '\n';
    }
    return !std::cin.eof();
}
