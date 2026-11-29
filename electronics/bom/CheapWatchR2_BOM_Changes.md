# BOM changes: old Gate2 / 8-builds files vs current schematic/PCB (generated 2026-11-22)

Source of truth: proj_get_bom of the current project (197 components).
Prices/stock come from the old sheets (verified 2026-11-18, 4 days old). No live LCSC/JLC pricing API was
reachable from this session; lines marked ESTIMATE-unverified have no prior price.

## Removed vs old
- U7 DW01A (C351410) and Q1 FS8205A (C2830320): battery protection is NOT in the current design.
  Use a protected cell (PCM) or add protection back before ordering.
- Dock pogo pins C2826547 on the watch: replaced by copper coil pads CP1/CP2 + Schottky bridge.
- 12 pF crystal caps (C1547) from the 8-builds file: not in the current schematic.
- Old Gate2 LDO C5148691 (3.0 V): current part is XC6206P332MR-G (3.3 V, C5446).

## Added / changed
- 74HC595BQ x3 (was x2), AO3401A P-MOSFET x12 (power path + 10 LED row drivers), AO3400A x3, B5819WS x6,
  MM3Z5V6, L1 22 uH, USB-C connector, USBLC6-2SC6, SW1+SW2 (BOOT/RESET), SW3 (YSS18), 3x BM02B-SRSS-TB,
  470 R x10, 5.1 k x2, 2.2 uF and 4.7 uF caps.
- Ref changes: accel U2 -> U4, mag U3 -> U5, MCU U1 -> U3, regulator U8 -> U1, charger U6 -> U2.

## Open design issues found while routing (affect the BOM/schematic)
- SINK7 and ROW_G5 have no shift-register pin: U6 pin 7 = NetU6_7, U7 pin 7 = NetU7_7, U8 pins 4-7,9 unused.
- LCSC numbers still to add: USB1, SW3, D1 (USBLC6-2SC6), 5.1 k resistors.

## Files
- CheapWatchR2_BOM_Current.csv  : full current BOM with qty, LCSC, price, stock, change flag
- CheapWatchR2_Cost_5units_2L_vs_4L.csv : cost for 5 units, 2-layer vs 4-layer
- Archive_2026-11-18/ : superseded BOM/cost files (kept, not deleted)
