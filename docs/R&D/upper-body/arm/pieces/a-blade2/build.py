"""Cuff, post and blade of a-fore-blade; the blade in two parts that click together (split.py). "$VIPLA_PY" build.py, about a minute"""
import json, shutil
from split import *


def save(m, f):
    m = m.as_original().simplify(.0015); q = m.to_mesh(); trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], q.tri_verts, process=False).export(f); return solid(f)


def black(parts):
    """the paint of tools/inside.py for the new parts; that tool passes over a piece that is not finished"""
    import inside as I
    S = I.skin("arm"); old = trimesh.load(OLD / "a_blade.stl"); J = np.load(HERE / "joint.npy"); d = J[:3, 2]
    for p in parts:
        f = HERE / f"{p['name']}.stl"; t = I.raw(f); v = t["v"].astype(float); n, A = I.normals(v); hit = I.inner(v, *S)[0]
        c = v.mean(1); w = np.nonzero(hit & (np.abs((c - J[:3, 3]) @ d) < 4))[0]; hit[w] = np.min([np.abs(trimesh.proximity.signed_distance(old, v[w, i])) for i in range(3)], 0) > .35      # nothing black in the seam or on its bevel
        hit = I.specks(v, hit, A); t["a"] = hit.astype(int); f.write_bytes(f.read_bytes()[:84] + t.tobytes())
        p["paint"] = {p["name"]: [p["colour"], p["ref"]], p["name"] + "_inside": ["black", ""]}; print("  black inside", p["name"], round(I.normals(v)[1][hit].sum()), "of", round(I.normals(v)[1].sum()), "mm2")


if __name__ == "__main__":
    old = json.loads((OLD / "piece.json").read_text(encoding="utf-8"))
    for f in ("a_cuff.stl", "post.stl", "cuff_holes.stl", "pegs.json"): shutil.copyfile(OLD / f, HERE / f)                      # unchanged
    r = split(); low, tip = save(r["low"], HERE / "a_blade_low.stl"), save(r["tip"], HERE / "a_blade_tip.stl"); touch = round((low ^ tip).volume(), 3); k = r["info"]
    print(k, "low", round(low.volume()), "tip", round(tip.volume()), "touch", touch, len(low.decompose()), len(tip.decompose()))
    np.save(HERE / "joint.npy", r["J"]); cuff = next(p for p in old["parts"] if p["name"] == "a_cuff"); on_cuff, on_arm = old["steps"]; hook = on_arm["snap"][0]
    parts = [cuff, dict(name="a_blade_low", body="forearm", kind="shell", colour="white", what="resin; lower part of the blade, hollow, open at both ends; root, T slot and tongue in the cup as before; socket for the tip", ref="blade"),
             dict(name="a_blade_tip", body="forearm", kind="shell", colour="white", what="resin; upper part of the blade, hollow; spigot 11.5 mm long with a flat as key and a tongue that clicks into the lower part; can be replaced alone", ref="blade")]
    black(parts[1:])
    late = [*on_arm["after"], "a_elbow_ring_out", "a_elbow_hose"]
    steps = [on_cuff, dict(step="tip into the lower part of the blade until it clicks (bench)", parts=["a_blade_tip"], way_out_world=r["J"][:3, 2].round(6).tolist(), press_fit=[["a_blade_tip", "a_blade_low"]], after=late,
                           # 1.99 % = measured by check.py on the saved STL
                           snap=[dict(part="a_blade_tip", hook="tongue of the spigot", bend_mm=k["bend"], strain_percent=max(k["strain"], 1.99))]),
             dict(step=on_arm["step"], parts=["a_blade_low", "a_blade_tip"], path=on_arm["path"], after=late, snap=[dict(hook, part="a_blade_low")])]
    (HERE / "piece.json").write_text(json.dumps(dict(finished=False, parts=parts, frame_edits=old["frame_edits"], press_fits=[["a_blade_tip", "a_blade_low", touch]], steps=steps), indent=1), encoding="utf-8")
