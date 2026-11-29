# The KT-0603 STEP has the epoxy lens (0.27..0.65 mm) merged into the "term" mesh, so the simulator lit the plastic base instead.
# This splits that mesh: the connected component that rises highest becomes role 'lens'; electrodes stay 'term'. Idempotent.
import json, base64, numpy as np
M = json.load(open("tools/model.json")); leds = {l["d"] for l in json.load(open("leds.json"))}
dec = lambda s, dt: np.frombuffer(base64.b64decode(s), dt)
enc = lambda a: base64.b64encode(np.ascontiguousarray(a).tobytes()).decode()
if any(p["r"] == "lens" for p in M): raise SystemExit("already split")
out = []; n_ok = 0
for p in M:
    out.append(p)
    if p["n"] not in leds or p["r"] != "term": continue
    v = dec(p["p"], "<f4").reshape(-1, 3); t = dec(p["i"], "<u4").reshape(-1, 3)
    key = {}; vid = np.array([key.setdefault(tuple(np.round(x, 3)), len(key)) for x in v])
    par = list(range(len(key)))
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, c in vid[t]: par[f(a)] = f(b); par[f(b)] = f(c)
    comp = {}
    for k, tri in enumerate(t): comp.setdefault(f(vid[tri[0]]), []).append(k)
    best = max(comp.values(), key=lambda ks: np.abs(v[t[ks].ravel()][:, 2]).max())
    zz = v[t[best].ravel()][:, 2]
    if len(best) < 60 or np.abs(zz).max() < 0.5: continue
    rest = [k for ks in comp.values() if ks is not best for k in ks]
    def sub(ks, role):
        idx = np.unique(t[ks].ravel()); remap = {int(o): i for i, o in enumerate(idx)}
        vv = v[idx]; ii = np.array([[remap[int(x)] for x in tri] for tri in t[ks]], "<u4")
        return {"n": p["n"], "r": role, "bb": [float(x) for x in np.r_[vv.min(0), vv.max(0)]], "p": enc(vv.astype("<f4")), "i": enc(ii), "nt": len(ii)}
    out.pop(); out.append(sub(rest, "term") if rest else p); out.append(sub(best, "lens")); n_ok += 1
json.dump(out, open("tools/model.json", "w"), separators=(",", ":"))
print("split", n_ok, "of", len(leds), "LEDs")
