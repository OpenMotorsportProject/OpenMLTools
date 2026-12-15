/* Define ticks() and put_byte() before including this file. */
#include <stdint.h>
#ifdef __cplusplus
extern "C"
#endif
int32_t classify(int8_t, int8_t, int8_t, int8_t);

static void hex32(uint32_t n) {
    for (int i = 28; i >= 0; i -= 4) {
        unsigned digit = (n >> i) & 15;
        put_byte(digit < 10 ? 48 + digit : 55 + digit);
    }
    put_byte(' ');
}

static void benchmark(void) {
    uint32_t h = 2166136261u, positive = 0;
    uint32_t samples[32];
    for (int z = -128; z <= 127; ++z) {
        uint32_t start = ticks();
        for (int w = -128; w <= 127; ++w) {
            int32_t m = classify(0, 0, z, w);
            positive += m > 0;
            h = (h ^ (uint32_t)m) * 16777619u;
        }
        uint32_t elapsed = ticks() - start;
        if ((z + 128) % 8 == 0) samples[(z + 128) / 8] = elapsed;
    }
    put_byte('O'); put_byte('M'); put_byte('L'); put_byte('1'); put_byte(' ');
    hex32(h); hex32(positive);
    for (int i = 0; i < 32; ++i) hex32(samples[i]);
    put_byte('\n');
}
