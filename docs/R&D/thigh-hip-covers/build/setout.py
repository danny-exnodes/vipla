"""Full part set with the proposal: scratch/set/stl + manifest.json, painted areas carried over."""
from lib import *
import shutil
from scipy.spatial import cKDTree
REC = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]); D = S / "set/stl"
shutil.rmtree(S / "set", ignore_errors=True); shutil.copytree(S / "stl", D); doc = json.loads((D / "manifest.json").read_text(encoding="utf-8")); P = {p["name"]: p for p in doc["parts"]}
WHAT = dict(thigh_spear="tough resin; three split pegs from behind: one into each white thigh shell, one through the joint into the tongue of the inner shell",
            stand_plug="resin; closes the stand socket when the robot is off the stand; square skirt in the socket, spring tongue of pelvis_frame clicks into it (unchanged); trapezoid cover in a seat of rear_plate")
for f in sorted((S / "new").glob("*.stl")):
    n = f.stem; m = trimesh.load(f, process=False); a = np.zeros(len(m.faces), REC); a["v"] = m.triangles; a["n"] = m.face_normals
    if n == "thigh_spear": P[n] = dict(file=f"{n}.stl", name=n, zone="thigh", link="thigh", ref="", bodies=1, kind="shell", module="leg", side="left, mirror x -> -x for the right", copies=2); doc["parts"].append(P[n])
    if n in WHAT: P[n].update(colour="gunmetal", what=WHAT[n], paint={n: ["gunmetal", ""]})
    else:
        o = np.fromfile(S / f"stl/{n}.stl", REC, offset=84); q = trimesh.load(S / f"stl/{n}.stl", process=False); d, i = cKDTree(np.c_[q.triangles_center, 2 * q.face_normals]).query(np.c_[m.triangles_center, 2 * m.face_normals]); a["a"] = np.where(d < 2.5, o["a"][i], 0)
        if n == "rear_plate":
            P[n]["paint"]["rear_plate_seat"] = ["gunmetal", ""]; d, _ = cKDTree(np.load(S / "seat.npy")).query(m.triangles_center); a["a"][d < .15] = len(P[n]["paint"]) - 1
    P[n].update(volume_mm3=round(float(man(m).volume()), 1), triangles=len(m.faces), watertight=bool(trimesh.Trimesh(m.vertices, m.faces, process=True).is_watertight)); (D / f"{n}.stl").write_bytes(b"\0" * 80 + np.uint32(len(a)).tobytes() + a.tobytes()); print(n, P[n]["volume_mm3"], P[n]["triangles"], P[n]["watertight"], np.bincount(a["a"]))
(D / "manifest.json").write_text(json.dumps(doc, indent=1), encoding="utf-8")
