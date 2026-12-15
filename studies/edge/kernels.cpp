#include <algorithm>
#include <array>
#include <cstdlib>
#include <iostream>

int main() {
    using Lanes = int __attribute__((vector_size(16)));
    constexpr std::array<int,4> w{65,27,127,75};
    std::array<int,4> x{};
    auto& [a,b,c,d] = x;
    while (std::cin >> a >> b >> c >> d) {
        int peak = 0, full = -161, cut = -161, sparse = -161, tiles = -161;
        for (int j=0; j<4; ++j) {
            if (x[j] < -128 || x[j] > 127) return 2;
            peak = std::max(peak, std::abs(x[j]));
            full += w[j]*x[j];
            if (w[j]>=32) cut += w[j]*x[j];
        }
        for (int i : {0,2,3}) sparse += x[i]*w[i];
        for (int k : {0,3})
            for (int i=k; i<std::min(k+3,4); ++i) tiles += w[i]*x[i];
        auto p = Lanes{a,b,c,d} * Lanes{65,27,127,75};
        int fixed = ((std::abs(a*b)+8)/16)*(a*b<0 ? -1 : 1);
        int target = c + std::max(b,d);
        std::cout << fixed << ' ' << full << ' ' << peak << ' ' << cut << ' '
                  << sparse << ' ' << tiles << ' ' << p[0]+p[1]+p[2]+p[3]-161
                  << ' ' << a+b << ' ' << a+target << ' ' << target << ' '
                  << (a>=0 ? 4*b : 0) << '\n';
    }
}
