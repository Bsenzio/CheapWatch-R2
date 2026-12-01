"""Antenna geometry analysis from the Gerber files (build-time).
Returns a JSON-able dict: region bitmaps (PNG, base64), measured metrics, and the openEMS box data."""
import io, base64, math, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize
from gerber_raster import raster

PX = 20.0                      # px per mm
ORG = (5.9, 5.9)               # gerber window origin (gerber = pcb + 6)
REG = (8.0, 36.0, 24.0, 38.0)  # antenna region in PCB mm: x0 x1 y0 y1
FEED = (23.3, 27.2)            # AE1 origin = feed point (PCB mm)
CENTER = (19.0, 19.0); R_BOARD = 19.0

def png_b64(a):
    b = io.BytesIO(); Image.fromarray((a * 255).astype("uint8")).convert("1").save(b, "PNG", optimize=True)
    return base64.b64encode(b.getvalue()).decode()

def analyse(gdir):
    L = {n: raster(f"{gdir}/CheapWatch R2.{n}", PX, origin=ORG) for n in ("GTL", "G1", "G2", "GBL")}
    H = L["GTL"].shape[0]
    # gerber coords = pcb + 6; raster origin ORG is in gerber mm, so pcb x -> pixel (x+6-ORG)*PX
    def pix(x, y): return int(round((x + 6 - ORG[0]) * PX)), int(round(H - (y + 6 - ORG[1]) * PX))
    x0, y1 = pix(REG[0], REG[2]); x1, y0 = pix(REG[1], REG[3])
    sl = (slice(y0, y1), slice(x0, x1))
    reg = {n: a[sl] for n, a in L.items()}
    top = reg["GTL"]
    lab, n = ndi.label(top)
    fx, fy = pix(FEED[0], FEED[1] + 1.0); fx -= x0; fy -= y0
    comp = lab == lab[fy, fx]
    # antenna conductor = this connected copper above the feed point (drops the RF trace to U3)
    cut = pix(0, FEED[1] + 0.15)[1] - y0
    ant = comp.copy(); ant[cut:, :] = False
    ant[:, int((27.25 - REG[0]) * PX):] = False                 # right edge of the keep-out window: drops the ground pour
    ys, xs = np.nonzero(ant)
    area = ant.sum() / PX ** 2
    sk = skeletonize(ant)
    # electrical length: longest geodesic path along the skeleton from the feed point to the open end
    from collections import deque
    skp = set(zip(*np.nonzero(sk)))
    fr, fc = pix(FEED[0], FEED[1] + 0.35)[1] - y0, pix(FEED[0], FEED[1] + 0.35)[0] - x0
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
    length = max(dist.values()) / PX
    total_len = sk.sum() / PX
    width = area / max(total_len, 1e-6)
    mea = ant.copy(); mea[int((REG[3] - 28.3) * PX):, :] = False      # meander only (above the feed/ground gap)
    other = top & ~comp                                               # copper of other nets (LED ring, tracks)
    clr = float(ndi.distance_transform_edt(~other)[mea].min() / PX)
    gnd = comp & ~ant                                                 # ground reached through the shorting stub / window edge
    mea2 = mea.copy(); mea2[:, int((26.5 - REG[0]) * PX):] = False
    clr_all = float(ndi.distance_transform_edt(~gnd)[mea2].min() / PX)
    # distance of antenna to board edge
    yy, xx = np.mgrid[0:ant.shape[0], 0:ant.shape[1]]
    px_x = REG[0] + (xx[ant] + 0.5) / PX; px_y = REG[3] - (yy[ant] + 0.5) / PX
    edge = float((R_BOARD - np.hypot(px_x - CENTER[0], px_y - CENTER[1])).min())
    bbox = [float(REG[0] + xs.min() / PX), float(REG[0] + xs.max() / PX), float(REG[3] - ys.max() / PX), float(REG[3] - ys.min() / PX)]
    # copper under / around the antenna bounding box (+1 mm) on every layer
    m = 1.0
    bx0 = max(0, int((bbox[0] - m - REG[0]) * PX)); bx1 = int((bbox[1] + m - REG[0]) * PX)
    by0 = max(0, int((REG[3] - bbox[3] - m) * PX)); by1 = int((REG[3] - bbox[2] + m) * PX)
    cov = {n: float(reg[n][by0:by1, bx0:bx1].mean()) for n in reg}
    # keep-out window on inner layers: largest empty rectangle around the antenna on G1/G2/GBL
    empty = ~(reg["G1"] | reg["G2"] | reg["GBL"])
    # ground reference below the antenna (copper on all of top/G2/GBL just below feed?)
    out = {
        "pxmm": PX, "region": list(REG), "feed": list(FEED),
        "w": int(top.shape[1]), "h": int(top.shape[0]),
        "layers": {n: png_b64(a) for n, a in reg.items()},
        "ant": png_b64(ant), "skel": png_b64(sk),
        "metrics": {"length_mm": round(float(length), 2), "skeleton_total_mm": round(float(total_len), 2), "clear_ground_mm": round(clr_all, 2), "width_mm": round(float(width), 3), "area_mm2": round(float(area), 2),
                    "bbox": [round(v, 2) for v in bbox], "clear_other_nets_mm": round(clr, 2), "edge_gap_mm": round(edge, 2),
                    "coverage_under": {k: round(v, 3) for k, v in cov.items()}},
    }
    # rectangles for the openEMS model (run-length merge): antenna, and neighbouring copper per layer
    def rects(a, res=2):
        a = a[::res, ::res]; rs = []; prev = {}
        for r in range(a.shape[0]):
            runs = []; c = 0
            while c < a.shape[1]:
                if a[r, c]:
                    s = c
                    while c < a.shape[1] and a[r, c]: c += 1
                    runs.append((s, c))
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
        return [(round(REG[0] + a_ * k, 3), round(REG[0] + b_ * k, 3), round(REG[3] - d_ * k, 3), round(REG[3] - c_ * k, 3)) for a_, b_, c_, d_ in rs]
    out["rects"] = {"ant": rects(ant, 1), **{n: rects(reg[n] & ~comp if n == "GTL" else reg[n], 3) for n in reg}}
    return out

