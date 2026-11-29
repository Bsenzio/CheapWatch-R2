# -*- coding: utf-8 -*-
# Widens the USB-C opening and adds a reference slim USB-C plug + cable, then reports interference. Run with freecadcmd (fast).
import FreeCAD as App, Part, math
from FreeCAD import Vector as V
OUT = r"D:/AltiumProjects/CheapWatch R2/3D_Enclosure/"
OV_W, OV_H, OV_L = 9.0, 3.0, 12.0        # slim plug overmold envelope (assumed target spec, not a vendor drawing)
SH_W, SH_H, SH_L = 8.3, 2.5, 6.2         # USB-C plug metal shell
CABLE_D, CABLE_L = 3.4, 30.0
OPEN_W, OPEN_H = 11.0, 4.0               # opening in the wall (housing + cover)

doc = App.openDocument(OUT + "CheapWatchR2_Enclosure.FCStd")
G = lambda n: doc.getObject(n).Shape
bot = G("PCBA_bottom_parts")
usb = [s for s in bot.Solids if s.BoundBox.ZLength > 2.9 and 8 < s.BoundBox.Center.x < 14 and 22 < s.BoundBox.Center.y < 28]
x_mouth = min(s.BoundBox.XMin for s in usb); zmin = min(s.BoundBox.ZMin for s in usb); zmax = G('PCB_envelope').BoundBox.ZMin   # receptacle body ends at the PCB underside (tabs through the board ignored)
yc = sum(s.BoundBox.Center.y for s in usb) / len(usb); zc = (zmin + zmax) / 2
Z_PCB_BOT = G("PCB_envelope").BoundBox.ZMin
print("USB mouth x=%.2f  centre y=%.2f z=%.2f  receptacle z %.2f..%.2f  PCB bottom %.2f" % (x_mouth, yc, zc, zmin, zmax, Z_PCB_BOT))

def box(x0, x1, yc_, w, zc_, h): return Part.makeBox(x1 - x0, w, h, V(x0, yc_ - w/2, zc_ - h/2))
cutter = box(2.0, 7.2, yc, OPEN_W, zc, OPEN_H)
for n in ("Housing_bottom", "Cover_light_shield"): doc.getObject(n).Shape = G(n).cut(cutter)

shell = box(x_mouth, x_mouth + SH_L, yc, SH_W, zc, SH_H)
over  = box(x_mouth - OV_L, x_mouth, yc, OV_W, zc, OV_H)
cable = Part.makeCylinder(CABLE_D/2, CABLE_L, V(x_mouth - OV_L - CABLE_L, yc, zc), V(1, 0, 0))
plug = shell.fuse(over).fuse(cable)
o = doc.getObject("USB_plug_reference") or doc.addObject("Part::Feature", "USB_plug_reference"); o.Shape = plug
doc.recompute(); doc.save(); plug.exportStep(OUT + "USB_plug_reference.step")
for n in ("Housing_bottom", "Cover_light_shield"): G(n).exportStep(OUT + n + ".step")

# interference of the overmold + cable (the shell is meant to overlap the receptacle) against everything near the opening
near = Part.makeBox(30, 30, 20, V(-8, yc - 15, 0))
others = [s for s in bot.Solids if s.BoundBox.intersect(near.BoundBox) and s not in usb]
print("overmold vs PCB            %.3f" % over.common(G("PCB_envelope")).Volume)
print("overmold+cable vs housing  %.3f" % over.fuse(cable).common(G("Housing_bottom")).Volume)
print("overmold+cable vs cover    %.3f" % over.fuse(cable).common(G("Cover_light_shield")).Volume)
print("overmold vs bottom parts   %.3f (%d parts checked)" % (sum(over.common(s).Volume for s in others), len(others)))
print("overmold vs top parts      %.3f" % sum(over.common(s).Volume for s in G("PCBA_top_parts").Solids if s.BoundBox.intersect(over.BoundBox)))
print("max overmold height under the PCB edge: %.2f mm (PCB bottom %.2f - connector centre %.2f, x2)" % (2 * (Z_PCB_BOT - zc), Z_PCB_BOT, zc))
print("PATCH OK")
