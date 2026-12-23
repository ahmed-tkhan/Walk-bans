/* Motion log in Gyroflow's .gcsv format, from the kernel's st_lsm6dsx driver. */
#ifndef GYRO_H
#define GYRO_H
#include <stdint.h>

int gyro_start(void);                       /* -1: no sensor */
void gyro_open(const char *path, int64_t video_start_us);
void gyro_close(void);
#endif
