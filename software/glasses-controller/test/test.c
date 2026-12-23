/* Runs the core against a pretend camera board and music module. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "app.h"

/* ---- the pretend world ---- */

#define QUEUE 64
typedef struct { uint32_t at; char text[64]; } event_t;

static struct {
    app_t app;
    inputs_t in;
    uint32_t now;

    /* outputs of the controller */
    bool vcam, amp, led, sys, rst;
    int power_ups;
    uint32_t vcam_off_at;

    /* camera board */
    bool cam_dead, cam_no_rec, cam_no_safe, cam_usb_broken;
    int cam_lose_stop;          /* ignore this many STOPs */
    bool cam_recording;
    uint32_t rec_since, stat_at;
    int temp;
    int got_stop, got_start, got_off;
    event_t cam_q[QUEUE];
    char link_out[QUEUE];       /* what the controller said this tick */

    /* music module */
    bool mod_on, mod_dead;
    char name[32];
    uint32_t rst_since, tone_at;
    int writes, boots;
    int tones[7];
    char cmds[4096];
    event_t mod_q[QUEUE];
} w;

static int checks, failures;
#define CHECK(x) do { checks++; if (!(x)) { failures++; \
    printf("FAIL line %d: %s (t=%lu state=%d)\n", __LINE__, #x, \
           (unsigned long)w.now, (int)app_state(&w.app)); } } while (0)

static void later(event_t *q, uint32_t ms, const char *text)
{
    for (int i = 0; i < QUEUE; i++) {
        if (!q[i].text[0]) {
            q[i].at = w.now + ms;
            snprintf(q[i].text, sizeof q[i].text, "%s", text);
            return;
        }
    }
}

/* One queued line at a time, oldest first. */
static bool due(event_t *q, char *out)
{
    int best = -1;
    for (int i = 0; i < QUEUE; i++)
        if (q[i].text[0] && q[i].at <= w.now && (best < 0 || q[i].at < q[best].at))
            best = i;
    if (best < 0)
        return false;
    strcpy(out, q[best].text);
    q[best].text[0] = 0;
    return true;
}

static void cam_say(uint32_t ms, const char *msg) { later(w.cam_q, ms, msg); }

void hal_vcam(bool on)
{
    if (on == w.vcam)
        return;
    w.vcam = on;
    memset(w.cam_q, 0, sizeof w.cam_q);
    w.cam_recording = false;
    if (!on) {
        w.vcam_off_at = w.now;
        return;
    }
    w.power_ups++;
    if (w.cam_dead)
        return;
    if (w.in.vbus) {
        if (!w.cam_usb_broken)
            cam_say(1500, "USB");
        return;
    }
    cam_say(1500, "HELLO");
    if (!w.cam_no_rec)
        cam_say(2500, "REC");
}

void hal_amp(bool on) { w.amp = on; }
void hal_led(bool on) { w.led = on; }

void hal_sysctrl(bool high)
{
    if (high && !w.sys && !w.mod_dead) {
        if (!w.mod_on)
            later(w.mod_q, 600, "Ready");
        w.mod_on = true;       /* a real one may switch off when already on */
    }
    w.sys = high;
}

void hal_reset_module(bool hold)
{
    if (hold && !w.rst)
        w.rst_since = w.now;
    if (!hold && w.rst && w.now - w.rst_since > 1800)
        w.mod_on = false;
    w.rst = hold;
}

void hal_link_send(const char *line)
{
    CHECK(!w.in.link_low);
    strncat(w.link_out, line, sizeof w.link_out - strlen(w.link_out) - 1);
}

static const char *const TONE_NAMES[] = {
    "N C5 L 8 N G5", "N G5 L 8 N C5", "N A5", "N C4", "N C5 L 8 N E5", "N G5 L 8 N E5", "N E5 L 8 N R0"
};

