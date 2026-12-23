/* SPDX-License-Identifier: MIT
 * Layout while recording:  ftyp | free(8) | moov | moof mdat | moof mdat | ...
 * Layout when finished:    ftyp | mdat(everything above) | moov
 * See NOTICES for the projects this work learned from. */
#define _FILE_OFFSET_BITS 64
#define _GNU_SOURCE
#include "mp4.h"
#include <fcntl.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define SCALE 90000u          /* movie and video time scale */
#define AAC_SAMPLES 1024
#define MAX_V 256             /* samples per fragment */
#define MAX_A 512

/* ---- growing byte buffer and box writing ---- */
typedef struct { uint8_t *p; size_t n, cap; int err; } buf_t;

static void put(buf_t *b, const void *d, size_t n)
{
    if (b->err) return;
    if (b->n + n > b->cap) {
        size_t cap = b->cap ? b->cap : 4096;
        while (cap < b->n + n) cap *= 2;
        uint8_t *p = realloc(b->p, cap);
        if (!p) { b->err = 1; return; }
        b->p = p; b->cap = cap;
    }
    if (d) memcpy(b->p + b->n, d, n); else memset(b->p + b->n, 0, n);
    b->n += n;
}
static void u8(buf_t *b, unsigned v) { uint8_t c = v; put(b, &c, 1); }
static void u16(buf_t *b, unsigned v) { u8(b, v >> 8); u8(b, v); }
static void u32(buf_t *b, uint32_t v) { u16(b, v >> 16); u16(b, v); }
static void u64(buf_t *b, uint64_t v) { u32(b, v >> 32); u32(b, (uint32_t)v); }
static void zero(buf_t *b, size_t n) { put(b, NULL, n); }
static uint32_t rd32(const uint8_t *p) { return (uint32_t)p[0] << 24 | p[1] << 16 | p[2] << 8 | p[3]; }
static void wr32(uint8_t *p, uint32_t v) { p[0] = v >> 24; p[1] = v >> 16; p[2] = v >> 8; p[3] = v; }

static size_t box(buf_t *b, const char *type)
{
    size_t at = b->n;
    u32(b, 0); put(b, type, 4);
    return at;
}
static size_t fullbox(buf_t *b, const char *type, unsigned ver, uint32_t flags)
{
    size_t at = box(b, type);
    u32(b, ver << 24 | flags);
    return at;
}
static void end(buf_t *b, size_t at) { if (!b->err) wr32(b->p + at, b->n - at); }

/* ---- writer state ---- */
typedef struct { uint8_t d[256]; size_t n; } nal_t;

struct mp4 {
    int fd, err;
    mp4_cfg_t cfg;
    char *path;
    nal_t vps, sps, pps;
    int header_done;
    int64_t v0;               /* pts of the first video frame */
    int have_v0;
    buf_t v, a, out;
    uint32_t vsize[MAX_V], asize[MAX_A];
    uint8_t vkey[MAX_V];
    uint64_t vdts[MAX_V];
    int nv, na;
    uint32_t last_dur, seq;
    uint64_t atime;           /* samples written or queued, from a_off */
    int64_t a_off_us;
    int have_audio;
    size_t a_last;            /* offset of the newest AAC frame in a */
};

/* ---- initial moov ---- */
static void matrix(buf_t *b)
{
    static const uint32_t m[9] = { 0x10000, 0, 0, 0, 0x10000, 0, 0, 0, 0x40000000 };
    for (int i = 0; i < 9; i++) u32(b, m[i]);
}

/* Removes the 00 00 03 escapes so that fields of the SPS can be read. */
static size_t unescape(const uint8_t *s, size_t n, uint8_t *d, size_t max)
{
    size_t o = 0; int z = 0;
    for (size_t i = 0; i < n && o < max; i++) {
        if (z >= 2 && s[i] == 3) { z = 0; continue; }
        z = s[i] ? 0 : z + 1;
        d[o++] = s[i];
    }
    return o;
}

