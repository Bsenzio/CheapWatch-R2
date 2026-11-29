CheapWatch R2 | JLCPCB BOM and pick-and-place (all units in mm)

Main (manufactured) variant: CW-64-USB-ERM - 64 LEDs, USB-C charging, ERM motor.
Folders CW-*: BOM / CPL / DNP.csv for each of the 12 variants. Files in this folder are the main variant.
BOM and CPL list only parts to assemble. DNP.csv lists the designators left off.
AE1 (printed antenna), CP1/CP2 (coil contacts) and JP1-JP5 (solder jumpers) are board geometry, not assembled.
Motor is external, connected at J2. ERM motor: bridge solder jumpers JP1 and JP2, leave JP3 and JP4 open (Haptics sheet: JP1 VBAT-ACT_1, JP2 MOTOR_NEG-ACT_2).

L1 is a 10 uH FTC201210S100MBCA (C18724410): the part its footprint was drawn for and the value the CH592F datasheet recommends.
Parts availability (JLCPCB library, checked 2026-11-28): see JLCPCB_Parts_Check.csv.
SW3 is the ALPS SSSS820101 (C97434), an extended part in the JLCPCB library. It uses the footprint of the former YSS18 (pads 0.8 x 1.1 mm) with the ALPS 3D body; the ALPS land pattern is 0.7 x 1.5 mm pads, so check the pad fit in the JLCPCB preview.
Orientation: CPL_Orientation_Check.csv lists pin-1 position and rotation for polarized parts. Confirm in the JLCPCB assembly preview before paying.
SW3 rotation: the ALPS pads are the YSS18 footprint turned 180 degrees. If the JLCPCB assembly preview shows SW3 with its terminals off the pads, set its rotation in the CPL to 45 (the CPL has 225).
