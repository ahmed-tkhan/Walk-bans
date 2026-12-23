/* Everything the core needs from the outside world. The chip layer and the
   PC simulator each implement these. */
#ifndef HAL_H
#define HAL_H
#include <stdbool.h>
#include <stdint.h>

#define TICK_MS 10

typedef struct {
    bool link_low;       /* LINK reads low */
    bool vbus;           /* 5 V from USB is there */
    uint16_t batt_mv;    /* battery voltage */
    bool folded;         /* left arm is folded */
    bool stat1, stat2;   /* charger pins, true = high */
    bool playing;        /* music module says audio is playing */
    bool button[3];      /* quieter, play, louder; true = pressed */
} inputs_t;

void hal_vcam(bool on);
void hal_amp(bool on);
void hal_led(bool on);
void hal_sysctrl(bool high);
void hal_reset_module(bool hold);
void hal_link_send(const char *line);
void hal_music_send(const char *line);

#endif
