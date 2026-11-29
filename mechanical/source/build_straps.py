# -*- coding: utf-8 -*-
# Segmented flexible wrist straps for the CheapWatch R2 lugs. Run with freecadcmd (fast).
# Output: strap_rig.json (for other simulations), STEP per strap/pose, one reusable segment STEP/STL, wrist reference STEP.
# The strap is a chain of rigid segments joined by hinges whose axis is the strap width direction (world X).
import FreeCAD as App, Part, Mesh, MeshPart, json, math
from FreeCAD import Vector as V, Matrix, Placement

OUT = r"D:/AltiumProjects/CheapWatch R2/3D_Enclosure/"
CX, CY = 25.0, 25.0
R_OUT = 20.3
WIDTH, THICK, SEG_L = 16.0, 2.0, 5.0           # slot in the lug is 17 x 2.4
LUG_BAR_DY, LUG_Z = R_OUT + 5.0, 2.3            # outer face of the lug bar (dy from watch centre), mid-height of the lug
WR_A, WR_B, WR_N = 30.0, 22.0, 2.6              # wrist: 60 mm wide x 44 mm thick superellipse (~170 mm circumference)
GAP = 3.0                                       # gap left at the underside where the two straps meet (adjustment range)
DENSITY_G_MM3 = 1.15e-3                         # silicone

def wrist(phi):
    c, s = math.cos(phi), math.sin(phi)
    return (WR_A * math.copysign(abs(c) ** (2 / WR_N), c), -WR_B + WR_B * math.copysign(abs(s) ** (2 / WR_N), s))
def offset(phi, d):
    y, z = wrist(phi); u, w = y / WR_A, (z + WR_B) / WR_B
    gy = WR_N * math.copysign(abs(u) ** (WR_N - 1), u) / WR_A; gz = WR_N * math.copysign(abs(w) ** (WR_N - 1), w) / WR_B
    n = math.hypot(gy, gz); return (y + d * gy / n, z + d * gz / n)

# centre line: horizontal leaving the lug bar -> smooth Bezier -> wrist offset curve down to the underside centre
phis = [math.radians(90 - 180 * k / 4000) for k in range(4001)]          # top (90 deg) round the +dy side to the underside (-90 deg)
curve = [offset(p, THICK / 2) for p in phis]
iE = next(i for i, (y, z) in enumerate(curve) if y > LUG_BAR_DY + 5.0 and z < LUG_Z - 6)
E = curve[iE]; tE = (curve[iE + 5][0] - E[0], curve[iE + 5][1] - E[1]); n = math.hypot(*tE); tE = (tE[0] / n, tE[1] / n)
S = (LUG_BAR_DY, LUG_Z); h = 5.0
P = [S, (S[0] + h, S[1]), (E[0] - h * tE[0], E[1] - h * tE[1]), E]
bez = []
for k in range(201):
    t = k / 200; u = 1 - t
    bez.append((u**3 * P[0][0] + 3*u*u*t * P[1][0] + 3*u*t*t * P[2][0] + t**3 * P[3][0], u**3 * P[0][1] + 3*u*u*t * P[1][1] + 3*u*t*t * P[2][1] + t**3 * P[3][1]))
