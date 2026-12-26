"""Kiểm độc lập các bàn đã có giá đỡ: cắt lớp bằng PrusaSlicer (tắt giá đỡ và đế của nó), rồi cho UVtools dò đảo, hốc đọng resin, hút chân không, chạm mép.

    "$VIPLA_PY" docs/vipla/tools/lower-body/check_supports.py [tên bàn ...]      → print/plates-supported/check.json; mã thoát 1 nếu có lỗi

supports.py tự tìm chỗ đỡ trên lưới 0,1 mm. Ở đây hai phần mềm khác, đọc lại tệp STL từ đĩa, lớp 0,05 mm, ô 0,042 mm. Chỉ dùng 6 lõi, ưu tiên thấp.
Không kiểm được: lực bóc lớp, độ cong vênh, thời gian phơi sáng. Những thứ đó phải in thử."""
import ctypes
import hashlib
import io
import functools
import json
import re
import subprocess
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import parts as P

P.low()
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from scipy.ndimage import label  # noqa: E402
from PIL import Image  # noqa: E402

import supports as S  # noqa: E402
from supports import solid  # noqa: E402

SLICER = P.ROOT / "env/tools/prusaslicer/PrusaSlicer-2.9.8/prusa-slicer-console.exe"
UV = P.ROOT / "env/tools/uvtools/UVtoolsCmd.exe"
TMP = S.CACHE / "sl1"
W, D, H = 211.68, 118.37, 220.0
PX = 0.042                                                           # cỡ ô
SPEC = dict(printer_technology="SLA", display_width=W, display_height=D, display_pixels_x=5040, display_pixels_y=2818, display_orientation="landscape", max_print_height=H, bed_shape=f"0x0,{W}x0,{W}x{D},0x{D}",
            layer_height=0.05, initial_layer_height=0.05, exposure_time=3, initial_exposure_time=30, faded_layers=5, supports_enable=0, pad_enable=0, support_object_elevation=0, hollowing_enable=0,
            elefant_foot_compensation=0, absolute_correction=0, gamma_correction=0, sla_archive_format="SL1", material_density=1.15)


def few_cores(mask=0x3F):
    """Tiến trình con thừa hưởng: PrusaSlicer và UVtools vốn chiếm mọi lõi."""
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    k.SetProcessAffinityMask(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.c_size_t(mask))