static void codec_config(buf_t *b, const struct mp4 *m)
{
    if (!m->cfg.h265) {
        size_t c = box(b, "avcC");
        u8(b, 1); put(b, m->sps.d + 1, 3);             /* profile, compat, level */
        u8(b, 0xff); u8(b, 0xe1);
        u16(b, m->sps.n); put(b, m->sps.d, m->sps.n);
        u8(b, 1); u16(b, m->pps.n); put(b, m->pps.d, m->pps.n);
        end(b, c);
        return;
    }
    uint8_t r[32] = { 0 };
    unescape(m->sps.d, m->sps.n, r, sizeof r);
    size_t c = box(b, "hvcC");
    u8(b, 1);
    put(b, r + 3, 12);                                 /* general profile_tier_level */
    u16(b, 0xf000); u8(b, 0xfc);
    u8(b, 0xfd); u8(b, 0xf8); u8(b, 0xf8);             /* 4:2:0, 8 bit */
    u16(b, 0);
    u8(b, ((r[2] >> 1 & 7) + 1) << 3 | (r[2] & 1) << 2 | 3);
    u8(b, 3);
    const nal_t *set[3] = { &m->vps, &m->sps, &m->pps };
    for (int i = 0; i < 3; i++) {
        u8(b, 0x80 | (32 + i)); u16(b, 1);
        u16(b, set[i]->n); put(b, set[i]->d, set[i]->n);
    }
    end(b, c);
}

static void descr(buf_t *b, int tag, int len) { u8(b, tag); u8(b, len); }

static void audio_entry(buf_t *b, const mp4_cfg_t *c)
{
    static const int rates[] = { 96000, 88200, 64000, 48000, 44100, 32000, 24000,
                                 22050, 16000, 12000, 11025, 8000 };
    int idx = 3;
    for (int i = 0; i < 12; i++) if (rates[i] == c->audio_rate) idx = i;
    size_t e = box(b, "mp4a");
    zero(b, 6); u16(b, 1); zero(b, 8);
    u16(b, c->audio_channels); u16(b, 16); zero(b, 4);
    u32(b, (uint32_t)c->audio_rate << 16);
    size_t s = fullbox(b, "esds", 0, 0);
    descr(b, 3, 25); u16(b, 0); u8(b, 0);
    descr(b, 4, 17); u8(b, 0x40); u8(b, 0x15); zero(b, 3); u32(b, 128000); u32(b, 128000);
    descr(b, 5, 2); u16(b, 2 << 11 | idx << 7 | c->audio_channels << 3);
    descr(b, 6, 1); u8(b, 2);
    end(b, s);
    end(b, e);
}

static void trak(buf_t *b, struct mp4 *m, int audio)
{
    const mp4_cfg_t *c = &m->cfg;
    size_t t = box(b, "trak"), x;

    x = fullbox(b, "tkhd", 0, 3);
    u32(b, 0); u32(b, 0); u32(b, audio + 1); u32(b, 0); u32(b, 0);
    zero(b, 8); u16(b, 0); u16(b, audio); u16(b, audio ? 0x100 : 0); u16(b, 0);
    matrix(b);
    u32(b, audio ? 0 : (uint32_t)c->width << 16);
    u32(b, audio ? 0 : (uint32_t)c->height << 16);
    end(b, x);

    if (audio) {
        uint32_t delay = m->a_off_us > 0 ? (uint64_t)m->a_off_us * SCALE / 1000000 : 0;
        size_t ed = box(b, "edts");
        x = fullbox(b, "elst", 0, 0);
        u32(b, delay ? 2 : 1);
        if (delay) { u32(b, delay); u32(b, 0xffffffff); u32(b, 0x10000); }
        u32(b, 0); u32(b, c->audio_priming); u32(b, 0x10000);   /* duration set when finished */
        end(b, x);
        end(b, ed);
    }

    size_t md = box(b, "mdia");
    x = fullbox(b, "mdhd", 0, 0);
    u32(b, 0); u32(b, 0); u32(b, audio ? (uint32_t)c->audio_rate : SCALE); u32(b, 0);
    u16(b, 0x55c4); u16(b, 0);
    end(b, x);
    x = fullbox(b, "hdlr", 0, 0);
    u32(b, 0); put(b, audio ? "soun" : "vide", 4); zero(b, 12);
    put(b, audio ? "Sound" : "Video", 6);
    end(b, x);

    size_t mi = box(b, "minf");
    if (audio) { x = fullbox(b, "smhd", 0, 0); u32(b, 0); end(b, x); }
    else { x = fullbox(b, "vmhd", 0, 1); zero(b, 8); end(b, x); }
    size_t di = box(b, "dinf");
    x = fullbox(b, "dref", 0, 0); u32(b, 1);
    size_t url = fullbox(b, "url ", 0, 1); end(b, url);
    end(b, x);
    end(b, di);

    size_t st = box(b, "stbl");
    x = fullbox(b, "stsd", 0, 0); u32(b, 1);
    if (audio) {
        audio_entry(b, c);
    } else {
        size_t e = box(b, c->h265 ? "hvc1" : "avc1");
        zero(b, 6); u16(b, 1); zero(b, 16);
        u16(b, c->width); u16(b, c->height);
        u32(b, 0x480000); u32(b, 0x480000); u32(b, 0); u16(b, 1);
        zero(b, 32); u16(b, 24); u16(b, 0xffff);
        codec_config(b, m);
        end(b, e);
    }
    end(b, x);
    x = fullbox(b, "stts", 0, 0); u32(b, 0); end(b, x);
    x = fullbox(b, "stsc", 0, 0); u32(b, 0); end(b, x);
    x = fullbox(b, "stsz", 0, 0); u32(b, 0); u32(b, 0); end(b, x);
    x = fullbox(b, "stco", 0, 0); u32(b, 0); end(b, x);
    end(b, st);
    end(b, mi);
    end(b, md);
    end(b, t);
}