path = bez[:-1] + curve[iE:]
cum = [0.0]
for a, b in zip(path[:-1], path[1:]): cum.append(cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
def at(s):
    i = max(k for k in range(len(cum)) if cum[k] <= s) if s < cum[-1] else len(cum) - 2
    f = (s - cum[i]) / (cum[i + 1] - cum[i]); return (path[i][0] + f * (path[i + 1][0] - path[i][0]), path[i][1] + f * (path[i + 1][1] - path[i][1]))
# stop where the path reaches the underside centre (dy = 0), minus the meeting gap
i0 = next(i for i, (y, z) in enumerate(path) if y <= 0.0) if any(y <= 0 for y, z in path) else len(path) - 1
L_total = cum[i0] - GAP
N = int(L_total // SEG_L)
Q = [at(k * SEG_L) for k in range(N + 1)]
theta = [math.atan2(Q[k + 1][1] - Q[k][1], Q[k + 1][0] - Q[k][0]) for k in range(N)]
joint = [theta[0]] + [theta[k] - theta[k - 1] for k in range(1, N)]          # hinge 0 = lug bar, then relative angles
jd = [math.degrees(a) for a in joint]
lim = (round(min(jd) - 5, 1), 5.0)
print("segments %d, strap length %.1f mm, joint angles %.1f..%.1f deg, total bend %.0f deg" % (N, N * SEG_L, min(jd), max(jd), -math.degrees(sum(joint))))

def frame(sx, th, p_dy, p_z):
    hy, hz = sx * math.cos(th), math.sin(th); ny, nz = -sx * math.sin(th), math.cos(th)
    X = V(0, hy, hz); Y = V(0, ny, nz); Z = X.cross(Y)
    m = Matrix(X.x, Y.x, Z.x, CX, X.y, Y.y, Z.y, CY + sx * p_dy, X.z, Y.z, Z.z, p_z, 0, 0, 0, 1)
    return Placement(m)
def seg_solid(): return Part.makeBox(SEG_L, THICK, WIDTH, V(0, -THICK / 2, -WIDTH / 2))
def build(sx, angles, strap):
    solids, th, y, z, tf = [], 0.0, S[0], S[1], []
    for k in range(N):
        th += angles[k]
        s = seg_solid(); s.Placement = frame(sx, th, y, z)
        pl = s.Placement; tf.append({"index": k, "origin_mm": [round(pl.Base.x, 3), round(pl.Base.y, 3), round(pl.Base.z, 3)], "quat_xyzw": [round(c, 6) for c in pl.Rotation.Q]})
        solids.append(s); y += SEG_L * math.cos(th); z += SEG_L * math.sin(th)
    if strap == "top":                                           # pin-buckle frame at the end of the "top" strap
        b = Part.makeBox(9.0, 3.0, WIDTH + 2, V(0, -1.5, -(WIDTH + 2) / 2)).cut(Part.makeBox(5.0, 5.0, WIDTH - 2, V(2.0, -2.5, -(WIDTH - 2) / 2)))
        b.Placement = frame(sx, th, y, z); b.translate(b.Placement.Rotation.multVec(V(1.0, 0, 0))); solids.append(b)
    else:                                                        # row of 5 adjustment holes through the last segments
        for k in range(N - 11, N - 1, 2):
            pl = solids[k].Placement; hole = Part.makeCylinder(1.0, THICK + 2, V(SEG_L / 2, -THICK / 2 - 1, 0), V(0, 1, 0)); hole.Placement = pl
            solids[k] = solids[k].cut(hole); solids[k].Placement = Placement()
    return solids, tf

poses = {"flat": [0.0] * N, "wrapped": joint}
rig = {"units": "mm", "frame": "watch centre (%.0f, %.0f); +Z toward the LEDs; strap width along world X" % (CX, CY),
       "segment": {"length": SEG_L, "width": WIDTH, "thickness": THICK, "mass_g": round(SEG_L * WIDTH * THICK * DENSITY_G_MM3, 4), "material": "silicone, 1.15 g/cm3"},
       "hinge": {"axis_world": "X (strap width); angle in the YZ plane, negative bends toward the wrist (-Z)", "limit_deg": list(lim), "first_hinge": "lug bar"},
       "mount": {"top": {"world_point": [CX, CY + S[0], S[1]], "heading": "+Y"}, "bottom": {"world_point": [CX, CY - S[0], S[1]], "heading": "-Y"}},
       "wrist_reference": {"a_half_width": WR_A, "b_half_thickness": WR_B, "superellipse_n": WR_N, "centre_world": [CX, CY, -WR_B]},
       "n_segments": N, "poses_joint_angles_deg": {k: [round(math.degrees(a), 3) for a in v] for k, v in poses.items()}, "frames": {}}
doc = App.newDocument("Straps")
for strap, sx in (("top", +1), ("bottom", -1)):
    for pn, ang in poses.items():
        solids, tf = build(sx, ang, strap)
        comp = Part.makeCompound(solids); comp.exportStep(OUT + "Strap_%s_%s.step" % (strap, pn))
        rig["frames"]["%s_%s" % (strap, pn)] = tf
seg = seg_solid(); seg.exportStep(OUT + "Strap_segment.step")
Mesh.Mesh(MeshPart.meshFromShape(seg, LinearDeflection=0.05)).write(OUT + "Strap_segment.stl")
pts = [V(CX - 25, CY + wrist(math.radians(a / 4))[0], wrist(math.radians(a / 4))[1]) for a in range(0, 1440, 8)]
w = Part.makePolygon(pts + [pts[0]]); face = Part.Face(w); Part.makeCompound([face.extrude(V(50, 0, 0))]).exportStep(OUT + "Wrist_reference.step")
json.dump(rig, open(OUT + "strap_rig.json", "w"), indent=1)
json.dump({"n": N, "seg_l": SEG_L, "w": WIDTH, "t": THICK, "mount": [S[0], S[1]], "lim": list(lim), "wrapped": [round(a, 5) for a in joint], "wr": [WR_A, WR_B, WR_N], "cx": CX, "cy": CY},
          open(OUT + "viewer/strap_rig_min.json", "w"))
print("STRAPS OK")
