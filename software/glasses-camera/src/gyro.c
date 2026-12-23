/* SPDX-License-Identifier: MIT */
#include "gyro.h"
#include <dirent.h>
#include <fcntl.h>
#include <poll.h>
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#define RATE "416"
#define SYS "/sys/bus/iio/devices"

static FILE *log_file;
static int64_t start_us;
static pthread_mutex_t lock = PTHREAD_MUTEX_INITIALIZER;
static int fd_gyro = -1, fd_accel = -1;
static double gscale, ascale;

/* What one read of the character device returns: x, y, z and the time. */
struct sample { int16_t v[3]; int16_t pad; int64_t ns; };

static void put_attr(const char *dev, const char *name, const char *value)
{
    char p[256];
    snprintf(p, sizeof p, SYS "/%s/%s", dev, name);
    FILE *f = fopen(p, "w");
    if (f) { fputs(value, f); fclose(f); }
}

static int get_attr(const char *dev, const char *name, char *out, int max)
{
    char p[256];
    snprintf(p, sizeof p, SYS "/%s/%s", dev, name);
    FILE *f = fopen(p, "r");
    if (!f) return -1;
    int ok = fgets(out, max, f) != NULL;
    fclose(f);
    out[strcspn(out, "\n")] = 0;
    return ok ? 0 : -1;
}

static int setup(const char *dev, const char *kind, double *scale)
{
    char name[96], value[64];
    put_attr(dev, "buffer/enable", "0");
    for (int i = 0; i < 3; i++) {
        snprintf(name, sizeof name, "scan_elements/in_%s_%c_en", kind, 'x' + i);
        put_attr(dev, name, "1");
    }
    put_attr(dev, "scan_elements/in_timestamp_en", "1");
    put_attr(dev, "current_timestamp_clock", "monotonic\n");
    snprintf(name, sizeof name, "in_%s_sampling_frequency", kind);
    put_attr(dev, name, RATE);
    put_attr(dev, "sampling_frequency", RATE);
    snprintf(name, sizeof name, "in_%s_x_scale", kind);
    if (get_attr(dev, name, value, sizeof value)) {
        snprintf(name, sizeof name, "in_%s_scale", kind);
        if (get_attr(dev, name, value, sizeof value)) return -1;
    }
    *scale = atof(value);
    put_attr(dev, "buffer/length", "512");
    put_attr(dev, "buffer/enable", "1");
    snprintf(name, sizeof name, "/dev/%s", dev);
    return open(name, O_RDONLY | O_NONBLOCK | O_CLOEXEC);
}

static void *gyro_thread(void *arg)
{
    (void)arg;
    struct sample a = { { 0 }, 0, 0 }, g[32], t[32];
    struct pollfd p[2] = { { fd_gyro, POLLIN, 0 }, { fd_accel, POLLIN, 0 } };
    for (;;) {
        if (poll(p, 2, 500) <= 0) continue;
        ssize_t n = read(fd_accel, t, sizeof t);
        if (n >= (ssize_t)sizeof *t) a = t[n / sizeof *t - 1];
        n = read(fd_gyro, g, sizeof g);
        pthread_mutex_lock(&lock);
        for (int i = 0; log_file && i < (int)(n / (ssize_t)sizeof *g); i++) {
            long long us = g[i].ns / 1000 - start_us;
            if (us >= 0)
                fprintf(log_file, "%lld,%d,%d,%d,%d,%d,%d\n", us, g[i].v[0], g[i].v[1], g[i].v[2], a.v[0], a.v[1], a.v[2]);
        }
        pthread_mutex_unlock(&lock);
    }
    return NULL;
}

int gyro_start(void)
{
    char dg[32] = "", da[32] = "", name[64];
    DIR *d = opendir(SYS);
    if (!d) return -1;
    for (struct dirent *e; (e = readdir(d));) {
        if (strncmp(e->d_name, "iio:device", 10) || get_attr(e->d_name, "name", name, sizeof name)) continue;
        if (strstr(name, "gyro")) snprintf(dg, sizeof dg, "%.31s", e->d_name);
        if (strstr(name, "accel")) snprintf(da, sizeof da, "%.31s", e->d_name);
    }
    closedir(d);
    if (!*dg || !*da) return -1;
    double a_ms2;
    fd_gyro = setup(dg, "anglvel", &gscale);
    fd_accel = setup(da, "accel", &a_ms2);
    ascale = a_ms2 / 9.80665;
    if (fd_gyro < 0 || fd_accel < 0) return -1;
    pthread_t t;
    return pthread_create(&t, NULL, gyro_thread, NULL) ? -1 : 0;
}

void gyro_open(const char *path, int64_t video_start_us)
{
    if (fd_gyro < 0) return;
    pthread_mutex_lock(&lock);
    start_us = video_start_us;
    if ((log_file = fopen(path, "w")))
        fprintf(log_file, "GYROFLOW IMU LOG\nversion,1.3\nid,glasses\norientation,XYZ\n"
                "tscale,0.000001\ngscale,%.10g\nascale,%.10g\nt,gx,gy,gz,ax,ay,az\n", gscale, ascale);
    pthread_mutex_unlock(&lock);
}

void gyro_close(void)
{
    pthread_mutex_lock(&lock);
    if (log_file) { fflush(log_file); fsync(fileno(log_file)); fclose(log_file); log_file = NULL; }
    pthread_mutex_unlock(&lock);
}
