/* The server reports connections with printf; unbuffered, they reach the journal when they happen (build.py server-linux). */
#include <stdio.h>
__attribute__((constructor)) static void coop_unbuffered_stdout(void) { setvbuf(stdout, NULL, _IONBF, 0); }
