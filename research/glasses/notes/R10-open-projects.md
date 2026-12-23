# R10: open projects we can learn from or reuse (23 Dec 2026)

## Recommendation
No open project found does "1080p camera plus phone music in ordinary-looking temples". Assemble it from parts of several, and draw our own frame.

**Build on the RV1103 / Luckfox Pico ecosystem for the camera, copy the ideas of Brilliant Labs Frame for the wearable electronics, and put Bluetooth audio on an original ESP32 running ESP32-A2DP.** (The chip choice belongs to the camera lead; V851S references are listed as the fallback.)

## Five most valuable things to reuse, ranked

| # | What | Exactly what to take | Licence and what it demands | Evidence it works |
|---|---|---|---|---|
| 1 | Luckfox Pico (RV1103) board and SDK | `docs/open/luckfox/Luckfox-Pico-Mini_Schematic.pdf` as circuit reference; SDK `media/samples/example/demo/sample_demo_vi_venc.c`, `project/app/rkipc`, `rkmuxer.h` | GitHub reports no repo licence; schematic states none that I checked. Use as reference, redraw, do not republish their files. `librkmuxer.so` is a binary: link on device, do not commit | Sold boards; several third-party firmwares run on them |
| 2 | Brilliant Labs Frame | `docs/open/frame/`: main schematic (PMIC MAX77654, per-cell protection GLF73910 x2, NN02-101 chip antenna, charging pads), mechanical drawing | Schematic says **CERN-OHL-P v2** on the sheet (permissive: keep notices, mark changes). `frame.stl` and drawing: no licence seen, reference only | Shipping product, about 39 g |
| 3 | PicoCam fragmented MP4 writer | `docs/open/picocam-mp4/mp4.cc`, `mp4.h` (about 260 lines) | **MIT**: keep copyright and licence text | Project documents it; no independent power-cut report seen; 3 stars, very new |
| 4 | ESP32-A2DP library | `BluetoothA2DPSink` (I2S out, AVRCP, volume) | **Apache-2.0**: keep licence and notices, mark changed files | About 2,800 stars, pushed Dec 2026 |
| 5 | Gyroflow `.gcsv` log format | Sidecar `clip.gcsv` next to `clip.mp4`; header + `t,gx,gy,gz,ax,ay,az` | A file format, nothing to copy | Supported by Gyroflow |

