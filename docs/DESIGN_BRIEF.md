# CheapWatch R2 — Design brief (handoff for schematic + PCB)

> The user speaks Spanish; reply in Spanish. Client-facing material is in English.
> Owner / drawn by: **BSSB** (Senzio Tek). Client contact: Yeddi.

---

## 0. Status and what to do next

- Gate 1 (architecture) and Gate 2 (sourcing) are **done and approved** (18 Nov 2026).
- **Next: Gate 3 = schematic** in Altium, then Gate 4 = PCB layout. Stop for user approval after each gate.
- Recommended model plan: schematic with Sonnet (high effort); repetitive placement / variants / BOM export with Sonnet or Haiku (medium); final ERC/DRC + design review with Opus (high).
- Work in stages to control cost: (1) schematic, (2) placement, (3) routing, (4) outputs.

## 1. Tooling (Altium + MCP)

- Altium Designer 26.3 at `C:\Program Files\Altium\AD26`.
- MCP server **eda-agent 0.8.1** (salitronic), venv `C:\Users\SenzioTekUBRAction\EDA Agent\venv` (Python 3.11).
- Registered in `D:\AltiumProjects\.mcp.json` as server `altium` (env: `EDA_AGENT_UI_AUTOMATION=0`, `EDA_AGENT_UPDATE_CHECK=0`, `EDA_AGENT_DISABLE_DASHBOARD=1`). **Open the session in `D:\AltiumProjects`** so it loads.
- In Altium, every session: **File → Run Script → Altium_API → Dispatcher.pas → StartMCPServer**. The loop **auto-stops after ~10 min idle** (see "AUTO-OFF" in the EDA Agent window); re-run it if calls time out.
- Health check: `& "$env:USERPROFILE\EDA Agent\venv\Scripts\python.exe" -m eda_agent doctor`
- Useful eda-agent tools: `proj_create`, `app_create_document`, `sch_sheet_template`, `proj_set_document_parameter`, `obj_create`/`obj_modify`/`obj_delete`, `sch_place_*`, `sch_draw_template`, `lib_easyeda_import` (by LCSC id; EasyEDA API may return 403 if hammered — space requests), `proj_create_variant`, `proj_set_component_variation`, `proj_export_jlc_assembly`, `pcb_*`, `audit`, `design_visual_review`.
- Gotchas learned:
  - Do not launch Altium via computer-use `open_application` (it starts extra instances).
  - `obj_delete` refuses empty filters (safety guard).
  - `sch_sheet_template set` leaves Altium's standard title block ON → duplicated title. Turn it off: close the doc and patch FileHeader `|TitleBlockOn=T|` → `|TitleBlockOn=F|` (olefile, same length), or uncheck Properties → Page Options → Title Block.
  - Set `SheetNumber` / `SheetTotal` parameters or they print `*`.
  - Print-to-PDF dialog needs the user to type the filename (computer-use cannot type in the Windows save dialog).

## 2. Project files

```
D:\AltiumProjects\
  .mcp.json
  Templates\SenzioTek_A4.SchDot        ← company sheet template (A4, title block, logo)
  Templates\SenzioTek_Logo.png         ← linked by the template, do not move
  CheapWatch R2\
    CheapWatch R2.PrjPcb / .SchDoc / .PcbDoc   ← empty, template applied
    BOM\CheapWatchR2_BOM_LCSC_8builds.csv      ← current BOM (LCSC prices, 8 builds)
    BOM\CheapWatchR2_Costos_Componentes_vs_Ensamble.xlsx (older JLC-based model)
    Presentacion\CheapWatchR2_OnePCB_EN.html   ← interactive client page
    DESIGN_BRIEF.md                            ← this file
```

Sheet conventions: template `SenzioTek_A4.SchDot`; parameters `Title` = "CheapWatch R2", `Revision` = "1.0", `DocumentNumber` = sheet number, `DrawnBy` = "BSSB", `SheetNumber`/`SheetTotal` set. Add more sheets (e.g. Power, MCU+RF, Sensors, LED matrix, Haptics/IO) as needed, each with the template.

## 3. Product requirements (from client spec)

- Round wristwatch, **max 38 mm** body (incl. buttons/lugs), as thin as possible.
- Tilt-compensated compass heading; BLE peripheral to central **Infineon KIT_PSE84_AI** (CYW55513 radio); send heading + motion; receive commands to **vibrate** and **wake display**; **button** wakes display.
- **24 h runtime** target; protected single-cell Li battery with **NTC** monitoring.
- Dock: keyed pogo pins, 5 V charging (UART/EN/BOOT not needed: one-time flashing + BLE OTA).
- 5 prototypes. Deliverables later: editable SCH/PCB, Gerbers/drill, BOM + CPL for JLCPCB, ERC/DRC report, dimensioned drawing + cross-section, cost for 5 units, test plan (bring-up, programming, charging, battery life, vibration effect on compass, BLE range with enclosure closed).
- Display replaced: **LED ring + 3 seven-segment digits + degree + status LEDs** (client wanted round; ring gives round look). Client mentioned a **"bullet" indicator** (gunfire alert).

