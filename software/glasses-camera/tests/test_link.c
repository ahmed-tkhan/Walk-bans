#include "../src/link.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static const char *feed(link_rx_t *rx, const char *s)
{
    const char *got = NULL, *m;
    while (*s) if ((m = link_byte(rx, *s++))) got = m;
    return got;
}

int main(void)
{
    link_rx_t rx = { 0 };
    char line[64];
    assert(link_format(line, sizeof line, "REC") > 0);
    assert(!strcmp(line, "DA REC\n"));
    assert(!strcmp(feed(&rx, line), "REC"));
    assert(!feed(&rx, "00 REC\n"));
    assert(!feed(&rx, "garbage without newline, far too long to be a message on this wire xxxxxxxxxxxxxxxx\n"));
    link_format(line, sizeof line, "STAT 12 34 56");
    assert(!strcmp(feed(&rx, line), "STAT 12 34 56"));
    puts("link tests passed");
    return 0;
}
