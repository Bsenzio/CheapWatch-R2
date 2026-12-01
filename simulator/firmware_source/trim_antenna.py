"""Trim the meander tip by TRIM mm of electrical (geodesic) length, draw where to cut on the real gerber copper,
and export the trimmed geometry for openEMS.   usage: python trim_antenna.py 1.9"""
import sys, json, os
import numpy as np
from collections import deque
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
from PIL import Image, ImageDraw
from gerber_raster import raster
from antenna_analysis import PX, ORG, REG, FEED, CENTER, R_BOARD

GD = r"D:\AltiumProjects\CheapWatch R2\Outputs_Iteration4\Gerber\Gerber"
TRIM = float(sys.argv[1]) if len(sys.argv) > 1 else 1.9
TAG = ("%.1f" % TRIM).replace(".", "p")
HERE = os.path.dirname(os.path.abspath(__file__))

L = {n: raster(f"{GD}/CheapWatch R2.{n}", PX, origin=ORG) for n in ("GTL", "G1", "G2", "GBL")}
H = L["GTL"].shape[0]
def pix(x, y): return int(round((x + 6 - ORG[0]) * PX)), int(round(H - (y + 6 - ORG[1]) * PX))
x0, y1 = pix(REG[0], REG[2]); x1, y0 = pix(REG[1], REG[3])
top = L["GTL"][y0:y1, x0:x1]
lab, _ = ndi.label(top)
fx, fy = pix(FEED[0], FEED[1] + 1.0); fx -= x0; fy -= y0
comp = lab == lab[fy, fx]
cut = pix(0, FEED[1] + 0.15)[1] - y0
ant = comp.copy(); ant[cut:, :] = False
ant[:, int((27.25 - REG[0]) * PX):] = False
sk = skeletonize(ant)
skp = set(zip(*np.nonzero(sk)))
fr = pix(FEED[0], FEED[1] + 0.35)[1] - y0; fc = pix(FEED[0], FEED[1] + 0.35)[0] - x0
start = min(skp, key=lambda q: (q[0] - fr) ** 2 + (q[1] - fc) ** 2)
dist = {start: 0.0}; dq = deque([start])
while dq:
    q = dq.popleft()
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            n2 = (q[0] + dr, q[1] + dc)
            if (dr or dc) and n2 in skp:
                nd = dist[q] + (1.414 if dr and dc else 1.0)
                if nd < dist.get(n2, 1e9): dist[n2] = nd; dq.append(n2)
Lmax = max(dist.values()) / PX
tip = max(dist, key=dist.get)
Lk = (Lmax - TRIM) * PX
D = np.full(ant.shape, np.inf)
for q, v in dist.items(): D[q] = v
iy, ix = ndi.distance_transform_edt(~sk, return_indices=True)[1]
nd = D[iy, ix]
removed = ant & np.isfinite(nd) & (nd > Lk)
kept = ant & ~removed
edge = removed & ndi.binary_dilation(kept, iterations=2)
def mm(r, c): return REG[0] + (c + 0.5) / PX, REG[3] - (r + 0.5) / PX
ey, ex = np.nonzero(edge)
cx, cy = (REG[0] + (ex.mean() + 0.5) / PX, REG[3] - (ey.mean() + 0.5) / PX) if len(ex) else (0, 0)
tx, ty = mm(*tip)
print("path length %.2f mm, trim %.2f mm, kept %.2f mm" % (Lmax, TRIM, Lmax - TRIM))
print("meander tip (open end) at PCB x=%.2f y=%.2f mm" % (tx, ty))
print("cut line centre at PCB x=%.2f y=%.2f mm; removed copper %.2f mm2" % (cx, cy, removed.sum() / PX ** 2))
rys, rxs = np.nonzero(removed)
if len(rxs): print("removed copper bbox x %.2f..%.2f  y %.2f..%.2f mm" % (REG[0] + rxs.min() / PX, REG[0] + (rxs.max() + 1) / PX, REG[3] - (rys.max() + 1) / PX, REG[3] - rys.min() / PX))

