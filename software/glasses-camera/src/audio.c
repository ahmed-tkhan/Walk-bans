/* SPDX-License-Identifier: MIT
 * Capture settings follow Rockchip's rkipc (BSD-3-Clause); encoder: vo-aacenc (Apache-2.0).
 * See NOTICES. */
#include "audio.h"
#include <pthread.h>
#include <stdio.h>
#include <string.h>

#include "rk_mpi_ai.h"
#include "rk_mpi_mb.h"
#include <vo-aacenc/cmnMemory.h>
#include <vo-aacenc/voAAC.h>

#define BLOCK (1024 * AUDIO_CHANNELS * 2)

static audio_cb_t callback;
static VO_AUDIO_CODECAPI aac;
static VO_HANDLE enc;
static VO_MEM_OPERATOR mem = { .Alloc = cmnMemAlloc, .Free = cmnMemFree, .Set = cmnMemSet,
                               .Copy = cmnMemCopy, .Check = cmnMemCheck };

static void encode(uint8_t *pcm, int64_t pts)
{
    static uint8_t out[8192];
    VO_CODECBUFFER in = { .Buffer = pcm, .Length = BLOCK }, o = { .Buffer = out, .Length = sizeof out };
    VO_AUDIO_OUTPUTINFO info;
    aac.SetInputData(enc, &in);
    if (aac.GetOutputData(enc, &o, &info) == VO_ERR_NONE && o.Length) callback(out, o.Length, pts);
}

static void *audio_thread(void *arg)
{
    (void)arg;
    static uint8_t block[BLOCK];
    size_t have = 0;
    for (;;) {
        AUDIO_FRAME_S f;
        if (RK_MPI_AI_GetFrame(0, 0, &f, NULL, 500) != RK_SUCCESS) continue;
        const uint8_t *p = (const uint8_t *)RK_MPI_MB_Handle2VirAddr(f.pMbBlk);
        size_t len = f.u32Len;                  /* bytes, as in the kit's sample_ai.c */
        int64_t pts = (int64_t)f.u64TimeStamp - (int64_t)(have / 4) * 1000000 / AUDIO_RATE;
        while (len) {
            size_t n = BLOCK - have < len ? BLOCK - have : len;
            memcpy(block + have, p, n);
            have += n; p += n; len -= n;
            if (have == BLOCK) {
                encode(block, pts);
                pts += 1024 * 1000000LL / AUDIO_RATE;
                have = 0;
            }
        }
        RK_MPI_AI_ReleaseFrame(0, 0, &f, NULL);
    }
    return NULL;
}

int audio_start(const char *card, int kbps, audio_cb_t cb)
{
    callback = cb;
    VO_CODEC_INIT_USERDATA user = { .memflag = VO_IMF_USERMEMOPERATOR, .memData = &mem };
    AACENC_PARAM par = { .sampleRate = AUDIO_RATE, .bitRate = kbps * 1000, .nChannels = AUDIO_CHANNELS, .adtsUsed = 0 };
    voGetAACEncAPI(&aac);
    if (aac.Init(&enc, VO_AUDIO_CodingAAC, &user) != VO_ERR_NONE ||
        aac.SetParam(enc, VO_PID_AAC_ENCPARAM, &par) != VO_ERR_NONE) return -1;

    AIO_ATTR_S a;
    memset(&a, 0, sizeof a);
    snprintf((char *)a.u8CardName, sizeof a.u8CardName, "%s", card);
    a.soundCard.channels = AUDIO_CHANNELS;
    a.soundCard.sampleRate = AUDIO_RATE;
    a.soundCard.bitWidth = a.enBitwidth = AUDIO_BIT_WIDTH_16;
    a.enSamplerate = AUDIO_RATE;
    a.enSoundmode = AUDIO_SOUND_MODE_STEREO;
    a.u32FrmNum = 4;
    a.u32PtNumPerFrm = 1024;
    a.u32ChnCnt = 2;
    if (RK_MPI_AI_SetPubAttr(0, &a) || RK_MPI_AI_Enable(0) || RK_MPI_AI_EnableChn(0, 0)) return -1;
    pthread_t t;
    return pthread_create(&t, NULL, audio_thread, NULL) ? -1 : 0;
}
