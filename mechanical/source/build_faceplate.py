# -*- coding: utf-8 -*-
# v2 (JLC3DP-ready): the black faceplate is now INTEGRATED into the light-shield cover as a 0.8 mm opaque top skin with the
# small LED windows; a separate clear lens (0.8 mm body + 1.4 mm pull knob = 2.2 mm overall) sits in a bezel seat and is glued.
# Run with freecadcmd after build_enclosure.py (it reads the cover built there).
import FreeCAD as App, Part, Mesh, MeshPart, json, math, os
from FreeCAD import Vector as V, Matrix

ROOT = r"D:/AltiumProjects/CheapWatch R2/"; OUT = ROOT + "3D_Enclosure/"
CX, CY = 25.0, 25.0
SKIN_T       = 0.80                # opaque top skin that replaces the faceplate (>= JLC3DP 0.8 mm wall)
PLATE_T      = 0.90                # original top-plate thickness in build_enclosure.py (skin bottom = Z_TOP - PLATE_T)
LENS_R       = 18.4                # clear lens radius
LENS_T       = 0.80                # lens body thickness
KNOB_D, KNOB_H = 8.0, 1.40         # pull knob -> lens overall thickness 0.8 + 1.4 = 2.2 mm (JLC3DP minimum is 2.0 mm overall)
KNOB_XY      = (25.0, 30.0)
REC_R        = 18.65               # lens seat radius (0.25 mm clearance)
# window sizes (the cover pocket under each LED is 1.8 x 1.0)
RING_D       = 0.6                 # round dots
SEG_L, SEG_W = 1.4, 0.45           # 7-segment bars
ICON_BOX     = (1.6, 0.9)          # icons are scaled to fit inside this box
DEG_RO, DEG_RI, DEG_BRIDGE = 0.45, 0.20, 0.20

doc = App.openDocument(OUT + "CheapWatchR2_Enclosure.FCStd")
cover = doc.getObject("Cover_light_shield").Shape
Z_TOP = cover.BoundBox.ZMax
z_skin0 = Z_TOP - PLATE_T; z_skin1 = z_skin0 + SKIN_T          # 8.7 .. 9.5
z_lens0 = z_skin1; z_lens1 = z_lens0 + LENS_T                   # 9.5 .. 10.3
BEZ_H = z_lens1 - Z_TOP                                         # bezel ring rises from the 9.6 rim to flush with the lens top
leds = json.load(open(ROOT + "Outputs_Iteration4/Simulator/leds.json"))

def cyl(r, h, x, y, z): return Part.makeCylinder(r, h, V(x, y, z))
def box(l, w, h, x, y, z, rot=0.0):
    b = Part.makeBox(l, w, h, V(-l/2, -w/2, 0)); b.rotate(V(0,0,0), V(0,0,1), rot); b.translate(V(x, y, z)); return b
def fuse(L):
    L = [s for s in L if s]; return L[0].multiFuse(L[1:]).removeSplitter() if len(L) > 1 else L[0]
def stroke(p, q, w, z, h):
    (x1, y1), (x2, y2) = p, q; L = math.hypot(x2-x1, y2-y1) + w*0.9
    return box(L, w, h, (x1+x2)/2, (y1+y2)/2, z, math.degrees(math.atan2(y2-y1, x2-x1)))

Z0 = z_skin0 - 0.2; H = SKIN_T + 0.4                            # window cutters pass fully through the skin
def glyph(name):
    """window shape in glyph units; small gaps leave plastic bridges so no island falls out"""
    if name == 'battery': return fuse([box(2.2, 1.2, H, -0.1, 0, Z0), box(0.35, 0.55, H, 1.15, 0, Z0)])
    if name == 'bluetooth':
        bt = [((0, -1.1), (0, 1.1)), ((0, 1.1), (0.65, 0.45)), ((0.65, 0.45), (-0.6, -0.55)), ((0, -1.1), (0.65, -0.45)), ((0.65, -0.45), (-0.6, 0.55))]
        g = fuse([stroke(p, q, 0.26, Z0, H) for p, q in bt])
        for vy in (0.45, -0.45): g = g.cut(box(0.34, 0.34, H, 0.68, vy, Z0))
        return g
    if name == 'drone':
        return fuse([stroke((-0.8, -0.8), (0.8, 0.8), 0.24, Z0, H), stroke((-0.8, 0.8), (0.8, -0.8), 0.24, Z0, H)] +
                    [cyl(0.42, H, sx*0.85, sy*0.85, Z0) for sx in (-1, 1) for sy in (-1, 1)] + [cyl(0.32, H, 0, 0, Z0)])
    if name == 'bullet':
        a = math.radians(40); P = [(-0.42, -1.1), (0.42, -1.1), (0.42, 0.25), (0.0, 1.15), (-0.42, 0.25)]
        pts = [V(px*math.cos(a) - py*math.sin(a), px*math.sin(a) + py*math.cos(a), Z0) for px, py in P]
        return Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(V(0, 0, H))
    if name == 'A':
        g = fuse([stroke((-0.9, -1.1), (0, 1.1), 0.28, Z0, H), stroke((0, 1.1), (0.9, -1.1), 0.28, Z0, H), stroke((-0.5, -0.4), (0.5, -0.4), 0.26, Z0, H)])
        return g.cut(box(0.3, 0.3, H, 0.48, -0.4, Z0))