def slice_plate(stl):
    TMP.mkdir(parents=True, exist_ok=True)
    ini, out = TMP / f"{stl.stem}.ini", TMP / f"{stl.stem}.sl1"
    ini.write_text("\n".join(f"{k} = {v}" for k, v in SPEC.items()), encoding="utf-8")
    out.unlink(missing_ok=True)
    r = subprocess.run([str(SLICER), "--datadir", str(P.ROOT / "env/tools/prusaslicer-data"), "--load", str(ini), "--export-sla", "--dont-arrange", "--output", str(out), str(stl)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not out.exists():
        raise SystemExit(f"DỪNG: không cắt lớp được {stl.name}: {(r.stderr or r.stdout)[-400:]}")
    return out


def issues(sl1):
    r = subprocess.run([str(UV), "print-issues", str(sl1), "-i", "-r", "-s", "-t", "-p", "-e"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stdout + r.stderr


def read(text):
    """Dòng của UVtools: 'Island, 121, 74px², {X=1629,Y=2587,Width=10,Height=9}' → (loại, lớp đầu, lớp cuối, số ô, tâm x, y theo ô)."""
    o = []
    for kind, a, b, n, x, y, w, h in re.findall(r"^(\w+), (\d+)(?:-(\d+))?[^,]*, (\d+)px.*?\{X=(\d+),Y=(\d+),Width=(\d+),Height=(\d+)\}", text, re.M):
        o.append((kind, int(a), int(b or a), int(n), int(x) + int(w) / 2, int(y) + int(h) / 2))
    return o


class Layers:
    """Ảnh từng lớp trong tệp cắt lớp."""

    def __init__(s, sl1):
        s.z = zipfile.ZipFile(sl1)
        s.n = sorted(n for n in s.z.namelist() if n.endswith(".png") and "thumb" not in n)

    @functools.lru_cache(14)
    def at(s, k):
        return np.array(Image.open(io.BytesIO(s.z.read(s.n[k])))) > 127

    def joins(s, k, x, y):
        """Đảo ở lớp k có dính vào phần đứng trên lớp dưới trong vòng 10 lớp (0,5 mm) không; mm² lớn nhất lúc còn trôi (mầm nhỏ có thể lớn dần)."""
        r = 90                                                       # chỉ xét ô vuông ±3,8 mm quanh đảo
        j0, i0 = max(0, int(y) - r), max(0, int(x) - r)
        cut = lambda q: s.at(q)[j0:j0 + 2 * r, i0:i0 + 2 * r]
        T, _ = label(cut(k))                                         # chạm nhau ở góc ô không tính là dính, như UVtools
        J, I = np.nonzero(T)
        me = T == T[J, I][np.hypot(J + j0 - y, I + i0 - x).argmin()]
        if (cut(k - 1) & me).sum() * PX * PX > 0.05:                 # đứng trên một đầu chạm (đầu nhỏ nhất 0,07 mm²); UVtools chê ít ô đỡ nên vẫn gọi là đảo
            return True, 0.0
        base, most = cut(k - 1) & ~me, me.sum()
        for q in range(k + 1, min(k + 11, len(s.n))):
            T, _ = label(cut(q))
            ids = np.unique(T[me & (T > 0)])
            ids = ids[ids > 0]
            if not len(ids) or (np.isin(T, ids) & base).any():       # mầm tắt hẳn ở lớp sau thì cũng không còn gì trôi
                return True, most * PX * PX
            me = np.isin(T, ids)
            most = max(most, me.sum())
        return False, most * PX * PX


def flips(sl1, m):
    """Ảnh lớp có bị lật so với STL không: so khung bao của một lớp cắt qua đế."""
    with zipfile.ZipFile(sl1) as z:
        im = np.array(Image.open(io.BytesIO(z.read(sorted(n for n in z.namelist() if n.endswith(".png") and "thumb" not in n)[12])))) > 127
    J, I = np.nonzero(im)
    got = np.array([I.min(), I.max() + 1, J.min(), J.max() + 1]) * PX
    c = solid(m).slice(0.6 + 0.025).bounds()                         # lớp 12: z 0,60 đến 0,65
    want = {(fx, fy): np.array([W - c[2], W - c[0]] if fx else [c[0], c[2]]).tolist() + (np.array([D - c[3], D - c[1]] if fy else [c[1], c[3]]).tolist()) for fx in (0, 1) for fy in (0, 1)}
    k = min(want, key=lambda q: np.abs(got - want[q]).max())
    if np.abs(got - want[k]).max() > 0.2:
        raise SystemExit(f"DỪNG: không khớp được ảnh lớp với STL {got} {want}")
    return k


def one(name):
    """Cắt lớp và dò một bàn; ghi lỗi theo từng mảnh, toạ độ mm của bàn (z tính từ đáy đế)."""
    few_cores()
    stl = S.OUT / f"{name}-co-gia-do.stl"
    memo = TMP / f"{name}-{hashlib.sha256(stl.read_bytes() + Path(__file__).read_bytes() + str(S.STUCK).encode()).hexdigest()[:16]}.json"
    if memo.exists():                                                # bàn không đổi, bộ kiểm không đổi: dùng lại kết quả
        return name, json.loads(memo.read_text(encoding="utf-8"))
    m = trimesh.load(stl, process=False)
    m.merge_vertices()
    lo, hi = m.bounds
    sl1 = slice_plate(stl)
    text = issues(sl1)
    fx, fy = flips(sl1, m)
    L, Z = [], Layers(sl1)
    layers = int(re.search(r"numFast = (\d+)", zipfile.ZipFile(sl1).read("config.ini").decode())[1])
    if "Issues:" not in text:
        raise SystemExit(f"DỪNG: UVtools không chạy: {text[-300:]}")
    B = {j["ma"]: (j["tri"].reshape(-1, 3).min(0), j["tri"].reshape(-1, 3).max(0)) for j in S.jobs() if j["ban"] == name}
    for kind, a, b, n, x, y in sorted(read(text), key=lambda e: e[1]):       # theo lớp, để khỏi giải nén lại ảnh
        ok, most = Z.joins(a, x, y) if kind == "Island" else (False, 0.0)
        low = ok and most < S.STUCK
        x, y = (W - x * PX if fx else x * PX), (D - y * PX if fy else y * PX)
        who = min(B, key=lambda c: max(B[c][0][0] - x, x - B[c][1][0], B[c][0][1] - y, y - B[c][1][1]))
        L.append(dict(loai=kind, ma=who, lop=[a, b], z=round(a * 0.05, 2), x=round(x, 1), y=round(y, 1), mm2=round(n * PX * PX, 3), mm2_luc_troi=round(float(most), 3), tu_dinh=bool(low)))
    Z.z.close()
    sl1.unlink()
    r = dict(manh=len(B), cao_mm=round(float(hi[2]), 1), lop=layers, resin_cm3=round(abs(solid(m).volume()) / 1000, 1), trong_vung_in=bool((lo[:2] >= 0).all() and hi[0] <= W and hi[1] <= D and hi[2] <= H and abs(lo[2]) < 1e-3), loi=L)
    memo.write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    return name, r


def main():
    names = sys.argv[1:] or [f.stem.removesuffix("-co-gia-do") for f in sorted(S.OUT.glob("*-co-gia-do.stl"))]
    sys.path.insert(0, str(Path(__file__).parent))
    rep, bad = {}, []
    with ProcessPoolExecutor(2) as ex:
        for name, r in ex.map(one, names):
            rep[name] = r
            big = [e for e in r["loi"] if e["loai"] == "Island" and not e["tu_dinh"] or e["loai"] in ("TouchingBound", "PrintHeight", "EmptyLayer")]
            bad += [f"{name}: {e}" for e in big] + ([] if r["trong_vung_in"] else [f"{name}: ra ngoài vùng in"])
            cup = [e for e in r["loi"] if e["loai"] == "SuctionCup"]
            print(name, r["manh"], "mảnh", r["lop"], "lớp", r["resin_cm3"], "cm³ · đảo to:", [(e["ma"], e["z"], e["x"], e["y"], e["mm2"]) for e in big][:12], "· đảo nhỏ", sum(e["loai"] == "Island" and e["tu_dinh"] for e in r["loi"]), "· tự dính trong 0,5 mm", sum(e["tu_dinh"] for e in r["loi"]), "· hốc đọng", sum(e["loai"] == "ResinTrap" for e in r["loi"]), "· hút", [(e["ma"], e["lop"]) for e in cup if e["lop"][1] - e["lop"][0] > 40][:8], flush=True)
    if not sys.argv[1:]:
        (S.OUT / "check.json").write_text(json.dumps(dict(dat=not bad, loi=bad, dao_bo_qua_duoi_mm2=S.STUCK, ban=rep, khong_kiem=["lực bóc lớp", "cong vênh, độ co", "thời gian phơi sáng", "mọi thứ trên vật thật: chưa in gì"]), ensure_ascii=False, indent=1), encoding="utf-8")
    print("ĐẠT" if not bad else f"KHÔNG ĐẠT: {len(bad)} lỗi")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
