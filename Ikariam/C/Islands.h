#define DIST 16.0
#define EPSI 0.03
#define N 25


typedef struct {
    int x;
    int y;
} island;


typedef struct {
    int d;
    int c;
    float time;
} boosters;


typedef struct {
    void *p;
    int n;
} List;


float distance(const island *a, const island *b);
float calc_time(const int h, const int min, const float sec);
List get_times(const island *from, const island *to);


List find(const island *isl, const float time);