void hal_music_send(const char *line)
{
    if (!w.mod_on || w.mod_dead)
        return;
    CHECK(strchr(line, '\r') != NULL);
    if (strlen(w.cmds) + strlen(line) >= sizeof w.cmds)
        w.cmds[0] = 0;
    strcat(w.cmds, line);
    if (!strncmp(line, "GET NAME", 8)) {
        char r[40];
        snprintf(r, sizeof r, "NAME=%s", w.name);
        later(w.mod_q, 20, r);
    } else if (!strncmp(line, "SET NAME=", 9)) {
        snprintf(w.name, sizeof w.name, "%.*s", (int)strlen(line) - 10, line + 9);
    } else if (!strncmp(line, "WRITE", 5)) {
        w.writes++;
    } else if (!strncmp(line, "RESET", 5)) {
        later(w.mod_q, 600, "Ready");
        w.boots++;
    } else if (!strncmp(line, "POWER OFF", 9)) {
        w.mod_on = false;
    } else if (!strncmp(line, "STATUS", 6)) {
        later(w.mod_q, 20, "STATE CONNECTABLE[ON]");
    } else if (!strncmp(line, "TONE ", 5)) {
        for (int i = 0; i < 7; i++)
            if (strstr(line, TONE_NAMES[i])) {
                w.tones[i]++;
                w.tone_at = w.now;
                break;
            }
    }
}

static void feed_link(const char *s) { while (*s) app_link_byte(&w.app, (uint8_t)*s++); }
static void feed_music(const char *s)
{
    while (*s) app_music_byte(&w.app, (uint8_t)*s++);
    app_music_byte(&w.app, '\r');
}

static void cam_hears(const char *line)
{
    if (!w.vcam || w.cam_dead)
        return;
    if (strstr(line, " STOP\n")) {
        w.got_stop++;
        if (w.cam_lose_stop) {
            w.cam_lose_stop--;
            return;
        }
        w.cam_recording = false;
        cam_say(400, "SAVED");
    } else if (strstr(line, " START\n")) {
        w.got_start++;
        cam_say(300, "REC");
    } else if (strstr(line, " OFF\n")) {
        w.got_off++;
        w.cam_recording = false;
        memset(w.cam_q, 0, sizeof w.cam_q);
        if (!w.cam_no_safe)
            cam_say(500, "SAFE");
    }
}

static void step(void)
{
    char s[64], line[LINK_MAX];

    w.now += TICK_MS;
    while (due(w.cam_q, s)) {
        if (!strcmp(s, "REC")) {
            w.cam_recording = true;
            w.rec_since = w.now;
            w.stat_at = w.now + 5000;
        }
        link_encode(line, s);
        if (!w.in.link_low)
            feed_link(line);
    }
    if (w.cam_recording && w.now >= w.stat_at) {
        char stat[32];
        w.stat_at += 5000;
        snprintf(stat, sizeof stat, "STAT %lu 90 %d",
                 (unsigned long)(w.now - w.rec_since) / 1000, w.temp);
        cam_say(0, stat);
    }
    while (due(w.mod_q, s))
        feed_music(s);

    app_tick(&w.app, &w.in);

    if (w.link_out[0]) {
        char copy[QUEUE];
        strcpy(copy, w.link_out);
        w.link_out[0] = 0;
        feed_link(copy);            /* one wire: we hear ourselves */
        cam_hears(copy);
    }
}

static void run(uint32_t ms) { for (uint32_t t = 0; t < ms; t += TICK_MS) step(); }

/* The battery is connected. The module starts by itself, as its data sheet says. */
static void power_up(const char *name)
{
    memset(&w, 0, sizeof w);
    w.in.batt_mv = 4000;
    w.in.stat1 = w.in.stat2 = true;
    w.temp = 40;
    strcpy(w.name, name);
    w.mod_on = true;
    later(w.mod_q, 600, "Ready");
    app_init(&w.app);
}

/* Everything is off and has settled. */
#define SETTLED 3000
static void reset(void)
{
    power_up(MODULE_NAME);
    run(SETTLED);
    w.cmds[0] = 0;
    w.writes = w.boots = 0;
}

static void record(void) { w.in.link_low = true; run(150); w.in.link_low = false; run(100); }
static void hold(int button, uint32_t ms) { w.in.button[button] = true; run(ms); w.in.button[button] = false; run(100); }
static void click(int n) { while (n--) hold(1, 80); run(600); }
static void start_recording(void) { reset(); record(); run(3000); }
static void usb(bool in) { w.in.vbus = in; run(300); }

/* ---- what the owner does ---- */

