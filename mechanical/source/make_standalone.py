# Builds ONE self-contained HTML (three.js + gzip/base64 meshes inline, no server, no network). Run with normal Python after export_mesh.py.
import gzip, base64, os, re
D = r"D:/AltiumProjects/CheapWatch R2/3D_Enclosure/"
rd = lambda p, m="r": open(p, m, **({} if m == "rb" else {"encoding": "utf-8"})).read()
b = lambda data: base64.b64encode(gzip.compress(data, 9)).decode()
t = rd(D + "viewer/template.html")
safe = lambda s: s.replace("</script", "<\\/script")
t = t.replace("<script>/*THREE*/</script>", "<script>" + safe(rd(D + "viewer/three.min.js")) + "</script>")
t = t.replace("<script>/*ORBIT*/</script>", "<script>" + safe(rd(D + "viewer/OrbitControls.js")) + "</script>")
t = t.replace("__STRAP__", rd(D + "viewer/strap_rig_min.json")).replace("__META__", b(rd(D + "viewer/mesh_meta.json", "rb"))).replace("__V__", b(rd(D + "viewer/mesh_v.bin", "rb"))).replace("__I__", b(rd(D + "viewer/mesh_i.bin", "rb")))
out = D + "CheapWatchR2_Enclosure_Viewer.html"
open(out, "w", encoding="utf-8").write(t)
open(D + "viewer/standalone.html", "w", encoding="utf-8").write(t)
print("written", out, round(os.path.getsize(out) / 1e6, 2), "MB")

# Artifact variant: no doctype/html/head/body wrapper (the platform adds it)
a = t
a = re.sub(r'^<!doctype html>\s*<html[^>]*><head><meta charset="utf-8"><meta name="viewport"[^>]*>', '', a)
a = a.replace('</head><body>', '').replace('</body></html>', '')
open(D + "viewer/artifact.html", "w", encoding="utf-8").write(a)
print("artifact", round(os.path.getsize(D + "viewer/artifact.html") / 1e6, 2), "MB", a[:120].replace(chr(10), ' '))
