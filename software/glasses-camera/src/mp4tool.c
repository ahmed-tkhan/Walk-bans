/* PC tool for the tests: builds files from elementary streams, repairs files.
 *   mp4tool mux OUT VIDEO.h264|h265 AUDIO.aac|- W H FPS [--cut]   (--cut: stop without closing; --rough: sound starts 0.1 s late and loses 10 frames)
 *   mp4tool repair FILE                                              */
#include "mp4.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static uint8_t *load(const char *path, size_t *n)
{
    FILE *f = fopen(path, "rb");
    if (!f) { perror(path); exit(2); }
    fseek(f, 0, SEEK_END); *n = ftell(f); rewind(f);
    uint8_t *p = malloc(*n + 1);
    if (fread(p, 1, *n, f) != *n) exit(2);
    fclose(f);
    return p;
}

/* The test streams carry an access unit delimiter in front of every frame. */
static size_t next_aud(const uint8_t *p, size_t n, size_t from, int h265)
{
    for (size_t i = from; i + 4 < n; i++)
        if (!p[i] && !p[i + 1] && p[i + 2] == 1 && (h265 ? (p[i + 3] >> 1 & 63) == 35 : (p[i + 3] & 31) == 9))
            return i && !p[i - 1] ? i - 1 : i;
    return n;
}

int main(int argc, char **argv)
{
    if (argc == 3 && !strcmp(argv[1], "repair")) {
        int r = mp4_repair(argv[2]);
        printf("%d\n", r);
        return r == 1 ? 0 : r == 0 ? 1 : 2;
    }
    if (argc < 8 || strcmp(argv[1], "mux")) return 2;
    size_t vn, an = 0;
    uint8_t *v = load(argv[3], &vn), *a = strcmp(argv[4], "-") ? load(argv[4], &an) : NULL;
    int h265 = strstr(argv[3], "265") != NULL;
    int rough = argc > 8 && !strcmp(argv[8], "--rough");
    double fps = atof(argv[7]);
    mp4_cfg_t c = { atoi(argv[5]), atoi(argv[6]), h265, a ? 48000 : 0, 2, 1024 };
    mp4_t *m = mp4_open(argv[2], &c);
    if (!m) return 2;
    const int64_t base = 1234567;
    size_t ap = 0;
    long frame = 0, af = 0;
    for (size_t p = 0, q; p < vn; p = q, frame++) {
        q = next_aud(v, vn, p + 4, h265);
        int64_t t = (int64_t)(frame * 1e6 / fps);
        if (mp4_video(m, v + p, q - p, base + t) < 0) return 2;
        /* sound runs a little ahead of the video, as it does from the codec */
        while (a && ap + 7 < an && af * 1024 * 1000000LL / 48000 <= t + 50000) {
            size_t len = (a[ap + 3] & 3) << 11 | a[ap + 4] << 3 | a[ap + 5] >> 5;
            size_t h = a[ap + 1] & 1 ? 7 : 9;
            if (len < h || ap + len > an) break;
            if (!rough || af < 200 || af >= 210)
                mp4_audio(m, a + ap + h, len - h, base + af * 1024 * 1000000LL / 48000 + (rough ? 100000 : 0));
            ap += len; af++;
        }
    }
    if (argc > 8 && !strcmp(argv[8], "--cut")) _exit(0);
    free(v); free(a);
    return mp4_close(m) ? 2 : 0;
}
