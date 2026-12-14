// C++17. The kernel assumes one event per channel and a valid query.
#include <algorithm>
#include <array>
#include <cmath>
#include <iomanip>
#include <iostream>
#include <numeric>

struct Event { unsigned key; int value; };
using Weights = std::array<double, 32>;
using Window = std::array<Event, 4>;

double predict(const Weights& w, unsigned q, const Window& events) {
    std::array<double, 4> a{};
    std::transform(events.begin(), events.end(), a.begin(),
                   [&](Event e) { return w.at(4*q + e.key) / 2; });
    const double peak = *std::max_element(a.begin(), a.end());
    for (auto& s : a) s = std::exp(s - peak);

    double context = 0;
    const double total = std::accumulate(a.begin(), a.end(), 0.0);
    for (std::size_t i = 0; i < a.size(); ++i)
        context += (a[i] / total) * events[i].value;

    const double z = context + w.at(16 + q);
    auto unit = [&](unsigned j) {
        return w.at(j+5) * std::max(0.0, w.at(j+q) + z * w.at(j+4));
    };
    return z + unit(20) + unit(26);
}

int main() {
    Weights w{};
    for (auto& x : w) {
        if (!(std::cin >> x)) return 1;
        x /= 1'000'000;
    }
    unsigned q;
    while (std::cin >> q) {
        if (q >= 4) return 1;
        Window events{};
        std::array<bool, 4> seen{};
        for (auto& [k, v] : events) {
            if (!(std::cin >> k >> v) || k >= 4 || seen[k] ||
                (v != 1 && v != -1)) return 1;
            seen[k] = true;
        }
        std::cout << std::setprecision(17) << predict(w, q, events) << '\n';
    }
    return std::cin.eof() ? 0 : 1;
}
