# -*- coding: utf-8 -*-
# CheapWatch R2 - enclosure + cradle ("camita") + LIR2032 + ERM motor + simulated wiring. FreeCAD 1.1, run with freecadcmd.
# Board frame = Altium frame (mm, board centre (25,25), Y up). Z = 0 is the bottom of the case, +Z toward the LEDs.
import FreeCAD as App, Part, json, csv, math, os
from FreeCAD import Vector as V

ROOT = r"D:/AltiumProjects/CheapWatch R2/"
OUT  = ROOT + "3D_Enclosure/"
CX, CY = 25.0, 25.0

# ---------------- parameters (mm) ----------------
PCB_R, PCB_T = 19.0, 1.6
R_IN  = PCB_R + 0.2;  R_OUT = R_IN + 1.1             # case OD 40.6
FLOOR = 0.8
BAT_D, BAT_H, BAT_C = 20.0, 3.2, (26.2, 24.0)        # LIR2032
ERM_D, ERM_H         = 7.0, 2.0                      # LCM0720 (BOM)
TRAY_PLATE_T = 1.7                                   # plastic bed between cell and PCB-bottom parts
TRAY_RELIEF_MIN = 0.35                               # minimum plastic left under a pocket
Z_CELL_TOP = FLOOR + BAT_H                           # 4.0
Z_PLATE0   = Z_CELL_TOP + 0.2                        # plate 4.2 .. 5.9 (0.2 air gap above the cell)
Z_PCB_BOT  = Z_PLATE0 + TRAY_PLATE_T + 0.1           # 5.8
Z_PCB_TOP  = Z_PCB_BOT + PCB_T                       # 7.4
Z_SPLIT    = Z_PCB_BOT - 0.4                         # housing / cover split, 5.4
Z_TOP      = Z_SPLIT + 4.0                           # cover height 4.0 -> 9.4
PLATE_T    = 0.9
SHIELD_Z0  = Z_PCB_TOP + 0.2
LED_L, LED_W, LED_H = 1.6, 0.8, 0.55
HDR_H      = 4.25                                    # BM02B-SRSS-TB (STEP bbox Z), top entry, opens away from the PCB
PLUG_PROTRUSION = 2.0                                # ASSUMED extra height of a mated SH plug beyond the header tip
WIRE_R     = 0.3

def cyl(r, h, x, y, z): return Part.makeCylinder(r, h, V(x, y, z))
def box(l, w, h, x, y, z, rot=0.0):
    b = Part.makeBox(l, w, h, V(-l/2, -w/2, 0)); b.rotate(V(0,0,0), V(0,0,1), rot); b.translate(V(x, y, z)); return b
def fuse(L):
    L = [s for s in L if s]; return L[0].multiFuse(L[1:]).removeSplitter() if len(L) > 1 else L[0]
def wire(pts, r=WIRE_R):
    segs = []
    for a, b in zip(pts[:-1], pts[1:]):
        d = V(*b) - V(*a)
        if d.Length > 1e-6: segs.append(Part.makeCylinder(r, d.Length, V(*a), d))
        segs.append(Part.makeSphere(r, V(*b)))
    segs.append(Part.makeSphere(r, V(*pts[0])))
    return fuse(segs)

leds = json.load(open(ROOT + "Outputs_Iteration4/Simulator/leds.json"))
cpl = {r[0]: (float(r[1][:-2]), float(r[2][:-2]), r[3], float(r[4]))
       for r in list(csv.reader(open(ROOT + "Outputs_Iteration4/BOM_JLCPCB/CheapWatchR2_CPL_JLCPCB.csv", encoding="utf8")))[1:]}

# ---------------- real PCBA from Altium (Outputs_Iteration4/3D/CheapWatchR2.step) ----------------
# Altium export frame: board centre (25,25), PCB top surface at z=0, board z -1.6..0. Moved so the PCB top sits at Z_PCB_TOP.
pcba = Part.read(ROOT + "Outputs_Iteration4/3D/CheapWatchR2.step"); pcba.translate(V(0, 0, Z_PCB_TOP))
pcb = None; top_l, bot, bot_h, hdr_l = [], {}, {}, []
hdr_xy = [cpl["J1"][:2], cpl["J2"][:2]]
for k, so in enumerate(pcba.Solids):
    bb = so.BoundBox
    if so.Volume > 1500 and bb.XLength > 37: pcb = so; continue
    zc = (bb.ZMin + bb.ZMax) / 2
    if zc >= Z_PCB_BOT + PCB_T/2: top_l.append(so); continue
    c = bb.Center
    if bb.ZMin < Z_PCB_BOT - 4.0 and any(math.hypot(c.x-h[0], c.y-h[1]) < 3.5 for h in hdr_xy): hdr_l.append(so); continue   # J1/J2 headers
    bot[k] = so; bot_h[k] = Z_PCB_BOT - bb.ZMin
