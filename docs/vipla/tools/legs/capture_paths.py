"""Lấy đường lắp THẬT của từng bước (ma trận theo thời gian) từ build_order.py của researcher, để diễn hoạt lắp ráp trong Blender.

    "$VIPLA_PY" docs/vipla/tools/legs/capture_paths.py      → docs/vipla/armors/Tusker/legs4/assembly-path.json

Không sửa gì trong docs/R&D: nạp mã nguồn vào bộ nhớ, thay ba hàm kiểm va chạm (go, stage, bent) bằng hàm ghi đường đi, dừng trước phần tháo servo."""
import json
import pathlib
import re
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[4]
SRC = ROOT / "docs/R&D/leg-sliding/build"
OUT = ROOT / "docs/vipla/armors/Tusker/legs4/assembly-path.json"
sys.path[:0] = [str(SRC), str(SRC.parent / "motion")]
sys.dont_write_bytecode = True
REC = []
DONE = {o["step"]: o for o in json.loads((SRC / "out/build-order.json").read_text(encoding="utf-8"))["order"]}
mat = lambda M: np.round(np.asarray(M, float)[:3], 5).tolist()


def T(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


def rec(group, what, seq, knee=0, bench=False):
    REC.append(dict(group=group, step=what, knee=knee, bench=bench, parts=list(seq[0]), path=[{n: mat(M) for n, M in s.items()} for s in seq]))


def go(group, what, parts, F, d, fixed=None, far=None, step=0.4):
    d = F[:3, :3] @ np.asarray(d, float) if F is not None else np.asarray(d, float)
    d = d / np.linalg.norm(d)
    parts = ["ankle_rod_upper" if p == "bare" else p for p in parts]
    L = {"snap": 6, "screw": 26}.get(next((k for k in ("snap", "screw") if k in what), ""), 60)
    if "whole lower leg" in what:
        L = 70
    rec(group, what, [{p: T(d * s) for p in parts} for s in (L, 0)], bench=fixed is not None and "(bench)" in what)
    if "slid 12 mm down" in what:                              # tấm trước đang hạ 12 mm trong lúc lắp carbon trước
        lo = T(-12.0 * g["K"][:3, 2])
        low = {n: lo for n in ("front_plate", "slide_rod_1", "slide_rod_2")}
        c = REC.pop()
        rec(group, "front plate down on its rods", [{n: T(np.zeros(3)) for n in low}, low])
        for s in c["path"]:
            s.update({n: mat(lo) for n in low})
        c["parts"] = list(c["path"][0])
        c["new"] = parts
        REC.append(c)
    if fixed is None:
        g["have"].extend(p for p in parts if p not in g["have"])
    g["STEPS"].append(dict(step=what, parts=parts))


def stage(group, what, states, fixed, allowed=(), note=None):
    k = max(1, len(states) // 60)
    S = states[::k] + ([states[-1]] if (len(states) - 1) % k else [])
    rec(group, what, S)


def bent(group, what, part, knee, start, lift=0.0):
    o = next(v for k, v in DONE.items() if part in v["parts"] and len(v["parts"]) == 1)
    u, X = np.array(o["way_out_world"]), g["K"][:3, :3]
    w = [X @ [np.sign(start) * min(s, abs(start)), 0, lift * np.clip((s - 12) / 2, 0, 1)] + max(0, s - abs(start)) * u for s in np.arange(56, -0.01, -1)]
    rec(group, what, [{part: T(v)} for v in w], knee=knee)       # dời theo hệ thế giới khi chân đang gập `knee`
    g["have"].append(part)


class Replay:
    """Thay IN.replay: ghi khung + thanh đẩy đi từ trên xuống vào vỏ ống chân."""
    def __init__(s, IN, F):
        s.IN, s.F = IN, F

    def __getattr__(s, n):
        return getattr(s.IN, n)

    def replay(s, G, way, sub=4):
        I = np.linalg.inv(s.F)
        seq = [{n: s.F @ s.IN.pose(np.array(q[1:]), q[0]) @ I for n in s.IN.FRAME} for q in way[::-1]]
        rec("S shin", "finished shin frame with hanging rods into the one-piece shin shell from the top", seq)
        return (0.0, "", "", 0.0), (0.0, "", "", 0.0)


src = (SRC / "build_order.py").read_text(encoding="utf-8")
src = src[:src.index("placed = set(have)")]
for f in ("go", "stage", "bent"):
    src = re.sub(rf"^def {f}\(.*?(?=^\S)", "", src, flags=re.S | re.M)
src = src.replace('print("ok  "', '(lambda *a, **k: None)("ok  "')
src = src.replace("LIMIT = 0.05\n", "LIMIT = 0.05\nIN = Replay(IN, F_leg)\n", 1)
g = dict(__file__=str(SRC / "build_order.py"), __name__="capture", go=go, stage=stage, bent=bent, Replay=Replay)
exec(compile(src, "build_order.py", "exec"), g)

want = [o["step"] for o in json.loads((SRC / "out/build-order.json").read_text(encoding="utf-8"))["order"]]
have = {p for r in REC for p in r["parts"]} | {"thigh_bone", "shin_bone", "shin_shell"}
names = {p["name"] for p in json.loads((SRC / "out/stl/manifest.json").read_text(encoding="utf-8"))["parts"]}
OUT.write_text(json.dumps(dict(unit="mm, chân trái, hệ thế giới; path = ma trận 3x4 theo thứ tự lắp", steps=REC), ensure_ascii=False), encoding="utf-8")
print(len(REC), "bước ghi;", len(want), "bước gốc; thiếu khối:", sorted(names - have), "; thừa:", sorted(have - names))
miss = [w for w in want if not any(r["step"][:40] == w[:40] for r in REC)]
print("bước gốc không thấy:", miss)
for i, r in enumerate(REC):
    e = max(np.abs(np.array(M) - np.eye(4)[:3]).max() for M in r["path"][-1].values())
    print(i, r["group"][0], "B" if r["bench"] else " ", len(r["path"]), r["knee"] or "", r["step"][:95], "| lệch cuối", round(e, 2) if e > .01 else "")
