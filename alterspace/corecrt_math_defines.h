// Shim: this UCRT keeps the M_* constants inside <math.h> behind _USE_MATH_DEFINES.
#pragma once
#ifndef _USE_MATH_DEFINES
#define _USE_MATH_DEFINES
#endif
#include <math.h>
