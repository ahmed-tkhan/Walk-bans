/* SPDX-License-Identifier: MIT
 * Records from power-on; talks to the controller over LINK (see LINK in the design notes).
 * Threads: video and sound fill a queue, the main thread writes, one serves LINK so that
 * a slow card never silences it, one logs motion. Only the writer feeds the watchdog.
 * Settings come from the environment, see recorder.conf. */
#define _GNU_SOURCE
#include "audio.h"
#include "camera.h"
#include "ctl.h"
#include "gyro.h"
#include "link.h"
#include "mp4.h"

#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mount.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>

#define QUEUE_MAX (4u << 20)
#define RESERVE_MB 200
#define READY_US 20000000LL            /* camera keeps streaming this long after STOP */

enum { ERR_NO_CARD = 1, ERR_FULL, ERR_CAMERA, ERR_HOT, ERR_WRITE };

static const char *env(const char *name, const char *fallback)
{
    const char *v = getenv(name);
    return v && *v ? v : fallback;
}
static int envi(const char *name, int fallback) { return atoi(env(name, "0")) ? atoi(env(name, "0")) : fallback; }

static int64_t now_us(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1000000LL + t.tv_nsec / 1000;
}

/* ---- queue ---- */
typedef struct packet { struct packet *next; int video, key; int64_t pts; size_t len; uint8_t d[]; } packet_t;
static packet_t *head, *tail;
static size_t queued;
static int dropping;
static pthread_mutex_t q_lock = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t q_cond;

static void push(int video, const uint8_t *d, size_t len, int64_t pts, int key)
{
    pthread_mutex_lock(&q_lock);
    if (video && dropping && key && queued + len <= QUEUE_MAX) dropping = 0;
    if (queued + len > QUEUE_MAX || (video && dropping)) {
        /* a slow card: lose video up to the next key frame, never stall the encoder */
        if (video && !dropping) { dropping = 1; fprintf(stderr, "queue full, dropping\n"); }
    } else {
        packet_t *p = malloc(sizeof *p + len);
        if (p) {
            *p = (packet_t){ NULL, video, key, pts, len };
            memcpy(p->d, d, len);
            if (tail) tail->next = p; else head = p;
            tail = p;
            queued += len;
            pthread_cond_signal(&q_cond);
        }
    }
    pthread_mutex_unlock(&q_lock);
}
static void on_video(const uint8_t *d, size_t n, int64_t pts, int key) { push(1, d, n, pts, key); }
static void on_audio(const uint8_t *d, size_t n, int64_t pts) { push(0, d, n, pts, 0); }

static packet_t *pop(void)
{
    struct timespec until;
    clock_gettime(CLOCK_MONOTONIC, &until);
    until.tv_nsec += 100000000;
    if (until.tv_nsec >= 1000000000) { until.tv_sec++; until.tv_nsec -= 1000000000; }
    pthread_mutex_lock(&q_lock);
    while (!head && pthread_cond_timedwait(&q_cond, &q_lock, &until) != ETIMEDOUT) { }
    packet_t *p = head;
    if (p) {
        head = p->next;
        if (!head) tail = NULL;
        queued -= p->len;
    }
    pthread_mutex_unlock(&q_lock);
    return p;
}

/* ---- LINK ---- */
static int uart = -1;
static pthread_mutex_t link_lock = PTHREAD_MUTEX_INITIALIZER;
/* shared between the writer and the LINK thread, under link_lock */
static struct {
    char command[8];                    /* newest from the controller, not yet acted on */
    int recording;                      /* REC sent, clip open */
    int64_t beat, since, before;        /* writer alive; start of clip; recorded before it */
    long free_min;
    int temp;
} shared;

static void uart_open(const char *path)
{
    uart = open(path, O_RDWR | O_NOCTTY | O_NONBLOCK | O_CLOEXEC);
    if (uart < 0) { perror(path); return; }
    struct termios t;
    tcgetattr(uart, &t);
    cfmakeraw(&t);
    cfsetspeed(&t, B9600);
    t.c_cflag |= CLOCAL | CREAD;
    t.c_cflag &= ~(CSTOPB | PARENB | CRTSCTS);
    tcsetattr(uart, TCSANOW, &t);
    tcflush(uart, TCIOFLUSH);
}

static void say(const char *msg)
{
    char line[64];
    int n = link_format(line, sizeof line, msg);
    fprintf(stderr, "link> %s\n", msg);
    if (uart >= 0 && n > 0 && write(uart, line, n) != n) perror("link");  /* one write, never interleaved */
}
static void say_error(int code) { char m[16]; snprintf(m, sizeof m, "ERR %d", code); say(m); }