static void test_record_and_stop(void)
{
    reset();
    CHECK(app_state(&w.app) == APP_OFF && app_can_sleep(&w.app) && !w.vcam && !w.amp);
    record();
    CHECK(w.vcam && app_state(&w.app) == APP_CAMERA_STARTING);
    run(3000);
    CHECK(app_state(&w.app) == APP_RECORDING && w.led);
    CHECK(w.tones[TONE_START] == 1 && w.tone_at < SETTLED + 3500);
    run(30000);
    CHECK(app_state(&w.app) == APP_RECORDING && !w.amp && !w.mod_on);
    record();
    run(2000);
    CHECK(w.got_stop == 1 && app_state(&w.app) == APP_CAMERA_READY && w.tones[TONE_STOP] == 1);
    run(17500);
    CHECK(w.vcam);
    run(2500);
    CHECK(!w.vcam && w.got_off == 1 && app_state(&w.app) == APP_OFF);
    run(2000);
    CHECK(app_can_sleep(&w.app) && !w.mod_on && !w.amp && w.tones[TONE_ERROR] == 0);
}

static void test_record_again_while_ready(void)
{
    start_recording();
    record(); run(3000);
    record(); run(1500);
    CHECK(w.got_start == 1 && app_state(&w.app) == APP_RECORDING);
    CHECK(w.tones[TONE_START] == 2 && w.power_ups == 1);
}

static void test_press_while_closing_restarts(void)
{
    start_recording();
    record(); run(3000);
    w.cam_no_safe = true;
    run(19000);
    CHECK(app_state(&w.app) == APP_CAMERA_CLOSING);
    record();
    run(9000);
    CHECK(w.power_ups == 2 && app_state(&w.app) == APP_RECORDING);
}

static void test_music_on_off_pair_and_clicks(void)
{
    reset();
    hold(1, 2300);
    run(2000);
    CHECK(app_state(&w.app) == APP_MUSIC && w.mod_on && w.tones[TONE_ON] == 1);
    feed_music("OPEN_OK 10 A2DP 30D875EB8C1C");
    feed_music("OPEN_OK 11 AVRCP 30D875EB8C1C");
    w.cmds[0] = 0;
    click(1);
    CHECK(strstr(w.cmds, "MUSIC 11 PLAY\r"));
    feed_music("AVRCP_PLAY 11");
    w.in.playing = true; run(200);
    CHECK(w.amp);
    click(1);
    CHECK(strstr(w.cmds, "MUSIC 11 PAUSE\r"));
    w.in.playing = false; run(1000);
    CHECK(!w.amp);
    w.cmds[0] = 0; click(2);
    CHECK(strstr(w.cmds, "MUSIC 11 FORWARD\r") && !strstr(w.cmds, "PLAY"));
    w.cmds[0] = 0; click(3);
    CHECK(strstr(w.cmds, "MUSIC 11 BACKWARD\r") && !strstr(w.cmds, "FORWARD"));
    hold(0, 100); hold(2, 100);
    CHECK(strstr(w.cmds, "VOLUME 10 DOWN\r") && strstr(w.cmds, "VOLUME 10 UP\r"));

    hold(1, 2300);                          /* off */
    run(3000);
    CHECK(app_state(&w.app) == APP_OFF && w.tones[TONE_OFF] == 1 && !w.mod_on && !w.amp);
    CHECK(app_can_sleep(&w.app));

    w.cmds[0] = 0;
    hold(1, 6300);                          /* from off: on, then pairing */
    run(2000);
    CHECK(app_state(&w.app) == APP_MUSIC && w.tones[TONE_PAIR] == 1);
    CHECK(strstr(w.cmds, "DISCOVERABLE ON\r"));
    run(PAIRING_MS);
    CHECK(strstr(w.cmds, "DISCOVERABLE OFF\r") && app_state(&w.app) == APP_MUSIC);
    w.cmds[0] = 0;
    hold(1, 6300);                          /* while on: pairs, stays on */
    CHECK(app_state(&w.app) == APP_MUSIC && strstr(w.cmds, "DISCOVERABLE ON\r"));
}

