#include "buttons.h"
#include "hal.h"

btn_event_t button_tick(button_t *b, bool pressed)
{
    /* A change counts only after it has been stable for DEBOUNCE_MS. */
    if (pressed != b->down) {
        b->change_ms += TICK_MS;
        if (b->change_ms > DEBOUNCE_MS) {
            b->change_ms = 0;
            b->down = pressed;
            if (pressed) {
                b->held_ms = 0;
                return BTN_DOWN;
            }
            if (b->held_ms >= HOLD_MS) {
                b->clicks = 0;
                return BTN_RELEASE;
            }
            b->gap_ms = 0;
            if (b->clicks < 3)
                b->clicks++;
            return BTN_NONE;
        }
    } else {
        b->change_ms = 0;
    }

    if (b->down) {
        if (b->held_ms < LONG_HOLD_MS) {
            b->held_ms += TICK_MS;
            if (b->held_ms == HOLD_MS)
                return BTN_HOLD;
            if (b->held_ms == LONG_HOLD_MS)
                return BTN_LONG;
        }
    } else if (b->clicks) {
        b->gap_ms += TICK_MS;
        if (b->gap_ms >= CLICK_GAP_MS) {
            uint8_t n = b->clicks;
            b->clicks = 0;
            return n == 1 ? BTN_CLICK : n == 2 ? BTN_DOUBLE : BTN_TRIPLE;
        }
    }
    return BTN_NONE;
}

bool button_idle(const button_t *b)
{
    return !b->down && !b->clicks && !b->change_ms;
}
