#include <string.h>
#include "hal.h"
#include "music.h"

static const char *const TONES[] = {
    [TONE_START]   = "TONE TE 400 V 64 N C5 L 8 N G5 L 8\r",
    [TONE_STOP]    = "TONE TE 400 V 64 N G5 L 8 N C5 L 8\r",
    [TONE_WARNING] = "TONE TE 400 V 64 N A5 L 8 N R0 L 8 N A5 L 8\r",
    [TONE_ERROR]   = "TONE TE 400 V 64 TI 1 N C4 L 4 N R0 L 16 N C4 L 4\r",
    [TONE_ON]      = "TONE TE 400 V 64 N C5 L 8 N E5 L 8 N G5 L 8\r",
    [TONE_OFF]     = "TONE TE 400 V 64 N G5 L 8 N E5 L 8 N C5 L 8\r",
    [TONE_PAIR]    = "TONE TE 400 V 64 N E5 L 8 N R0 L 8 N E5 L 8 N R0 L 8 N E5 L 8\r",
};

void music_init(music_t *m)
{
    memset(m, 0, sizeof *m);
    /* The module starts by itself when the battery is connected, and it may
       still be on after a restart of this chip. So greet it like a starting
       module: a new one gets its settings, then it is switched off. */
    m->state = MOD_BOOT;
    m->timer = BOOT_WAIT_MS;
}

static void go(music_t *m, mod_state_t state, uint16_t ms)
{
    m->state = state;
    m->timer = ms;
}

static void boot(music_t *m)
{
    hal_sysctrl(true);
    go(m, MOD_PULSE, BOOT_PULSE_MS);
}

static void ready(music_t *m)
{
    go(m, MOD_READY, 0);
    m->tries = 0;
    if (m->pair_ms)
        hal_music_send("DISCOVERABLE ON\r");
}

void music_set_on(music_t *m, bool on)
{
    m->want = on;
    if (on && m->state == MOD_DEAD)
        m->state = MOD_OFF;
    if (!on)
        m->pair_ms = 0;
}

void music_tone(music_t *m, tone_t tone)
{
    if (m->queued < TONE_QUEUE)
        m->queue[m->queued++] = tone;
    else
        m->queue[TONE_QUEUE - 1] = tone;
}

void music_pair(music_t *m)
{
    music_set_on(m, true);
    m->pair_ms = PAIRING_MS;
    if (m->state == MOD_READY)
        hal_music_send("DISCOVERABLE ON\r");
    music_tone(m, TONE_PAIR);
}

/* "<command> <link id> <action>" with a two digit link id */
static void to_link(music_t *m, const char *command, uint8_t id, const char *action)
{
    static const char HEX[] = "0123456789ABCDEF";
    char out[24];
    size_t n = strlen(command);

    if (m->state != MOD_READY || !id)
        return;
    memcpy(out, command, n);
    out[n++] = ' ';
    out[n++] = HEX[id >> 4];
    out[n++] = HEX[id & 15];
    out[n++] = ' ';
    strcpy(out + n, action);
    strcat(out, "\r");
    hal_music_send(out);
}

void music_play_pause(music_t *m)
{
    to_link(m, "MUSIC", m->avrcp, m->playing ? "PAUSE" : "PLAY");
    m->playing = !m->playing;
}

void music_next(music_t *m)     { to_link(m, "MUSIC", m->avrcp, "FORWARD"); }
void music_previous(music_t *m) { to_link(m, "MUSIC", m->avrcp, "BACKWARD"); }
void music_volume(music_t *m, bool up) { to_link(m, "VOLUME", m->a2dp, up ? "UP" : "DOWN"); }

static bool starts(const char *s, const char *prefix)
{
    return strncmp(s, prefix, strlen(prefix)) == 0;
}

/* Link ids are two hex digits: device number, then profile (0 A2DP, 1 AVRCP). */
static uint8_t link_id(const char *s)
{
    if (s[0] < '1' || s[0] > '9' || (s[1] != '0' && s[1] != '1'))
        return 0;
    return (uint8_t)((s[0] - '0') * 16 + (s[1] - '0'));
}

/* Writes the settings a new module needs, then restarts it. */
static void set_up(music_t *m)
{
    hal_music_send("SET NAME=" MODULE_NAME "\r");
    hal_music_send("SET GPIO_CONFIG=OFF OFF 00\r");  /* pin 4 = audio playing */
    hal_music_send("SET AUTOCONN=1 1\r");            /* reconnect the phone */
    hal_music_send("WRITE\r");
    hal_music_send("RESET\r");
    m->set_up = true;
    go(m, MOD_BOOT, BOOT_WAIT_MS);
}

