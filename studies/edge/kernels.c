/* C11 plus GCC/Clang vector extensions. All four inputs are signed bytes. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
typedef int32_t lanes __attribute__((vector_size(16)));
int32_t classify(int8_t, int8_t, int8_t, int8_t);
static int larger(int a, int b) { return a > b ? a : b; }

int main(void) {
    int a,b,c,d;
    while (scanf("%d%d%d%d",&a,&b,&c,&d) == 4) {
        if (a < -128 || b < -128 || c < -128 || d < -128 ||
            a > 127 || b > 127 || c > 127 || d > 127) return 2;
        int v[] = {a,b,c,d}, weight[] = {65,27,127,75}, index[] = {0,2,3};
        int fixed = (a*b + (a*b < 0 ? -8 : 8)) / 16;
        int peak = 0, pruned = -161, sparse = -161, tiled = -161;
        for (int i=0;i<4;i++) {
            peak = larger(peak,abs(v[i]));
            if (abs(weight[i]) >= 32) pruned += v[i]*weight[i];
        }
        for (int j=0;j<3;j++) sparse += v[index[j]]*weight[index[j]];
        for (int k=0;k<4;k+=3)
            for (int j=k;j<k+3 && j<4;j++) tiled += v[j]*weight[j];
        lanes x = {a,b,c,d}, w = {65,27,127,75};
        lanes p = x*w;
        int simd = p[0]+p[1]+p[2]+p[3]-161;
        /* Arm mean and Q update are expressed in half units. */
        int target = c+larger(b,d);
        printf("%d %d %d %d %d %d %d %d %d %d %d\n",fixed,classify(a,b,c,d),
               peak,pruned,sparse,tiled,simd,a+b,a+target,target,a>=0 ? 4*b : 0);
    }
    return 0;
}