top_all = Part.makeCompound(top_l); bot_all = Part.makeCompound(list(bot.values())); hdr_ref = Part.makeCompound(hdr_l)
def header(ref):
    x, y, side, rot = cpl[ref]; a = math.radians(rot)
    return None, [(x + dx*math.cos(a), y + dx*math.sin(a)) for dx in (-0.5, 0.5)]     # signal pins, 1.0 mm pitch
J1s, J1p = header("J1"); J2s, J2p = header("J2")

# ---------------- battery + motor placement ----------------
bat = cyl(BAT_D/2, BAT_H, BAT_C[0], BAT_C[1], FLOOR)
best = None
j2 = cpl["J2"][:2]
for ri in range(100, 145, 5):
    for i in range(0, 360, 2):
        a = math.radians(i); r = ri/10.0
        m = (CX + r*math.cos(a), CY + r*math.sin(a))
        if math.hypot(m[0]-BAT_C[0], m[1]-BAT_C[1]) < BAT_D/2 + ERM_D/2 + 1.0: continue
        if math.hypot(m[0]-cpl["USB1"][0], m[1]-cpl["USB1"][1]) < 8.0: continue
        if math.hypot(m[0]-cpl["J1"][0], m[1]-cpl["J1"][1]) < 5.0: continue
        if any(math.hypot(m[0]-cpl[k][0], m[1]-cpl[k][1]) < r0 for k, r0 in (('SW1', 5.0), ('SW2', 5.0), ('SW3', 8.0))): continue
        d = math.hypot(m[0]-j2[0], m[1]-j2[1])
        if d < 4.5: continue
        if best is None or d < best[0]: best = (d, m)
ERM_C = best[1]
motor = cyl(ERM_D/2, ERM_H, ERM_C[0], ERM_C[1], FLOOR)
tab_y = BAT_C[1] - BAT_D/2
tab_x = (BAT_C[0] - 1.2, BAT_C[0] + 1.2)
bat_tabs = fuse([box(1.0, 3.0, 0.2, tx, tab_y - 0.5, Z_CELL_TOP - 0.3) for tx in tab_x])
bat_all = bat.fuse(bat_tabs)

# ---------------- cradle (camita) ----------------
RING = 1.0
skirt_b = cyl(BAT_D/2 + RING, Z_PLATE0 - FLOOR, BAT_C[0], BAT_C[1], FLOOR)
skirt_m = cyl(ERM_D/2 + RING, 1.6, ERM_C[0], ERM_C[1], FLOOR)
dx, dy = ERM_C[0]-BAT_C[0], ERM_C[1]-BAT_C[1]; ang = math.degrees(math.atan2(dy, dx)); L = math.hypot(dx, dy)
strip = box(L, 4.0, 1.2, (BAT_C[0]+ERM_C[0])/2, (BAT_C[1]+ERM_C[1])/2, FLOOR, ang)
tray = fuse([skirt_b, skirt_m, strip])
tray = tray.cut(cyl(BAT_D/2 + 0.25, BAT_H, BAT_C[0], BAT_C[1], FLOOR)).cut(cyl(ERM_D/2 + 0.2, ERM_H + 0.4, ERM_C[0], ERM_C[1], FLOOR))
# hollow under the plate down to the cell/motor level so both are free; plate on top
plate_foot = cyl(BAT_D/2 + RING, TRAY_PLATE_T, BAT_C[0], BAT_C[1], Z_PLATE0)
tray = tray.fuse(plate_foot)
# pockets for bottom-side parts under the plate
pocket_notes = []
for ref, b in bot.items():
    if b.common(plate_foot).Volume <= 0.001: continue
    bb = b.BoundBox; h = bot_h[ref]
    depth = h + 0.1
    z_bot = Z_PCB_BOT - depth
    if z_bot < Z_PLATE0 + TRAY_RELIEF_MIN:
        pocket_notes.append("WINDOW through cradle for %s (part %.2f mm, plate would need %.2f)" % (ref, h, Z_PCB_BOT - Z_PLATE0 - 0.1 + TRAY_RELIEF_MIN))
        tray = tray.cut(Part.makeBox(bb.XLength + 0.6, bb.YLength + 0.6, Z_PCB_BOT + 0.2 - FLOOR, V(bb.XMin - 0.3, bb.YMin - 0.3, FLOOR))); continue
    tray = tray.cut(Part.makeBox(bb.XLength + 0.6, bb.YLength + 0.6, Z_PCB_BOT + 0.2 - z_bot, V(bb.XMin - 0.3, bb.YMin - 0.3, z_bot)))
