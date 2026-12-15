/* Iris, fold 0. Inputs in mm minus (60,30,50,15). Strictly positive means virginica. */
#include <stdint.h>

int32_t classify(int8_t a, int8_t b, int8_t c, int8_t d) {
    return 65 * (int32_t)a + 27 * (int32_t)b + 127 * (int32_t)c + 75 * (int32_t)d - 161;
}
