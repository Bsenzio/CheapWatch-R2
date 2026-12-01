# CheapWatch R2

Low-cost LED watch: 64-LED matrix, CH592F BLE MCU, LSM6DS3 + MMC5603 sensors, USB-C charging, ERM haptics.
This repository consolidates the **mechanical**, **electronics** and **simulation** work in one place.

**Live page (GitHub Pages):** see the repository's *About* link. Open `index.html` locally to browse the same tabbed hub.

## Layout

| Folder | Contents |
|---|---|
| `index.html` | Tabbed hub: Overview, Mechanical, Electronics, Simulator, Docs |
| `mechanical/` | `viewer/` 3D enclosure viewer, `step/` STEP parts, `renders/`, `source/` FreeCAD file and build scripts |
| `electronics/` | `viewer/` PCB viewer, `schematics/` PDFs, `fabrication/` Gerbers, reports, 3D, `bom/` JLCPCB BOM/CPL per variant, `altium/` project sources |
| `downloads/` | Ready-made zips: entire project, electronics, mechanical, JLCPCB and JLC3DP files |
| `simulator/` | LED and daylight simulator (`source/`) and CH592F chip-firmware simulator (RF, EM results tabs; see docs/CheapWatchR2_Simulation_Report.html) (`firmware_source/`, incl. antenna analysis and openEMS model; build script expects the full Altium project folder) |
| `docs/` | Product requirements, presentation |

## Version

Electronics and simulator: Iteration 4 (2026-11-29). Mechanical: enclosure build of 2026-11-29.

## Known caveats

- Variant DNP entries need an audit before ordering from JLCPCB (see the Overview tab note).
- Very large STEP files (full assembly, PCBA parts) are zipped in `mechanical/step/Large_STEP_files.zip`.
- Datasheets are not included (copyright and size).

## Opening the Altium project

Copy the files from `electronics/altium/schematic/`, `pcb/` and `libraries/` into a single folder and open `CheapWatch R2.PrjPcb`.
