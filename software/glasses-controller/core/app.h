/* The state machine of the glasses. No hardware access here: see hal.h. */
#ifndef APP_H
#define APP_H
#include "buttons.h"
#include "hal.h"
#include "link.h"
#include "music.h"

#define RECORD_PRESS_MS    30
#define CAMERA_WAIT_MS     6000u
#define POWER_GAP_MS       500
#define SILENCE_MS         5000u   /* after OFF: then cut the power */
#define RESEND_MS          1000u
#define SAVE_WAIT_MS       8000u
#define READY_MS           20000u
#define STAT_LOST_MS       16000u  /* recording with no STAT: camera hangs */
#define CLIP_MAX_MS        600000ul
#define HOT_C              80      /* to be set on the bench */
#define FAULT_MS           3000u
#define FOLD_MS            500u
#define VBUS_MS            100u
#define BATT_MS            5000u
#define BATT_WARN_MV       3700    /* about 15 % */
#define BATT_STOP_MV       3600    /* about 5 % */

typedef enum {
    CAM_NONE, CAM_STARTING, CAM_RECORDING, CAM_STOPPING, CAM_READY, CAM_CLOSING,
    CAM_USB, CAM_FAULT
} cam_state_t;

typedef enum {
    APP_OFF, APP_MUSIC, APP_CAMERA_STARTING, APP_RECORDING, APP_CAMERA_STOPPING,
    APP_CAMERA_READY, APP_CAMERA_CLOSING, APP_USB, APP_CHARGING, APP_FAULT
} app_state_t;

typedef struct {
    cam_state_t cam;
    uint16_t cam_ms;       /* time in the current camera state or step */
    uint16_t quiet_ms;     /* time since the last good LINK message */
    uint16_t resend_ms, gap_ms;
    uint32_t clip_ms;
    bool powered, hello, retried, resume, clip_open, again, usb_tried;

    button_t button[3];
    music_t music;
    link_rx_t rx;

    uint16_t record_low_ms, record_high_ms;
    bool record_down;
    uint16_t fold_ms, vbus_ms, warn_ms, stop_ms, led_ms;
    bool folded, vbus, warned, empty, hold_turned_on;
    inputs_t in;
} app_t;

void app_init(app_t *a);
void app_tick(app_t *a, const inputs_t *in);    /* every TICK_MS */
void app_link_byte(app_t *a, uint8_t byte);
void app_music_byte(app_t *a, uint8_t byte);
app_state_t app_state(const app_t *a);
bool app_can_sleep(const app_t *a);             /* nothing left to do */

#endif
