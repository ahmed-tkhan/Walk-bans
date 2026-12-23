/* Image control and hardware video encoder. Start once per power-up, never restart. */
#ifndef CAMERA_H
#define CAMERA_H
#include <stddef.h>
#include <stdint.h>

typedef struct {
    int width, height;          /* 0: take the sensor's size; filled in */
    int fps, kbps, h265, flip, mains_hz;
    const char *iq_dir;
} camera_cfg_t;

typedef void (*camera_cb_t)(const uint8_t *annexb, size_t len, int64_t pts_us, int key);

int camera_start(camera_cfg_t *cfg, camera_cb_t cb);
void camera_key_frame(void);
#endif