# ---- preview on the real gerber copper (top layer) ----
S = 3
img = np.full(top.shape + (3,), 255, np.uint8)
img[top & ~ant] = (150, 150, 150)
img[kept] = (40, 90, 200)
img[removed] = (220, 40, 40)
im = Image.fromarray(img).resize((top.shape[1] * S, top.shape[0] * S), Image.NEAREST)
d = ImageDraw.Draw(im)
def P(x, y): return ((x - REG[0]) * PX * S, (REG[3] - y) * PX * S)
for gx in range(int(REG[0]), int(REG[1]) + 1, 2):
    d.line([P(gx, REG[2]), P(gx, REG[3])], fill=(225, 225, 225)); d.text((P(gx, REG[2])[0] + 2, im.height - 12), str(gx), fill=(80, 80, 80))
for gy in range(int(REG[2]), int(REG[3]) + 1, 2):
    d.line([P(REG[0], gy), P(REG[1], gy)], fill=(225, 225, 225)); d.text((2, P(REG[0], gy)[1] + 1), str(gy), fill=(80, 80, 80))
fxp, fyp = P(FEED[0], FEED[1])
d.ellipse([fxp - 5, fyp - 5, fxp + 5, fyp + 5], outline=(0, 150, 0), width=2); d.text((fxp + 8, fyp - 6), "feed (%.1f, %.1f)" % FEED, fill=(0, 120, 0))
cxp, cyp = P(cx, cy)
d.ellipse([cxp - 7, cyp - 7, cxp + 7, cyp + 7], outline=(220, 40, 40), width=2)
d.text((cxp + 12, cyp - 20), "CUT HERE  (%.2f, %.2f) mm" % (cx, cy), fill=(200, 0, 0))
d.text((8, 6), "GTL top copper, PCB mm.  blue = antenna kept, RED = remove %.1f mm of tip, grey = other nets" % TRIM, fill=(0, 0, 0))
out_png = os.path.join(HERE, "antenna_trim_%smm.png" % TAG); im.save(out_png); print("preview:", out_png)
json.dump({"trim_mm": TRIM, "path_mm": round(Lmax, 2), "kept_mm": round(Lmax - TRIM, 2), "tip": [round(tx, 2), round(ty, 2)], "cut": [round(cx, 2), round(cy, 2)],
           "removed_mm2": round(removed.sum() / PX ** 2, 2)}, open(os.path.join(HERE, "openems", "trim_%smm.json" % TAG), "w"))

# ---- export trimmed geometry for openEMS ----
L["GTL"][y0:y1, x0:x1] &= ~np.pad(removed, 0)
def rects_full(a, res, x_off, y_top):
    a = a[::res, ::res]; rs = []; prev = {}
    for r in range(a.shape[0]):
        runs = []; c = 0
        while c < a.shape[1]:
            if a[r, c]:
                s0 = c
                while c < a.shape[1] and a[r, c]: c += 1
                runs.append((s0, c))
            else: c += 1
        cur = {}
        for run in runs:
            if run in prev: cur[run] = prev[run]; cur[run][1] = r + 1
            else: cur[run] = [r, r + 1]
        for run, v in prev.items():
            if run not in cur: rs.append((run[0], run[1], v[0], v[1]))
        prev = cur
    for run, v in prev.items(): rs.append((run[0], run[1], v[0], v[1]))
    k = res / PX
    return [[round(x_off + a_ * k, 3), round(x_off + b_ * k, 3), round(y_top - d_ * k, 3), round(y_top - c_ * k, 3)] for a_, b_, c_, d_ in rs]
xo, yt = ORG[0] - 6, ORG[1] - 6 + H / PX
X0 = int((REG[0] - xo) * PX); X1 = int((REG[1] - xo) * PX); Y0 = int((yt - REG[3]) * PX); Y1 = int((yt - REG[2]) * PX)
res = {}
for n, a in L.items():
    coarse = a.copy(); coarse[Y0:Y1, X0:X1] = False
    fine = np.zeros_like(a); fine[Y0:Y1, X0:X1] = a[Y0:Y1, X0:X1]
    res[n] = rects_full(coarse, 8, xo, yt) + rects_full(fine, 2, xo, yt)
op = os.path.join(HERE, "openems", "rects_trim_%smm.json" % TAG)
json.dump({"rects": res, "feed": list(FEED), "center": list(CENTER), "radius": R_BOARD}, open(op, "w")); print("openEMS geometry:", op)
