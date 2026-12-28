#include <algorithm>
#include <cstdlib>
#include <iostream>

int main() {
    int a, b, c, d;
    while (std::cin >> a) {
        if (!(std::cin >> b >> c >> d)) return 2;
        for (int x : {a, b, c, d})
            if (x < -128 || x > 127) return 2;
        const int ratio = std::abs(a), clipped = std::clamp(ratio, 8, 12);
        const int twin = c + std::min(b, d);
        std::cout << a+c+b << ' ' << c+std::max(b,d) << ' '
                  << std::min(ratio*b, clipped*b) << ' ' << d*(c+b-a)
                  << ' ' << twin-a << ' ' << twin << '\n';
    }
    return std::cin.eof() ? 0 : 2;
}
