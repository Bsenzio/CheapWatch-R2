# Genera leds.json a partir del CPL de Iteracion 4 + netlist consultado en Altium (LRn/LCn)
import csv, math, json, re
cpl = {}
for r in list(csv.reader(open("../BOM_JLCPCB/CheapWatchR2_CPL_JLCPCB.csv", encoding="utf-8-sig")))[1:]:
    if re.fullmatch(r"D\d+", r[0]):
        cpl[r[0]] = (float(r[1][:-2]), float(r[2][:-2]), r[3], float(r[4]))
CX = CY = 25.0
seg = {  # designador -> (digito, segmento)
 **{d:(0,s) for d,s in zip(["D11","D12","D21","D22","D31","D32","D41"],"abcdefg")},
 **{d:(1,s) for d,s in zip(["D42","D51","D52","D61","D62","D71","D72"],"abcdefg")},
 **{d:(2,s) for d,s in zip(["D81","D82","D83","D84","D85","D86","D87"],"abcdefg")},
}
leds = []
for n in range(3, 94):
    d = f"D{n}"; x, y, layer, rot = cpl[d]
    # fila/columna segun nets LRn (pad1) y LCn (pad2) leidas en el PcbDoc
    if 83 <= n <= 92: row, col = 8, n - 83
    elif n == 93: row, col = 9, 0
    elif n % 10 in (1, 2): row, col = (n - 11) // 10, (8 if n % 10 == 1 else 9)
    else: row, col = (n - 3) // 10, (n - 3) % 10
    e = dict(d=d, x=x, y=y, rot=rot, row=row, col=col)
    if d in seg: e.update(kind="seg", digit=seg[d][0], seg=seg[d][1])
    elif d == "D88": e.update(kind="deg")
    elif 89 <= n <= 93: e.update(kind="ind", ind=n-89)
    else:
        e.update(kind="ring", ang=round(math.degrees(math.atan2(x-CX, y-CY)) % 360, 3))
    leds.append(e)
ring = sorted([l for l in leds if l["kind"]=="ring"], key=lambda l:l["ang"])
for i,l in enumerate(ring): l["idx"]=i
assert len(ring)==64 and len([l for l in leds if l["kind"]=="seg"])==21
# comprobaciones contra las listas de Altium
LR9 = [l["d"] for l in leds if l["row"]==9]; assert LR9==["D93"]
json.dump(leds, open("leds.json","w"), separators=(",",":"))
print(len(leds), "leds; anillo 0 =", ring[0]["d"], "; paso medio", round(360/64,3))
print([ (l["d"],l["ang"]) for l in ring[:4]])
