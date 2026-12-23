"""Tỉ lệ khung lộ theo tư thế (chạy trong Blender, đường dẫn tuyệt đối):

    blender -b --python exposure_bl.py -- --frame <frames/VPII> --armor <thư mục giáp> --out <kết quả.json>
        [--poses dung_yen|*|a,b] [--res 2.0] [--views 8] [--elev 15] [--map <tiền tố ảnh .npy>]

Mục tiêu của Danny (2026-12-21): giáp che phủ toàn bộ khung. Từ mỗi hướng nhìn (quanh thân, nâng `elev` độ) bắn lưới
tia song song cách nhau `res` mm vào robot đã đặt tư thế (khung + càng rời + bánh răng + giáp). Tia "lộ khung" khi vật
chạm đầu tiên là khung. Tỉ lệ khung lộ = tia lộ khung / tia chạm robot. Ghi theo tư thế, theo hướng và theo khâu khung bị
lộ. Biến đổi khâu như kin_check.py (kể cả khớp theo "follow")."""
import argparse, json, math, os, sys, time
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "frame"))
from kin_common import joint_matrix  # noqa: E402



def rmat(a, deg):
    a = np.asarray(a, float); a = a / np.linalg.norm(a); t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K


def world(J, ang):
    """Như render_assembly.world (không import được: tệp đó chạy main() khi nạp)."""
    by_child = {j["child"]: j for j in J}
    parent = {"pelvis": "base", **{j["child"]: j["parent"] for j in J}}
    order = ["base", "pelvis"]
    while len(order) < len(parent) + 1:
        for c, p in parent.items():
            if c not in order and p in order:
                order.append(c)
    T = {"base": np.eye(4), "pelvis": np.eye(4)}
    for g in order[2:]:
        j = by_child[g]
        T[g] = T[parent[g]] @ joint_matrix(j, ang)                   # quay, theo (follow) hoặc trượt (slide)
    return T


