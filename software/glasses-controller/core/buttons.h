/* Debounce, click counting and hold times for one button. Call every tick. */
#ifndef BUTTONS_H
#define BUTTONS_H
#include <stdbool.h>
#include <stdint.h>

#define DEBOUNCE_MS   30
#define CLICK_GAP_MS  400
#define HOLD_MS       2000
#define LONG_HOLD_MS  6000

typedef enum {
    BTN_NONE,
    BTN_DOWN,       /* pressed, after debounce */
    BTN_CLICK,      /* one, two or three short presses, sent after the gap */
    BTN_DOUBLE,
    BTN_TRIPLE,
    BTN_HOLD,       /* held for 2 s */
    BTN_LONG,       /* held for 6 s */
    BTN_RELEASE     /* released after BTN_HOLD */
} btn_event_t;

typedef struct {
    bool down;
    uint8_t clicks;
    uint16_t change_ms, held_ms, gap_ms;
} button_t;

btn_event_t button_tick(button_t *b, bool pressed);
bool button_idle(const button_t *b);

#endif
