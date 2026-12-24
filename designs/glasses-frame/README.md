# Glasses frame: the fit sample

Five printed parts that you can put on your head. They show whether the width, the nose, the bend behind the ear and the look are right, before any electronics go in. All holes and pockets for the camera, boards, battery and speakers are already there. Nothing of this has been printed yet; all numbers come from the computer model.

## What to print

| File in `parts/` | What it is | Time | Supports |
|---|---|---|---|
| `front.stl` | Front with nose pads | 2.1 h | yes |
| `arm-right.stl` | Right arm, camera side | 1.5 h | yes |
| `arm-left.stl` | Left arm | 1.5 h | yes |
| `lid-right.stl`, `lid-left.stl` | Lids for the head side of the arms | 0.3 h each | no |

Together a little under 6 hours and about 25 g of material.

## Settings in Bambu Studio

- Printer Bambu Lab H2S, **0.2 nozzle**, profile "0.10mm Standard".
- Material **ASA**, black. Door closed. For a first quick fitting PLA also works, but it goes soft in a hot car.
- **Do not turn the parts.** They already lie the right way: front on its face, arms on their outer side, lids flat.
- Supports for the front and the arms: type "tree (auto)", "on build plate only", threshold angle 30. No supports for the lids.
- For a cleaner face you can stand the front upright on its lower edge instead, with the same supports and a 5 mm brim. That takes 3.0 h. It is 50 mm high on two narrow feet, so watch the first layers.
- Bambu Studio shows a notice about a high bed temperature. All five parts show it, so it belongs to the ASA profile and not to a part.

## Clean up

1. Break off the supports. They touch almost the whole face, except about 2 cm in the middle, and the edges and ends of the arms. These places come out rough: smooth them with sandpaper, first 180, then 400.
2. Turn a 2 mm drill bit through the hinge holes **by hand**. The pin should sit tight in the arm and turn freely in the front.

## Put it together

1. Hold the arm in the opened position against the front, so that the three hinge rings line up.
2. Push in a **steel pin, 2 mm thick and 16 mm long**, until nothing sticks out. A piece of 1.75 mm filament also works for the fitting: cut 18 mm and press the ends flat with something hot.
3. Lids: push the tongue under the front edge first, then press the lid flat. Close it with two M1.6 x 5 screws for plastic, or with tape for now. To open it later, lift it at the sound slot on the lower edge.
4. Folding: right arm first, then the left. The left arm rests on the right one and stands off a little. That is expected.

Lenses are not needed for the fitting. The grooves are made for lenses 2 mm thick with a curve of 110 mm radius, but no real lens has been tried. Do not force one in.

## Wear it for 20 minutes and check

- **Above the ears** (141 mm between the arms): light touch on both sides, no pressure, no gap?
- **Bend behind the ear**: does it start right behind the top of the ear? If not, mark the right place on the arm with a pencil.
- **Nose**: do both pads rest evenly? Does the frame stay up when you look down and shake your head?
- **Eyes and cheeks**: do eyelashes or cheeks touch the frame when you blink and smile?
- **Corners** (153 mm wide): do they stand out too far next to your face?
- **Mirror**: is it level, and does it look like the glasses you want?
- **Hinges**: do both arms open to the same position, without wobble and without scraping?

Note what is wrong and by how many millimetres. Every size is one line at the top of `frame.py`, for example `BEND_AT` for the bend, `FLARE` for the width at the ears and `PAD_AT` for the nose pads.

## Other files

`pictures/` shows the frame from outside, inside and cut open. `checks.txt` lists every check with its result. `python frame.py` builds everything again and also writes `.step` files for other CAD programs. It needs build123d and the two files beside it, `cadkit.py` and `lens-outline.json`.