def load(path):
    bpy.ops.wm.stl_import(filepath=path)
    o = bpy.context.selected_objects[0]
    v = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v)
    f = np.array([p.vertices[:] for p in o.data.polygons], np.int64)
    bpy.data.objects.remove(o)
    return v.reshape(-1, 3), f


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", required=True); ap.add_argument("--armor", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--poses", default="dung_yen"); ap.add_argument("--poses-file", default="")
    ap.add_argument("--res", type=float, default=2.0); ap.add_argument("--views", type=int, default=8)
    ap.add_argument("--elev", type=float, default=15.0); ap.add_argument("--map", default="")
    ap.add_argument("--points", default="", help="ghi điểm khung lộ (x, y, z, chỉ số nhãn) của mỗi tư thế ra <tiền tố>_<tư thế>.npz")
    a = ap.parse_args(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    J = json.load(open(os.path.join(a.frame, "joints.json"), encoding="utf-8"))["joints"]
    joint_parent = {j["name"]: j["parent"] for j in J}
    poses = json.load(open(a.poses_file or os.path.join(a.frame, "poses.json"), encoding="utf-8"))
    amap = json.load(open(os.path.join(a.armor, "armor_map.json"), encoding="utf-8"))
    # (đường dẫn, khâu mang, nhãn): nhãn "K:<khâu>" là khung, còn lại là giáp
    items = [(os.path.join(a.frame, "links", f), f[:-4], "K:" + f[:-4]) for f in os.listdir(os.path.join(a.frame, "links"))]
    pdir = os.path.join(a.frame, "parts")
    for f in sorted(os.listdir(pdir)):
        owner = f.split("__")[0]
        owner = joint_parent.get(owner, owner)                    # bánh răng đặt tên theo khớp: thuộc khâu cha
        items.append((os.path.join(pdir, f), owner, "K:" + owner))
    items += [(os.path.join(a.armor, "assembly", f), link, "A:" + f) for f, link in amap.items()]
    meshes = []
    for path, link, lab in items:
        v, f = load(path)
        meshes.append((link, lab, v, f))
    labels = sorted({m[1] for m in meshes})
    face_lab = np.concatenate([np.full(len(m[3]), labels.index(m[1])) for m in meshes])
    is_frame = np.array([l.startswith("K:") for l in labels])
    names = list(poses) if a.poses == "*" else a.poses.split(",")
    res, t0 = [], time.time()
    for pn in names:
        T = world(J, poses.get(pn, {}))
        V, F, off = [], [], 0
        for link, lab, v, f in meshes:
            M = T.get(link, np.eye(4))
            V.append(v @ M[:3, :3].T + M[:3, 3]); F.append(f + off); off += len(v)
        V = np.vstack(V); F = np.vstack(F)
        bvh = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True)
        lo, hi = V.min(0), V.max(0); ctr = (lo + hi) / 2; R = np.linalg.norm(hi - lo) * 0.6
        per, link_hits, pts = [], {}, []
        hits_all = exp_all = 0
        for k in range(a.views):
            yaw = 2 * math.pi * k / a.views; el = math.radians(a.elev)
            d = -np.array([math.sin(yaw) * math.cos(el), -math.cos(yaw) * math.cos(el), math.sin(el)])
            u = np.cross(d, [0, 0, 1.0]); u /= np.linalg.norm(u); w = np.cross(u, d)
            g = np.arange(-R, R, a.res); n = len(g)
            img = np.full((n, n), 0, np.uint8) if a.map else None
            D = Vector(d.tolist()); hits = exp = 0
            for i, vv in enumerate(g):
                for j, uu in enumerate(g):
                    o = ctr - d * 2 * R + uu * u + vv * w
                    p, nrm, fi, dist = bvh.ray_cast(Vector(o.tolist()), D)
                    if p is None:
                        continue
                    hits += 1
                    li = face_lab[fi]
                    if is_frame[li]:
                        exp += 1; link_hits[labels[li]] = link_hits.get(labels[li], 0) + 1
                        if a.points:
                            pts.append((p.x, p.y, p.z, li))
                    if img is not None:
                        img[n - 1 - i, j] = 2 if is_frame[li] else 1
            per.append(dict(yaw_deg=round(math.degrees(yaw)), rays=hits, exposed_pct=round(exp / max(hits, 1) * 100, 2)))
            hits_all += hits; exp_all += exp
            if img is not None:
                np.save(f"{a.map}_{pn}_{int(math.degrees(yaw)):03d}.npy", img)
        if a.points:
            np.savez(f"{a.points}_{pn}.npz", pts=np.array(pts, np.float32).reshape(-1, 4), labels=np.array(labels))
        top = sorted(link_hits.items(), key=lambda x: -x[1])[:8]
        r = dict(pose=pn, exposed_pct=round(exp_all / max(hits_all, 1) * 100, 2), views=per,
                 top_links=[[l[2:], round(c / max(hits_all, 1) * 100, 2)] for l, c in top])
        res.append(r)
        print(f"{pn:28s} lộ khung {r['exposed_pct']:5.2f} %   {time.time() - t0:6.1f} s   {r['top_links'][:3]}", flush=True)
    worst = max(res, key=lambda r: r["exposed_pct"])
    rest = next((r for r in res if r["pose"] == "dung_yen"), res[0])
    out = dict(res_mm=a.res, elev_deg=a.elev, views=a.views, rest_pose=rest["pose"], rest_exposed_pct=rest["exposed_pct"],
               worst_pose=worst["pose"], worst_exposed_pct=worst["exposed_pct"],
               mean_exposed_pct=round(float(np.mean([r["exposed_pct"] for r in res])), 2), poses=res)
    json.dump(out, open(a.out, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("REST", out["rest_exposed_pct"], "WORST", out["worst_pose"], out["worst_exposed_pct"], "MEAN", out["mean_exposed_pct"])


main()
