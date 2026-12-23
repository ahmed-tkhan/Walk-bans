/* Text lines on the LINK wire: two hex digits of checksum, a space, the message. */
#ifndef LINK_H
#define LINK_H
#include <stddef.h>

typedef struct { char line[64]; size_t n; } link_rx_t;

/* Returns the line length, or -1 if it does not fit. */
int link_format(char *out, size_t max, const char *msg);
/* Feed one byte. Returns the message when a line with a good checksum ends, else NULL. */
const char *link_byte(link_rx_t *rx, char c);
#endif
