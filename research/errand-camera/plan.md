# Errand camera: plan

Status: direction set 24 December 2026. Nothing bought or tested. This replaces the self-contained glasses in [../glasses/architecture.md](../glasses/architecture.md), which stay as a fallback.

## Goal

Film shopping and cleaning from the wearer's point of view, about 4 hours at a time, for a personal YouTube channel. One wearer. No deadline. Building hardware skills counts as success.

## Decisions

| Topic | Decision |
| --- | --- |
| Glasses | Camera and recording light only. A wire goes under the shirt to a belt pack |
| Belt pack | Computer, memory card, power bank. Size is not critical |
| Sound | None: no microphones, speakers or Bluetooth |
| View | Wide, tilted down so the hands are in the picture |
| Computer (to test) | Raspberry Pi Zero 2 W, saving the camera's own H.264 without re-encoding |
| Camera (to test) | USB camera with its own H.264 compression |

## Next step: test on the table and on one errand

Questions it answers: is the view right, how far down must the camera point, is the shake acceptable, does it run 4 hours, how warm does the camera get?

| Buy | Rough cost, CAD | Note |
| --- | --- | --- |
| Arducam B0201 USB camera (IMX291, 120° diagonal, H.264) | 100 to 120 | US$70.52 at [Robotshop](https://www.robotshop.com/products/arducam-1080p-low-light-wide-angle-usb-camera-module-w-microphone). Its microphone goes unused |
| Raspberry Pi Zero 2 W | 30 | |
| microSD card, 128 GB, high endurance | 30 | |
| USB power bank, 10,000 mAh | 35 | Use one you own if you have it |
| Micro-USB OTG adapter, 2 m USB extension, short Micro-USB power cable | 20 | |

Prices other than the camera are estimates. The B0201 is for testing only: its board is about 38 × 38 mm (not confirmed), too big for the glasses.

Then: run [the recorder](../../software/errand-camera/README.md), tape the camera to the side of a pair of glasses, run the wire to your pocket, and do one real errand.

## Open

- A small enough camera for the frame. A first search found no module with all of: about 10 to 15 mm head, wide lens, 1080p, H.264 and USB.
- Smoothing the shake. The test camera has no motion sensor.
- Stores may forbid filming, and other people did not agree to be filmed: ask, or blur faces.