static void test_module_starts_with_the_battery(void)
{
    power_up(MODULE_NAME);
    run(500);
    CHECK(w.mod_on && !app_can_sleep(&w.app));
    run(2500);
    CHECK(!w.mod_on && w.writes == 0 && app_can_sleep(&w.app));
    CHECK(strstr(w.cmds, "POWER OFF OFF\r") != NULL && !w.amp);
    power_up("AA-010209");                  /* new: settings first, then off */
    run(6000);
    CHECK(!w.mod_on && w.writes == 1 && !strcmp(w.name, "Glasses") && app_can_sleep(&w.app));
    power_up(MODULE_NAME);                  /* the chip restarted during music */
    memset(w.mod_q, 0, sizeof w.mod_q);
    run(8000);
    CHECK(!w.mod_on && app_can_sleep(&w.app));
    power_up(MODULE_NAME);                  /* pressed while it still starts */
    run(200);
    hold(1, 2300);
    run(3000);
    CHECK(w.mod_on && w.app.music.state == MOD_READY && w.tones[TONE_ON] == 1);
}

static void test_new_module_is_set_up_once(void)
{
    reset();
    strcpy(w.name, "AA-010209");
    hold(1, 2300);
    run(3000);
    CHECK(!strcmp(w.name, "Glasses") && w.writes == 1 && w.boots == 1);
    CHECK(strstr(w.cmds, "SET GPIO_CONFIG=OFF OFF 00\r") && w.tones[TONE_ON] == 1);
    hold(1, 2300); run(3000);
    hold(1, 2300); run(3000);
    CHECK(w.writes == 1);
}

static void test_module_already_on_and_module_dead(void)
{
    reset();
    w.mod_on = true;                        /* no "Ready" will come */
    hold(1, 2300);
    run(6000);
    CHECK(w.app.music.state == MOD_READY && w.tones[TONE_ON] == 1);
    reset();
    w.mod_dead = true;
    hold(1, 2300);
    run(20000);
    CHECK(w.app.music.state == MOD_DEAD && app_state(&w.app) == APP_OFF && app_can_sleep(&w.app));
    record(); run(3000);                    /* recording still works, without tones */
    CHECK(app_state(&w.app) == APP_RECORDING);
}

static void test_usb(void)
{
    reset();
    w.in.stat2 = false;
    usb(true);
    run(2000);
    CHECK(app_state(&w.app) == APP_USB && w.vcam && !app_can_sleep(&w.app));
    record(); run(1000);
    CHECK(app_state(&w.app) == APP_USB && w.got_stop == 0);
    usb(false);
    run(2000);
    CHECK(!w.vcam && w.got_off == 1 && app_state(&w.app) == APP_OFF);

    usb(true);                              /* camera closes the drive itself */
    run(2000);
    cam_say(0, "SAFE");
    run(8000);
    CHECK(!w.vcam && app_state(&w.app) == APP_CHARGING);
}

static void test_usb_while_recording(void)
{
    start_recording();
    usb(true);
    run(6000);
    CHECK(w.got_stop == 1 && w.got_off == 1 && w.tones[TONE_STOP] == 1);
    CHECK(app_state(&w.app) == APP_USB && w.power_ups == 2);
}

static void test_usb_while_starting(void)
{
    reset();
    record();
    usb(true);
    run(12000);
    CHECK(app_state(&w.app) == APP_USB && w.power_ups == 2);
}

/* ---- messages and errors ---- */

static void test_camera_never_answers(void)
{
    reset();
    w.cam_dead = true;
    record();
    run(5500);
    CHECK(w.power_ups == 1 && w.vcam);
    run(2000);
    CHECK(w.power_ups == 2 && w.tones[TONE_ERROR] == 0);
    run(6000);
    CHECK(!w.vcam && w.tones[TONE_ERROR] == 1 && app_state(&w.app) == APP_FAULT);
    run(6000);
    CHECK(app_state(&w.app) == APP_OFF && app_can_sleep(&w.app) && w.power_ups == 2);
}

static void test_hello_without_rec_then_ok(void)
{
    reset();
    w.cam_no_rec = true;
    record();
    run(4000);
    w.cam_no_rec = false;
    run(8000);
    CHECK(w.power_ups == 2 && app_state(&w.app) == APP_RECORDING && w.tones[TONE_ERROR] == 0);
}

static void test_rec_lost_stat_rescues(void)
{
    reset();
    w.cam_no_rec = true;
    record();
    run(3000);
    cam_say(0, "STAT 1 90 40");
    run(100);
    CHECK(app_state(&w.app) == APP_RECORDING);
}

