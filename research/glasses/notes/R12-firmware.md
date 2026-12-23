# R12: camera software (23 Dec 2026)

SDK = [luckfox-pico](https://github.com/LuckfoxTECH/luckfox-pico) (read at 824b817). PicoCam = [luckfox-picocam](https://github.com/anand34577/luckfox-picocam) (3c04bd2, MIT). `#n` = SDK issue, `https://github.com/LuckfoxTECH/luckfox-pico/issues/n`.

## Decision
1. **Write one small recorder** on Rockchip's closed `rockit` (encoder) and `rkaiq` (image control) libraries: video from PicoCam, sound from Rockchip's `rkipc`.
2. **Do not ship `rkipc`.** It records video with sound, but as a normal MP4 that is never flushed, so a power cut loses the file. Its files only take MP2/MP3 sound.
3. **2304x1296, 30 fps, H.265, 12 Mb/s, AAC, "hybrid" MP4**, 3 minutes per file.
4. **Start the camera once per power-up, never restart it.** On the sister chip RV1106, restarting hangs the card bus about once in 5–20 tries (#376, open).
5. **Chip: RV1103G1.** No file name in the SDK mentions the better-stocked RV1103B.
6. **Bench board: Luckfox Pico Plus, not Mini B.** The Mini leaves the microphone inputs unconnected; the Plus has them on pads TP1, TP2, TP4 (`docs/rv1103/SCH_*.pdf`).

## Where to start coding
| Part | Start from | Calls, in order |
|---|---|---|
| Image | PicoCam `picocam/firmware/src/media/isp.cc` | `rk_aiq_uapi2_sysctl_enumStaticMetasByPhyId`, `_preInit_devBufCnt`, `_preInit_scene`, `_init`, `_prepare`, `_start` |
| Video | PicoCam `video.cc`, same folder; SDK `media/samples/example/demo/sample_demo_vi_venc.c` (`--wrap 1`) | `RK_MPI_SYS_Init`; `RK_MPI_VI_SetDevAttr`, `_EnableDev`, `_SetDevBindPipe`, `_SetChnAttr`, `_SetChnWrapBufAttr`, `_EnableChn`; `RK_MPI_VENC_CreateChn`, `_SetRcParam`, `_SetChnBufWrapAttr`, `_SetChnRefBufShareAttr`, `_StartRecvFrame`; `RK_MPI_SYS_Bind`; loop `RK_MPI_VENC_GetStream`, `_ReleaseStream` |
| Sound | SDK `project/app/rkipc/rkipc/common/audio/rv1106/audio.c`, `media/samples/simple_test/simple_ai_get_frame.c` | `RK_MPI_AI_SetPubAttr` (`hw:0,0`, 48 kHz, 16 bit, 2 channels), `_Enable`, `_EnableChn`, loop `_GetFrame`, `_ReleaseFrame`; then [vo-aacenc](https://github.com/mstorsjo/vo-aacenc), 128 kb/s |
| MP4 | PicoCam `mp4.cc` (260 lines, video only, `hvc1` tag) | add sound track, `fsync` every 1 s (now 5 s), finishing step |

Encoder: `RK_VIDEO_ID_HEVC`, `VENC_RC_MODE_H265VBR`, `u32BitRate` 12000, `u32MaxBitRate` 16000, `u32Gop` 30, `VENC_GOPMODE_NORMALP`, `u32BufSize` 2 MB, wrap 324 lines. Keep H.264 as a setting. `rockit` has no AAC encoder. Skip `librkmuxer.so`: FFmpeg code without source.

## Power-cut-safe MP4
Each second becomes a complete fragment, then `fsync` (this kernel also flushes the FAT and card cache). On stop, append a full index and turn the spare `free` box at the start into one large `mdat`: now it is a normal MP4 ([method, from OBS](https://obsproject.com/blog/obs-studio-hybrid-mp4)). Before USB mode, finish any cut-off file.

My PC test (20 s, H.265 + AAC, 20 random cuts):

| Written as | Unreadable | Worst loss |
|---|---|---|
| Normal MP4 | 20 of 20 | all |
| Hybrid MP4, cut while recording | 0 | 0.3 s |
| Fragmented MP4, MPEG-TS, MKV | 0 | 0.3 s |

On the glasses, add the unflushed second: expect up to 2 s. FFmpeg's `hybrid_fragmented` flag makes reference files. Scripts: `work/R12-firmware/py/`.

## Memory: fits in 64 MB
- Media pool 24 MB. PicoCam lists 3 MP video plus a detector as fitting; it was tested on a real Pico and Pico Plus with the SC3336 (default 25 fps). My estimate for our stream: 13 MB.
- Linux keeps 33.6 MB, 15.8 MB available in the stock image (#79).
- Needed: wrap and reference sharing (calls above), `.bin` tuning file, no NPU or network. Write queue 4 MB (2.7 s).
- Wrap mode forbids image flip; use the sensor's flip.

## Start time: about 2–3 s expected, not measured
Mini B log without camera (#338): kernel done at 0.32 s, stock scripts until 2.79 s, camera modules until 3.49 s (0.39 s of it unloading unused sensor drivers).

Own init script: from `sysdrv/drv_ko/insmod_ko.sh` keep only `rk_dvbm`, `videobuf2-*`, `sc3336`, `video_rkcif`, `video_rkisp`, both `csi2-dphy`, `rga3`, `mpp_vcodec`, `snd-soc-rv1106`, `rockit` (its arguments, `isp_max_h=1296`). Start the recorder, then everything else.

Estimate: loader 0.5–1.0 + kernel 0.3 + modules 0.3 + pipeline 0.3–0.8 + exposure 0.3 = 1.7–2.7 s. Keep streaming 20 s after a stop, so a second clip starts at once. Rockchip's fast boot exists here only for RV1106 boards, unsupported (#198, #99). Sleep: the RV1103 has one always-on pin, so a button probably cannot wake it.

## Storage and USB drive
- SPI NAND: read-only system, small settings area. SD card: videos only, one FAT32 partition, 32 GB = over 5 h.
- SDK `sysdrv/tools/board/android-tools/S50usbdevice`: `UMS_EN=on`, `UMS_BLOCK=/dev/mmcblk1`, all else off, card unmounted on our side. Choose once per boot: reconfiguring hangs (#151, #296).
- Mass storage, not MTP: Mac and iPhone lack MTP (memory).

## Gyro log
LSM6DS3TR-C, kernel driver `st_lsm6dsx`, 416 Hz, same monotonic clock as the frames, into `clip.gcsv` ([format](https://docs.gyroflow.xyz/app/technical-details/gcsv-format)). `frame_readout_time` 31.8 ms (from the SC3336 driver: 1296 of 1360 lines).

## Processes and states
`init` → `recorder` (threads: video, sound, writer, gyro, UART) or `usb-mode`. Only the writer feeds `/dev/watchdog`.

| State | Camera chip | Leaves when |
|---|---|---|
| Off / Music only | unpowered | button or USB cable |
| Starting | MODE pin high, records by itself | `REC`: beep. None in 6 s: power-cycle once, then error beep |
| Recording | `STAT` every second | button, 5 % battery, card full: `STOP` |
| Saving | finishes file: `SAVED`; streams on 20 s; unmounts: `SAFE` | `SAFE`, or 5 s silence: cut power |
| USB drive | MODE pin low, camera never started | cable out |

UART, 115200, text lines with checksum. To camera: `TIME`, `START`, `STOP`, `OFF`. Back: `HELLO`, `REC`, `STAT,seconds,free_minutes,temperature`, `SAVED`, `SAFE`, `ERR`. Without `TIME`, number the files. The recording light hangs on the camera supply, not on software.

## For the board designer
- RV1103 pins: codec LINEOUT 21, VCM 22, AVDD1V8 23, MIC0P 24, MICBIAS 25, MIC1P 26; camera I2C 4/5; gyro I2C 54/55; controller UART3 RX 56, TX 57; MODE 52; gyro interrupt 53; debug UART 49/50.
- **Own clean 1.8 V regulator for pin 23**: otherwise loud noise while encoding (#263).
- Analogue microphones only.

## Licences
| Part | Publish? |
|---|---|
| Our code; parts of PicoCam (MIT), rkipc (BSD), vo-aacenc (Apache-2.0) | yes, keep notices |
| Kernel, U-Boot, BusyBox (GPL-2.0, memory) | patches yes |
| `rockit`, `rkaiq`, tuning files (no licence found) | no |
| `rkbin` boot files (copying allowed) | link only |

Publish source and a build script, never a finished image.

## Build and tasks
Ubuntu 22.04 in WSL; remove spaces from PATH first ([wiki](https://wiki.luckfox.com/Luckfox-Pico-Pi/SDK/)).

| Task | Lines (estimate) | Needs board |
|---|---|---|
| 1 MP4 writer, finisher, cut tests | 500 | no |
| 2 Video recorder | 500 | yes |
| 3 Fast init, trimmed image | 150 | yes |
| 4 Sound + AAC | 250 | yes |
| 5 Queue, segments, watchdog | 250 | partly |
| 6 USB mode | 60 | yes |
| 7 UART and states, both ends | 400 | at the end |
| 8 Gyro log | 200 | yes |

## Riskiest unknown
**Cold start to first saved frame, repeated without hangs.** Pico Plus + SC3336 + SD card: the controller switches the 5 V and starts a millisecond display in front of the lens; the first frame shows the answer. Run 100 cycles, 50 with random power cuts. Up to 3 s: go. Over 5 s: RV1106 with fast boot. Second: record sound while encoding, before and after a separate 1.8 V supply.

## Not verified
Nothing ran on hardware. Unknown: start time, 30 fps at 12 Mb/s with sound, playback on phones, AAC load, power use, iPhone reading the drive. Wi-Fi (SDK drivers: AIC8800, RTL8189FS) is left out of v1.
