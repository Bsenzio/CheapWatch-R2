"""Build the single-file CheapWatch R2 simulator.

Inputs  : src/simulator.src.html  (template with __LEDS__, __MESH__, /*__THREE__*/ placeholders)
          ../Cheap Watch R2 - Visor PCB.html  (LED coordinates D2..D92, PCB mm)
          ../3D_Enclosure/viewer/{three.min.js,OrbitControls.js,mesh_*.bin,mesh_meta.json}
Output  : CheapWatchR2_Simulator.html  (self-contained, works from file:// and GitHub Pages)
"""
import re, json, gzip, base64, math, pathlib
import numpy as np

here = pathlib.Path(__file__).parent
root = here.parent
view = root / "3D_Enclosure" / "viewer"
KEEP = ["Housing_bottom", "Cover_light_shield", "Cradle_plastic", "LIR2032_cell", "ERM_motor_0720",
        "PCB_envelope", "PCBA_top_parts", "PCBA_bottom_parts", "Clear_lens"]
CX = CY = 19.0                       # PCB centre (mm); mesh = PCB + (6, 6)

# ---------- LEDs from the PCB export ----------
html = (root / "Outputs_Iteration4" / "CheapWatchR2_PCB_Viewer.html").read_text(encoding="utf-8", errors="ignore")
led = {}
for m in re.finditer(r'\{"ref":"(D\d+)","x":([-\d.]+),"y":([-\d.]+),"rot":([-\d.]+),"side":"top","footprint":"CW_C2286"', html):
    led[m.group(1)] = (float(m.group(2)), float(m.group(3)), float(m.group(4)))
assert len(led) == 91, len(led)

def bearing(x, y):                   # clockwise from 12 o'clock (+y)
    return math.degrees(math.atan2(x - CX, y - CY)) % 360

ring, digits, status, degree = [], [[], [], []], [], None
for ref, (x, y, rot) in led.items():
    r = math.hypot(x - CX, y - CY)
    e = {"ref": ref, "x": x, "y": y, "rot": rot}
    if r > 15.5:
        e["bearing"] = bearing(x, y); ring.append(e)
    elif abs(y - 5.6) < 0.2:
        status.append(e)
    elif x > 24 and y > 14:
        degree = e
    else:
        digits[0 if x < 16.5 else 1 if x < 21.5 else 2].append(e)
ring.sort(key=lambda e: e["bearing"]); assert len(ring) == 64
status.sort(key=lambda e: e["x"]); assert len(status) == 5
SEG = "abcdefg"
segs = []
for d in digits:
    assert len(d) == 7, len(d)
    cx = sum(e["x"] for e in d) / 7; cy = sum(e["y"] for e in d) / 7
    out = {}
    for e in d:
        dx, dy = e["x"] - cx, e["y"] - cy
        if abs(dx) < 0.3:   s = "a" if dy > 2 else "d" if dy < -2 else "g"
        elif dx > 0:        s = "b" if dy > 0 else "c"
        else:               s = "f" if dy > 0 else "e"
        e["seg"] = s; out[s] = e
    assert sorted(out) == list(SEG), sorted(out)
    segs.append([out[s] for s in SEG])          # index 0..6 = a..g

# ---------- netlist (pad -> net) from the same PCB export ----------
def arr(key):
    i = html.find(key) + len(key); d = 0
    for j in range(i, len(html)):
        c = html[j]
        if c == '[': d += 1
        elif c == ']':
            d -= 1
            if d == 0: return json.loads(html[i:j + 1])
nets = arr('"nets":')
i0 = html.find('{"ref":"'); s0 = html.rfind('[', 0, i0); d = 0
for j in range(s0, len(html)):
    if html[j] == '[': d += 1
    elif html[j] == ']':
        d -= 1
        if d == 0: break
parts = json.loads(html[s0:j + 1]); refs = [p["ref"] for p in parts]
pins = {}
for p in arr('"pads":'):
    nn = p[-1]
    pins.setdefault(refs[p[9]], {})[p[10]] = nets[nn] if isinstance(nn, int) and 0 <= nn < len(nets) else None
for grp in (ring, status, [degree], *digits):
    for e in grp:
        pp = pins[e["ref"]]; e["row"] = int(pp["1"][2:]); e["col"] = int(pp["2"][2:])   # anode LRn / cathode LCn
NET = {"nets": nets,
       "parts": {p["ref"]: [p["part"], p["desc"][:40]] for p in parts if p["footprint"] != "CW_C2286"},
       "pins": {r: v for r, v in pins.items() if r not in led}}
leds = {"ring": ring, "segs": segs, "degree": degree, "status": status, "center": [CX, CY]}

# ---------- mesh subset ----------
meta = json.load(open(view / "mesh_meta.json"))
V = np.fromfile(view / "mesh_v.bin", dtype=np.float32).reshape(-1, 3)
I = np.fromfile(view / "mesh_i.bin", dtype=np.uint32)
vs, is_, nm, v0, i0 = [], [], {}, 0, 0
for n in KEEP:
    m = meta[n]
    vs.append(V[m["v0"]:m["v0"] + m["vn"]]); is_.append(I[m["i0"]:m["i0"] + m["in"]])
    nm[n] = {"v0": v0, "vn": m["vn"], "i0": i0, "in": m["in"]}
    v0 += m["vn"]; i0 += m["in"]
gz = lambda b: base64.b64encode(gzip.compress(b, 9)).decode()
mesh = {"meta": gz(json.dumps(nm).encode()),
        "v": gz(np.concatenate(vs).astype(np.float32).tobytes()),
        "i": gz(np.concatenate(is_).astype(np.uint32).tobytes())}

# ---------- antenna from the Gerbers ----------
import sys; sys.path.insert(0, str(here))
import antenna_analysis as AA
gdir = root / "Outputs_Iteration4" / "Gerber" / "Gerber"
ANT = AA.analyse(str(gdir)); ANT.pop("rects", None)
print("openEMS rects:", AA.export_openems(str(gdir), str(here / "openems")))

# ---------- assemble ----------
src = (here / "src" / "simulator.src.html").read_text(encoding="utf-8")
three = (view / "three.min.js").read_text(encoding="utf-8") + "\n" + (view / "OrbitControls.js").read_text(encoding="utf-8")
out = (src.replace("/*__THREE__*/", three.replace("</script", "<\\/script"))
          .replace("__LEDS__", json.dumps(leds)).replace("__MESH__", json.dumps(mesh))
          .replace("__NET__", json.dumps(NET, ensure_ascii=True))
          .replace("__ANT__", json.dumps(ANT)))
(here / "CheapWatchR2_Simulator.html").write_text(out, encoding="utf-8")
print("ring", len(ring), "segs", [[e["ref"] + e["seg"] for e in d] for d in segs], "deg", degree["ref"],
      "status", [e["ref"] for e in status], "size MB", round(len(out) / 1e6, 2))