static void test_stop_resent_and_saved_lost(void)
{
    start_recording();
    w.cam_lose_stop = 2;
    record(); run(4000);
    CHECK(w.got_stop == 3 && app_state(&w.app) == APP_CAMERA_READY);

    start_recording();
    w.cam_lose_stop = 100;                  /* STOP never works, OFF does */
    record(); run(10000);
    CHECK(!w.vcam && w.tones[TONE_STOP] == 1 && w.tones[TONE_ERROR] == 0);
}

static void test_off_without_safe(void)
{
    start_recording();
    record(); run(2000);
    w.cam_no_safe = true;
    run(18500);
    CHECK(app_state(&w.app) == APP_CAMERA_CLOSING);
    run(3000);
    CHECK(w.vcam);                          /* not before 5 s of silence */
    run(3000);
    CHECK(!w.vcam && w.got_off >= 4);
}

static void test_camera_dies_while_recording(void)
{
    start_recording();
    w.cam_dead = true;
    w.cam_recording = false;
    run(30000);
    CHECK(!w.vcam && w.tones[TONE_ERROR] >= 1);
}

static void test_errors(void)
{
    for (int n = 1; n <= 5; n++) {
        char msg[8];
        snprintf(msg, sizeof msg, "ERR %d", n);
        start_recording();
        w.cam_recording = false;
        cam_say(0, msg);
        run(4000);
        CHECK(w.tones[TONE_ERROR] == 1 && !w.vcam && w.got_off == 1);

        reset();
        w.cam_no_rec = true;
        record(); run(2000);
        cam_say(0, msg);
        run(4000);
        CHECK(w.tones[TONE_ERROR] == 1 && !w.vcam && w.power_ups == 1);
    }
}

static void test_camera_stops_itself_and_restarts(void)
{
    start_recording();
    w.cam_recording = false;
    cam_say(0, "SAVED");
    run(1000);
    CHECK(app_state(&w.app) == APP_CAMERA_READY && w.tones[TONE_STOP] == 1);

    start_recording();
    cam_say(0, "HELLO");                    /* it rebooted */
    cam_say(1000, "REC");
    run(3000);
    CHECK(app_state(&w.app) == APP_RECORDING && w.tones[TONE_WARNING] == 1);
}

static void test_limits(void)
{
    start_recording();
    run(590000);
    CHECK(app_state(&w.app) == APP_RECORDING);
    run(15000);
    CHECK(w.got_stop == 1 && w.tones[TONE_STOP] == 1);

    start_recording();
    w.temp = HOT_C;
    run(9000);
    CHECK(w.got_stop == 1 && w.tones[TONE_WARNING] == 1 && w.tones[TONE_STOP] == 1);

    start_recording();
    w.in.folded = true;
    run(3000);
    CHECK(w.got_stop == 1 && app_state(&w.app) == APP_CAMERA_READY);
    record(); run(1500);
    CHECK(w.got_start == 0 && w.tones[TONE_ERROR] == 1);

    start_recording();
    w.in.batt_mv = 3690; run(8000);
    CHECK(app_state(&w.app) == APP_RECORDING && w.tones[TONE_WARNING] == 1);
    w.in.batt_mv = 3500; run(2000);
    w.in.batt_mv = 3690; run(2000);         /* a short dip does nothing */
    CHECK(app_state(&w.app) == APP_RECORDING);
    w.in.batt_mv = 3550; run(8000);
    CHECK(w.got_stop == 1 && w.tones[TONE_WARNING] == 2);
    run(30000);
    record(); run(2000);
    CHECK(!w.vcam && w.power_ups == 1);
    hold(1, 2300);
    CHECK(app_state(&w.app) != APP_MUSIC);
    usb(true); usb(false); w.in.batt_mv = 4000;
    run(9000); record(); run(3000);
    CHECK(app_state(&w.app) == APP_RECORDING);
}

/* ---- noise ---- */

