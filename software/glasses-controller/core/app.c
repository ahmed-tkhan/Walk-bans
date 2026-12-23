#include <string.h>
#include "app.h"

void app_init(app_t *a)
{
    memset(a, 0, sizeof *a);
    a->gap_ms = POWER_GAP_MS;
    music_init(&a->music);
    hal_vcam(false);
    hal_amp(false);
    hal_led(false);
    hal_sysctrl(false);
    hal_reset_module(false);
}

/* ---- camera ---- */

/* We may only talk when nobody holds the line down. */
static void say(app_t *a, const char *msg)
{
    char out[LINK_MAX];

    if (a->in.link_low)
        return;          /* the resend timer tries again */
    link_encode(out, msg);
    hal_link_send(out);
    a->resend_ms = 0;
}

static void power(app_t *a, bool on)
{
    if (a->powered && !on)
        a->gap_ms = 0;
    a->powered = on;
    hal_vcam(on);
}

static void enter(app_t *a, cam_state_t s)
{
    a->cam = s;
    a->cam_ms = 0;
    a->quiet_ms = 0;
    a->resend_ms = 0;
}

static void start_camera(app_t *a)
{
    a->hello = a->retried = a->resume = a->again = false;
    enter(a, CAM_STARTING);
}

static void close_camera(app_t *a)
{
    enter(a, CAM_CLOSING);
    a->resend_ms = RESEND_MS;   /* send as soon as the line is free */
}

static void stop_clip(app_t *a)
{
    enter(a, CAM_STOPPING);
    a->resend_ms = RESEND_MS;
}

static void fault(app_t *a)
{
    music_tone(&a->music, TONE_ERROR);
    a->again = false;
    a->led_ms = 0;
}

/* The camera has to go: close it, whatever it is doing. */
static void shut_down(app_t *a)
{
    a->again = false;
    switch (a->cam) {
    case CAM_RECORDING: stop_clip(a); break;
    case CAM_STARTING:
    case CAM_READY:     close_camera(a); break;
    default: break;
    }
}

static void recording(app_t *a)
{
    enter(a, CAM_RECORDING);
    a->clip_ms = 0;
    a->clip_open = true;
    music_tone(&a->music, TONE_START);
}

static void saved(app_t *a)
{
    if (a->clip_open)
        music_tone(&a->music, TONE_STOP);
    a->clip_open = false;
}

static void powered_off(app_t *a, bool failed)
{
    power(a, false);
    if (a->clip_open) {          /* the camera never confirmed the clip */
        a->clip_open = false;
        failed = true;
        fault(a);
    }
    if (a->again)
        start_camera(a);
    else
        enter(a, failed ? CAM_FAULT : CAM_NONE);
}

static void camera_error(app_t *a)
{
    fault(a);
    a->clip_open = false;
    close_camera(a);
}

static void message(app_t *a, const link_msg_t *m)
{
    if (!a->powered)
        return;
    a->quiet_ms = 0;

    if (m->type == MSG_USB) {
        a->clip_open = false;
        a->usb_tried = true;
        enter(a, CAM_USB);
        return;
    }
    switch (a->cam) {
    case CAM_STARTING:
        if (m->type == MSG_HELLO && !a->hello) {
            a->hello = true;
            a->cam_ms = 0;
        } else if (m->type == MSG_REC || m->type == MSG_STAT) {
            recording(a);
        } else if (m->type == MSG_ERR) {
            camera_error(a);
        }
        break;
    case CAM_RECORDING:
        if (m->type == MSG_STAT) {
            a->cam_ms = 0;
            if (m->temp_c >= HOT_C) {
                music_tone(&a->music, TONE_WARNING);
                stop_clip(a);
            } else if (m->seconds >= CLIP_MAX_MS / 1000) {
                stop_clip(a);
            }
        } else if (m->type == MSG_SAVED) {      /* the camera stopped itself */
            saved(a);
            enter(a, CAM_READY);
        } else if (m->type == MSG_HELLO) {      /* the camera restarted */
            music_tone(&a->music, TONE_WARNING);
            a->clip_open = false;
            start_camera(a);
            a->hello = true;
        } else if (m->type == MSG_ERR) {
            camera_error(a);
        }
        break;
    case CAM_STOPPING:
        if (m->type == MSG_SAVED) {
            saved(a);
            enter(a, CAM_READY);
        } else if (m->type == MSG_SAFE) {
            saved(a);
            powered_off(a, false);
        } else if (m->type == MSG_ERR) {
            camera_error(a);
        }
        break;
    case CAM_READY:
        if (m->type == MSG_ERR)
            camera_error(a);
        else if (m->type == MSG_SAFE)
            powered_off(a, false);
        break;
    case CAM_CLOSING:
        if (m->type == MSG_SAFE) {
            saved(a);
            powered_off(a, false);
        } else if (m->type == MSG_SAVED) {
            saved(a);
        } else if (m->type == MSG_HELLO) {
            a->resend_ms = RESEND_MS;           /* it missed OFF while booting */
        }
        break;
    case CAM_USB:
        if (m->type == MSG_SAFE)
            powered_off(a, false);
        else if (m->type == MSG_ERR)
            music_tone(&a->music, TONE_ERROR);
        break;
    case CAM_NONE:
    case CAM_FAULT:
        break;
    }
}