static void header(buf_t *b, struct mp4 *m)
{
    size_t x = box(b, "ftyp");
    put(b, "isom", 4); u32(b, 0x200);
    put(b, m->cfg.h265 ? "isomiso6mp41hvc1" : "isomiso6mp41avc1", 16);
    end(b, x);
    x = box(b, "free"); end(b, x);

    size_t mv = box(b, "moov");
    x = fullbox(b, "mvhd", 0, 0);
    u32(b, 0); u32(b, 0); u32(b, SCALE); u32(b, 0);
    u32(b, 0x10000); u16(b, 0x100); zero(b, 10);
    matrix(b); zero(b, 24);
    u32(b, m->cfg.audio_rate ? 3 : 2);
    end(b, x);
    trak(b, m, 0);
    if (m->cfg.audio_rate) trak(b, m, 1);
    size_t ex = box(b, "mvex");
    for (int i = 1; i <= (m->cfg.audio_rate ? 2 : 1); i++) {
        x = fullbox(b, "trex", 0, 0);
        u32(b, i); u32(b, 1); u32(b, 0); u32(b, 0); u32(b, 0);
        end(b, x);
    }
    end(b, ex);
    end(b, mv);
}

/* ---- fragments ---- */
static int write_all(int fd, const void *d, size_t n)
{
    const uint8_t *p = d;
    while (n) {
        ssize_t w = write(fd, p, n);
        if (w <= 0) return -1;
        p += w; n -= w;
    }
    return 0;
}

/* Returns the position of the data_offset field. */
static size_t traf(buf_t *b, int id, uint64_t base, int n)
{
    size_t x = fullbox(b, "tfhd", 0, 0x020000); u32(b, id); end(b, x);
    x = fullbox(b, "tfdt", 1, 0); u64(b, base); end(b, x);
    fullbox(b, "trun", 0, 0x000701);
    u32(b, n);
    size_t off = b->n; u32(b, 0);
    return off;
}

static int flush_fragment(struct mp4 *m, uint64_t next_dts)
{
    if (m->err) return -1;
    if (!m->nv && !m->na) return 0;
    buf_t *b = &m->out;
    b->n = 0;
    if (!m->header_done) header(b, m);

    size_t moof = box(b, "moof"), x, tr, vo = 0, ao = 0;
    x = fullbox(b, "mfhd", 0, 0); u32(b, ++m->seq); end(b, x);
    if (m->nv) {
        tr = box(b, "traf");
        vo = traf(b, 1, m->vdts[0], m->nv);
        for (int i = 0; i < m->nv; i++) {
            uint32_t dur = (uint32_t)((i + 1 < m->nv ? m->vdts[i + 1] : next_dts) - m->vdts[i]);
            u32(b, dur); u32(b, m->vsize[i]); u32(b, m->vkey[i] ? 0x02000000 : 0x01010000);
            m->last_dur = dur;
        }
        end(b, vo - 16);
        end(b, tr);
    }
    if (m->na) {
        tr = box(b, "traf");
        ao = traf(b, 2, m->atime - (uint64_t)m->na * AAC_SAMPLES, m->na);
        for (int i = 0; i < m->na; i++) { u32(b, AAC_SAMPLES); u32(b, m->asize[i]); u32(b, 0x02000000); }
        end(b, ao - 16);
        end(b, tr);
    }
    end(b, moof);
    uint32_t data = b->n - moof + 8;
    if (m->nv) wr32(b->p + vo, data);
    if (m->na) wr32(b->p + ao, data + m->v.n);
    u32(b, 8 + m->v.n + m->a.n); put(b, "mdat", 4);

    if (b->err || m->v.err || m->a.err ||
        write_all(m->fd, b->p, b->n) || write_all(m->fd, m->v.p, m->v.n) ||
        write_all(m->fd, m->a.p, m->a.n) || fsync(m->fd)) {
        m->err = 1;
        return -1;
    }
    m->header_done = 1;
    m->nv = m->na = 0;
    m->v.n = m->a.n = 0;
    return 1;
}

