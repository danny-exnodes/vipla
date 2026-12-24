"""Which parts changed against an older copy of this folder, by file content, and why -> ../out/changes.json.   "$VIPLA_PY" changes.py <older lower-body folder>
why: reason per new or changed part, from ../out/repairs.json, ../out/printable.json and COVERS; membrane_only: True = only a thin membrane inside was opened, taken away or thickened, nothing else"""
import datetime
import hashlib
import json
import pathlib
import sys

OUT, OLD = pathlib.Path(__file__).resolve().parent.parent / "out", pathlib.Path(sys.argv[1]) / "out"
sha = lambda d: {f.stem: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((d / "stl").glob("*.stl"))}
new, old = sha(OUT), sha(OLD)
names = lambda d: {p["name"] for p in json.loads((d / "manifest.json").read_text(encoding="utf-8"))["parts"]}
assert set(new) == names(OUT) and set(old) == names(OLD)
r = dict(compared_with=f"{OLD.parent.name} as of {datetime.datetime.fromtimestamp((OLD / 'manifest.json').stat().st_mtime):%d %b %Y %H:%M}", method="sha256 of the STL files", new=sorted(set(new) - set(old)), removed=sorted(set(old) - set(new)), changed=sorted(n for n in new if n in old and new[n] != old[n]), unchanged=sorted(n for n in new if new[n] == old.get(n)),
         replaced_by={k: v for k, v in dict(shin_shell=["shin_half_out", "shin_half_inn", "shin_front_plate", "shin_crest", "calf_spear"], ankle_core=["collar_half_out", "collar_half_inn"], ankle_column=["ankle_ring_inn", "ankle_ring_out"]).items() if k in old and k not in new})
COVERS = {                                                   # ../../thigh-hip-covers
    "thigh_spear": "new cover behind the joint of the two white thigh shells", "thigh_shell_outer": "pocket and peg hole for thigh_spear", "thigh_shell_inner": "pocket and two peg holes for thigh_spear",
    "rear_plate": "seat for the trapezoid plug, spring arm that hooks over the block of pelvis_frame", "stand_plug": "trapezoid cover"}
rep = {k: v for f in ("repairs", "printable") for k, v in json.loads((OUT / f"{f}.json").read_text(encoding="utf-8")).items()}
r["why"] = {n: dict(why=rep[n]["why"], membrane_only=rep[n]["membrane_only"], taken_off_mm3=rep[n]["taken_off_mm3"], added_mm3=rep[n]["added_mm3"], **({"paint_only": True} if rep[n].get("paint_only") else {})) if n in rep else dict(why=COVERS[n], membrane_only=False) for n in r["new"] + r["changed"]}      # a KeyError here = a part changed without a known reason
r["manifest_text_changed"] = [n for n, a, b in ((n, *({p["name"]: p["what"] for p in json.loads((d / "manifest.json").read_text(encoding="utf-8"))["parts"]}.get(n) for d in (OUT, OLD))) for n in sorted(new)) if b and a != b]
r["counts"] = {k: len(r[k]) for k in ("new", "removed", "changed", "unchanged")}
(OUT / "changes.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
print(r["counts"], r["new"], r["removed"], r["changed"])
