/* Power-cut-safe MP4 writer. One H.264 or H.265 track, optionally one AAC track.
 * While recording the file is a fragmented MP4, flushed about once a second.
 * Closing (or mp4_repair after a power cut) appends a normal index. */
#ifndef MP4_H
#define MP4_H
#include <stddef.h>
#include <stdint.h>

typedef struct mp4 mp4_t;

typedef struct {
    int width, height;
    int h265;            /* 0 = H.264 */
    int audio_rate;      /* 0 = no sound track */
    int audio_channels;
    int audio_priming;   /* encoder delay in samples, skipped on playback */
} mp4_cfg_t;

mp4_t *mp4_open(const char *path, const mp4_cfg_t *cfg);
/* One access unit in Annex B form. Frames before the first key frame are dropped.
 * Returns 1 when this call put a new fragment on the card, 0 if not, -1 on error. */
int mp4_video(mp4_t *m, const uint8_t *data, size_t len, int64_t pts_us);
/* One raw AAC-LC frame of 1024 samples, without ADTS header. */
int mp4_audio(mp4_t *m, const uint8_t *data, size_t len, int64_t pts_us);
/* Writes what is left, adds the index, frees m. 0 on success. */
int mp4_close(mp4_t *m);
/* 1 = file is a complete MP4 now, 0 = holds no video, -1 = I/O error or not ours. */
int mp4_repair(const char *path);
#endif