static void line(music_t *m, const char *s)
{
    if (starts(s, "Ready")) {
        if (m->state == MOD_PULSE || m->state == MOD_BOOT || m->state == MOD_PROBE) {
            hal_sysctrl(false);
            hal_music_send("GET NAME\r");
            go(m, MOD_NAME, PROBE_WAIT_MS);
        }
    } else if (m->state == MOD_PROBE && (starts(s, "STATE") || strcmp(s, "OK") == 0)) {
        hal_music_send("GET NAME\r");  /* it was on already */
        go(m, MOD_NAME, PROBE_WAIT_MS);
    } else if (m->state == MOD_NAME && starts(s, "NAME=")) {
        if (strcmp(s + 5, MODULE_NAME) != 0 && !m->set_up)
            set_up(m);
        else
            ready(m);
    } else if (starts(s, "OPEN_OK ")) {
        const char *id = s + 8;
        if (link_id(id) && starts(id + 2, " A2DP")) m->a2dp = link_id(id);
        if (link_id(id) && starts(id + 2, " AVRCP")) m->avrcp = link_id(id);
        m->pair_ms = 0;
    } else if (starts(s, "CLOSE_OK ")) {
        uint8_t id = link_id(s + 9);
        if (id && id == m->a2dp) m->a2dp = 0;
        if (id && id == m->avrcp) m->avrcp = 0;
        m->playing = false;
    } else if (starts(s, "AVRCP_PLAY") || starts(s, "A2DP_STREAM_START")) {
        m->playing = true;
    } else if (starts(s, "AVRCP_PAUSE") || starts(s, "AVRCP_STOP") || starts(s, "A2DP_STREAM_SUSPEND")) {
        m->playing = false;
    }
}

void music_byte(music_t *m, uint8_t byte)
{
    if (byte == '\r' || byte == '\n') {
        if (m->len) {
            m->line[m->len] = 0;
            m->len = 0;
            line(m, m->line);
        }
    } else if (m->len < sizeof m->line - 1) {
        m->line[m->len++] = (char)byte;
    }
}

static void count_down(uint16_t *t)
{
    *t = *t > TICK_MS ? *t - TICK_MS : 0;
}

static void power(music_t *m)
{
    bool needed = m->want || m->queued || m->tone_ms;

    count_down(&m->timer);
    switch (m->state) {
    case MOD_OFF:
        if (needed) {
            m->tries = 0;
            m->set_up = false;
            boot(m);
        }
        break;
    case MOD_PULSE:
        if (!m->timer) {
            hal_sysctrl(false);
            go(m, MOD_BOOT, BOOT_WAIT_MS);
        }
        break;
    case MOD_BOOT:
        if (!m->timer) {
            hal_music_send("STATUS\r");
            go(m, MOD_PROBE, PROBE_WAIT_MS);
        }
        break;
    case MOD_PROBE:
    case MOD_NAME:
        if (!m->timer) {
            if (++m->tries < 2) {
                hal_reset_module(true);
                go(m, MOD_RESET, RESET_HOLD_MS);
            } else {
                m->queued = 0;
                m->want = false;
                go(m, MOD_DEAD, 0);
            }
        }
        break;
    case MOD_RESET:
        if (!m->timer) {
            hal_reset_module(false);
            boot(m);
        }
        break;
    case MOD_READY:
        if (!needed) {
            hal_music_send("POWER OFF OFF\r");
            m->a2dp = m->avrcp = 0;
            m->playing = false;
            go(m, MOD_STOPPING, OFF_WAIT_MS);
        }
        break;
    case MOD_STOPPING:
        if (!m->timer)
            m->state = MOD_OFF;
        break;
    case MOD_DEAD:
        m->queued = 0;
        break;
    }
}

void music_tick(music_t *m, bool playing_pin)
{
    power(m);

    if (m->pair_ms) {
        count_down(&m->pair_ms);
        if (!m->pair_ms)
            hal_music_send("DISCOVERABLE OFF\r");
    }

    count_down(&m->tone_ms);
    if (m->state == MOD_READY && !m->tone_ms && m->queued) {
        hal_music_send(TONES[m->queue[0]]);
        memmove(m->queue, m->queue + 1, --m->queued * sizeof m->queue[0]);
        m->tone_ms = TONE_MS;
    }

    count_down(&m->amp_ms);
    if (m->tone_ms || (m->want && m->state == MOD_READY && playing_pin))
        m->amp_ms = AMP_TAIL_MS;
    hal_amp(m->amp_ms != 0);
}

bool music_off(const music_t *m)
{
    return (m->state == MOD_OFF || m->state == MOD_DEAD) && !m->want && !m->queued && !m->amp_ms;
}
