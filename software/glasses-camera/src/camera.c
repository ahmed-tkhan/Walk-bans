/* SPDX-License-Identifier: MIT
 * Order of calls and encoder settings follow PicoCam (MIT), see NOTICES. */
#include "camera.h"
#include <pthread.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "rk_aiq_user_api2_ae.h"
#include "rk_aiq_user_api2_imgproc.h"
#include "rk_aiq_user_api2_sysctl.h"
#include "rk_mpi_mb.h"
#include "rk_mpi_sys.h"
#include "rk_mpi_venc.h"
#include "rk_mpi_vi.h"

#define CHECK(x) do { int r_ = (x); if (r_) { fprintf(stderr, "camera: %s = %#x\n", #x, r_); return -1; } } while (0)

static camera_cb_t callback;
static int is_h265;

static int isp_start(camera_cfg_t *c)
{
    static rk_aiq_static_info_t info;
    setenv("HDR_MODE", "0", 1);
    CHECK(rk_aiq_uapi2_sysctl_enumStaticMetasByPhyId(0, &info));
    const char *name = info.sensor_info.sensor_name;
    if (!c->width || !c->height) {
        c->width = info.sensor_info.support_fmt[0].width;
        c->height = info.sensor_info.support_fmt[0].height;
    }
    rk_aiq_uapi2_sysctl_preInit_devBufCnt(name, "rkraw_rx", 2);
    rk_aiq_uapi2_sysctl_preInit_scene(name, "normal", "day");
    rk_aiq_sys_ctx_t *ctx = rk_aiq_uapi2_sysctl_init(name, c->iq_dir, NULL, NULL);
    if (!ctx) { fprintf(stderr, "camera: no image control for %s in %s\n", name, c->iq_dir); return -1; }
    CHECK(rk_aiq_uapi2_sysctl_prepare(ctx, 0, 0, RK_AIQ_WORKING_MODE_NORMAL));
    CHECK(rk_aiq_uapi2_sysctl_start(ctx));

    Uapi_ExpSwAttrV2_t ae;
    CHECK(rk_aiq_user_api2_ae_getExpSwAttr(ctx, &ae));
    ae.stAuto.stFrmRate.isFpsFix = true;
    ae.stAuto.stFrmRate.FpsValue = c->fps;
    rk_aiq_user_api2_ae_setExpSwAttr(ctx, ae);
    rk_aiq_uapi2_setExpPwrLineFreqMode(ctx, c->mains_hz == 50 ? EXP_PWR_LINE_FREQ_50HZ : EXP_PWR_LINE_FREQ_60HZ);
    if (c->flip) rk_aiq_uapi2_setMirrorFlip(ctx, true, true, 4);
    return 0;
}

static int vi_start(const camera_cfg_t *c, int wrap_lines)
{
    VI_DEV_ATTR_S dev;
    memset(&dev, 0, sizeof dev);
    if (RK_MPI_VI_GetDevAttr(0, &dev) == RK_ERR_VI_NOT_CONFIG) CHECK(RK_MPI_VI_SetDevAttr(0, &dev));
    if (RK_MPI_VI_GetDevIsEnable(0) != RK_SUCCESS) {
        CHECK(RK_MPI_VI_EnableDev(0));
        VI_DEV_BIND_PIPE_S bind;
        memset(&bind, 0, sizeof bind);
        bind.u32Num = 1;
        CHECK(RK_MPI_VI_SetDevBindPipe(0, &bind));
    }
    VI_CHN_ATTR_S a;
    memset(&a, 0, sizeof a);
    a.stIspOpt.u32BufCount = 2;
    a.stIspOpt.enMemoryType = VI_V4L2_MEMORY_TYPE_DMABUF;
    a.stIspOpt.stMaxSize.u32Width = a.stSize.u32Width = c->width;
    a.stIspOpt.stMaxSize.u32Height = a.stSize.u32Height = c->height;
    a.enPixelFormat = RK_FMT_YUV420SP;
    a.enCompressMode = COMPRESS_MODE_NONE;
    a.u32Depth = 0;
    a.stFrameRate.s32SrcFrameRate = a.stFrameRate.s32DstFrameRate = -1;
    CHECK(RK_MPI_VI_SetChnAttr(0, 0, &a));
    VI_CHN_BUF_WRAP_S w;
    memset(&w, 0, sizeof w);
    w.bEnable = RK_TRUE;
    w.u32BufLine = wrap_lines;
    w.u32WrapBufferSize = wrap_lines * c->width * 3 / 2;
    CHECK(RK_MPI_VI_SetChnWrapBufAttr(0, 0, &w));
    CHECK(RK_MPI_VI_EnableChn(0, 0));
    return 0;
}

