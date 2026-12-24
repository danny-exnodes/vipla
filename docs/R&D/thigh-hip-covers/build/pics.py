"""Renders with the house renderer; everything goes to the scratch folder."""
from lib import *
import shutil
from scipy.spatial import cKDTree
sys.path.insert(0, str(RD / "hip-pelvis/build"))
OLD, HI = S / "hi_old", S / "hi_new"
COL = dict(thigh_spear=("gunmetal", "thigh", "thigh"), stand_plug=("gunmetal", "pelvis", "pelvis"))
def prep(src="new", dst=HI):
    if not dst.exists(): shutil.copytree(OLD, dst)
    doc = {p["name"]: p for p in json.loads((OLD / "manifest.json").read_text())["parts"]}
    for f in sorted((S / src).glob("*.stl")):
        n = f.stem; m = trimesh.load(f, process=False); v, t = np.unique(np.asarray(m.vertices, np.float32), axis=0, return_inverse=True); t = t.reshape(-1)[np.asarray(m.faces)].astype(np.int32)
        lab = np.zeros(len(t), np.int32)
        if n in COL:
            c, zone, link = COL[n]; doc[n] = {**doc.get(n, dict(name=n, kind="shell", ref="")), "colour": c, "zone": zone, "link": link, "paint": {n: [c, ""]}}
        else:
            o = np.load(OLD / f"{n}.npz"); a = trimesh.Trimesh(o["v"], o["t"], process=False); C = trimesh.Trimesh(v, t, process=False)
            d, i = cKDTree(np.c_[a.triangles_center, 2 * a.face_normals]).query(np.c_[C.triangles_center, 2 * C.face_normals]); lab = o["lab"][i].astype(np.int32); lab[d > 2.5] = 0
            if n == "rear_plate" and (S / "seat.npy").exists():
                q = np.load(S / "seat.npy"); kk = len(doc[n]["paint"]); doc[n] = {**doc[n], "paint": {**doc[n]["paint"], "rear_plate_seat": ["gunmetal", ""]}}
                P = C.triangles_center; d2, _ = cKDTree(q).query(P); lab[d2 < .15] = kk
        np.savez(dst / f"{n}.npz", v=v, t=t, lab=lab)
    (dst / "manifest.json").write_text(json.dumps(dict(parts=list(doc.values()))))
def setup(hi=HI):
    import pictures_hip as PH
    PH.TMP, PH.HI, PH.OFF = S, hi, ("stand_tube", "stand_plug"); PH.OUT = S / "render"
    PH.BODY = {**BODY, "thigh_spear": "thigh"}
    a, b = PH.place, PH.shoot
    if not hasattr(PH, "_raw"): PH._raw = (a, b)
    a, b = PH._raw
    PH.place = lambda *x, **k: {**a(*x, **k), "abdomen": []}
    def shoot(job, name, s):
        PH.HI = hi if "hi" not in job else job.pop("hi"); return b({**job, "cpu": 0}, name, s)
    PH.shoot = shoot
    return PH
BG = dict(floor=False, backdrop=(.035, .040, .047), ambient=.16)
