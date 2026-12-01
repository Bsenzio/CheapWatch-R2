"""Minimal RS-274X (Altium) rasteriser: Gerber copper layer -> 1-bit numpy bitmap (build-time tool).
Supports %FSLAX44Y44 / MM, apertures C R O P, D01/D02/D03, G01/G02/G03 (G75), regions G36/G37, polarity LPD/LPC."""
import re, math
import numpy as np
from PIL import Image, ImageDraw

def raster(path, px_per_mm=10.0, size_mm=(38.2, 38.2), origin=(-0.1, -0.1)):
    W, H = int(size_mm[0] * px_per_mm), int(size_mm[1] * px_per_mm)
    img = Image.new("L", (W, H), 0); d = ImageDraw.Draw(img)
    def P(x, y): return ((x - origin[0]) * px_per_mm, H - (y - origin[1]) * px_per_mm)
    txt = open(path, encoding="latin-1").read()
    ap = {}
    for m in re.finditer(r"%ADD(\d+)([CROP]),([^*]*)\*%", txt):
        ap[int(m.group(1))] = (m.group(2), [float(v) for v in re.split(r"X", m.group(3))])
    fmt = re.search(r"%FSLAX(\d)(\d)Y", txt); xi, xd = (int(fmt.group(1)), int(fmt.group(2))) if fmt else (4, 4)
    sc = 10.0 ** -xd
    x = y = 0.0; cur = None; interp = 1; polarity = 255; region = None; pts = []
    body = txt.replace("\r", "")
    for blk in re.split(r"\*", body):
        b = blk.strip().lstrip("%").strip()
        if not b or b.startswith("G04") or b.startswith(("AD", "AM", "FS", "MO", "TF", "TA", "TD", "AB")): continue
        if b.startswith("LP"): polarity = 255 if b[2] == "D" else 0; continue
        g = re.match(r"G0?([1-3])(?!\d)", b)
        if b.startswith("G36"): region = []; continue
        if b.startswith("G37"):
            if region and len(region) > 2: d.polygon([P(*q) for q in region], fill=polarity)
            region = None; continue
        if g and not re.match(r"G7", b):
            interp = int(g.group(1)); b = b[g.end():]
        elif b.startswith(("G70", "G71", "G74", "G75", "G90", "G91")): b = b[3:]
        m = re.match(r"D(\d+)$", b)
        if m and int(m.group(1)) >= 10: cur = int(m.group(1)); continue
        cm = {k: v for k, v in re.findall(r"([XYIJD])(-?\d+)", b)}
        if not cm: continue
        nx = int(cm["X"]) * sc if "X" in cm else x; ny = int(cm["Y"]) * sc if "Y" in cm else y
        op = int(cm["D"]) if "D" in cm else 1
        if op == 2:
            if region is not None and len(region) > 2: d.polygon([P(*q) for q in region], fill=polarity)   # contour ends
            x, y = nx, ny
            if region is not None: region = [(x, y)]
            continue
        if op == 3 and cur in ap:
            k, v = ap[cur]; cx, cy = P(nx, ny)
            if k == "C": r = v[0] / 2 * px_per_mm; d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=polarity)
            elif k == "R": w, h = v[0] * px_per_mm / 2, v[1] * px_per_mm / 2; d.rectangle([cx - w, cy - h, cx + w, cy + h], fill=polarity)
            elif k == "O":
                w, h = v[0] * px_per_mm / 2, v[1] * px_per_mm / 2; r = min(w, h)
                d.rounded_rectangle([cx - w, cy - h, cx + w, cy + h], radius=r, fill=polarity)
            elif k == "P":
                n = int(v[1]); rot = v[2] if len(v) > 2 else 0; R = v[0] / 2 * px_per_mm
                d.polygon([(cx + R * math.cos(math.radians(rot + 360 * i / n)), cy - R * math.sin(math.radians(rot + 360 * i / n))) for i in range(n)], fill=polarity)
            x, y = nx, ny; continue
        if op == 1:
            seg = [(x, y), (nx, ny)]
            if interp in (2, 3):
                i_, j_ = int(cm.get("I", 0)) * sc, int(cm.get("J", 0)) * sc
                cx_, cy_ = x + i_, y + j_; a0 = math.atan2(y - cy_, x - cx_); a1 = math.atan2(ny - cy_, nx - cx_)
                if interp == 2:   # clockwise
                    while a1 >= a0: a1 -= 2 * math.pi
                else:
                    while a1 <= a0: a1 += 2 * math.pi
                if abs(a1 - a0) < 1e-9: a1 = a0 + (2 * math.pi if interp == 3 else -2 * math.pi)
                r_ = math.hypot(x - cx_, y - cy_); n = max(6, int(abs(a1 - a0) * r_ * px_per_mm / 1.5))
                seg = [(cx_ + r_ * math.cos(a0 + (a1 - a0) * t / n), cy_ + r_ * math.sin(a0 + (a1 - a0) * t / n)) for t in range(n + 1)]
            if region is not None: region.extend(seg[1:])
            elif cur in ap and ap[cur][0] == "C":
                wpx = max(1, ap[cur][1][0] * px_per_mm); pp = [P(*q) for q in seg]
                d.line(pp, fill=polarity, width=int(round(wpx)), joint="curve")
                r = wpx / 2
                for q in (pp[0], pp[-1]): d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=polarity)
            x, y = nx, ny
    return np.array(img) > 127

if __name__ == "__main__":
    import sys
    a = raster(sys.argv[1], 20.0); Image.fromarray((a * 255).astype("uint8")).save(sys.argv[2]); print(a.shape, a.mean())