static void camera_tick(app_t *a)
{
    if (a->gap_ms < POWER_GAP_MS)
        a->gap_ms += TICK_MS;
    if (a->cam_ms < 60000u)
        a->cam_ms += TICK_MS;
    if (a->quiet_ms < 60000u)
        a->quiet_ms += TICK_MS;
    if (a->resend_ms < RESEND_MS)
        a->resend_ms += TICK_MS;

    switch (a->cam) {
    case CAM_STARTING:
        if (!a->powered) {
            if (a->gap_ms >= POWER_GAP_MS) {
                power(a, true);
                a->cam_ms = 0;
            }
        } else if (a->cam_ms >= CAMERA_WAIT_MS) {
            a->resume = false;
            power(a, false);
            if (a->retried) {
                fault(a);
                enter(a, CAM_FAULT);
            } else {
                a->retried = true;
                a->hello = false;
                a->cam_ms = 0;
            }
        } else if (a->resume && a->resend_ms >= RESEND_MS) {
            say(a, "START");
        }
        break;
    case CAM_RECORDING:
        a->clip_ms += TICK_MS;
        if (a->clip_ms >= CLIP_MAX_MS) {
            stop_clip(a);
        } else if (a->cam_ms >= STAT_LOST_MS) {
            fault(a);
            close_camera(a);
        }
        break;
    case CAM_STOPPING:
        if (a->cam_ms >= SAVE_WAIT_MS)
            close_camera(a);
        else if (a->resend_ms >= RESEND_MS)
            say(a, "STOP");
        break;
    case CAM_READY:
        if (a->again) {
            start_camera(a);      /* powered already: send START, wait for REC */
            a->hello = a->resume = true;
            a->resend_ms = RESEND_MS;
        } else if (a->cam_ms >= READY_MS || (a->vbus && !a->usb_tried)) {
            close_camera(a);
        }
        break;
    case CAM_CLOSING:
        if (a->quiet_ms >= SILENCE_MS)
            powered_off(a, false);
        else if (a->resend_ms >= RESEND_MS)
            say(a, "OFF");
        break;
    case CAM_FAULT:
        if (a->cam_ms >= FAULT_MS)
            enter(a, CAM_NONE);
        /* fall through */
    case CAM_NONE:
        if (a->vbus && !a->usb_tried && a->gap_ms >= POWER_GAP_MS) {
            a->usb_tried = true;
            power(a, true);
            enter(a, CAM_USB);
        }
        break;
    case CAM_USB:
        if (!a->vbus)
            close_camera(a);
        break;
    }
}

/* ---- buttons and sensors ---- */

static void record_pressed(app_t *a)
{
    if (a->cam == CAM_USB)
        return;
    if (a->cam == CAM_RECORDING) {
        stop_clip(a);
        return;
    }
    if (a->cam == CAM_STARTING) {
        close_camera(a);
        return;
    }
    if (a->folded || a->empty) {
        music_tone(&a->music, TONE_ERROR);
        return;
    }
    switch (a->cam) {
    case CAM_NONE:
    case CAM_FAULT:    start_camera(a); break;
    case CAM_READY:    a->again = true; break;
    case CAM_STOPPING:
    case CAM_CLOSING:  a->again = !a->again; break;
    default: break;
    }
}

static void record_button(app_t *a)
{
    if (a->in.link_low) {
        a->record_high_ms = 0;
        if (a->record_low_ms <= RECORD_PRESS_MS)
            a->record_low_ms += TICK_MS;
        if (a->record_low_ms > RECORD_PRESS_MS && !a->record_down) {
            a->record_down = true;
            record_pressed(a);
        }
    } else {
        a->record_low_ms = 0;
        if (a->record_down) {
            a->record_high_ms += TICK_MS;
            if (a->record_high_ms > DEBOUNCE_MS)
                a->record_down = false;
        }
    }
}

