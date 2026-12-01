"""CheapWatch R2 - 2.4 GHz antenna model for openEMS, generated from your Gerber files.

STATUS: written by the simulator build, NOT executed or validated (openEMS has no WebAssembly build, so it
cannot run in the web page). Treat it as a starting point: check the model in AppCSXCAD (--view) first.

Run (after installing openEMS + Python bindings, see https://openems.de):
    python cheapwatch_antenna_openems.py --view      # inspect geometry only
    python cheapwatch_antenna_openems.py             # simulate, plot S11 + 3D far-field at 2.44 GHz
Geometry:  rects.json (copper rectangles in PCB mm, from the .GTL/.G1/.G2/.GBL gerbers; the antenna window is
           fine, the rest of the board coarse). Stack from the PCB data: Top / 0.2104 / G2 / 1.0585 / G1 / 0.2104 / Bottom.
"""
import json, os, sys
import numpy as np
from CSXCAD import ContinuousStructure
from openEMS import openEMS
from openEMS.physical_constants import C0

here = os.path.dirname(os.path.abspath(__file__))
SUF = os.environ.get("SUF", "")                       # e.g. SUF=_trim1p9 with RECTS=rects_trim_1p9mm.json -> separate outputs
D = json.load(open(os.path.join(here, os.environ.get("RECTS", "rects.json"))))
R, FEED, CEN, RAD = D["rects"], D["feed"], D["center"], D["radius"]
f0, fc = 2.44e9, 1.0e9                    # Gaussian excitation 1.44 .. 3.44 GHz (wider = shorter pulse, fewer timesteps)
# Stackup read from Outputs_Iteration4 PcbDoc: Top Cu 1.378 mil / FR-4 prepreg 8.2835 mil er 4.4 / L2 Cu 0.5984 mil /
# FR-4 core 41.6724 mil er 4.6 / L3 Cu 0.5984 mil / prepreg 8.2835 mil er 4.4 / Bottom Cu 1.378 mil. Solder mask 0.4 mil (er 3.5) omitted:
# a 10 um layer would force 10 um cells and a tiny timestep (it detunes by only ~1-2 %).
MIL = 0.0254
CUT = {"GBL": 1.378 * MIL, "G1": 0.5984 * MIL, "G2": 0.5984 * MIL, "GTL": 1.378 * MIL}   # copper thickness (mm), sheets are placed at mid-plane
PRE, CORE = 8.2835 * MIL, 41.6724 * MIL
T = {"GBL": 0.0}                                    # copper sheet z (mm), bottom copper centre = 0
T["G1"] = T["GBL"] + CUT["GBL"] / 2 + PRE + CUT["G1"] / 2
T["G2"] = T["G1"] + CUT["G1"] / 2 + CORE + CUT["G2"] / 2
T["GTL"] = T["G2"] + CUT["G2"] / 2 + PRE + CUT["GTL"] / 2
T = {k: round(v, 4) for k, v in T.items()}          # must equal the (rounded) mesh lines or the sheets are dropped as "unused"
CU = {k: 0.0 for k in T}                            # zero-thickness PEC sheets (see mask note above)
ZTOP = T["GTL"]
LAYERS = [(0.0, T["G1"], 4.4), (T["G1"], T["G2"], 4.6), (T["G2"], ZTOP, 4.4)]   # (z0, z1, er)
AIR = 18.0                                # mm of air padding (about lambda/7) + absorbing boundary

fdtd = openEMS(NrTS=int(os.environ.get("NTS", 100000)), EndCriteria=1e-3)    # stops early at -30 dB if it converges
fdtd.SetGaussExcite(f0, fc)
fdtd.SetBoundaryCond(["MUR"] * 6)         # use "PML_8" if you have the space; MUR is the simple choice
csx = ContinuousStructure(); fdtd.SetCSX(csx)
mesh = csx.GetGrid(); mesh.SetDeltaUnit(1e-3)

TAND = 0.02                                          # loss tangent: ASSUMED (not in the PcbDoc), typical FR-4 at 2.4 GHz
for i, (za, zb, er) in enumerate(LAYERS):
    m = csx.AddMaterial("FR4_%d" % i); m.SetMaterialProperty(epsilon=er, kappa=2 * np.pi * f0 * 8.854e-12 * er * TAND)
    m.AddCylinder([CEN[0], CEN[1], za], [CEN[0], CEN[1], zb], RAD, priority=1)
cu = csx.AddMetal("copper")
for layer, rects in R.items():
    z0 = T[layer]; z1 = z0 + CU[layer]
    for x0, x1, y0, y1 in rects:
        cu.AddBox([x0, y0, z0], [x1, y1, z1], priority=10)