for ref, b in bot.items():
    if b.BoundBox.ZMin < Z_PLATE0 + TRAY_PLATE_T and ref not in pocket_notes and tray.common(b).Volume > 0.001 and b.BoundBox.ZMin < Z_PLATE0:
        bb = b.BoundBox; tray = tray.cut(Part.makeBox(bb.XLength + 0.6, bb.YLength + 0.6, Z_PCB_BOT + 0.2 - FLOOR, V(bb.XMin - 0.3, bb.YMin - 0.3, FLOOR)))
# wire notches in the skirts + vertical wire holes through the plate
tray = tray.cut(box(5.0, 4.0, 1.0, BAT_C[0], tab_y, Z_CELL_TOP - 1.0))
# ---------------- wiring: connectors vs reference stack ----------------
hdr_tip = Z_PCB_BOT - HDR_H
gap_floor = hdr_tip - FLOOR
if abs(gap_floor) <= 0.1:       mode = "REFERENCE"       # header height == cell+cradle stack: leave as height reference, no wires
elif gap_floor >= PLUG_PROTRUSION + 0.2: mode = "PLUG"   # a short stub of plug + cable fits
else:                           mode = "SOLDER"          # plug cannot fit: wires soldered to the pads
wires, blobs = {}, []
if mode == "SOLDER":
    pad_z = Z_PCB_BOT - 0.15
    for pads, tgts, zl, name in ((J1p, [(tab_x[0], tab_y - 2.0), (tab_x[1], tab_y - 2.0)], Z_CELL_TOP - 0.2, "J1_battery"),
                                 (J2p, None, 1.8, "J2_ERM")):
        if tgts is None:
            a = math.atan2(pads[0][1] - ERM_C[1], pads[0][0] - ERM_C[0]); n = (-math.sin(a), math.cos(a))
            tgts = [(ERM_C[0] + (ERM_D/2)*math.cos(a) + k*0.8*n[0], ERM_C[1] + (ERM_D/2)*math.sin(a) + k*0.8*n[1]) for k in (-0.5, 0.5)]
        for k, (p, t) in enumerate(zip(pads, tgts)):
            zw = zl + 0.15*k
            wires["%s_%s" % (name, "red" if k else "black")] = wire([(p[0], p[1], pad_z), (p[0], p[1], zw), (t[0], t[1], zw)])
            blobs.append(cyl(0.45, 0.25, p[0], p[1], Z_PCB_BOT - 0.25))
    # clear the plate where the wires drop vertically
    for p in J1p + J2p: tray = tray.cut(cyl(1.0, Z_PCB_BOT - FLOOR, p[0], p[1], FLOOR))
    # notches through skirt for the wire entry on the motor side
    a = math.atan2(J2p[0][1] - ERM_C[1], J2p[0][0] - ERM_C[0])
    tray = tray.cut(box(4.0, 3.0, 1.2, ERM_C[0] + (ERM_D/2 + 0.5)*math.cos(a), ERM_C[1] + (ERM_D/2 + 0.5)*math.sin(a), 1.2, math.degrees(a)))
solder_blobs = fuse(blobs) if blobs else None

# ---------------- bottom housing (black) ----------------
ledge_z0 = Z_PCB_BOT - 1.2
hous = cyl(R_OUT, Z_SPLIT, CX, CY, 0).cut(cyl(R_IN, Z_SPLIT, CX, CY, FLOOR))
ledge = cyl(R_IN + 0.01, Z_PCB_BOT - ledge_z0, CX, CY, ledge_z0).cut(cyl(PCB_R - 1.1, Z_PCB_BOT - ledge_z0, CX, CY, ledge_z0))
for s in (+1, -1):
    lug = box(24.0, 8.0, 3.0, CX, CY + s*(R_OUT + 1.0), FLOOR); slot = box(17.0, 2.4, 3.0, CX, CY + s*(R_OUT + 2.2), FLOOR)
    hous = hous.fuse(lug.cut(slot))
hous = hous.cut(cyl(R_IN, Z_SPLIT, CX, CY, FLOOR)).fuse(ledge)

# ---------------- top cover / light shield (red) ----------------
cover = cyl(R_OUT, Z_TOP - Z_SPLIT, CX, CY, Z_SPLIT).cut(cyl(R_IN, Z_TOP - PLATE_T - Z_SPLIT, CX, CY, Z_SPLIT))
cells = fuse([box(2.6, 1.8, Z_TOP - PLATE_T - SHIELD_Z0 + 0.01, d['x'], d['y'], SHIELD_Z0, d['rot']) for d in leds])
cover = cover.fuse(cells).cut(fuse([box(1.8, 1.0, Z_TOP - SHIELD_Z0 + 1, d['x'], d['y'], SHIELD_Z0 - 0.5, d['rot']) for d in leds]))

# ---------------- wall openings ----------------
def radial_cut(angle_deg, w, depth, z0, z1, r_mid):
    a = math.radians(angle_deg); return box(depth, w, z1 - z0, CX + r_mid*math.cos(a), CY + r_mid*math.sin(a), z0, angle_deg)