static void music_buttons(app_t *a)
{
    btn_event_t quieter = button_tick(&a->button[0], a->in.button[0]);
    btn_event_t play    = button_tick(&a->button[1], a->in.button[1]);
    btn_event_t louder  = button_tick(&a->button[2], a->in.button[2]);

    if (quieter == BTN_DOWN) music_volume(&a->music, false);
    if (louder == BTN_DOWN)  music_volume(&a->music, true);

    switch (play) {
    case BTN_CLICK:  if (a->music.want) music_play_pause(&a->music); break;
    case BTN_DOUBLE: if (a->music.want) music_next(&a->music); break;
    case BTN_TRIPLE: if (a->music.want) music_previous(&a->music); break;
    case BTN_HOLD:
        a->hold_turned_on = !a->music.want;
        if (a->hold_turned_on) {
            if (a->empty) {
                music_tone(&a->music, TONE_ERROR);
            } else {
                music_set_on(&a->music, true);
                music_tone(&a->music, TONE_ON);
            }
        }
        break;
    case BTN_LONG:
        if (!a->empty) {
            music_pair(&a->music);
            a->hold_turned_on = true;
        }
        break;
    case BTN_RELEASE:
        /* Off happens at release, so that a 6 s hold can still pair. */
        if (!a->hold_turned_on && a->music.want) {
            music_set_on(&a->music, false);
            music_tone(&a->music, TONE_OFF);
        }
        break;
    default:
        break;
    }
}

/* Counts up while cond holds; true once it has held for ms. */
static bool held(uint16_t *t, bool cond, uint16_t ms)
{
    if (!cond)
        *t = 0;
    else if (*t < ms)
        *t += TICK_MS;
    return cond && *t >= ms;
}

static void sensors(app_t *a)
{
    bool was;

    if (held(&a->fold_ms, a->in.folded != a->folded, FOLD_MS)) {
        a->folded = a->in.folded;
        if (a->folded && a->cam != CAM_USB)
            shut_down(a);
    }

    if (held(&a->vbus_ms, a->in.vbus != a->vbus, VBUS_MS)) {
        a->vbus = a->in.vbus;
        if (a->vbus) {
            a->warned = a->empty = false;
            shut_down(a);          /* then it starts again as a drive */
        } else {
            a->usb_tried = false;
        }
    }

    was = a->empty;
    if (held(&a->stop_ms, !a->vbus && !a->empty && a->in.batt_mv < BATT_STOP_MV, BATT_MS))
        a->empty = true;
    if (a->empty && !was) {
        a->warned = true;
        music_tone(&a->music, TONE_WARNING);
        music_set_on(&a->music, false);
        shut_down(a);
    }
    if (held(&a->warn_ms, !a->vbus && !a->warned && a->in.batt_mv < BATT_WARN_MV, BATT_MS)) {
        a->warned = true;
        if (a->cam != CAM_NONE || a->music.want)
            music_tone(&a->music, TONE_WARNING);
    }
}

/* ---- status light ---- */

static void light(app_t *a)
{
    bool on = false;
    uint16_t t;

    a->led_ms = (a->led_ms + TICK_MS) % 3000u;
    t = a->led_ms;

    if (a->cam == CAM_FAULT)
        on = t % 200 < 100;
    else if (a->cam == CAM_RECORDING)
        on = true;
    else if (a->cam == CAM_STARTING || a->cam == CAM_STOPPING || a->cam == CAM_CLOSING)
        on = t % 500 < 250;
    else if (a->vbus) {
        if (a->in.stat1 && a->in.stat2)       on = true;            /* full */
        else if (a->in.stat1)                 on = t < 1500;        /* charging */
        else                                  on = t % 200 < 100;   /* charger fault */
    } else if (a->music.pair_ms)
        on = t % 200 < 100;
    else if (a->music.want)
        on = t < 50 || (a->warned && t >= 200 && t < 250);
    hal_led(on);
}

/* ---- entry points ---- */

void app_tick(app_t *a, const inputs_t *in)
{
    a->in = *in;
    record_button(a);
    music_buttons(a);
    sensors(a);
    camera_tick(a);
    music_tick(&a->music, a->in.playing);
    light(a);
}

void app_link_byte(app_t *a, uint8_t byte)
{
    link_msg_t m;

    a->record_low_ms = 0;          /* a talking line is not a held button */
    if (link_rx_byte(&a->rx, byte, &m))
        message(a, &m);
}

void app_music_byte(app_t *a, uint8_t byte)
{
    music_byte(&a->music, byte);
}

app_state_t app_state(const app_t *a)
{
    switch (a->cam) {
    case CAM_STARTING:  return APP_CAMERA_STARTING;
    case CAM_RECORDING: return APP_RECORDING;
    case CAM_STOPPING:  return APP_CAMERA_STOPPING;
    case CAM_READY:     return APP_CAMERA_READY;
    case CAM_CLOSING:   return APP_CAMERA_CLOSING;
    case CAM_USB:       return APP_USB;
    case CAM_FAULT:     return APP_FAULT;
    case CAM_NONE:      break;
    }
    if (a->vbus)        return APP_CHARGING;
    if (a->music.want)  return APP_MUSIC;
    return APP_OFF;
}

bool app_can_sleep(const app_t *a)
{
    return a->cam == CAM_NONE && !a->vbus && !a->in.vbus && !a->in.link_low &&
           !a->record_down && music_off(&a->music) &&
           !a->in.button[0] && !a->in.button[1] && !a->in.button[2] &&
           button_idle(&a->button[0]) && button_idle(&a->button[1]) &&
           button_idle(&a->button[2]);
}