static void test_bad_lines(void)
{
    link_rx_t rx = {0};
    link_msg_t m;
    char good[LINK_MAX];
    const char *bad[] = {"00 SAVED\n", "SAVED\n", "\n", "ZZ SAFE\n", "6E STAT 1 2\n"};
    bool got = false;

    link_encode(good, "STAT 12 34 -5");
    for (const char *p = good; *p; p++) got |= link_rx_byte(&rx, (uint8_t)*p, &m);
    CHECK(got && m.seconds == 12 && m.minutes_free == 34 && m.temp_c == -5);
    for (size_t i = 0; i < sizeof bad / sizeof bad[0]; i++)
        for (const char *p = bad[i]; *p; p++) CHECK(!link_rx_byte(&rx, (uint8_t)*p, &m));
    for (size_t skip = 0; skip + 1 < strlen(good); skip++)   /* every lost byte */
        for (size_t i = 0; i < strlen(good); i++)
            if (i != skip) CHECK(!link_rx_byte(&rx, (uint8_t)good[i], &m));
    for (int i = 0; i < 100; i++) CHECK(!link_rx_byte(&rx, 'A', &m));
    link_rx_byte(&rx, '\n', &m);
    const char *odd[] = {"STAT", "STAT 1 2 x", "STAT 1 2 3 4", "ERR 0", "ERR 9", "STOP", "STAT 99999999999 1 1"};
    for (size_t i = 0; i < sizeof odd / sizeof odd[0]; i++) {
        link_encode(good, odd[i]);
        for (const char *p = good; *p; p++) CHECK(!link_rx_byte(&rx, (uint8_t)*p, &m));
    }
}

static void test_bounce(void)
{
    reset();
    for (int i = 0; i < 20; i++) {          /* too short to count */
        w.in.link_low = true; run(20); w.in.link_low = false; run(20);
        w.in.button[1] = true; run(20); w.in.button[1] = false; run(20);
    }
    run(1000);
    CHECK(app_state(&w.app) == APP_OFF && w.power_ups == 0 && app_can_sleep(&w.app));
    for (int i = 0; i < 5; i++) {           /* a bouncing press is one press */
        w.in.link_low = true; run(10); w.in.link_low = false; run(10);
    }
    record();
    CHECK(w.power_ups == 1);
}

/* Anything at all, in any order: it must not crash, never talk over a pressed
   button, and always be able to get back to off. */
static void test_random(void)
{
    srand(1);
    for (int round = 0; round < 50; round++) {
        reset();
        for (int i = 0; i < 2000; i++) {
            int r = rand() % 100;
            if (r < 6) w.in.link_low = !w.in.link_low;
            else if (r < 14) w.in.button[rand() % 3] ^= 1;
            else if (r == 14) w.in.vbus ^= 1;
            else if (r == 15) w.in.folded ^= 1;
            else if (r == 16) w.in.batt_mv = (uint16_t)(3400 + rand() % 800);
            else if (r == 17) w.cam_dead ^= 1;
            else if (r < 25) app_link_byte(&w.app, (uint8_t)rand());
            else if (r < 28) app_music_byte(&w.app, (uint8_t)rand());
            else if (r == 28) cam_say(0, "ERR 3");
            else if (r == 29) cam_say(0, "HELLO");
            else if (r == 30) cam_say(0, "USB");
            run(10u * (1 + (uint32_t)(rand() % 50)));
        }
        memset(w.in.button, 0, sizeof w.in.button);
        w.in.link_low = w.in.vbus = w.in.folded = false;
        w.in.batt_mv = 4000;
        w.cam_dead = false;
        run(700000);                        /* longest: one full clip */
        if (w.app.music.want) hold(1, 2300);
        run(30000);
        CHECK(!w.vcam && !w.amp && app_can_sleep(&w.app));
    }
}

int main(void)
{
    test_record_and_stop();
    test_record_again_while_ready();
    test_press_while_closing_restarts();
    test_music_on_off_pair_and_clicks();
    test_module_starts_with_the_battery();
    test_new_module_is_set_up_once();
    test_module_already_on_and_module_dead();
    test_usb();
    test_usb_while_recording();
    test_usb_while_starting();
    test_camera_never_answers();
    test_hello_without_rec_then_ok();
    test_rec_lost_stat_rescues();
    test_stop_resent_and_saved_lost();
    test_off_without_safe();
    test_camera_dies_while_recording();
    test_errors();
    test_camera_stops_itself_and_restarts();
    test_limits();
    test_bad_lines();
    test_bounce();
    test_random();
    printf("%d checks, %d failures\n", checks, failures);
    return failures != 0;
}