mp4_t *mp4_open(const char *path, const mp4_cfg_t *cfg)
{
    struct mp4 *m = calloc(1, sizeof *m);
    if (!m) return NULL;
    m->cfg = *cfg;
    m->path = strdup(path);
    m->fd = open(path, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
    if (m->fd < 0 || !m->path) { free(m->path); free(m); return NULL; }
    m->last_dur = SCALE / 30;
    return m;
}

/* Finds the next NAL unit of an Annex B stream. */
static const uint8_t *next_nal(const uint8_t *p, const uint8_t *e, size_t *len)
{
    while (e - p >= 3 && !(p[0] == 0 && p[1] == 0 && p[2] == 1)) p++;
    if (e - p < 4) return NULL;
    p += 3;
    const uint8_t *q = p;
    while (e - q >= 3 && !(q[0] == 0 && q[1] == 0 && q[2] <= 1)) q++;
    if (e - q < 3) q = e;
    while (q > p && q[-1] == 0) q--;
    *len = q - p;
    return p;
}

enum { NAL_OTHER, NAL_SKIP, NAL_VPS, NAL_SPS, NAL_PPS, NAL_KEY };

static int nal_kind(int h265, uint8_t first)
{
    if (h265) {
        int t = first >> 1 & 63;
        if (t >= 16 && t <= 23) return NAL_KEY;
        if (t >= 32 && t <= 34) return NAL_VPS + (t - 32);
        return t == 35 ? NAL_SKIP : NAL_OTHER;
    }
    int t = first & 31;
    return t == 5 ? NAL_KEY : t == 7 ? NAL_SPS : t == 8 ? NAL_PPS : t == 9 ? NAL_SKIP : NAL_OTHER;
}

int mp4_video(mp4_t *m, const uint8_t *data, size_t len, int64_t pts_us)
{
    const uint8_t *e = data + len, *p;
    size_t n;
    int key = 0, flushed = 0;
    if (m->err) return -1;
    for (p = data; (p = next_nal(p, e, &n)); p += n) {
        if (!n) continue;
        int k = nal_kind(m->cfg.h265, *p);
        if (k == NAL_KEY) key = 1;
        nal_t *s = k == NAL_VPS ? &m->vps : k == NAL_SPS ? &m->sps : k == NAL_PPS ? &m->pps : NULL;
        if (s && !s->n && n <= sizeof s->d) { memcpy(s->d, p, n); s->n = n; }
    }
    if (!m->have_v0) {
        if (!key || !m->sps.n || !m->pps.n || (m->cfg.h265 && !m->vps.n)) return 0;
        m->have_v0 = 1;
        m->v0 = pts_us;
    }
    uint64_t dts = pts_us > m->v0 ? ((uint64_t)(pts_us - m->v0) * 9 + 50) / 100 : 0;
    if (m->nv) {
        if (dts <= m->vdts[m->nv - 1]) dts = m->vdts[m->nv - 1] + 1;
        /* The first fragment is short so that "recording" can be reported early. */
        int first = !m->header_done && (!m->cfg.audio_rate || m->na || dts - m->vdts[0] > SCALE / 3);
        if (first || key || dts - m->vdts[0] >= SCALE || m->nv == MAX_V) {
            flushed = flush_fragment(m, dts);
            if (flushed < 0) return -1;
        }
    }
    size_t start = m->v.n;
    for (p = data; (p = next_nal(p, e, &n)); p += n) {
        if (!n) continue;
        int k = nal_kind(m->cfg.h265, *p);
        if (k != NAL_OTHER && k != NAL_KEY) continue;
        u32(&m->v, n); put(&m->v, p, n);
    }
    if (m->v.n == start) return flushed;
    m->vsize[m->nv] = m->v.n - start;
    m->vkey[m->nv] = key;
    m->vdts[m->nv++] = dts;
    return flushed;
}

int mp4_audio(mp4_t *m, const uint8_t *data, size_t len, int64_t pts_us)
{
    if (m->err) return -1;
    if (!m->cfg.audio_rate || !m->have_v0 || pts_us < m->v0 || !len) return 0;
    int64_t rel = pts_us - m->v0;
    if (!m->have_audio) {
        m->a_off_us = m->header_done ? 0 : rel;   /* the offset lives in the header */
        m->have_audio = 1;
    }
    /* Fill holes left by lost frames so that sound stays in step. */
    int64_t behind = (rel - m->a_off_us) * m->cfg.audio_rate / 1000000 - (int64_t)m->atime;
    int copies = 1;
    while (behind >= AAC_SAMPLES && copies < 200) { behind -= AAC_SAMPLES; copies++; }
    for (int i = 0; i < copies; i++) {
        if (m->na == MAX_A) return 0;   /* video has stalled */
        put(&m->a, data, len);
        m->asize[m->na++] = len;
        m->atime += AAC_SAMPLES;
    }
    return 0;
}

int mp4_close(mp4_t *m)
{
    int r = -1;
    if (m->nv) flush_fragment(m, m->vdts[m->nv - 1] + m->last_dur);
    int empty = !m->header_done && !m->err;      /* stopped before the first frame */
    if (close(m->fd) == 0 && !m->err) r = empty ? unlink(m->path) : mp4_repair(m->path) == 1 ? 0 : -1;
    free(m->v.p); free(m->a.p); free(m->out.p); free(m->path); free(m);
    return r;
}

/* ---- finishing and repair ---- */
typedef struct { uint32_t *size, *dur, *key; int n, cap; uint64_t total; uint32_t *chunk_off, *chunk_n; int nc, ccap; } track_t;

static int grow(uint32_t **p, int cap)
{
    uint32_t *q = realloc(*p, (size_t)cap * sizeof *q);
    if (q) *p = q;
    return q ? 0 : -1;
}

/* Reads a box header; returns its size if the whole box is inside the file. */
static uint64_t box_at(int fd, uint64_t pos, uint64_t fsize, char type[4])
{
    uint8_t h[8];
    if (pos + 8 > fsize || pread(fd, h, 8, pos) != 8) return 0;
    memcpy(type, h + 4, 4);
    uint32_t s = rd32(h);
    return s >= 8 && pos + s <= fsize ? s : 0;
}

/* Adds one fragment to the tables. Returns the number of mdat payload bytes it
 * describes, or -1 if the moof is not one of ours. */
static int64_t read_moof(const uint8_t *p, uint32_t len, uint64_t moof_pos, track_t *tr)
{
    int64_t bytes = 0;
    int id = 0;
    for (uint32_t i = 8; i + 8 <= len;) {
        uint32_t s = rd32(p + i);
        if (s < 8 || s > len - i) return -1;
        if (!memcmp(p + i + 4, "traf", 4)) { s = 8; }          /* step inside */
        else if (!memcmp(p + i + 4, "tfhd", 4) && s >= 16) id = rd32(p + i + 12);
        else if (!memcmp(p + i + 4, "trun", 4) && s >= 20) {
            uint32_t n = rd32(p + i + 12), off = rd32(p + i + 16);
            if (id < 1 || id > 2 || rd32(p + i + 8) != 0x000701 || n > MAX_A || s != 20 + 12 * n) return -1;
            track_t *t = &tr[id - 1];
            if (t->n + (int)n > t->cap) {
                t->cap = (t->n + n) * 2;
                if (grow(&t->size, t->cap) || grow(&t->dur, t->cap) || grow(&t->key, t->cap)) return -1;
            }
            if (t->nc == t->ccap) {
                t->ccap = t->ccap * 2 + 64;
                if (grow(&t->chunk_off, t->ccap) || grow(&t->chunk_n, t->ccap)) return -1;
            }
            t->chunk_off[t->nc] = (uint32_t)(moof_pos + off);
            t->chunk_n[t->nc++] = n;
            for (uint32_t k = 0; k < n; k++) {
                const uint8_t *e = p + i + 20 + 12 * k;
                t->dur[t->n] = rd32(e);
                t->size[t->n] = rd32(e + 4);
                t->key[t->n++] = rd32(e + 8) == 0x02000000;
                t->total += rd32(e);
                bytes += rd32(e + 4);
            }
        }
        i += s;
    }
    return bytes;
}

/* The NAL lengths of every video sample must add up; a torn write does not. */
static int samples_intact(int fd, const track_t *v, int chunk)
{
    int first = 0;
    for (int c = 0; c < chunk; c++) first += v->chunk_n[c];
    uint64_t pos = v->chunk_off[chunk];
    for (int i = first; i < v->n; i++) {
        uint64_t stop = pos + v->size[i];
        while (pos < stop) {
            uint8_t l[4];
            if (pread(fd, l, 4, pos) != 4 || !rd32(l)) return 0;
            pos += 4 + (uint64_t)rd32(l);
        }
        if (pos != stop) return 0;
    }
    return 1;
}

static void tables(buf_t *b, const track_t *t, int video)
{
    size_t x = fullbox(b, "stts", 0, 0), count_at = b->n;
    uint32_t runs = 0;
    u32(b, 0);
    for (int i = 0, j; i < t->n; i = j) {
        for (j = i + 1; j < t->n && t->dur[j] == t->dur[i]; j++) { }
        u32(b, j - i); u32(b, t->dur[i]); runs++;
    }
    if (!b->err) wr32(b->p + count_at, runs);
    end(b, x);
    if (video) {
        x = fullbox(b, "stss", 0, 0); count_at = b->n; runs = 0;
        u32(b, 0);
        for (int i = 0; i < t->n; i++) if (t->key[i]) { u32(b, i + 1); runs++; }
        if (!b->err) wr32(b->p + count_at, runs);
        end(b, x);
    }
    x = fullbox(b, "stsc", 0, 0); count_at = b->n; runs = 0;
    u32(b, 0);
    for (int i = 0; i < t->nc; i++)
        if (!i || t->chunk_n[i] != t->chunk_n[i - 1]) { u32(b, i + 1); u32(b, t->chunk_n[i]); u32(b, 1); runs++; }
    if (!b->err) wr32(b->p + count_at, runs);
    end(b, x);
    x = fullbox(b, "stsz", 0, 0); u32(b, 0); u32(b, t->n);
    for (int i = 0; i < t->n; i++) u32(b, t->size[i]);
    end(b, x);
    x = fullbox(b, "stco", 0, 0); u32(b, t->nc);
    for (int i = 0; i < t->nc; i++) u32(b, t->chunk_off[i]);
    end(b, x);
}

/* Copies the first moov, filling in durations and sample tables and leaving out mvex. */
static void rebuild(buf_t *b, const uint8_t *p, size_t len, track_t *tr, int *ti, uint32_t *scale, uint32_t movie_dur)
{
    for (size_t i = 0; i + 8 <= len;) {
        uint32_t s = rd32(p + i);
        const uint8_t *q = p + i, *type = q + 4;
        if (s < 8 || s > len - i) { b->err = 1; return; }
        i += s;
        if (!memcmp(type, "mvex", 4)) continue;
        if (!memcmp(type, "moov", 4) || !memcmp(type, "trak", 4) || !memcmp(type, "mdia", 4) ||
            !memcmp(type, "minf", 4) || !memcmp(type, "edts", 4) || !memcmp(type, "stbl", 4)) {
            size_t x = box(b, (const char *)type);
            if (!memcmp(type, "trak", 4)) (*ti)++;
            rebuild(b, q + 8, s - 8, tr, ti, scale, movie_dur);
            if (!memcmp(type, "stbl", 4)) tables(b, &tr[*ti], *ti == 0);
            end(b, x);
            continue;
        }
        if (!memcmp(type, "stts", 4) || !memcmp(type, "stsc", 4) || !memcmp(type, "stsz", 4) || !memcmp(type, "stco", 4)) continue;
        size_t at = b->n;
        put(b, q, s);
        if (b->err) return;
        uint8_t *d = b->p + at;
        track_t *t = *ti >= 0 ? &tr[*ti] : NULL;
        if (!memcmp(type, "mvhd", 4)) wr32(d + 24, movie_dur);
        else if (!memcmp(type, "tkhd", 4) && t) wr32(d + 28, movie_dur);
        else if (!memcmp(type, "mdhd", 4) && t) { scale[*ti] = rd32(d + 20); wr32(d + 24, t->total); }
        else if (!memcmp(type, "elst", 4) && t) {
            uint32_t n = rd32(d + 12), delay = n == 2 ? rd32(d + 16) : 0;
            wr32(d + 16 + 12 * (n - 1), movie_dur > delay ? movie_dur - delay : 0);
        }
    }
}

int mp4_repair(const char *path)
{
    int fd = open(path, O_RDWR | O_CLOEXEC), result = -1;
    if (fd < 0) return -1;
    track_t tr[2];
    memset(tr, 0, sizeof tr);
    uint8_t *init = NULL, *moof = NULL;
    buf_t b = { 0 };
    struct stat st;
    char type[4];
    if (fstat(fd, &st)) goto out;
    uint64_t fsize = st.st_size, hdr, pos, s;
    result = 0;
    if (!(hdr = box_at(fd, 0, fsize, type))) goto out;
    if (memcmp(type, "ftyp", 4)) { result = -1; goto out; }

    uint8_t h[8];
    if (pread(fd, h, 8, hdr) != 8) goto out;
    if (!memcmp(h + 4, "mdat", 4) && rd32(h) >= 8 && box_at(fd, hdr + rd32(h), fsize, type) &&
        !memcmp(type, "moov", 4)) { result = 1; goto out; }     /* already finished */

    pos = hdr + 8;
    uint64_t init_len = box_at(fd, pos, fsize, type);
    if (!init_len || memcmp(type, "moov", 4) || init_len > 65536) goto out;
    if (!(init = malloc(init_len)) || pread(fd, init, init_len, pos) != (ssize_t)init_len) { result = -1; goto out; }
    pos += init_len;

    int prev_n[2] = { 0 }, prev_nc[2] = { 0 }, frags = 0;
    uint64_t prev_total[2] = { 0 }, prev_pos = pos;
    while ((s = box_at(fd, pos, fsize, type)) && !memcmp(type, "moof", 4) && s <= 65536 && pos + s < 0xf0000000u) {
        free(moof);
        if (!(moof = malloc(s)) || pread(fd, moof, s, pos) != (ssize_t)s) { result = -1; goto out; }
        uint64_t ms = box_at(fd, pos + s, fsize, type);
        if (!ms || memcmp(type, "mdat", 4)) break;
        int n0[2] = { tr[0].n, tr[1].n }, c0[2] = { tr[0].nc, tr[1].nc };
        uint64_t t0[2] = { tr[0].total, tr[1].total };
        if (read_moof(moof, s, pos, tr) != (int64_t)ms - 8) {
            for (int k = 0; k < 2; k++) { tr[k].n = n0[k]; tr[k].nc = c0[k]; tr[k].total = t0[k]; }
            break;
        }
        for (int k = 0; k < 2; k++) { prev_n[k] = n0[k]; prev_nc[k] = c0[k]; prev_total[k] = t0[k]; }
        prev_pos = pos;
        pos += s + ms;
        frags++;
    }
    if (frags && tr[0].nc > prev_nc[0] && !samples_intact(fd, &tr[0], prev_nc[0])) {
        for (int k = 0; k < 2; k++) { tr[k].n = prev_n[k]; tr[k].nc = prev_nc[k]; tr[k].total = prev_total[k]; }
        pos = prev_pos;
    }
    if (!tr[0].n) goto out;

    /* Movie length = video length. */
    int ti = -1;
    uint32_t scale[2] = { SCALE, SCALE };
    rebuild(&b, init, init_len, tr, &ti, scale, (uint32_t)tr[0].total);
    uint8_t mdat[8];
    wr32(mdat, (uint32_t)(pos - hdr));
    memcpy(mdat + 4, "mdat", 4);
    /* Index first and flushed, then the one small write that switches the file over. */
    if (b.err || ftruncate(fd, pos) || lseek(fd, pos, SEEK_SET) < 0 || write_all(fd, b.p, b.n) ||
        fsync(fd) || pwrite(fd, mdat, 8, hdr) != 8 || fsync(fd)) { result = -1; goto out; }
    result = 1;
out:
    for (int k = 0; k < 2; k++) {
        free(tr[k].size); free(tr[k].dur); free(tr[k].key); free(tr[k].chunk_off); free(tr[k].chunk_n);
    }
    free(init); free(moof); free(b.p);
    close(fd);
    return result;
}
