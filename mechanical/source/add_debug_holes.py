# -*- coding: utf-8 -*-
# Adds two 2.0 mm pencil/probe holes through the bottom of the housing (and the battery cradle if it is in the way),
# directly under SW1 and SW2 (BOOT / RESET tactile switches on the PCB bottom side). Run with freecadcmd.
import FreeCAD as App, Part, csv, shutil
from FreeCAD import Vector as V
OUT = r"D:/AltiumProjects/CheapWatch R2/3D_Enclosure/"
ROOT = r"D:/AltiumProjects/CheapWatch R2/"
HOLE_D = 2.0
cpl = {}
for r in csv.reader(open(ROOT + "Outputs_Iteration4/BOM_JLCPCB/CheapWatchR2_CPL_JLCPCB.csv", encoding="utf-8")):
    if r and r[0] in ("SW1", "SW2"): cpl[r[0]] = (float(r[1].replace("mm", "")), float(r[2].replace("mm", "")))
print("SW positions", cpl)
shutil.copy(OUT + "CheapWatchR2_Enclosure.FCStd", OUT + "CheapWatchR2_Enclosure.before_debug_holes.FCStd")
doc = App.openDocument(OUT + "CheapWatchR2_Enclosure.FCStd")
G = lambda n: doc.getObject(n)
print("objects:", [o.Name for o in doc.Objects])
hous, tray, pcb = G("Housing_bottom"), G("Cradle_plastic"), G("PCB_envelope")
z_pcb_bot = pcb.Shape.BoundBox.ZMin
floor_top = hous.Shape.common(Part.makeBox(60, 60, 1.0, V(0, 0, 0))).BoundBox.ZMax
others = [G(n).Shape for n in ("LIR2032_cell", "ERM_motor_0720") if G(n)]
for ref, (x, y) in cpl.items():
    cyl_all = Part.makeCylinder(HOLE_D / 2, z_pcb_bot + 0.05, V(x, y, -0.5))
    hv = hous.Shape.common(cyl_all).Volume; tv = tray.Shape.common(cyl_all).Volume
    blocked = [round(o.common(cyl_all).Volume, 3) for o in others]
    print(ref, "housing removed %.3f mm3, cradle removed %.3f mm3, cell/motor overlap" % (hv, tv), blocked)
    hous.Shape = hous.Shape.cut(cyl_all)
    if tv > 0.001: tray.Shape = tray.Shape.cut(cyl_all)
doc.recompute(); doc.save()
for n in ("Housing_bottom", "Cradle_plastic"): G(n).Shape.exportStep(OUT + n + ".step")
skip = ("J1_J2_header_reference_DNP",)
objs = [o for o in doc.Objects if o.Name not in skip and hasattr(o, "Shape") and not o.Shape.isNull()]
Part.export(objs, OUT + "CheapWatchR2_Assembly.step")
print("DONE", len(objs), "objects in assembly")
