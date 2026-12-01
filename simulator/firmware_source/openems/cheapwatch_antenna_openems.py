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
D = json.load(open(os.path.join(here, "rects.json")))
R, FEED, CEN, RAD = D["rects"], D["feed"], D["center"], D["radius"]
f0, fc = 2.44e9, 0.6e9                    # Gaussian excitation 1.84 .. 3.04 GHz
T = {"GBL": 0.0, "G1": 0.2104, "G2": 1.2689, "GTL": 1.4793}   # copper layer z (mm), bottom = 0
CU = {"GBL": 0.035, "G1": 0.0152, "G2": 0.0152, "GTL": 0.035}
ZTOP = T["GTL"] + CU["GTL"]
AIR = 18.0                                # mm of air padding (about lambda/7) + absorbing boundary

fdtd = openEMS(NrTS=60000, EndCriteria=1e-4)
fdtd.SetGaussExcite(f0, fc)
fdtd.SetBoundaryCond(["MUR"] * 6)         # use "PML_8" if you have the space; MUR is the simple choice
csx = ContinuousStructure(); fdtd.SetCSX(csx)
mesh = csx.GetGrid(); mesh.SetDeltaUnit(1e-3)

fr4 = csx.AddMaterial("FR4"); fr4.SetMaterialProperty(epsilon=4.5, kappa=2 * np.pi * f0 * 8.854e-12 * 4.5 * 0.02)
fr4.AddCylinder([CEN[0], CEN[1], 0], [CEN[0], CEN[1], ZTOP], RAD, priority=1)
cu = csx.AddMetal("copper")
for layer, rects in R.items():
    z0 = T[layer]; z1 = z0 + CU[layer]
    for x0, x1, y0, y1 in rects:
        cu.AddBox([x0, y0, z0], [x1, y1, z1], priority=10)

# lumped port: between the RF feed trace (top copper) and the G2 plane directly beneath it
fx, fy = FEED
port = fdtd.AddLumpedPort(1, 50, [fx - 0.175, fy - 0.20, T["G2"] + CU["G2"]], [fx + 0.175, fy - 0.05, T["GTL"]], "z", 1.0, priority=50, edges2grid="xy")

# mesh: 0.25 mm over the board, 0.1 mm around the antenna window, graded air
lam = C0 / (f0 + fc) * 1e3
x = np.concatenate([np.arange(CEN[0] - RAD - AIR, CEN[0] + RAD + AIR, 0.5)])
mesh.AddLine("x", np.unique(np.round(np.concatenate([x, np.arange(8, 36, 0.25), np.arange(12, 28, 0.1)]), 3)))
y = np.arange(CEN[1] - RAD - AIR, CEN[1] + RAD + AIR, 0.5)
mesh.AddLine("y", np.unique(np.round(np.concatenate([y, np.arange(6, 38, 0.25), np.arange(26, 34, 0.1)]), 3)))
z = [-AIR, -6, -2, 0, T["G1"], 0.75, T["G2"], T["GTL"], ZTOP, 2, 6, AIR + ZTOP]
mesh.AddLine("z", np.unique(np.round(z, 4)))
mesh.SmoothMeshLines("all", lam / 20.0, 1.4)

nf2ff = fdtd.CreateNF2FFBox()
sim = os.path.join(here, "sim_out")
if "--view" in sys.argv:
    csx.Write2XML(os.path.join(here, "model.xml")); os.system("AppCSXCAD " + os.path.join(here, "model.xml")); sys.exit()
fdtd.Run(sim, cleanup=True)

import matplotlib.pyplot as plt
f = np.linspace(2.2e9, 2.7e9, 201)
port.CalcPort(sim, f)
s11 = port.uf_ref / port.uf_inc
print("S11 min %.1f dB at %.3f GHz" % (20 * np.log10(abs(s11)).min(), f[np.argmin(abs(s11))] / 1e9))
plt.figure(); plt.plot(f / 1e9, 20 * np.log10(abs(s11))); plt.axvspan(2.402, 2.480, alpha=.2)
plt.axhline(-10, ls="--"); plt.xlabel("GHz"); plt.ylabel("S11 (dB)"); plt.grid(); plt.title("CheapWatch R2 antenna S11")
theta = np.arange(-180, 180, 2.0)
res = nf2ff.CalcNF2FF(sim, [2.44e9], theta, [0., 90.], center=[CEN[0], CEN[1], 0])
print("Peak directivity %.2f dBi (before mismatch / efficiency)" % (10 * np.log10(res.Dmax[0])))
plt.figure(); plt.plot(theta, 20 * np.log10(abs(res.E_norm[0][:, 0]) / abs(res.E_norm[0]).max()), label="phi=0")
plt.plot(theta, 20 * np.log10(abs(res.E_norm[0][:, 1]) / abs(res.E_norm[0]).max()), label="phi=90"); plt.legend(); plt.grid()
plt.title("Normalised far-field cut @ 2.44 GHz"); plt.savefig(os.path.join(here, "farfield.png"), dpi=110)
plt.figure(1); plt.savefig(os.path.join(here, "s11.png"), dpi=110)
np.savetxt(os.path.join(here, "s11.csv"), np.c_[f / 1e9, 20 * np.log10(abs(s11))], delimiter=",", header="GHz,S11_dB")
if "--show" in sys.argv: plt.show()
