# -*- coding: utf-8 -*-
# Adds to CheapWatchR2_Enclosure.FCStd: cover bezel + recess + snap lips + finger notches, a 0.25 mm black stencil faceplate
# (small round dots for the ring, small 7-seg bars, icon windows sized to the LED opening, bridged "degree" ring),
# and a 0.8 mm clear lens with a pull knob that snaps under the lips and holds the faceplate. Run with freecadcmd after build_enclosure.py.
import FreeCAD as App, Part, json, math
from FreeCAD import Vector as V, Matrix

ROOT = r"D:/AltiumProjects/CheapWatch R2/"; OUT = ROOT + "3D_Enclosure/"
CX, CY = 25.0, 25.0
FP_T, FP_R   = 0.25, 18.4          # faceplate thickness / radius
LENS_T       = 0.8                 # clear lens thickness (clear SLA / cut PC or acrylic)
REC_R, REC_D = 18.65, 0.50         # recess radius (0.25 mm clearance to the lens) and depth below the cover top plate
LIP_T        = 0.20                # snap-lip thickness
BEZ_EXTRA    = 0.05                # air gap between lens top and lip underside
KNOB_D, KNOB_H = 6.0, 0.9          # pull knob on the lens
KNOB_XY      = (25.0, 30.0)
# window sizes (the cover pocket under each LED is 1.8 x 1.0)
RING_D       = 0.6                 # round dots
SEG_L, SEG_W = 1.4, 0.45           # 7-segment bars
ICON_BOX     = (1.6, 0.9)          # icons are scaled to fit inside this box
DEG_RO, DEG_RI, DEG_BRIDGE = 0.45, 0.20, 0.20

doc = App.openDocument(OUT + "CheapWatchR2_Enclosure.FCStd")
cover = doc.getObject("Cover_light_shield").Shape
Z_TOP = cover.BoundBox.ZMax
z_rec = Z_TOP - REC_D; z_fp0 = z_rec; z_lens0 = z_fp0 + FP_T; z_lens1 = z_lens0 + LENS_T
z_lip0 = z_lens1 + BEZ_EXTRA; BEZ_H = (z_lip0 + LIP_T + 0.1) - Z_TOP
leds = json.load(open(ROOT + "Outputs_Iteration4/Simulator/leds.json"))

def cyl(r, h, x, y, z): return Part.makeCylinder(r, h, V(x, y, z))
def box(l, w, h, x, y, z, rot=0.0):
    b = Part.makeBox(l, w, h, V(-l/2, -w/2, 0)); b.rotate(V(0,0,0), V(0,0,1), rot); b.translate(V(x, y, z)); return b
def fuse(L):
    L = [s for s in L if s]; return L[0].multiFuse(L[1:]).removeSplitter() if len(L) > 1 else L[0]
def stroke(p, q, w, z, h):
    (x1, y1), (x2, y2) = p, q; L = math.hypot(x2-x1, y2-y1) + w*0.9
    return box(L, w, h, (x1+x2)/2, (y1+y2)/2, z, math.degrees(math.atan2(y2-y1, x2-x1)))

H = FP_T + 1.0; Z0 = z_fp0 - 0.5
def glyph(name):
    """window shape in glyph units, centred near the origin; small gaps leave plastic bridges so no island falls out"""
    if name == 'battery': return fuse([box(2.2, 1.2, H, -0.1, 0, Z0), box(0.35, 0.55, H, 1.15, 0, Z0)])
    if name == 'bluetooth':
        bt = [((0, -1.1), (0, 1.1)), ((0, 1.1), (0.65, 0.45)), ((0.65, 0.45), (-0.6, -0.55)), ((0, -1.1), (0.65, -0.45)), ((0.65, -0.45), (-0.6, 0.55))]
        g = fuse([stroke(p, q, 0.26, Z0, H) for p, q in bt])
        for vy in (0.45, -0.45): g = g.cut(box(0.34, 0.34, H, 0.68, vy, Z0))          # bridges at the two side vertices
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
        return g.cut(box(0.3, 0.3, H, 0.48, -0.4, Z0))                                # bridge so the counter is not an island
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
        ring = ring.cut(box(DEG_RO - DEG_RI + 0.2, DEG_BRIDGE, H, x + mid*math.cos(a), y + mid*math.sin(a), Z0, -45))
        wins.append(ring)
ind = sorted([d for d in leds if d['kind'] == 'ind'], key=lambda d: d['x'])
for d, nm in zip(ind, ['battery', 'bluetooth', 'drone', 'bullet', 'A']): wins.append(place(glyph(nm), d['x'], d['y'], ICON_BOX))

faceplate = cyl(FP_R, FP_T, CX, CY, z_fp0).cut(fuse(wins))

lens = cyl(FP_R, LENS_T, CX, CY, z_lens0)
knob = fuse([cyl(KNOB_D/2, KNOB_H - 0.25, KNOB_XY[0], KNOB_XY[1], z_lens1), cyl(KNOB_D/2 - 0.25, 0.25, KNOB_XY[0], KNOB_XY[1], z_lens1 + KNOB_H - 0.25)])
lens = lens.fuse(knob)

# ---- cover: bezel ring, recess, snap lips, finger notches ----
bezel = cyl(18.9, BEZ_H, CX, CY, Z_TOP).cut(cyl(REC_R, BEZ_H, CX, CY, Z_TOP)).fuse(cyl(20.3, BEZ_H, CX, CY, Z_TOP).cut(cyl(19.9, BEZ_H, CX, CY, Z_TOP)))
bezel = cyl(20.3, BEZ_H, CX, CY, Z_TOP).cut(cyl(REC_R, BEZ_H, CX, CY, Z_TOP))
cover = cover.fuse(bezel).cut(cyl(REC_R, REC_D + BEZ_H + 1.0, CX, CY, z_rec))
lips = []
for ang in (30, 90, 150, 210, 270, 330):
    a = math.radians(ang); r = REC_R - 0.025
    lips.append(box(3.0, 0.65, LIP_T, CX + r*math.cos(a), CY + r*math.sin(a), z_lip0, ang + 90))
cover = cover.fuse(fuse(lips))
for ang in (0, 180):
    a = math.radians(ang)
    cover = cover.cut(cyl(1.9, BEZ_H + REC_D + 1.0, CX + (REC_R + 0.1)*math.cos(a), CY + (REC_R + 0.1)*math.sin(a), z_lens0 + 0.2))
doc.getObject("Cover_light_shield").Shape = cover
for nm, sh in (("Faceplate_black", faceplate), ("Clear_lens", lens)):
    o = doc.getObject(nm) or doc.addObject("Part::Feature", nm); o.Shape = sh
doc.recompute(); doc.save()
cover.exportStep(OUT + "Cover_light_shield.step"); faceplate.exportStep(OUT + "Faceplate_black.step"); lens.exportStep(OUT + "Clear_lens.step")
names = [n.Name for n in doc.Objects if n.Name != "J1_J2_header_reference_DNP"]
Part.export([doc.getObject(n) for n in names], OUT + "CheapWatchR2_Assembly.step")
print("FACEPLATE OK Z_TOP=%.2f bezel top %.2f | faceplate z %.2f..%.2f lens z %.2f..%.2f knob top %.2f | lens x cover %.3f  faceplate x cover %.3f  lens x faceplate %.3f" %
      (Z_TOP, Z_TOP + BEZ_H, z_fp0, z_lens0, z_lens0, z_lens1, z_lens1 + KNOB_H, lens.common(cover).Volume, faceplate.common(cover).Volume, lens.common(faceplate).Volume))
