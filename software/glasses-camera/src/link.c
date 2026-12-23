/* SPDX-License-Identifier: MIT */
#include "link.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned sum(const char *s)
{
    unsigned v = 0;
    while (*s) v += (unsigned char)*s++;
    return v & 0xff;
}

int link_format(char *out, size_t max, const char *msg)
{
    int n = snprintf(out, max, "%02X %s\n", sum(msg), msg);
    return n > 0 && (size_t)n < max ? n : -1;
}

const char *link_byte(link_rx_t *rx, char c)
{
    if (c != '\n') {
        /* an over-long or broken line is dropped at the next newline */
        if (rx->n < sizeof rx->line) rx->line[rx->n++] = c;
        return NULL;
    }
    size_t n = rx->n;
    rx->n = 0;
    if (n < 4 || n >= sizeof rx->line) return NULL;
    rx->line[n] = 0;
    char *end;
    unsigned long want = strtoul(rx->line, &end, 16);
    if (end != rx->line + 2 || *end != ' ' || want != sum(rx->line + 3)) return NULL;
    return rx->line + 3;
}
