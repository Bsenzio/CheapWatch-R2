# Packs the enclosure meshes (3D_Enclosure/viewer/mesh_*.bin, exported from the FreeCAD enclosure model) into tools/enclosure.json.
# PCB-side parts are NOT included: the simulator uses its own per-designator PCB model (tools/model.json) so each LED can light up.
import json, base64, numpy as np, shutil
SRC = "../../3D_Enclosure/viewer/"
meta = json.load(open(SRC + "mesh_meta.json"))
V = np.fromfile(SRC + "mesh_v.bin", "<f4").reshape(-1, 3)
I = np.fromfile(SRC + "mesh_i.bin", "<u4")
SKIP = {"Clear_lens", "PCBA_top_parts", "PCBA_bottom_parts", "PCB_envelope", "J1_J2_header_reference_DNP"}
out = []
for n, m in meta.items():
    if n in SKIP: continue
    v = np.ascontiguousarray(V[m["v0"]:m["v0"] + m["vn"]], "<f4"); i = np.ascontiguousarray(I[m["i0"]:m["i0"] + m["in"]], "<u4")
    out.append({"n": n, "p": base64.b64encode(v.tobytes()).decode(), "i": base64.b64encode(i.tobytes()).decode(), "nt": len(i) // 3})
json.dump(out, open("tools/enclosure.json", "w"), separators=(",", ":"))
shutil.copy(SRC + "strap_rig_min.json", "tools/strap_rig.json")
print([(o["n"], o["nt"]) for o in out])
