#include "Islands.h"
#include <stdlib.h>
#include <math.h>
#include <malloc.h>


float distance(const island *a, const island *b)
{
    return sqrt(((float)a->x - (float)b->x) * ((float)a->x - (float)b->x) + ((float)a->y - (float)b->y) * ((float)a->y - (float)b->y));
}


float calc_time(const int h, const int min, const float sec)
{
    return (float)h * 60.0 + (float)min + sec/60.0;
}


static int compare_t(const void *a, const void *b)
{
    float _a = (*(const booster*)a).time;
    float _b = (*(const booster*)b).time;
    if (_a < _b) return -1;
    else if (_a > _b) return 1;
    else return 0;
}


static List get_distances()
{
    List list;
    booster *boost = calloc(N, sizeof(booster)); // 0xff435453 0xff43545f
    for (int i = 0; i < 5; i++) {
        for (int j = 0; j < 5; j++){
            boost[5*i + j].d = i;
            boost[5*i + j].c = j;
            boost[5*i + j].time = (1.0 + (float)i) * (1.0 + (float)j / 6.0);
        }
    }
    qsort(boost, N, sizeof(booster), compare_t);
    int j = 0;
    for (int i=0; i<N-1; i++) {
        if(boost[i].time != boost[i+1].time) {
            boost[j++] = boost[i];
        }
    }
    boost[j++] = boost[N-1];
    boost[j].time = 0;
    boost = realloc(boost, j*sizeof(booster));
    list.p = boost;
    list.n = j;
    return list;
}


List get_times(const island *from, const island *to)
{
    List list = get_distances();
    booster *dists = (booster *)list.p;
    float time = distance(from, to);
    for (int i = 0; i < list.n; i++) {
        dists[i].time = DIST * time / dists[i].time;
    }
    return list;
}


List find(const island *isl, const float time)
{
    List list = get_distances();
    booster *dists = (booster *)list.p;
    booster *cp = dists;
    island *posibilities = calloc(500, sizeof(island));
    island temp;
    int l=0;
    while ((*dists).time != 0) {
        for (int x = 1; x < 100; x++) {
            for (int y = 1; y < 100; y++) {
                temp.x = x;
                temp.y = y;
                float t = DIST * distance(isl, &temp) / (*dists).time;
                if (t - time < EPSI && t - time > - EPSI) {
                    posibilities[l++] = temp;
                }
            }
        }
        posibilities[l].x = -1;
        posibilities[l++].y = -1;
        dists++;
    }
    posibilities[--l].x = 0;
    posibilities[l++].y = 0;
    free(cp);
    dists = 0;
    posibilities = realloc(posibilities, l * sizeof(island));
    list.p = posibilities;
    list.n = l;
    return list;
}


Time get_time_from_float(float t)
{
    Time time;
    time.d = (int)(t / 1440.0f);
    t -= time.d * 1440.0f;
    time.h = (int)(t / 60.0f);
    t -= time.h * 60.0f;
    time.m = (int)t;
    time.s = (int)((t - time.m) * 60.0f);
    return time;
}


float get_time(const island *from, const island *to, const int d, const int t, const int c)
{
    float dist = distance(from, to);
    dist = (dist == 0.0f ? 0.5f : dist) * DIST;
    dist /= (1.0 + (float)d + (float)t) * (1.0 + (float)c / 6.0);
    return dist;
}