# plated through-holes (stitching and signal vias) from the NC drill file: vertical PEC conductors tying all four layers together.
# Without them the inner planes would be floating sheets. Cells are 0.1 mm in the antenna window, 0.25 mm in the board, 0.5 mm outside;
# a conductor thinner than a cell is dropped, so outside the window each via is widened to about one cell.
VIA = os.path.join(here, "vias.json")
NVIA = 0
if os.path.exists(VIA) and not os.environ.get("NOVIAS"):
    VM = os.environ.get("VIAMODE", "all")      # all | fine (only vias inside the antenna window) | far (only the others)
    for vx, vy, vd in json.load(open(VIA)):
        infine = 12 <= vx <= 28 and 26 <= vy <= 34
        if (VM == "fine" and not infine) or (VM == "far" and infine): continue
        EX = float(os.environ.get("EXCL", 0))      # EXCL=r: debugging, skip vias closer than r mm to the feed strip (x 23.35, y 25.0-27.2)
        if EX > 0 and np.hypot(vx - 23.35, vy - min(max(vy, 25.0), 27.2)) < EX: continue
        if infine:
            cu.AddCylinder([vx, vy, T["GBL"]], [vx, vy, T["GTL"]], max(vd / 2, 0.1), priority=10)
        else:
            hw = 0.125 if (8 <= vx <= 36 and 6 <= vy <= 38) else 0.25
            cu.AddBox([vx - hw, vy - hw, T["GBL"]], [vx + hw, vy + hw, T["GTL"]], priority=10)
        NVIA += 1
print("vias added:", NVIA)

# lumped port: between the RF feed trace (top copper) and the G2 plane directly beneath it
fx, fy = FEED
# port sits on the 0.3 mm feed strip (GTL x 23.2..23.5) where G2 ground exists beneath it (G2 ends at y=26.9)
port = fdtd.AddLumpedPort(1, 50, [fx - 0.10, fy - 0.70, T["G2"] + CU["G2"]], [fx + 0.20, fy - 0.60, T["GTL"]], "z", 1.0, priority=50, edges2grid="xy")

# mesh: 0.25 mm over the board, 0.1 mm around the antenna window, graded air
lam = C0 / (f0 + fc) * 1e3
COARSE = bool(os.environ.get("COARSE"))     # COARSE=1: 0.25 mm cells everywhere near the board (minutes instead of an hour; for debugging only)
FS, MS, OS = (0.25, 0.25, 1.0) if COARSE else (0.1, 0.25, 0.5)
x = np.concatenate([np.arange(CEN[0] - RAD - AIR, CEN[0] + RAD + AIR, OS)])
mesh.AddLine("x", np.unique(np.round(np.concatenate([x, np.arange(8, 36, MS), np.arange(12, 28, FS)]), 3)))
y = np.arange(CEN[1] - RAD - AIR, CEN[1] + RAD + AIR, OS)
mesh.AddLine("y", np.unique(np.round(np.concatenate([y, np.arange(6, 38, MS), np.arange(26, 34, FS)]), 3)))
z = [-AIR, -6, -2, 0, T["G1"], 0.75, T["G2"], T["GTL"], ZTOP, 2, 6, AIR + ZTOP]
mesh.AddLine("z", np.unique(np.round(z, 4)))
mesh.SmoothMeshLines("all", lam / 20.0, 1.4)

nf2ff = fdtd.CreateNF2FFBox()
sim = os.path.join(here, "sim_out" + SUF)
if "--view" in sys.argv:
    csx.Write2XML(os.path.join(here, "model.xml")); os.system("AppCSXCAD " + os.path.join(here, "model.xml")); sys.exit()
POST = bool(os.environ.get("POST"))        # POST=1: do not simulate, only re-process the port data of an existing run (wide band S11)
if not POST:
    fdtd.Run(sim, cleanup=True)

import matplotlib.pyplot as plt
f = np.linspace(float(os.environ.get("FMIN", 2.2e9)), float(os.environ.get("FMAX", 2.7e9)), 401 if POST else 201)
port.CalcPort(sim, f)
s11 = port.uf_ref / port.uf_inc
print("S11 min %.1f dB at %.3f GHz" % (20 * np.log10(abs(s11)).min(), f[np.argmin(abs(s11))] / 1e9))
if POST or os.environ.get("NOFF"):
    np.savetxt(os.path.join(here, "s11_wide%s.csv" % SUF), np.c_[f / 1e9, 20 * np.log10(abs(s11)), np.angle(s11, deg=True)], delimiter=",", header="GHz,S11_dB,S11_deg")
    sys.exit()
plt.figure(); plt.plot(f / 1e9, 20 * np.log10(abs(s11))); plt.axvspan(2.402, 2.480, alpha=.2)
plt.axhline(-10, ls="--"); plt.xlabel("GHz"); plt.ylabel("S11 (dB)"); plt.grid(); plt.title("CheapWatch R2 antenna S11")
theta = np.arange(-180, 180, 2.0)
res = nf2ff.CalcNF2FF(sim, [2.44e9], theta, [0., 90.], center=[CEN[0], CEN[1], 0])
print("Peak directivity %.2f dBi (before mismatch / efficiency)" % (10 * np.log10(res.Dmax[0])))
plt.figure(); plt.plot(theta, 20 * np.log10(abs(res.E_norm[0][:, 0]) / abs(res.E_norm[0]).max()), label="phi=0")
plt.plot(theta, 20 * np.log10(abs(res.E_norm[0][:, 1]) / abs(res.E_norm[0]).max()), label="phi=90"); plt.legend(); plt.grid()
plt.title("Normalised far-field cut @ 2.44 GHz"); plt.savefig(os.path.join(here, "farfield%s.png" % SUF), dpi=110)
plt.figure(1); plt.savefig(os.path.join(here, "s11%s.png" % SUF), dpi=110)
np.savetxt(os.path.join(here, "s11%s.csv" % SUF),np.c_[f / 1e9, 20 * np.log10(abs(s11))], delimiter=",", header="GHz,S11_dB")
if "--show" in sys.argv: plt.show()
