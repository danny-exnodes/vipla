"""Bước 0: tạo ../parts.json từ manifest của robot hiện tại, để các bước sau không đọc số cũ."""
import os, json, trimesh
H = os.path.dirname(os.path.abspath(__file__)); W = os.path.abspath(os.path.join(H, "../../upper-body/whole/out")); L = []
for p in json.load(open(os.path.join(W, "manifest.json"), encoding="utf8"))["parts"]:
    m = trimesh.load(os.path.join(W, "stl", p["file"])); e = m.bounds[1]-m.bounds[0]
    L.append(dict(name=p["name"], copies=p["copies"], module=p["module"], kind=p["kind"], colour=p["colour"], what=p["what"], size=[round(float(x), 1) for x in e], volume_mm3=round(float(m.volume), 1), area_mm2=round(float(m.area), 1)))
json.dump(L, open(os.path.join(H, "../parts.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1); print(len(L), sum(p["copies"] for p in L))
