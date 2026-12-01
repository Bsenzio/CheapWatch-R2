"""Plated through-hole list for the openEMS model: Excellon (METRIC, LZ, 2:5) -> openems/vias.json [[x_pcb, y_pcb, dia], ...] (PCB mm).
Drill coordinates equal the gerber coordinates, and gerber = PCB + 6 mm (checked: 100 % of 0.3 mm vias land on top/bottom pads)."""
import re, json, os
GD = r"D:\AltiumProjects\CheapWatch R2\Outputs_Iteration4\Gerber\NC Drill\CheapWatch R2-RoundHoles.TXT"
HERE = os.path.dirname(os.path.abspath(__file__))
tools, tplated, cur, plated, pts, x, y = {}, {}, None, True, [], None, None
def val(s):
    neg = s.startswith("-"); s = s.lstrip("-").ljust(7, "0"); return (-1 if neg else 1) * int(s) / 1e5
for ln in open(GD, encoding="latin-1").read().splitlines():
    m = re.match(r"T(\d+)F.*C([\d.]+)", ln)
    if m: tools[int(m.group(1))] = float(m.group(2)); tplated[int(m.group(1))] = plated; continue   # plating applies to the tools declared after the ;TYPE line
    if ln.startswith(";TYPE=NON"): plated = False
    if ln.startswith(";TYPE=PLATED"): plated = True
    m = re.match(r"^T(\d+)$", ln)
    if m: cur = int(m.group(1)); continue
    if cur is None or not ln.startswith(("X", "Y")): continue
    mx, my = re.search(r"X(-?\d+)", ln), re.search(r"Y(-?\d+)", ln)
    if mx: x = val(mx.group(1))
    if my: y = val(my.group(1))
    if tplated[cur]: pts.append([round(x - 6, 3), round(y - 6, 3), round(tools[cur], 3)])
json.dump(pts, open(os.path.join(HERE, "openems", "vias.json"), "w"))
print(len(pts), "plated round holes written; diameters:", {d: sum(1 for p in pts if p[2] == d) for d in sorted(set(p[2] for p in pts))})
