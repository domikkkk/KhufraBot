#include <stdio.h>
#include "Islands.h"
#include <malloc.h>
#include <stdlib.h>


int main(int argc, char *argv[]) {
    // void *p;
    island src, rr;
    // p = src;
    src.x = atoi(argv[1]);
    src.y = atoi(argv[2]);
    rr.x = 50;
    rr.y = 50;
    float time = calc_time(atoi(argv[3]), atoi(argv[4]), atoi(argv[5]));
    island *is = (island *)find(&src, time).p;
    while (is->x && is->y){
        printf("%d %d\n", is->x, is->y);
        is++;
    }
    free(is);
    List l = get_times(&src, &rr);
    boosters *b = (boosters *)l.p;
    for (int i=0; i < l.n; ++i) {
        printf("%d %d %f\n", b[i].d, b[i].c, b[i].time);
    }
    // printf("%p\n%p\n%p\n", src, &(src)->y, src+1);
    return 0;
}
