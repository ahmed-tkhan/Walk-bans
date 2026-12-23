/* Microphones to AAC-LC frames. */
#ifndef AUDIO_H
#define AUDIO_H
#include <stddef.h>
#include <stdint.h>

#define AUDIO_RATE 48000
#define AUDIO_CHANNELS 2

typedef void (*audio_cb_t)(const uint8_t *aac, size_t len, int64_t pts_us);

/* -1 if the microphones or the encoder cannot start; video goes on without sound. */
int audio_start(const char *card, int kbps, audio_cb_t cb);
#endif
