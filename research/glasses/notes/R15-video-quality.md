# R15: video and sound quality for version 1

## Recommendation
Record **2304x1296 at 30 fps, H.265, about 12 Mb/s, landscape**, from a 3 MP 1/2.8" class sensor with a wide lens. Point the camera **8 degrees below the frame's horizontal, straight ahead**. Keep exposure short. Fit a **cheap gyroscope and log it, but ship v1 without in-camera stabilisation**. Use **two analog MEMS microphones near the front**, with a sheltered, mesh-covered port.

## Version 1 recording specification
| Item | Spec | Reason |
|---|---|---|
| Sensor | SC3336 class: 3 MP, 1/2.8", 2.45 um, 2304x1296, rolling shutter | Supported on Luckfox RV1103 boards; big enough pixels; native size leaves stabilisation margin |
| Lens / FOV | Want H 90-100 deg, V >= 55 deg. Accept the stock module: H 84, V 44, D 98, F2.0 | First person needs width; V 44 cuts off hands and faces close up |
| Orientation | Landscape | Sensor is 16:9; turned to portrait it is only about 44 deg wide |
| Mounting | Optical axis 8 deg down, 0 deg yaw (cancel the frame's wrap), 0 deg roll (within 1 deg) | Head and gaze sit downward when walking; V FOV is small |
| Position | Front outer corner (hinge/endpiece), about eye height; lowest practical spot above the eye line is fine (<= 20 mm) | Height hardly matters beyond arm's length |
| Resolution / rate | 2304x1296p30 (fallback 1920x1080p30) | |
| Codec | H.265 Main, MP4 tagged `hvc1`, GOP 1 s; settings switch for H.264 at 18 Mb/s | |
| Bit rate | 12 Mb/s VBR, cap 16 | Moving head-cam scenes are hard to encode |
| Size | about 91 MB/min with audio; 30 min = 2.7 GB; 32 GB card about 5 h | |
| Exposure | Auto, shutter first: 1/500-1/1000 outdoors; indoors 1/120 (60 Hz flicker-free); only at maximum gain 1/60; never 1/30 | Blur cannot be removed later |
| Noise reduction | ISP 3DNR on, moderate | Too strong smears when the head moves |
| Audio | 2 mics, 48 kHz, 16 bit, AAC-LC 128 kb/s | |
| Gyro | LSM6DS3TR-C (C967633), 416 Hz, +/-1000 dps, on-chip low pass about 100 Hz | Logged to `.gcsv` |
| Files | 3 min segments, fragmented MP4 flushed every 1 s; `YYYYMMDD_HHMMSS.mp4` + same-name `.gcsv`; never auto-delete | Survives power loss |

## Evidence and options

**Field of view.** Snap Spectacles 3: 105 deg 2D, 86 deg 3D, f/2.2, square 1216x1216 at 60 fps ([Snap](https://support.spectacles.com/hc/en-us/articles/360033392972-About-Spectacles-3)). Ray-Ban Stories: 1184x1184p30 ([DCW](https://www.digitalcameraworld.com/reviews/ray-ban-stories-review)). Ray-Ban Meta is portrait only, 1440x1920 reported (search summary, not opened); Gen 2 offers up to 3K with a 12 MP ultrawide ([MobileSyrup](https://mobilesyrup.com/2025/09/17/ray-ban-meta-gen-2-announcement-canadian-pricing/)). We choose landscape because of the sensor, and it suits watching on TV or computer. SC3336 module figures: 3.95 mm, F2.0, 98.3/84/44 deg, distortion <33% ([Luckfox](https://wiki.luckfox.com/SC3336-3MP-Camera/)). Pixel 2.45 um comes from distributor listings ([GoPhotonics](https://www.gophotonics.com/products/cmos-image-sensors/smartsens-technology/21-1025-sc3336), search summary).

**Tilt.** Daily-life head pitch is skewed downward ([Sci Rep 2023](https://www.nature.com/articles/s41598-023-32794-z.pdf), search summary). No study gives an ideal camera angle; 8 deg is my engineering choice. Print 0, 8 and 15 deg camera seats and pick after one walk.

**Shake.** Walking or running in place, median peak head velocity stayed under 90 deg/s, mostly 0.8-3 Hz, harmonics to 15-20 Hz ([Grossman 1988](https://link.springer.com/article/10.1007/BF00247595), abstract; figures from search summary). Free running rarely exceeded 160 (pitch) and 200 (yaw) deg/s ([MIT thesis](https://dspace.mit.edu/handle/1721.1/36298)); vigorous voluntary turns reach 780. So +/-1000 dps.

| Stabilisation option | Cost | Verdict |
|---|---|---|
| None | 0 | Watchable standing or slow walking; bouncy when walking briskly |
| Gyro log + Gyroflow afterwards | $1.31 + extended fee; software work | **v1.** Optional step for the owner |
| On-chip gyro EIS | Same gyro; tuning, RAM, crop | **Later.** Luckfox SDK has [sample_vi_eis.c](https://github.com/LuckfoxTECH/luckfox-pico/blob/main/media/samples/example/vi/sample_vi_eis.c) reading an IIO gyro through rkaiq; its build guards name RV1106, so RV1103 (64 MB) is unproven |

Stabilisation is **not required** to ship v1. It is the largest comfort gain after that: a trial found steadier walking video causes less cybersickness (Litleskare and Calogiuri 2019, search summary).

**Crop.** 2304 to 1920 is a 0.83 crop: about +/-7 deg horizontal and +/-4 deg vertical margin at the stock lens. 90 deg/s at 2 Hz is a 7 deg swing, so this covers ordinary walking. No crop can fix up-and-down or forward bounce (translation).

**Gyroflow needs** ([GCSV spec](https://docs.gyroflow.xyz/app/technical-details/gcsv-format), [logging notes](https://old-docs.gyroflow.xyz/logging/gcsv/)): timestamps on the same clock as the video (1 ms or better, microseconds preferred), data-ready interrupt rather than polling, low pass 50-100 Hz, frame readout time, a lens calibration done once. Its docs prefer 90 or 45 degree shutter ([tips](https://docs.gyroflow.xyz/app/getting-started/common-filming-tips-and-issues)). Implement: gyro INT to a SoC GPIO, stamp with CLOCK_MONOTONIC like V4L2 frames; gyro rigid with the camera (same printed part, no flex between them); log raw counts.

| Gyro (JLCPCB stock, 23 Dec) | Noise, mdps/rtHz | Price 1+ | Stock |
|---|---|---|---|
| **LSM6DS3TR-C** C967633 | 5 ([DS](https://www.lcsc.com/datasheet/C967633.pdf)) | $1.31 | 9867 |
| LSM6DSO C2655100 | 3.8 ([DS](https://www.lcsc.com/datasheet/C2655100.pdf)) | $3.84 | 19441 |
| BMI270 C2836813 | <7 typ ([DS](https://www.lcsc.com/datasheet/C2836813.pdf)) | $2.24 | 6128 |
| QMI8658A C3021082 | 13 ([DS](https://www.lcsc.com/datasheet/C3021082.pdf)) | $1.97 | 4702 |
| ICM-42688-P C1850418 | not checked | $22.65 | 2152 |

Noise is irrelevant at this level (about 0.05 dps rms over 100 Hz). Buy on price and driver support.

**Resolution, bit rate, codec.** YouTube's upload table gives 1080p30 8-10 Mb/s in H.264 ([Google](https://support.google.com/youtube/answer/1722171)). HEVC saves very roughly 25-45% (secondary sources, search only). 12 Mb/s HEVC at 1296p is therefore generous. 1440p+ needs a 4 MP sensor with smaller pixels and more RAM: not worth it. 60 fps costs light and bit rate: no. H.265 plays natively on current iPhones and Android; `hvc1` rather than `hev1` matters on Apple ([Apple forum](https://developer.apple.com/forums/thread/79048), search summary). Older Windows PCs may need a HEVC extension (memory), hence the H.264 switch. The RV1103 encodes H.265/H.264 up to 4 MP30 ([datasheet](https://www.lcsc.com/datasheet/C5307358.pdf)).

**Low light.** Even Ray-Ban Meta turns noisy and grainy after sunset ([review](https://www.guidingtech.com/ray-ban-meta-smart-glasses-review/)). At about 28 px/deg, a 40 deg/s head turn smears: 1/1000 1 px, 1/500 2 px, 1/120 9 px, 1/60 19 px, 1/30 37 px. My estimate, untested: daylight good; bright indoors (300 lux) acceptable; living room at night (under 50 lux) grainy. Do not promise night video. F2.0 or faster and no smaller than 2.4 um pixels; do not buy a 5 MP sensor.

## Sound

The RV1103 codec has 2 ADCs at 90 dB SNR, differential or single-ended mic inputs, up to 96 kHz, mic bias 1.44-1.75 V, boost 0 or 20 dB, ALC PGA -9 to +37.5 dB ([datasheet](https://www.lcsc.com/datasheet/C5307358.pdf)). Its pins are MIC0P_MICP and MIC1P_MICN: **two single-ended mics or one differential**. I found no PDM in the datasheet. So use analog.

| Mic | Port | SNR / AOP | Price, stock |
|---|---|---|---|
| **ZTS6216** C481302 | top | 65 dBA / 125 dB | $0.72, 33014 ([DS](https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2003161906_ZILLTEK-ZTS6216_C481302.pdf)) |
| Alternate MSM381ACB026 C51928208 | bottom (hole through PCB) | 64 dB / 130 dB | $0.31, 4922 ([DS](https://www.lcsc.com/datasheet/C51928208.pdf)) |

Both -38 dBV/Pa. Use two: MIC A on the front face by the camera; MIC B on the underside of the same temple 20-30 mm back. Do not wire across the hinge for stereo; record mono, using B as backup: below about 500 Hz take whichever channel is quieter (wind hits one more than the other).

- **Port:** 1.0 mm hole, path under 2 mm, sealed to the mic with a foam/silicone gasket, no cavity behind it. Outside it, a 5 mm x 1 mm recess filled with acoustic mesh or open-cell foam, facing down, not into the airflow. Turbulence at the port is the cause of wind noise ([Knowles AN-21](https://www.knowles.com/docs/default-source/default-document-library/an-21-microphone-wind-noise.pdf)).
- **Level:** AC couple 1 uF. Start with boost 20 dB, PGA 0 dB; ALC slow (attack about 10 ms, release about 1 s), capped gain so quiet rooms do not hiss. Tune on the first unit; codec full scale is unverified. Software high pass 100-150 Hz.
- **Music:** speakers near the ears, mics at least 80 mm away at the front. While recording, turn music down about 10 dB (setting: keep / duck / pause). No echo cancellation: both ADCs are used, so there is no reference channel. Meta also keeps music playing and admits slight bleed ([help](https://www.meta.com/help/ai-glasses/1344323737876436/), search summary).

## User experience
- **Start:** press to recording <= 2 s from sleep-capable standby, <= 0.5 s if the camera is warm. Do not beep "started" until the first frame is written.
- **Wearer feedback:** rising beep on start, falling on stop, three low beeps for error/full/low battery, played in the speakers (beeps may appear in the file; acceptable). A small LED inside the temple helps when music is loud. The white front LED stays hard-wired. Ray-Ban Meta also uses a white LED and chimes ([Tom's Guide](https://www.tomsguide.com/computing/smart-glasses/this-is-the-blink-and-youll-miss-it-sign-that-meta-glasses-are-recording)).
- **Length:** continuous until stopped, cut into 3 min files without dropped frames. (Meta caps clips at 3 min, per MobileSyrup search summary.)
- **Low battery:** warn at 15%; at 5% close the file and stop; refuse to start below 5%.
- **Last-30-s loop: not in v1.** It needs the camera and encoder always running, costs battery, and records people without a clear start.
- **Time stamps:** set clock from phone or RTC; otherwise number files sequentially.

## Numbers for the team
- Mechanical: camera wedge 8 deg down, yaw 0; gyro on the same rigid part; mics 2.75 x 1.85 x 1.0 mm; gyro 2.5 x 3 x 0.83 mm.
- Electrical: each mic about 120 uA; gyro+accel about 0.9 mA; gyro turn-on 35 ms. Mic bias pin max 3 mA.
- Storage write: about 1.5 MB/s. Card 32 GB minimum.
- Pins: gyro SPI or I2C plus 1 interrupt GPIO; 2 codec mic inputs.

## What matters most to a viewer (in order)
1. Sound without wind roar or clipping (port design, free).
2. Sharp frames: short exposure, good focus of the M12/module lens (free; check focus on every unit).
3. Level, well-aimed, wide view (printed wedge; wider lens if it fits).
4. Steadiness (gyro now, processing later).
5. Bit rate high enough.

Not worth money: 1440p/4K, 60 fps, 5+ MP, premium IMU, stereo or 5-mic arrays, HDR modes.

## Risks and what would change my mind
- **Biggest:** 44 deg vertical FOV frames badly. If a module with about 100 deg H on a 4:3 or taller crop fits, take it.
- RV1103 64 MB may not sustain 2304x1296 HEVC + 3DNR + audio + logging: fall back to 1080p, 10 Mb/s. Then stabilisation margin needs a 0.83 crop of 1080p (softer).
- Gyroflow sync or rolling-shutter readout may need trial and error; log in v1 costs little.
- If on-chip EIS runs on RV1103, make it the default.
- If indoor footage is unusably dark, a larger-pixel 2 MP sensor (GC2053/IMX307 class, memory) beats more megapixels.

## Not verified
Meta and Ray-Ban official spec pages (blocked to fetching); any measured Ray-Ban Meta bit rate; SC3336 official datasheet and readout time; AAC encoding load on RV1103; codec full-scale level; speaker-to-mic leakage; low-light behaviour (needs a real unit). Items marked "search summary" were not opened.