Sources: [Luckfox SDK](https://github.com/LuckfoxTECH/luckfox-pico) (pushed Mar 2026, 734 stars), [Frame hardware page](https://docs.brilliant.xyz/frame/hardware), [frame-codebase](https://github.com/brilliantlabsAR/frame-codebase) (Oct 2025, licence "other"), [PicoCam](https://github.com/anand34577/luckfox-picocam), [ESP32-A2DP](https://github.com/pschatzmann/ESP32-A2DP), [GCSV](https://docs.gyroflow.xyz/app/technical-details/gcsv-format). Frame weight from a search result: [mixed-news](https://mixed-news.com/en/brilliant-labs-ama-explains-design-goals-tradeoffs-and-future-capabilities/).

### Details that matter
- **Recording and power loss.** `rkmuxer.h` already takes video *and* audio parameters (the header comment names MP2 audio, not AAC) and has a `frag_keyframe` field, so try it first and check that phones play the result. Its source was not found (header + .so only). PicoCam's writer is **video only** (its FAQ says the boards have no microphone); using it means adding an audio track. It flushes each fragment and calls `fdatasync` every 5 s: set that to about 1 s for us.
- **Bluetooth.** A2DP is Bluetooth Classic, which the original ESP32 has and ESP32-S3/C3 do not (memory). So XIAO ESP32S3 glasses projects cannot play phone music. ESP32-A2DP does not support hands-free profile ([README](https://github.com/pschatzmann/ESP32-A2DP)).
- **Instant start / web gallery.** PicoCam has a web UI with a timeline player and SD recording, MIT, but is an always-on IP camera. Take the gallery idea, not the stack. [rerinku-luckfox-pico](https://github.com/rerinku/rerinku-luckfox-pico) (Apache-2.0, streaming only) is a readable 400 KB example of camera + ISP + encoder setup, verified by its author on Pico Plus with SC3336.

## V851S/SE fallback references

| Project | Contents checked | Licence | Note |
|---|---|---|---|
| [TinyVision](https://github.com/YuzukiHD/TinyVision) (Aug 2025) | EasyEDA schematic PDF, gerbers, Allwinner reference DSN/BRD, Linux 4.9 and mainline. Power: MT3520B 3V3, MP2122 1V5/0V9, CJ6211 1V2/2V8; 24-pin camera FPC | Repo says LGPL-2.1 and also ships CERN-OHL-S; which covers hardware is unclear | Best V851 reference. Allwinner reference files are not ours to republish |
| [Yuzukilizard](https://github.com/weiyongwill/V851S) (mirror, Dec 2022) | 4-page schematic: V851S, XR829 Wi-Fi/BT, DCDC, CSI, TF | README: **CERN-OHL-S v2**: a derived board must publish full sources under the same licence | Older |
| [Miaomiao V851S board](https://github.com/KanamiMiao/V851S_Linux_Board) + [OSHWHub](https://oshwhub.com/eda_xmaobrkph/project_xxfjurcx) (Dec 2026) | 64 MB board, camera, mic, speaker; firmware image records MJPEG AVI with sound; sources of software not published; design files need login (not opened) | MIT on OSHWHub, but the platform notice forbids commercial use | Not H.264; not reusable for our recorder |

## Other projects checked

| Project | Verdict |
|---|---|
| [OpenSourceSmartGlasses](https://github.com/Mentra-Community/OpenSourceSmartGlasses) | MIT, KiCad boards and F360 files; RP2040/ESP32 display glasses, superseded by MentraOS. Little to take |
| [MentraOS / Mentra Live](https://github.com/Mentra-Community/MentraOS) | Software (Apache-2.0 per GitHub). I found no published Mentra Live hardware files |
| [OpenGlass](https://github.com/BasedHardware/OpenGlass) / [omiGlass](https://docs.omi.me/doc/hardware/omiGlass.md) | MIT, XIAO ESP32S3 Sense, stills and AI. Docs call battery life and stability unvalidated. Repo moved to Omi |
| [louqingjie/rv1103-carrier-board](https://github.com/louqingjie/rv1103-carrier-board) | Unfinished rocket/dart carrier using a Luckfox module; no licence. Only useful for its copies of RV1103 documents |
| [Project Helios](https://github.com/f1yn/project-helios) | FreeCAD round frames, CC BY-NC-SA 4.0 (from search): avoid in our repo |
| [Tinkerbee hinge](https://github.com/Tinkerbee-Innovations/3Dprint-spectacle-hinge-leg) | **MIT** STL of a hinge add-on and leg. No proof of durability |

**Frames:** I found no openly licensed Wayfarer CAD with hollow temples. Draw it in FreeCAD. I did not reach Thingiverse/Printables licence pages for every candidate, so this is "not found", not "does not exist".

## Numbers for the team

| Item | Value | Source |
|---|---|---|
| Frame front width / hinge spacing / overall length | 135 / 130 / 152 mm | `frame-mechanical-drawing.pdf` |
| Frame STL envelope | 142 x 51.6 x 152.7 mm | measured from `frame.stl` |
| Frame cells | two 105 mAh (210 mAh), round cells at the temple ends behind the ears | hardware page, drawing |
| Frame total weight | about 39 g | search result above |
| Ray-Ban Stories cell in glasses | 167 mAh Li-po | [Stern teardown](https://beckystern.com/2023/04/30/ray-bans-stories-teardown/) |
| Meta temple cells | widths down to 7 mm, steel can; pouch cells waste volume | [Meta](https://engineering.fb.com/2026/06/23/production-engineering/how-meta-built-ultra-narrow-batteries-for-ai-glasses-meta-tech-podcast) |
| Frame camera | OV09734 (720p) | schematic. Not enough for 1080p |

## Traps to avoid
1. **Wires through the hinge.** Commercial flex there breaks when disturbed ([Stern](https://beckystern.com/2023/04/30/ray-bans-stories-teardown/)); wires in hinges fail by repeated bending ([iFixit forum](https://www.ifixit.com/Answers/View/43717/Wires+broken+inside+hinge), from search). Cross as few conductors as possible, use fine silicone wire in a slack loop with strain relief, make the hinge replaceable. (Design advice is mine.)
2. **Heat on the skin.** A XIAO ESP32S3 with camera reportedly passed 80 °C on the chip ([Seeed forum](https://forum.seeedstudio.com/t/my-xiao-esp32s3-with-camera-attached-is-overheating/276523), from search). Spread heat into copper, keep the SoC away from skin, do not print in PLA (memory).
3. **A dev board in the temple.** Hobby builds are bulky; design a narrow board. Use Luckfox only on the bench.
4. **All the mass at the front.** Frame puts cells behind the ears as counterweight.
5. **Choosing ESP32-S3** and then finding there is no A2DP (memory).
6. **MP4 with the index written at the end**: a power cut leaves it unplayable. Fragment it.
7. **Copying share-alike or non-commercial files** into our public repo (CERN-OHL-S, CC BY-NC-SA). `frame.stl`, Luckfox files and Allwinner reference files stay out of git.
8. **Cheap or unknown SD cards** can corrupt segmented recordings ([Ameba forum](https://forum.amebaiot.com/t/amb82-mini-continuous-recording-issue/4992), from search).

## Risks and what would change my mind
- Biggest risk: nothing open shows **RV1103 recording 1080p30 H.264 with sound to SD on a small battery**, with measured current and temperature. I found no measurement. Buy or bench one Pico board before the custom PCB.
- Move to V851S if Luckfox audio capture or `rkmuxer` fragments fail on the bench. Drop the ESP32 if one Linux chip plus a Wi-Fi/BT module gives reliable A2DP sink (not investigated).

## Not verified
- Wind noise, antenna-near-head problems, fixed-focus issues: no usable source found. From memory only: port mics away from the front edge with foam; put the Bluetooth antenna clear of battery and ground metal.
- Power draw and temperature of RV1103 while recording: none found.
- Halo, Even, Vuzix open hardware: not checked. Spy-glasses teardowns and YouTube descriptions: nothing useful reached.
- Schematics other than Frame and TinyVision were not reviewed visually.
