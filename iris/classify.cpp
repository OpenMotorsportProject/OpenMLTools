// C++17. Fit one model per batch and preserve input order for tied neighbors.
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <utility>
#include <vector>

using Point = std::array<std::int64_t, 4>;
using Sample = std::pair<Point, unsigned>;

Point read_point() {
    Point p;
    for (auto& x : p)
        if (!(std::cin >> x) || x < 0 || x > 255) throw std::runtime_error("bad feature");
    return p;
}

struct Center {
    Point sum{};
    std::int64_t count = 0;

    // Return numerator and denominator separately so a half-unit is never lost.
    auto distance(const Point& q) const {
        std::int64_t value = 0;
        for (unsigned j = 0; j < q.size(); ++j) {
            auto delta = count * q[j] - sum[j];
            value += delta * delta;
        }
        return std::pair{value, count * count};
    }
};

class Model {
    std::array<Center, 3> centers{};
    std::vector<Sample> rows;

public:
    explicit Model(std::vector<Sample> training) : rows(std::move(training)) {
        for (const auto& [point, label] : rows) {
            auto& center = centers.at(label);
            ++center.count;
            for (unsigned j = 0; j < point.size(); ++j)
                center.sum[j] += point[j];
        }
        for (const auto& center : centers)
            if (!center.count) throw std::runtime_error("missing class");
    }

    std::array<unsigned, 3> predict(const Point& q) const {
        auto best = std::min_element(centers.begin(), centers.end(), [&](auto& a, auto& b) {
            auto [an, ad] = a.distance(q);
            auto [bn, bd] = b.distance(q);
            return an * bd < bn * ad;
        });
        std::vector<std::pair<std::int64_t, unsigned>> neighbors;
        for (const auto& [p, label] : rows)
            neighbors.emplace_back(Center{p, 1}.distance(q).first, label);
        std::stable_sort(neighbors.begin(), neighbors.end(),
                         [](auto& a, auto& b) { return a.first < b.first; });
        std::array<int, 3> votes{};
        for (unsigned k = 0; k < 3; ++k) ++votes[neighbors[k].second];
        auto winner = std::max_element(votes.begin(), votes.end());
        return {static_cast<unsigned>(best - centers.begin()), neighbors.front().second,
                static_cast<unsigned>(winner - votes.begin())};
    }
};

int main() {
    int n, tests;
    while (std::cin >> n) {
        if (!(std::cin >> tests) || n < 3 || n > 150 || tests < 1 || tests > 150) return 1;
        std::vector<Sample> train(n);
        for (auto& [p, label] : train) {
            p = read_point();
            if (!(std::cin >> label) || label >= 3) return 1;
        }
        Model model(std::move(train));
        for (int i = 0; i < tests; ++i) {
            auto [center, one, three] = model.predict(read_point());
            std::cout << center << ' ' << one << ' ' << three << '\n';
        }
    }
    return std::cin.eof() ? 0 : 1;
}
