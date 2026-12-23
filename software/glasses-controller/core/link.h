/* LINK lines: two hex digits of checksum, a space, the message, '\n'. */
#ifndef LINK_H
#define LINK_H
#include <stdbool.h>
#include <stdint.h>

#define LINK_MAX 32

typedef enum {
    MSG_NONE, MSG_HELLO, MSG_REC, MSG_STAT, MSG_SAVED, MSG_SAFE, MSG_USB, MSG_ERR
} msg_type_t;

typedef struct {
    msg_type_t type;
    uint16_t seconds, minutes_free;  /* STAT */
    int16_t temp_c;                  /* STAT */
    uint8_t error;                   /* ERR */
} link_msg_t;

typedef struct {
    char buf[LINK_MAX];
    uint8_t len;
    bool overflow;
} link_rx_t;

/* Writes the full line into out (LINK_MAX bytes). */
void link_encode(char *out, const char *msg);
/* Feed one byte. Returns true when a good camera message is in *m. Lines with a
   wrong checksum and our own echoed messages are dropped. */
bool link_rx_byte(link_rx_t *rx, uint8_t byte, link_msg_t *m);

#endif
