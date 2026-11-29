# Run with FreeCADCmd:  FreeCADCmd.exe -c "exec(open('step_to_mesh.py').read())"
# STEP (Altium export) -> compact JSON mesh (one body mesh + one terminals mesh per designator).
import FreeCAD, Import, re, json, base64, array, time, sys
STEP = r"D:\AltiumProjects\CheapWatch R2\Outputs_Iteration4\3D\CheapWatchR2.step"
OUT  = r"D:\AltiumProjects\CheapWatch R2\Outputs_Iteration4\Simulator\tools\model.json"
t0 = time.time()
doc = FreeCAD.newDocument("d")
Import.insert(STEP, "d")
print("loaded", round(time.time()-t0), "s", flush=True)

def feats(o):
    if o.TypeId == "Part::Feature": yield o
    for c in getattr(o, "Group", []):
        yield from feats(c)

def tess(shape, tol):
    v, f = shape.tessellate(tol)
    return [(p.x, p.y, p.z) for p in v], f

roots = [o for o in doc.Objects if o.getParentGeoFeatureGroup() is None and o.TypeId in ("App::Part", "Part::Feature")]
units = []   # (name, [features])
for r in roots:
    if r.TypeId == "Part::Feature":
        units.append(("Board", [r]))
    else:
        kids = [c for c in r.Group if c.TypeId == "App::Part"]
        loose = [c for c in r.Group if c.TypeId == "Part::Feature"]
        if loose: units.append(("Board", loose))
        for k in kids: units.append((k.Label, list(feats(k))))
print("units", len(units), flush=True)
parts = []
for name, fl in units:
    if not fl: continue
    fl.sort(key=lambda o: -o.Shape.Volume if o.Shape.Volume else 0)
    groups = {"body": [], "term": []}
    for k, o in enumerate(fl):
        s = o.Shape
        tol = (0.04 if s.BoundBox.DiagonalLength < 6 else 0.1) if k == 0 else 0.25
        groups["body" if (k == 0 or name == "Board") else "term"].append(tess(s, tol))
    for role, lst in groups.items():
        if not lst: continue
        pos = array.array("f"); idx = array.array("I"); base = 0
        for v, f in lst:
            for p in v: pos.extend(p)
            for tri in f: idx.extend((tri[0]+base, tri[1]+base, tri[2]+base))
            base += len(v)
        bb = [min(pos[i::3]) for i in range(3)] + [max(pos[i::3]) for i in range(3)]
        parts.append(dict(n=name, r=role, bb=[round(x,3) for x in bb],
                          p=base64.b64encode(pos.tobytes()).decode(),
                          i=base64.b64encode(idx.tobytes()).decode(), nt=len(idx)//3))
print("parts", len(parts), "tris", sum(p["nt"] for p in parts), round(time.time()-t0), "s", flush=True)
json.dump(parts, open(OUT, "w"), separators=(",", ":"))
print("written", OUT, flush=True)