if __name__ == "__main__":
    import sys
    o = analyse(sys.argv[1]); print(json.dumps(o["metrics"], indent=1)); print({k: len(v) for k, v in o["rects"].items()})


def export_openems(gdir, outdir):
    """Write openems/rects.json (copper rectangles, PCB mm) + the runnable openEMS script."""
    import os
    os.makedirs(outdir, exist_ok=True)
    L = {n: raster(f"{gdir}/CheapWatch R2.{n}", PX, origin=ORG) for n in ("GTL", "G1", "G2", "GBL")}
    H = L["GTL"].shape[0]
    def rects_full(a, res, x_off, y_top):                  # row-run merge; a is indexed [row from top, col]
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
    # pixel (0,0) is gerber (5.9, 5.9+H/PX) -> PCB mm: x = col/PX - 0.1, y = (H-row)/PX - 0.1
    xo, yt = ORG[0] - 6, ORG[1] - 6 + H / PX
    x0 = int((REG[0] - xo) * PX); x1 = int((REG[1] - xo) * PX); y0 = int((yt - REG[3]) * PX); y1 = int((yt - REG[2]) * PX)
    out = {}
    for n, a in L.items():
        coarse = a.copy(); coarse[y0:y1, x0:x1] = False
        fine = np.zeros_like(a); fine[y0:y1, x0:x1] = a[y0:y1, x0:x1]
        out[n] = rects_full(coarse, 8, xo, yt) + rects_full(fine, 2, xo, yt)
    json.dump({"rects": out, "feed": list(FEED), "center": list(CENTER), "radius": R_BOARD}, open(os.path.join(outdir, "rects.json"), "w"))
    return {k: len(v) for k, v in out.items()}