static void *link_thread(void *arg)
{
    (void)arg;
    link_rx_t rx = { 0 };
    int64_t last_stat = 0;
    for (;;) {
        char c;
        const char *m;
        while (read(uart, &c, 1) == 1) {
            /* one wire: we also hear ourselves, so only the controller's words count */
            if (!(m = link_byte(&rx, c)) || (strcmp(m, "STOP") && strcmp(m, "START") && strcmp(m, "OFF"))) continue;
            pthread_mutex_lock(&link_lock);
            if (strcmp(shared.command, "OFF")) snprintf(shared.command, sizeof shared.command, "%s", m);
            pthread_mutex_unlock(&link_lock);
        }
        int64_t now = now_us();
        char line[64] = "";
        pthread_mutex_lock(&link_lock);
        if (!shared.recording) last_stat = now;
        else if (ctl_stat_due(now, last_stat, shared.beat)) {
            last_stat = now;
            snprintf(line, sizeof line, "STAT %lld %ld %d",
                     (long long)(shared.before + now - shared.since) / 1000000, shared.free_min, shared.temp);
        }
        pthread_mutex_unlock(&link_lock);
        if (*line) say(line);
        usleep(50000);
    }
    return NULL;
}

static void take_command(char *out)
{
    pthread_mutex_lock(&link_lock);
    memcpy(out, shared.command, sizeof shared.command);
    shared.command[0] = 0;
    shared.beat = now_us();
    pthread_mutex_unlock(&link_lock);
}

static void set_recording(int on, int64_t since)
{
    pthread_mutex_lock(&link_lock);
    if (!on && shared.recording) shared.before += now_us() - shared.since;
    shared.recording = on;
    if (on) shared.since = since;
    pthread_mutex_unlock(&link_lock);
}

/* ---- card and files ---- */
static char card_dir[128], clip_dir[160];

static int mounted(void)
{
    char line[256], dev[64], dir[128];
    int found = 0;
    FILE *f = fopen("/proc/mounts", "r");
    while (f && fgets(line, sizeof line, f))
        if (sscanf(line, "%63s %127s", dev, dir) == 2 && !strcmp(dir, card_dir)) found = 1;
    if (f) fclose(f);
    return found;
}

static int card_mount(void)
{
    const char *dev = env("CARD_DEV", "/dev/mmcblk1p1");
    mkdir(card_dir, 0755);
    for (int i = 0; !mounted(); i++) {
        if (!mount(dev, card_dir, "vfat", MS_NOATIME, "")) break;
        if (i >= 30) return -1;
        usleep(100000);                 /* the card may still be probing */
    }
    char dcim[160];
    snprintf(dcim, sizeof dcim, "%s/DCIM", card_dir);
    mkdir(dcim, 0755);
    mkdir(clip_dir, 0755);
    return 0;
}

static long free_mb(void)
{
    struct statvfs s;
    return statvfs(card_dir, &s) ? 0 : (long)((uint64_t)s.f_bavail * s.f_frsize >> 20);
}

static int clip_number(const char *name)
{
    int n;
    char end;
    return sscanf(name, "GLAS%4d.MP%c", &n, &end) == 2 ? n : 0;
}

static int last_number(void)
{
    int max = 0;
    DIR *d = opendir(clip_dir);
    for (struct dirent *e; d && (e = readdir(d));)
        if (clip_number(e->d_name) > max) max = clip_number(e->d_name);
    if (d) closedir(d);
    return max;
}

static void clip_path(char *out, size_t max, int n, const char *ext)
{
    snprintf(out, max, "%s/GLAS%04d.%s", clip_dir, n, ext);
}

/* Finishes a clip a power cut left open. A finished file is only looked at. */
static void repair(int n)
{
    char p[300];
    clip_path(p, sizeof p, n, "MP4");
    if (n > 0 && mp4_repair(p) == 0) unlink(p);      /* not one full fragment inside */
}

static void repair_all(void)
{
    DIR *d = opendir(clip_dir);
    for (struct dirent *e; d && (e = readdir(d));)
        repair(clip_number(e->d_name));
    if (d) closedir(d);
}

/* ---- machine ---- */
static int chip_temperature(void)
{
    int milli = 0;
    FILE *f = fopen("/sys/class/thermal/thermal_zone0/temp", "r");
    if (f) { if (fscanf(f, "%d", &milli) != 1) milli = 0; fclose(f); }
    return milli / 1000;
}

