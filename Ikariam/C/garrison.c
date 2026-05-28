#include "garrison.h"
#include <stddef.h>


int land_garrison(const int a, const int b)
{
    return 250 + 50 * (a + b);
}


int sea_garrison(const int a)
{
    return 125 + 25 * a;
}


int garrison(const int *a, const int *b)
{
    return b != NULL ? land_garrison(*a, *b) : sea_garrison(*a);
}