def place(shape, x, y, box_wh):
    bb = shape.BoundBox; s = min(box_wh[0] / bb.XLength, box_wh[1] / bb.YLength, 1.0)
    m = Matrix(); m.scale(s, s, 1.0); shape = shape.transformGeometry(m); c = shape.BoundBox.Center
    shape.translate(V(x - c.x, y - c.y, 0)); return shape

wins = []
for d in leds:
    x, y, rot, k = d['x'], d['y'], d['rot'], d['kind']
    if k == 'ring': wins.append(cyl(RING_D/2, H, x, y, Z0))
    elif k == 'seg':
        horiz = abs(rot % 180) < 1
        wins.append(box(SEG_L, SEG_W, H, x, y, Z0) if horiz else box(SEG_W, SEG_L, H, x, y, Z0))
    elif k == 'deg':
        ring = cyl(DEG_RO, H, x, y, Z0).cut(cyl(DEG_RI, H, x, y, Z0))
        a = math.radians(-45); mid = (DEG_RO + DEG_RI) / 2
        wins.append(ring.cut(box(DEG_RO - DEG_RI + 0.2, DEG_BRIDGE, H, x + mid*math.cos(a), y + mid*math.sin(a), Z0, -45)))
ind = sorted([d for d in leds if d['kind'] == 'ind'], key=lambda d: d['x'])
for d, nm in zip(ind, ['battery', 'bluetooth', 'drone', 'bullet', 'A']): wins.append(place(glyph(nm), d['x'], d['y'], ICON_BOX))
windows = fuse(wins)

# ---- cover = light shield + integrated opaque skin + bezel seat for the lens ----
R_SKIN = 19.2                                                    # case inner radius
skin = cyl(R_SKIN + 0.05, SKIN_T, CX, CY, z_skin0)               # closes the LED pockets that build_enclosure cut through the plate
bezel = cyl(20.3, BEZ_H, CX, CY, Z_TOP).cut(cyl(REC_R, BEZ_H, CX, CY, Z_TOP))
cover = cover.fuse(skin).fuse(bezel).cut(cyl(REC_R, 5.0, CX, CY, z_lens0))    # lens seat: everything above the skin inside r<18.65 is open
cover = cover.cut(windows)
for ang in (0, 180):                                              # two finger notches to lift the lens edge
    a = math.radians(ang)
    cover = cover.cut(cyl(1.9, BEZ_H + 2.0, CX + (REC_R + 0.1)*math.cos(a), CY + (REC_R + 0.1)*math.sin(a), z_lens0 + 0.3))

lens = cyl(LENS_R, LENS_T, CX, CY, z_lens0)
lens = lens.fuse(cyl(KNOB_D/2, KNOB_H - 0.25, KNOB_XY[0], KNOB_XY[1], z_lens1)).fuse(cyl(KNOB_D/2 - 0.3, 0.25, KNOB_XY[0], KNOB_XY[1], z_lens1 + KNOB_H - 0.25))

cover = max(cover.Solids, key=lambda x: x.Volume)              # drop boolean slivers so the cover is ONE solid
doc.getObject("Cover_light_shield").Shape = cover
if doc.getObject("Faceplate_black"): doc.removeObject("Faceplate_black")
o = doc.getObject("Clear_lens") or doc.addObject("Part::Feature", "Clear_lens"); o.Shape = lens
doc.recompute(); doc.save()

# ---- one-prototype package for JLC3DP ----
PKG = OUT + "JLC3DP_prototype/"; os.makedirs(PKG, exist_ok=True)
pkg = {"Cover_light_shield": cover, "Clear_lens": lens, "Housing_bottom": doc.getObject("Housing_bottom").Shape, "Cradle_plastic": doc.getObject("Cradle_plastic").Shape}
for n, sh in pkg.items():
    sh.exportStep(PKG + n + ".step")
    Mesh.Mesh(MeshPart.meshFromShape(sh, LinearDeflection=0.02, AngularDeflection=0.2)).write(PKG + n + ".stl")
cover.exportStep(OUT + "Cover_light_shield.step"); lens.exportStep(OUT + "Clear_lens.step")
if os.path.exists(OUT + "Faceplate_black.step"): os.remove(OUT + "Faceplate_black.step")
names = [n.Name for n in doc.Objects if n.Name != "J1_J2_header_reference_DNP"]
Part.export([doc.getObject(n) for n in names], OUT + "CheapWatchR2_Assembly.step")

# ---- checks ----
top = [s for s in doc.getObject("PCBA_top_parts").Shape.Solids if s.BoundBox.ZMax > z_skin0 - 0.5]
pcb = doc.getObject("PCB_envelope").Shape
print("COVER bbox z %.2f..%.2f | skin %.2f..%.2f | lens %.2f..%.2f knob top %.2f | lens overall thickness %.2f mm" % (cover.BoundBox.ZMin, cover.BoundBox.ZMax, z_skin0, z_skin1, z_lens0, z_lens1, z_lens1 + KNOB_H, lens.BoundBox.ZLength))
print("tallest top-side part reaches z=%.2f (skin underside z=%.2f) -> clearance %.2f" % (max(s.BoundBox.ZMax for s in top), z_skin0, z_skin0 - max(s.BoundBox.ZMax for s in top)))
print("cover x top parts %.3f | cover x PCB %.3f | lens x cover %.3f" % (sum(cover.common(s).Volume for s in top), cover.common(pcb).Volume, lens.common(cover).Volume))
print("smallest window feature %.2f mm (JLC3DP guideline for resin details: 0.8 mm)" % min(SEG_W, RING_D, DEG_BRIDGE))
print("FACEPLATE V2 OK")
