#include <string.h>
#include "link.h"

static const char HEX[] = "0123456789ABCDEF";

static uint8_t checksum(const char *s)
{
    uint8_t sum = 0;
    while (*s)
        sum += (uint8_t)*s++;
    return sum;
}

void link_encode(char *out, const char *msg)
{
    uint8_t sum = checksum(msg);
    size_t n = strlen(msg);

    if (n > LINK_MAX - 5)
        n = LINK_MAX - 5;
    out[0] = HEX[sum >> 4];
    out[1] = HEX[sum & 15];
    out[2] = ' ';
    memcpy(out + 3, msg, n);
    out[3 + n] = '\n';
    out[4 + n] = 0;
}

static int hex_value(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    return -1;
}

/* Reads " 123" or " -5" and moves *p past it. */
static bool number(const char **p, long min, long max, long *out)
{
    const char *s = *p;
    bool minus = false;
    long v = 0;

    if (*s++ != ' ')
        return false;
    if (*s == '-') {
        minus = true;
        s++;
    }
    if (*s < '0' || *s > '9')
        return false;
    while (*s >= '0' && *s <= '9') {
        v = v * 10 + (*s++ - '0');
        if (v > 100000L)
            return false;
    }
    if (minus)
        v = -v;
    if (v < min || v > max)
        return false;
    *p = s;
    *out = v;
    return true;
}

static bool parse(const char *s, link_msg_t *m)
{
    static const struct { const char *name; msg_type_t type; } plain[] = {
        {"HELLO", MSG_HELLO}, {"REC", MSG_REC}, {"SAVED", MSG_SAVED},
        {"SAFE", MSG_SAFE}, {"USB", MSG_USB},
    };
    long a, b, c;
    size_t i;

    memset(m, 0, sizeof *m);
    for (i = 0; i < sizeof plain / sizeof plain[0]; i++) {
        if (strcmp(s, plain[i].name) == 0) {
            m->type = plain[i].type;
            return true;
        }
    }
    if (strncmp(s, "STAT", 4) == 0) {
        s += 4;
        if (!number(&s, 0, 65535L, &a) || !number(&s, 0, 65535L, &b) ||
            !number(&s, -100, 200, &c) || *s)
            return false;
        m->type = MSG_STAT;
        m->seconds = (uint16_t)a;
        m->minutes_free = (uint16_t)b;
        m->temp_c = (int16_t)c;
        return true;
    }
    if (strncmp(s, "ERR", 3) == 0) {
        s += 3;
        if (!number(&s, 1, 5, &a) || *s)
            return false;
        m->type = MSG_ERR;
        m->error = (uint8_t)a;
        return true;
    }
    return false;
}

bool link_rx_byte(link_rx_t *rx, uint8_t byte, link_msg_t *m)
{
    int hi, lo;
    bool good;

    if (byte != '\n') {
        if (byte == '\r')
            return false;
        if (rx->len < LINK_MAX - 1)
            rx->buf[rx->len++] = (char)byte;
        else
            rx->overflow = true;
        return false;
    }
    rx->buf[rx->len] = 0;
    good = !rx->overflow && rx->len > 3 && rx->buf[2] == ' ';
    rx->len = 0;
    rx->overflow = false;
    if (!good)
        return false;
    hi = hex_value(rx->buf[0]);
    lo = hex_value(rx->buf[1]);
    if (hi < 0 || lo < 0 || checksum(rx->buf + 3) != (uint8_t)(hi * 16 + lo))
        return false;
    return parse(rx->buf + 3, m);
}