static int usb_present(void)
{
    const char *gpio = getenv("USB_GPIO");     /* sysfs number of the pin that sees 5 V */
    if (!gpio || !*gpio) return 0;
    char p[96], c = '0';
    FILE *f = fopen("/sys/class/gpio/export", "w");
    if (f) { fputs(gpio, f); fclose(f); }
    snprintf(p, sizeof p, "/sys/class/gpio/gpio%s/value", gpio);
    if ((f = fopen(p, "r"))) { if (fread(&c, 1, 1, f) != 1) c = '0'; fclose(f); }
    return c == '1';
}

static volatile sig_atomic_t quit;
static void on_signal(int s) { (void)s; quit = 1; }

/* ---- clips ---- */
static mp4_cfg_t mp4_cfg;
static mp4_t *clip;
static int clip_no, told_rec, kbps = 12000;
static int64_t clip_start;

static void measure(void)
{
    long mb = free_mb();
    int temp = chip_temperature();
    pthread_mutex_lock(&link_lock);
    shared.free_min = mb > RESERVE_MB ? (mb - RESERVE_MB) / (kbps * 60L / 8 / 1024 + 1) : 0;
    shared.temp = temp;
    pthread_mutex_unlock(&link_lock);
}

static int clip_open(void)
{
    char p[300];
    if (free_mb() < RESERVE_MB || clip_no >= 9999) { say_error(ERR_FULL); return -1; }
    clip_path(p, sizeof p, ++clip_no, "MP4");
    if (!(clip = mp4_open(p, &mp4_cfg))) { say_error(ERR_WRITE); return -1; }
    int dir = open(clip_dir, O_RDONLY | O_DIRECTORY);
    if (dir >= 0) { fsync(dir); close(dir); }
    clip_start = 0;
    return 0;
}

static void clip_close(void)
{
    if (!clip) return;
    gyro_close();
    if (mp4_close(clip)) say_error(ERR_WRITE);
    clip = NULL;
}

static void boot_log(int64_t pts)
{
    char p[200];
    double up = 0;
    FILE *f = fopen("/proc/uptime", "r");
    if (f) { if (fscanf(f, "%lf", &up) != 1) up = 0; fclose(f); }
    snprintf(p, sizeof p, "%s/boot.log", card_dir);
    if ((f = fopen(p, "a"))) {
        /* clock_gap should be a few hundred ms at most if frames carry the monotonic clock */
        fprintf(f, "GLAS%04d first_frame_on_card_s=%.2f clock_gap_ms=%lld\n",
                clip_no, up, (long long)(now_us() - pts) / 1000);
        fflush(f); fsync(fileno(f)); fclose(f);
    }
}

static int write_packet(const packet_t *p, int64_t segment_us)
{
    if (!p->video) return mp4_audio(clip, p->d, p->len, p->pts) < 0 ? -1 : 0;
    if (clip_start && p->key && p->pts - clip_start >= segment_us) {
        clip_close();
        if (clip_open()) return -2;            /* already reported */
    }
    if (!clip_start) {
        if (!p->key) return 0;
        clip_start = p->pts;
        char g[300];
        clip_path(g, sizeof g, clip_no, "gcsv");
        gyro_open(g, p->pts);
    }
    int r = mp4_video(clip, p->d, p->len, p->pts);
    if (r == 1 && !told_rec) {
        told_rec = 1;
        set_recording(1, clip_start);
        say("REC");
        boot_log(clip_start);
    }
    return r < 0 ? -1 : 0;
}

/* Nothing left to do: keep answering until the power goes. */
static void wait_for_power_off(int safe)
{
    while (!quit) {
        char cmd[8];
        const char *reply = NULL;
        take_command(cmd);
        if (*cmd && safe) ctl_command(CTL_SAFE, 0, cmd, &reply);
        if (reply) say(reply);
        usleep(50000);
    }
}