static int venc_start(const camera_cfg_t *c, int wrap_lines)
{
    VENC_CHN_ATTR_S a;
    memset(&a, 0, sizeof a);
    a.stVencAttr.enType = c->h265 ? RK_VIDEO_ID_HEVC : RK_VIDEO_ID_AVC;
    a.stVencAttr.u32Profile = c->h265 ? 0 : 100;
    a.stVencAttr.enPixelFormat = RK_FMT_YUV420SP;
    a.stVencAttr.u32MaxPicWidth = a.stVencAttr.u32PicWidth = a.stVencAttr.u32VirWidth = c->width;
    a.stVencAttr.u32MaxPicHeight = a.stVencAttr.u32PicHeight = a.stVencAttr.u32VirHeight = c->height;
    a.stVencAttr.u32StreamBufCnt = 4;
    a.stVencAttr.u32BufSize = 2 * 1024 * 1024;
    a.stGopAttr.enGopMode = VENC_GOPMODE_NORMALP;
    if (c->h265) {
        a.stRcAttr.enRcMode = VENC_RC_MODE_H265VBR;
        VENC_H265_VBR_S *r = &a.stRcAttr.stH265Vbr;
        r->u32Gop = c->fps;                     /* one key frame a second */
        r->u32SrcFrameRateNum = r->fr32DstFrameRateNum = c->fps;
        r->u32SrcFrameRateDen = r->fr32DstFrameRateDen = 1;
        r->u32BitRate = c->kbps;
        r->u32MaxBitRate = c->kbps * 4 / 3;
        r->u32MinBitRate = c->kbps / 2;
    } else {
        a.stRcAttr.enRcMode = VENC_RC_MODE_H264VBR;
        VENC_H264_VBR_S *r = &a.stRcAttr.stH264Vbr;
        r->u32Gop = c->fps;
        r->u32SrcFrameRateNum = r->fr32DstFrameRateNum = c->fps;
        r->u32SrcFrameRateDen = r->fr32DstFrameRateDen = 1;
        r->u32BitRate = c->kbps;
        r->u32MaxBitRate = c->kbps * 4 / 3;
        r->u32MinBitRate = c->kbps / 2;
    }
    CHECK(RK_MPI_VENC_CreateChn(0, &a));
    VENC_CHN_BUF_WRAP_S w;
    memset(&w, 0, sizeof w);
    w.bEnable = RK_TRUE;
    w.u32BufLine = wrap_lines;                  /* must match the input side */
    CHECK(RK_MPI_VENC_SetChnBufWrapAttr(0, &w));
    VENC_CHN_REF_BUF_SHARE_S share;
    memset(&share, 0, sizeof share);
    share.bEnable = RK_TRUE;
    CHECK(RK_MPI_VENC_SetChnRefBufShareAttr(0, &share));
    VENC_RECV_PIC_PARAM_S recv;
    memset(&recv, 0, sizeof recv);
    recv.s32RecvPicNum = -1;
    CHECK(RK_MPI_VENC_StartRecvFrame(0, &recv));
    return 0;
}

static void *video_thread(void *arg)
{
    (void)arg;
    VENC_STREAM_S st;
    VENC_PACK_S pack;
    memset(&st, 0, sizeof st);
    st.pstPack = &pack;
    for (;;) {
        if (RK_MPI_VENC_GetStream(0, &st, 200) != RK_SUCCESS) continue;
        const uint8_t *d = (const uint8_t *)RK_MPI_MB_Handle2VirAddr(pack.pMbBlk);
        int key = is_h265 ? pack.DataType.enH265EType == H265E_NALU_IDRSLICE || pack.DataType.enH265EType == H265E_NALU_ISLICE
                          : pack.DataType.enH264EType == H264E_NALU_IDRSLICE || pack.DataType.enH264EType == H264E_NALU_ISLICE;
        callback(d, pack.u32Len, (int64_t)pack.u64PTS, key);   /* copies, so the buffer goes back at once */
        RK_MPI_VENC_ReleaseStream(0, &st);
    }
    return NULL;
}

int camera_start(camera_cfg_t *c, camera_cb_t cb)
{
    callback = cb;
    is_h265 = c->h265;
    if (isp_start(c)) return -1;
    CHECK(RK_MPI_SYS_Init());
    int lines = (c->height / 4 + 15) & ~15;
    if (vi_start(c, lines) || venc_start(c, lines)) return -1;
    MPP_CHN_S from, to;
    memset(&from, 0, sizeof from);
    memset(&to, 0, sizeof to);
    from.enModId = RK_ID_VI;
    to.enModId = RK_ID_VENC;
    CHECK(RK_MPI_SYS_Bind(&from, &to));
    pthread_t t;
    return pthread_create(&t, NULL, video_thread, NULL) ? -1 : 0;
}

void camera_key_frame(void) { RK_MPI_VENC_RequestIDR(0, RK_TRUE); }
