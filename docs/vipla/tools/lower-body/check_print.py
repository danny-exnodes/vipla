"""Kiểm bộ in đã ghi ra đĩa, đọc lại từ đầu và so với mẫu gốc: đủ mảnh, kín, đúng thể tích, đúng bên, nằm trong bàn in.

    "$VIPLA_PY" docs/vipla/tools/lower-body/check_print.py      → docs/vipla/armors/Tusker/<bộ>/print/check.json; mã thoát 1 nếu có lỗi"""
import csv
import json
import sys

import parts as P

P.low()
import manifold3d as m3  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from scipy.spatial import cKDTree  # noqa: E402

OUT, EDGE, GAP = P.OUT / "print", 2.0, 5.0
# chênh lệch đã biết của mẫu gốc: phần mềm cắt lớp tự sửa được cạnh thừa; hốc kín ghi ở parts.CARE
EXTRA_EDGES, HOLLOW = ({"t_spine_upper", "t_arch_lip", "a_hand", "a_cap_lid"}, {"t_chest_core"}) if P.WHOLE else (set(), set())
bad = []


def fail(ok, text):
    if not ok:
        bad.append(text)
    return ok


def solid(path):
    m = trimesh.load(path)
    m.merge_vertices()
    return m


def rows(name):
    with open(OUT / name, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def plate(stl, codes, source, W, D, H, elev):
    """Cắt bàn thành từng mảnh theo số tam giác; mỗi mảnh phải là bản chỉ xoay và dời (không lật gương) của tệp nguồn."""
    tri = trimesh.load(stl, process=False).triangles
    k, boxes, worst = 0, [], 0.0
    for c in codes:
        s = source(c)
        t = tri[k:k + len(s)]
        k += len(s)
        if not fail(len(t) == len(s), f"{stl.name}: thiếu tam giác của {c}"):
            break
        M, _, _ = trimesh.registration.procrustes(s.reshape(-1, 3), t.reshape(-1, 3), reflection=False, scale=False)
        e = float(np.abs(trimesh.transform_points(s.reshape(-1, 3), M) - t.reshape(-1, 3)).max())
        worst = max(worst, e)
        fail(e < 2e-3, f"{stl.name}: {c} khác tệp nguồn {e:.3f} mm")
        boxes.append(np.array([t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0)]))
    fail(k == len(tri), f"{stl.name}: thừa {len(tri) - k} tam giác")
    b = np.array(boxes)
    lo, hi = b[:, 0].min(0), b[:, 1].max(0)
    fail(lo[0] >= EDGE - 1e-3 and lo[1] >= EDGE - 1e-3 and hi[0] <= W - EDGE + 1e-3 and hi[1] <= D - EDGE + 1e-3 and hi[2] + elev <= H and abs(lo[2]) < 1e-3, f"{stl.name}: ra ngoài vùng in {lo.round(1)} {hi.round(1)}")
    gap = min((max(b[i, 0, 0] - b[j, 1, 0], b[j, 0, 0] - b[i, 1, 0], b[i, 0, 1] - b[j, 1, 1], b[j, 0, 1] - b[i, 1, 1]) for i in range(len(b)) for j in range(i)), default=GAP)
    fail(gap >= GAP - 1e-3, f"{stl.name}: hai mảnh chỉ cách {gap:.2f} mm")
    return dict(ban=stl.stem, manh=len(codes), chiem_mm=[round(float(x), 1) for x in hi - lo], khe_nho_nhat_mm=round(float(gap), 2), lech_lon_nhat_mm=round(worst, 5))