## 4. Architecture (approved)

| Block | Choice |
|---|---|
| MCU + BLE | **WCH CH592F** (QFN-28 4×4), BLE 5, RISC-V, OTA via WCH EVT. 32 MHz crystal. **PCB trace antenna** (WCH reference) with copper keep-out on all layers. |
| Sensors | **SC7A20HTR** accelerometer (LIS3DH-compatible, wake-on-motion INT) + **MMC5603NJ** magnetometer (WLP-4). Shared I2C. Keep mag far from motor, battery, coil/ferrite. |
| Display | 64 ring LEDs + 22 LEDs for 3×7-seg + degree + 5 status = **91 × KT-0603R red 0603** (32-ring build = 59 LEDs). All one color. |
| LED driver | **2 × 74HC595PW (TSSOP-16)** + MCU GPIO commons → 10×10 multiplexed matrix (3 GPIO for 595s + ~4 GPIO commons). Spread even/odd ring LEDs across rows/cols so the 32-LED build stays balanced. Check 595 output current; add small transistors on commons if needed. Alternative evaluated: HTC1668 (C54565478). |
| Power | LiPo → **XC6206P332MR-G** 3.3 V LDO (verify CH592F VDD max; fallback XC6206P302 3.0 V C5148691). |
| Charger | **TP4054** (no TS pin: MCU reads NTC and disables charge via PROG). Charge current ~50 mA for 110 mAh cell. |
| NTC | **NCP15XH103F03RC** 10k 0402, next to the battery, to an ADC pin. |
| Battery protection | Built into the LiPo (PCM). DW01A/FS8205A no longer needed. |
| VBAT sense | Divider with gating to ADC. |
| Button | TS-1088C-02026 at board edge (side actuated). |
| Firmware ID | Solder jumper **JP1** to a GPIO: open = 64-LED build, bridged = 32-LED build. |
| Test points | SWD (2-wire WCH-Link) and/or USB D+/D− for one-time flashing, VBAT, GND, 3V3. Internal pads only. |

GPIO budget (verify against CH592F pinout): I2C ×2, accel INT ×1, button ×1, 595 data/clk/latch ×3, LED commons ×4, ERM PWM ×1, piezo ×2 (anti-phase), charge STAT ×1, charge enable/PROG ×1, NTC ADC ×1, VBAT ADC ×1, JP1 ×1, divider gate ×1, SWD ×2 (shared if possible). If short: move commons to a third 595 or reduce.

## 5. One PCB, eight builds

Options on the same board (Altium variants: `CW-64-ERM`, `CW-32-ERM`, `CW-64-PZ`, `CW-32-PZ`; charging is hand-fit):

| Axis | Option A | Option B |
|---|---|---|
| Ring | 64 LEDs (all fitted) | 32 LEDs (even positions only; odd = Not Fitted) |
| Charging | **Pogo pads** CP1/CP2 (5 V/GND) + ESD JED323-5V-C + Schottky B5819WS in series (OR-ing) | **Wireless**: coil pads + 4× B5819WS bridge + MM3Z5V6 5.6 V clamp + 10 µF — **DNP**, hand-fit. Receiver coil = separate thin PCB (~Ø30 mm, 0.4 mm) behind the cell with **ferrite sheet**; dock coil also PCB. |
| Haptics | **ERM** 0720 coin motor on J2: AO3400A low-side + 1N4148WS flyback + 100 µF 1206 reservoir; PWM-limited short pulses | **Piezo disc** FT-12T Ø12 mm on J3 driven by 2 GPIO anti-phase (~6 Vpp); mounted as cantilever on back cover with **non-magnetic mass** (brass/tungsten) to resonate ~150–250 Hz |

- Separate haptic outputs, no jumpers needed. Connectors **JST-SH 1.0 mm 2P** (C56379569) for battery (J1), ERM (J2), piezo (J3); pads in the same footprint for final builds.
- Optional normally-closed cut-jumpers (trace) on motor supply and LED supply for current measurement.
- JLC: one order = one BOM for all boards in it.

## 6. Mechanical stack (estimates)

| Build | Thickness |
|---|---|
| Pogo pads, LiPo 301525 (3.0 mm) | **≈ 6.9 mm** (lens 0.7, mask 0.3, top parts 1.1, PCB 0.8, cell 3.0, gap 0.1, cover 0.9) |
| Wireless | ≈ 7.5 mm (+ ferrite 0.1, coil PCB 0.4, adhesive 0.1) |
| Custom 2 mm cell (201525) | ≈ 5.9 mm |
| Original spec (ESP32-S3 + TFT) | ≈ 10.8 mm |

