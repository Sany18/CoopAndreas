// enet's own "time.h" shadows the system one for unix.c (build.py server-linux)
#include <sys/types.h>
time_t time(time_t *);