def main():
    C, info = P.codes(), json.loads((OUT / "plates.json").read_text(encoding="utf-8"))
    ini = P.load("resin_plates", P.ROOT / "docs/vipla/tools/resin/resin_plates.py").read_ini(P.ROOT / "docs/vipla/tools/resin/printers" / info["may_in"])
    size = [float(ini[k]) for k in ("display_width", "display_height", "max_print_height", "support_object_elevation")]
    fail(not P.banned(), f"còn vít hoặc keo: {P.banned()}")
    # 1. từng tệp STL so với mẫu gốc
    want = {f"{c}_{n}_{s}.stl": (n, s, c) for n in P.PRINT for s, c in C[n].items()}
    have = {f.name for f in (OUT / "stl").glob("*.stl")}
    fail(have == set(want), f"tệp thiếu {sorted(set(want) - have)[:5]}, thừa {sorted(have - set(want))[:5]}")
    dv, dp, file = 0.0, 0.0, {}
    for f, (n, s, c) in want.items():
        if f not in have:
            continue
        q, src = solid(OUT / "stl" / f), solid(P.LB / f"stl/{n}.stl")
        file[c] = OUT / "stl" / f
        g = m3.Manifold(m3.Mesh(np.asarray(q.vertices, np.float32), np.asarray(q.faces, np.uint32)))
        fail(q.is_watertight and q.is_winding_consistent if n not in EXTRA_EDGES else not g.is_empty() and abs(g.volume() - q.volume) < 1e-3 * q.volume, f"{f}: không kín hoặc sai pháp tuyến")
        fail(q.volume > 0 and (len(g.decompose()) == 1 if n in HOLLOW | EXTRA_EDGES else q.body_count == 1), f"{f}: nhiều khối rời")
        dv = max(dv, abs(q.volume - src.volume) / src.volume)
        fail(abs(q.volume - src.volume) <= 1e-5 * src.volume, f"{f}: thể tích {q.volume:.3f}, gốc {src.volume:.3f}")
        v = src.vertices * ([-1, 1, 1] if s == "R" else [1, 1, 1])
        d = max(cKDTree(v).query(q.vertices)[0].max(), cKDTree(q.vertices).query(v)[0].max())
        dp = max(dp, float(d))
        fail(d < 1e-3, f"{f}: lệch vị trí lắp {d:.3f} mm")
    # 2. từng bàn
    tri = lambda c: trimesh.load(file[c], process=False).triangles
    plates = [plate(OUT / f"plates/{i['ban']}.stl", i["manh"], tri, *size) for i in info["ban"]]
    TR = rows("test-pieces/test-pieces.csv")
    T = {r["ma"]: OUT / f"test-pieces/stl/{r['ma']}_{r['tep']}.stl" for r in TR}
    fail(set(T.values()) == set((OUT / "test-pieces/stl").glob("*.stl")), "mảnh in thử thiếu hoặc thừa tệp")
    fail(sorted(c for i in info["in_truoc"] for c in i["manh"]) == sorted(T), "bảng và bàn in thử khác nhau")
    for r in TR:                                                     # mảnh thử phải là một phần của khối đang dùng: mọi đỉnh nằm trong hoặc sát mặt khối
        q = solid(T[r["ma"]])
        fail(q.is_watertight and q.body_count == 1, f"mảnh thử {r['tep']} không kín")
        if r["khoi"]:
            src = P.mesh(r["khoi"])
            fail(q.volume <= src.volume * 1.0001, f"mảnh thử {r['tep']} to hơn khối thật")
    test = [plate(OUT / f"test-pieces/{i['ban']}.stl", i["manh"], lambda c: trimesh.load(T[c], process=False).triangles, *size) for i in info["in_truoc"]]
    hold = {c for n in P.HOLD for c in C[n].values()}
    for i in info["ban"]:
        fail(all((c in hold) == ("servo" in i["ban"]) for c in i["manh"]), f"{i['ban']}: mảnh chờ đo servo nằm sai bàn")
    fail(all(r["trang_thai"].startswith("CHƯA IN") == (r["ma"] in hold) for r in rows("print-list.csv")), "danh sách in ghi sai mảnh chờ đo servo")
    # 3. đếm
    on = [c for i in info["ban"] for c in i["manh"]]
    fail(len(on) == len(set(on)) and set(on) == {c for _, _, c in want.values()}, "có mảnh thiếu hoặc nằm hai lần trên bàn")
    fail(sorted(r["ma"] for r in rows("print-list.csv")) == sorted(on), "danh sách in khác các bàn")
    white = {c for n in P.PRINT for c in C[n].values() if P.RESIN(n) == "trắng"}
    fail(all((c in white) == (i["nhua"] == "trắng") for i in info["ban"] for c in i["manh"]), "có mảnh nằm sai màu nhựa")
    buy = rows("buy-list.csv")
    bought = sum(int(r["so_luong_robot"]) for r in buy)
    fail(sorted(n for r in buy for n in r["khoi"].split()) == sorted(P.BUY) and sorted(c for r in buy for c in r["ma"].split()) == sorted(c for n in P.BUY for c in C[n].values()), "danh sách mua thiếu hoặc trùng khối")
    total = sum(p["copies"] for p in P.MAN.values())
    fail(len(on) + bought == total, f"in {len(on)} + mua {bought} khác manifest {total}")
    every = [(s, int("".join(filter(str.isdigit, c))), c) for q in C.values() for s, c in q.items()]
    fail(len({c for *_, c in every}) == len(every) and all(k % 2 == (s == "R") for s, k, _ in every if s != "M"), "mã trùng hoặc sai chẵn lẻ")
    rep = dict(dat=not bad, loi=bad, loai_khoi=len(P.MAN), manifest=total, manh_in=len(on), mon_mua=bought, lech_the_tich_lon_nhat=float(f"{dv:.1e}"), lech_vi_tri_lon_nhat_mm=float(f"{dp:.1e}"), ban_in_thu=test, ban=plates,
               khong_kiem=["giá đỡ và cắt lớp", "độ co và dung sai của nhựa", "mọi thứ trên vật thật: chưa in gì"])
    (OUT / "check.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    print("ĐẠT" if not bad else "KHÔNG ĐẠT", {k: rep[k] for k in ("loai_khoi", "manifest", "manh_in", "mon_mua", "lech_the_tich_lon_nhat", "lech_vi_tri_lon_nhat_mm")})
    for p in test + plates:
        print(p)
    print(*bad, sep="\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