- PCB Ø38 mm. Previous case target: Ø38 mm. Confirm enclosure internal diameter and assembly clearance against the updated PCB. Approved PCB: 2-layer FR-4, 1.6 mm finished thickness, ENIG. AE1 footprint: ANT-F-1-2.4G-1.6mmFR4-WCH.
- Component designators on Top Overlay and Bottom Overlay: standard silkscreen text height 1.00 mm, stroke width 0.15 mm. Keep at least 0.15 mm from pads. Reference: https://jlcpcb.com/capabilities/pcb-capabilities
- **Top side (JLC SMT)**: 64-LED ring at r = 17.0 mm, digits center, CH592F, crystal, sensors, 595s, LDO, passives. Antenna keep-out near edge (conflicts with ring → leave a gap or place antenna inside ring; validate).
- **Bottom side (hand-fit)**: LiPo 25×15 mm footprint (silkscreen), J1/J2/J3, charger, NTC, ESD, Schottky, wireless DNP, button, charge pads, test points. Motor Ø7 or piezo disc in the band below the cell.

## 7. Parts (LCSC, verified 18 Nov 2026, price @ qty for 5 watches)

| Ref | Part | LCSC | Notes |
|---|---|---|---|
| U1 | CH592F | C39831287 | $0.84 |
| Y1 | X201632MMB4SI 32 MHz | C383840 | MOQ 5 |
| U2 | SC7A20HTR | C19274408 | $0.28 |
| U3 | MMC5603NJ | C404328 | MOQ 5 |
| U4,U5 | 74HC595PW,118 | C5948 | TSSOP-16 |
| D1–D91 | KT-0603R red | C2286 | MOQ 100 |
| U8 | XC6206P332MR-G | C5446 | 3.3 V |
| U6 | TP4054 | C668215 | MOQ 20 |
| RT1 | NCP15XH103F03RC | C77131 | MOQ 50 |
| D93 | JED323-5V-C ESD | C2982320 | MOQ 20 |
| Dx | B5819WS Schottky | C22624 | MOQ 20 |
| Dz | MM3Z5V6 zener | C123918 | wireless only |
| SW1 | TS-1088C-02026 | C455278 | |
| Q2 | AO3400A | C20917 | ERM only |
| D92 | 1N4148WS | C2128 | ERM only |
| C | 100 µF 1206 | C15008 | ERM only |
| J1–J3 | SH1.0 2P | C56379569 | |
| HAP | FT-12T piezo disc | C56374387 | only 50 in stock |
| — | Passives: 100 nF C1525, 1 µF C52923, 10 µF C19702, 10k C25744, 100k C25741, 4.7k C25900, 100R C25076, 12 pF C1547 | | values final in schematic |
| Dock | BWCD-L3.5W2.0H1.0 pogo | C2826547 | 2 per dock |

Not on LCSC (external, estimates): LiPo 301525 110 mAh with PCM (~$1.62 AliExpress), ERM 0720 coin motor (JLC C2895081 $0.66 or AliExpress), piezo mass, SH1.0 cables, ferrite sheet, receiver coil PCB, wireless dock electronics.

Rejected: QMC5883P (no stock), IS31FL3731 (not LCSC stock), TM1640 (5 V only), LSM303AGR (too expensive), VG6328A-Pro + CH32V203 (more expensive), TP4056 (too much current), PKMCS0909 (sealed buzzer, no tactile).

## 8. Cost reference (5-watch lot, LCSC parts)

Parts $27–39, optional JLC Economic assembly ~$40 (5 Extended types × $3.07, X-ray 15 pcs × $0.82, setup $8.18, stencil $1.53), PCB ~$17.5 [E]. Recommended build **V5 (32 LEDs, pads, ERM): ~$88.7 total, ~$17.7/watch; ~$4.1/watch @1k [E]**. Full table in `BOM\CheapWatchR2_BOM_LCSC_8builds.csv`.

## 9. To validate on prototypes

24 h runtime (estimate ~7 days with 110 mAh); ERM current peaks vs LiPo; piezo tactile strength with mass; magnetometer error from motor/ferrite/battery; PCB antenna next to LED ring and BLE range with case closed; wireless heating; CH592F BLE interoperability + OTA with KIT_PSE84_AI (suggest testing on a CH592 eval board + WCH-LinkE first).

## 10. Gate 3 checklist (schematic)

1. Load/import symbols & footprints (EasyEDA import by LCSC id or Altium IPC generator); motor/piezo/battery as 2-pad parts.
2. Sheets: Power & charging · MCU + RF + crystal + test points · Sensors (I2C) · LED matrix (595s, ring, digits, status, JP1) · Haptics (ERM driver, piezo) · Connectors/charge inputs (pogo, wireless DNP).
3. Final pin assignment table for CH592F (check against datasheet, GPIO count).
4. Net names, net classes (VBAT, 3V3, 5V_IN, RF).
5. Altium variants CW-64-ERM / CW-32-ERM / CW-64-PZ / CW-32-PZ with Not Fitted parts; wireless parts DNP.
6. LCSC part # parameter on every fitted part for JLC BOM export.
7. ERC clean, then STOP for user approval.
