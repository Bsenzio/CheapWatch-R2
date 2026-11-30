# CheapWatch R2 – enclosure prototype for JLC3DP (1 set)

Units: mm. Frame: watch centre at (25, 25), +Z toward the LEDs. Each part is a single valid solid (STEP + STL).

| File | Material (opaque / clear) | Overall size | Notes |
|---|---|---|---|
| `Housing_bottom` | opaque | 40.6 x 50.6 x 6.0 | Floor 0.8, wall 1.1. USB-C opening 11.0 x 4.0, switch slots, two 2.0 mm probe holes under SW1/SW2, strap lugs 3.0 thick. |
| `Cradle_plastic` | opaque | 21.3 x 29.3 x 5.1 | Battery + motor cradle. Plate 1.7. Some pockets leave 0.35 mm of plastic. |
| `Cover_light_shield` | opaque (black recommended) | 40.6 x 40.6 x 4.7 | **Faceplate integrated**: 0.8 mm opaque top skin (z 8.7-9.5) with the LED windows, over the light-shield cells. Lens seat r = 18.65 mm, depth 0.8 mm, two finger notches. |
| `Clear_lens` | clear | 36.8 x 36.8 x **2.2** | 0.8 mm body + 8 mm pull knob 1.4 mm high = **2.2 mm overall** (was 1.7). Glue it into the seat (0.25 mm radial clearance). |

## What changed vs. the rejected files
- The 0.25 mm black faceplate no longer exists as a part. It is the 0.8 mm skin of `Cover_light_shield`; window positions come from the same LED coordinates (`leds.json`), so they stay aligned with the pockets under them.
- The lens is 2.2 mm thick overall (was 1.7). The snap lips (0.2 mm) were removed; the lens is glued, so no feature thinner than 0.8 mm is needed to hold it.

## Fit check against the current PCB (Altium STEP, PCB top at z = 7.6)
- Tallest top-side part reaches z = 8.60; the skin underside is at z = 8.70 (0.10 mm clearance).
- Cover vs top-side parts, cover vs PCB, lens vs cover: 0.000 mm3 interference.
- Height above the PCB: skin top 9.5, lens top 10.3, knob top 11.7.

## Known print risks (not verified with the JLC3DP quote tool)
- LED windows are small on purpose: 0.6 mm dots, 1.4 x 0.45 mm segments, icons scaled into 1.6 x 0.9 mm (strokes down to ~0.1 mm). JLC3DP's resin guideline lists 0.8 mm for details, so these may be rejected or fill in.
- Light-shield cell walls around each LED are 0.4 mm.
- The 0.2 mm bridges in the degree sign, Bluetooth and "A" windows are below 0.8 mm.
If the quote tool flags them, the window and wall sizes are parameters in `build_faceplate.py` / `build_enclosure.py`.
