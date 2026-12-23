/* The IDC777 music module and the amplifier: power, first-time setup, tones,
   playback commands. Commands end in '\r'. */
#ifndef MUSIC_H
#define MUSIC_H
#include <stdbool.h>
#include <stdint.h>

#define MODULE_NAME      "Glasses"
#define BOOT_PULSE_MS    100
#define BOOT_WAIT_MS     4000
#define PROBE_WAIT_MS    1000
#define RESET_HOLD_MS    2000   /* RST# low for over 1.8 s powers it off */
#define OFF_WAIT_MS      500
#define TONE_MS          800
#define AMP_TAIL_MS      500
#define PAIRING_MS       60000u
#define TONE_QUEUE       4

typedef enum { TONE_START, TONE_STOP, TONE_WARNING, TONE_ERROR, TONE_ON, TONE_OFF, TONE_PAIR } tone_t;

typedef enum { MOD_OFF, MOD_PULSE, MOD_BOOT, MOD_PROBE, MOD_RESET, MOD_NAME, MOD_READY, MOD_STOPPING, MOD_DEAD } mod_state_t;

typedef struct {
    mod_state_t state;
    uint16_t timer, tone_ms, amp_ms, pair_ms;
    uint8_t tries, a2dp, avrcp;
    bool want;         /* the owner has music on */
    bool playing;      /* last notification from the phone */
    bool set_up;       /* setup was already written this power-up */
    tone_t queue[TONE_QUEUE];
    uint8_t queued;
    char line[48];
    uint8_t len;
} music_t;

void music_init(music_t *m);
void music_set_on(music_t *m, bool on);
void music_tone(music_t *m, tone_t tone);
void music_pair(music_t *m);
void music_play_pause(music_t *m);
void music_next(music_t *m);
void music_previous(music_t *m);
void music_volume(music_t *m, bool up);
void music_byte(music_t *m, uint8_t byte);
void music_tick(music_t *m, bool playing_pin);
bool music_off(const music_t *m);

#endif
