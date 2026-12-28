#include <stdio.h>
#include <stdlib.h>

static int lo(int x, int y) { return x < y ? x : y; }
static int hi(int x, int y) { return x > y ? x : y; }

int main(void) {
    int a, b, c, d, count;
    while ((count = scanf("%d%d%d%d", &a, &b, &c, &d)) != EOF) {
        if (count != 4 || a < -128 || b < -128 || c < -128 || d < -128 ||
            a > 127 || b > 127 || c > 127 || d > 127) return 2;
        int ratio = abs(a), clipped = hi(8, lo(12, ratio));
        printf("%d %d %d %d %d %d\n", a+c+b, c+hi(b,d),
               lo(ratio*b, clipped*b), d*(c+b-a), c+lo(b,d)-a, c+lo(b,d));
    }
    return ferror(stdin) ? 2 : 0;
}