zc0 = Z_PCB_BOT - 2.2
sw2 = radial_cut(-90, 3.2, 4.0, zc0, Z_PCB_BOT + 0.1, R_OUT - 0.5); sw2.translate(V(cpl["SW2"][0] - CX, 0, 0))
cutter = fuse([box(6.0, 9.6, 3.6 + 0.3 + 0.1, 6.0, cpl["USB1"][1], Z_PCB_BOT - 3.26 - 0.2),
               radial_cut(0, 3.2, 4.0, zc0, Z_PCB_BOT + 0.1, R_OUT - 0.5), sw2, radial_cut(-45, 8.4, 4.0, zc0, Z_PCB_BOT + 0.1, R_OUT - 0.5)])
hous = hous.cut(cutter); cover = cover.cut(cutter)

parts = {"Housing_bottom": hous, "Cover_light_shield": cover, "Cradle_plastic": tray, "LIR2032_cell": bat_all,
         "ERM_motor_0720": motor, "PCB_envelope": pcb, "PCBA_top_parts": top_all, "PCBA_bottom_parts": bot_all,
         "J1_J2_header_reference_DNP": hdr_ref}
for k, w in wires.items(): parts["Wire_" + k] = w
if solder_blobs: parts["Solder_joints"] = solder_blobs
colors = {"Housing_bottom": (.12,.12,.13), "Cover_light_shield": (.8,.05,.05), "Cradle_plastic": (.9,.9,.85), "LIR2032_cell": (.75,.75,.78),
          "ERM_motor_0720": (.6,.6,.6), "PCB_envelope": (.05,.45,.15), "PCBA_top_parts": (.15,.15,.18), "PCBA_bottom_parts": (.35,.35,.4),
          "J1_J2_header_reference_DNP": (.9,.9,.7), "Solder_joints": (.85,.85,.9)}
doc = App.newDocument("CheapWatchR2_Enclosure")
for n, s in parts.items():
    o = doc.addObject("Part::Feature", n); o.Shape = s
    try: o.ViewObject.ShapeColor = colors.get(n, (.8,0,0) if n.endswith("red") else (.1,.1,.1))
    except Exception: pass
doc.recompute(); os.makedirs(OUT, exist_ok=True); doc.saveAs(OUT + "CheapWatchR2_Enclosure.FCStd")
for n, s in parts.items(): s.exportStep(OUT + n + ".step")
Part.export([doc.getObject(n) for n in parts if n != "J1_J2_header_reference_DNP"], OUT + "CheapWatchR2_Assembly.step")

# ---------------- report ----------------
def vol(a, b):
    try: return a.common(b).Volume
    except Exception: return -1
rep = ["CheapWatch R2 enclosure check (mm / mm3)",
       "Case OD %.1f (PCB OD %.1f), total height %.1f, cover height %.1f" % (2*R_OUT, 2*PCB_R, Z_TOP, Z_TOP - Z_SPLIT),
       "Stack: floor %.1f | cell %.1f..%.1f | cradle plate %.1f..%.1f | PCB bottom %.1f" % (FLOOR, FLOOR, Z_CELL_TOP, Z_PLATE0, Z_PLATE0 + TRAY_PLATE_T, Z_PCB_BOT),
       "Header J1/J2: tip at z=%.2f (%.2f above the floor). Plug would need %.2f more -> mode = %s" % (hdr_tip, gap_floor, PLUG_PROTRUSION, mode),
       "Battery centre %s, motor centre (%.1f, %.1f)" % (BAT_C, ERM_C[0], ERM_C[1])] + pocket_notes + [""]
chk = [("cradle vs cell", tray, bat_all), ("cradle vs motor", tray, motor), ("cradle vs housing", tray, hous), ("cradle vs PCB", tray, pcb),
       ("cradle vs bottom parts", tray, bot_all), ("cell vs bottom parts", bat_all, bot_all), ("motor vs bottom parts", motor, bot_all),
       ("cell vs motor", bat_all, motor), ("cell vs housing", bat_all, hous), ("motor vs housing", motor, hous),
       ("cover vs top parts", cover, top_all), ("cover vs PCB", cover, pcb), ("housing vs PCB", hous, pcb), ("housing vs bottom parts", hous, bot_all)]
for k, w in wires.items(): chk += [("%s vs cradle" % k, w, tray), ("%s vs housing" % k, w, hous), ("%s vs cell" % k, w, bat), ("%s vs bottom parts" % k, w, bot_all)]
for nm, a, b in chk: rep.append("%-34s %.3f" % (nm, vol(a, b)))
open(OUT + "collision_report.txt", "w", encoding="utf8").write("\n".join(rep)); print("\n".join(rep))