int main(void)
{
    snprintf(card_dir, sizeof card_dir, "%s", env("CARD_DIR", "/mnt/sdcard"));
    snprintf(clip_dir, sizeof clip_dir, "%s/DCIM/100GLASS", card_dir);
    pthread_condattr_t ca;
    pthread_condattr_init(&ca);
    pthread_condattr_setclock(&ca, CLOCK_MONOTONIC);
    pthread_cond_init(&q_cond, &ca);
    signal(SIGTERM, on_signal);
    signal(SIGINT, on_signal);
    signal(SIGPIPE, SIG_IGN);
    uart_open(env("UART", "/dev/ttyS3"));
    pthread_t link;
    if (uart >= 0 && pthread_create(&link, NULL, link_thread, NULL)) return 1;

    if (usb_present()) {
        say("USB");
        if (!card_mount()) { repair_all(); sync(); umount(card_dir); }
        execl("/bin/sh", "sh", env("USB_SCRIPT", "/usr/bin/usb-mode.sh"), (char *)NULL);
        perror("usb mode");
        return 1;
    }
    say("HELLO");
    if (card_mount()) { say_error(ERR_NO_CARD); wait_for_power_off(1); return 1; }
    int previous = clip_no = last_number();    /* may have been cut off */

    camera_cfg_t cam = {
        .width = envi("WIDTH", 0), .height = envi("HEIGHT", 0),
        .fps = envi("FPS", 30), .kbps = envi("KBPS", 12000),
        .h265 = strcmp(env("CODEC", "h265"), "h264") != 0,
        .flip = envi("FLIP", 0), .mains_hz = envi("MAINS_HZ", 60),
        .iq_dir = env("IQ_DIR", "/oem/usr/share/iqfiles"),
    };
    kbps = cam.kbps;
    int sound = strcmp(env("AUDIO", "1"), "0") &&
                !audio_start(env("SOUND_CARD", "hw:0,0"), 128, on_audio);
    if (gyro_start()) fprintf(stderr, "no motion sensor\n");
    if (camera_start(&cam, on_video)) {
        say_error(ERR_CAMERA);
        umount(card_dir);
        wait_for_power_off(1);
        return 1;
    }
    mp4_cfg = (mp4_cfg_t){ cam.width, cam.height, cam.h265, sound ? AUDIO_RATE : 0, AUDIO_CHANNELS,
                           envi("AAC_PRIMING", 1600) };

    int wd = open(env("WATCHDOG", "/dev/watchdog"), O_WRONLY | O_CLOEXEC);
    int64_t segment_us = envi("SEGMENT_S", 180) * 1000000LL;
    int hot = envi("TEMP_MAX", 100);
    int64_t last_video = now_us(), last_measure = 0, idle_since = 0;
    measure();
    int off = clip_open() != 0;

    while (!off && !quit) {
        packet_t *p = pop();
        int64_t now = now_us();
        if (p) {
            if (p->video) last_video = now;
            int r = clip ? write_packet(p, segment_us) : 0;
            free(p);
            if (r) {
                if (r == -1) say_error(ERR_WRITE);
                break;
            }
        }
        if (wd >= 0 && write(wd, "w", 1) != 1) perror("watchdog");

        char cmd[8];
        const char *reply = NULL;
        take_command(cmd);
        enum ctl_action act = *cmd ? ctl_command(clip ? CTL_RECORDING : CTL_READY, told_rec, cmd, &reply) : ACT_NONE;
        if (reply) say(reply);
        if (act == ACT_OFF) off = 1;
        else if (act == ACT_STOP) {
            set_recording(0, 0);
            clip_close();
            say("SAVED");
            idle_since = now_us();
            /* a quiet moment: finish what an earlier power cut left open */
            repair(previous);
            previous = 0;
        } else if (act == ACT_START) {
            told_rec = 0;
            pthread_mutex_lock(&link_lock);
            shared.before = 0;
            pthread_mutex_unlock(&link_lock);
            camera_key_frame();
            if (clip_open()) off = 1;
        }
        if (!clip && now - idle_since > READY_US) off = 1;

        if (now - last_video > 5000000) { say_error(ERR_CAMERA); off = 1; }
        if (clip && now - last_measure >= 1000000) {
            last_measure = now;
            measure();
            if (free_mb() < RESERVE_MB) { say_error(ERR_FULL); off = 1; }
            /* the controller stops at 80; this is the backstop */
            if (chip_temperature() >= hot) { say_error(ERR_HOT); off = 1; }
        }
    }

    set_recording(0, 0);
    if (clip) { clip_close(); say("SAVED"); }
    if (wd >= 0) { if (write(wd, "V", 1) != 1) perror("watchdog"); close(wd); }
    sync();
    int safe = 0;
    for (int i = 0; i < 20 && !safe; i++) {
        safe = !umount(card_dir);
        if (!safe) usleep(100000);
    }
    if (safe) say("SAFE");
    else perror("umount");
    wait_for_power_off(safe);          /* the camera is not stopped: power goes off */
    fflush(NULL);
    _exit(0);
}
