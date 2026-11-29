# FreeCAD -> flat binary meshes for the three.js viewer. Run: freecadcmd export_mesh.py
import FreeCAD as App, json, struct
d = App.openDocument("D:/AltiumProjects/CheapWatch R2/3D_Enclosure/CheapWatchR2_Enclosure.FCStd")
out = "D:/AltiumProjects/CheapWatch R2/3D_Enclosure/viewer/"
meta = {}; vb = bytearray(); ib = bytearray(); nv = 0; ni = 0
for o in d.Objects:
    dev = 0.2 if o.Name.startswith("PCBA") else 0.08
    v, f = o.Shape.tessellate(dev)
    if not f: continue
    meta[o.Name] = {"v0": nv, "vn": len(v), "i0": ni, "in": len(f) * 3}
    for p in v: vb += struct.pack("<3f", p.x, p.y, p.z)
    for t in f: ib += struct.pack("<3I", *t)
    nv += len(v); ni += len(f) * 3
open(out + "mesh_v.bin", "wb").write(vb); open(out + "mesh_i.bin", "wb").write(ib)
json.dump(meta, open(out + "mesh_meta.json", "w"))
print("EXPORTED", {k: m["in"] // 3 for k, m in meta.items()})
