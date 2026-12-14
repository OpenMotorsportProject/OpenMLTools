/* Two signed quantized features, nearest of (-4, 1) and (2, -3).
 * The difference of the squared distances is 4 * (3*x - 2*y + 1).
 * Return class zero on ties. */
#include <stdint.h>

int32_t classify(int8_t x, int8_t y) {
    const int32_t margin = 3 * (int32_t)x - 2 * (int32_t)y + 1;
    return margin > 0;
}
