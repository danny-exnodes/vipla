"""Can a hooked part leave without bending its hook?   "$VIPLA_PY" escape.py [buttock] [shin] [covers]   -> ../out/escape.json, only the named groups are renewed
Fine search from the rest position, hooks as printed, all neighbours present: every way of 0.05 mm steps ('shift'), then steps that also turn the part by 0.25 deg ('shift and turn', limited number of positions).
A position is free when no neighbour overlaps more than TOL beyond the rest position. 'out' = the part got 3 mm away. A push in fixed directions misses ways round a corner; this search does not."""
import heapq
import itertools
import json
import os
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np

LB = pathlib.Path(__file__).resolve().parent.parent
RD = pathlib.Path(os.environ.get("VIPLA_RD", LB.parent))      # folder of the sources; VIPLA_RD only when this folder is a copy somewhere else
sys.path[:0] = [str(RD / "hip-pelvis/build")]
import trimesh  # noqa: E402

import frame_pelvis as FP  # noqa: E402

TOL, STEP, TURN, FAR, CAP = 0.03, 0.05, 0.25, 3.0, 4000
MAN = {p["name"]: p for p in json.loads((LB / "out/manifest.json").read_text(encoding="utf-8"))["parts"]}
YOKE = {n for n, p in MAN.items() if p["link"] in ("yoke", "pitch_horn", "pitch_link", "flange") or p["module"] == "leg"}
GROUPS = [["buttock_rim"], ["buttock_rim", "buttock_shell"]]
SHIN = [["cup_liner_out"], ["cup_liner_inn"], ["calf_spear"], ["ankle_ring_out"], ["ankle_ring_inn"], ["shin_crest"], ["shin_front_plate"], ["calf_strip"], ["collar_half_out"], ["collar_half_inn"], ["shin_half_out", "collar_half_out"], ["shin_half_inn", "collar_half_inn"], ["ankle_ring_inn", "ankle_ring_out"],
        ["shin_half_out", "shin_half_inn", "collar_half_out", "collar_half_inn", "shin_front_plate", "calf_strip", "calf_spear", "shin_crest"]]

COVERS = [["thigh_spear"], ["thigh_shell_outer", "arch_side_out", "hip_well", "thigh_slot"], ["thigh_shell_inner", "arch_side_in"], ["thigh_shell_outer", "arch_side_out", "hip_well", "thigh_slot", "thigh_shell_inner", "arch_side_in", "thigh_spear"], ["rear_plate"], ["stand_plug"], ["roll_cover"]]
KIND = lambda r: "shin" if r["parts"] in SHIN else "covers" if r["parts"] in COVERS else "buttock"


def low():
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)


def search(a):
    names, roll, turn, folder, cap = a
    low()
    G = {n: FP.man(trimesh.load(pathlib.Path(folder) / f"{n}.stl")) for n in MAN if n != ("stand_tube" if names == ["stand_plug"] else "stand_plug")}      # tube or plug: only one fits in the socket
    G = {n: FP.T(g, FP.Mr(roll)) if n in YOKE else g for n, g in G.items()}
    G.update({"R_" + n: FP.T(g, FP.MIR) for n, g in list(G.items()) if MAN[n]["copies"] == 2})
    me = FP.add(*[G[n] for n in names])
    lo, hi = np.array(me.bounding_box())[:3] - 4, np.array(me.bounding_box())[3:] + 4
    room = FP.box(lo, hi)
    near = {n: g ^ room for n, g in G.items() if n not in names}
    near = {n: g for n, g in near.items() if g.volume() > 0}
    near = {n: g.simplify(0.004) for n, g in near.items()}
    mine = {n: me ^ FP.box(np.array(g.bounding_box())[:3] - 3.6, np.array(g.bounding_box())[3:] + 3.6) for n, g in near.items()}      # only what can reach this neighbour
    mine = {n: g.simplify(0.004) for n, g in mine.items() if g.volume() > 0 and g.min_gap(near[n], 3.5) < 3.5}
    near = {n: near[n] for n in mine}
    rest, c = {n: (mine[n] ^ g).volume() for n, g in near.items()}, (lo + hi) / 2
    order = list(near)

    def free(k):
        M = np.eye(4)
        for i in range(3):
            if k[3 + i]:
                M = FP.rot(c, np.eye(3)[i], k[3 + i] * TURN) @ M
        M[:3, 3] += np.array(k[:3]) * STEP
        for i, n in enumerate(order):
            if (FP.T(mine[n], M) ^ near[n]).volume() - rest[n] > TOL:
                order.insert(0, order.pop(i))            # the one that stops most often is asked first
                return n
        return ""
    moves = [(*m, 0, 0, 0) for m in itertools.product((-1, 0, 1), repeat=3) if any(m)]
    if turn:
        moves = [m for m in moves if sum(map(abs, m)) == 1] + [(0,) * (3 + i) + (s,) + (0,) * (2 - i) for i in range(3) for s in (-1, 1)]
    seen, heap, n, best, by, deg = {(0,) * 6}, [(0.0, (0,) * 6)], 0, 0.0, {}, 0
    while heap and n < cap:
        d, k = heapq.heappop(heap)
        for m in moves:
            q = tuple(x + y for x, y in zip(k, m))
            if q in seen or max(map(abs, q[3:])) > 40:
                continue
            seen.add(q)
            n += 1
            s = free(q)
            if s:
                by[s] = by.get(s, 0) + 1
                continue
            far = float(np.linalg.norm(q[:3])) * STEP
            best, deg = max(best, far), max(deg, *map(abs, q[3:]))
            if far >= FAR:
                return dict(parts=names, roll=roll, kind="shift and turn" if turn else "shift", out=True, way_mm=(np.array(q[:3]) * STEP).round(2).tolist(), turn_deg=(np.array(q[3:]) * TURN).tolist(), positions=n, neighbours=len(near))
            heapq.heappush(heap, (-far, q))
    return dict(parts=names, roll=roll, kind="shift and turn" if turn else "shift", out=False, all_ways_tried=not heap, largest_shift_mm=round(best, 2), largest_turn_deg=deg * TURN, positions=n, neighbours=len(near), stopped_by=sorted(by, key=by.get, reverse=True)[:5])


if __name__ == "__main__":
    do, f = sys.argv[1:] or ["buttock", "shin", "covers"], LB / "out/escape.json"
    folder = str(LB / "out/stl")
    old = json.loads(f.read_text(encoding="utf-8"))["results"] if f.exists() else []
    R = [r for r in old if KIND(r) not in do]
    J = [(g, r, t, folder, CAP) for t in (False, True) for g in GROUPS for r in (0, 15)] if "buttock" in do else []
    J += [(g, 0, True, folder, 90000) for g in SHIN] if "shin" in do else []
    J += [(g, 0, t, folder, 90000) for t in (False, True) for g in COVERS] if "covers" in do else []
    with ProcessPoolExecutor(int(os.environ.get("VIPLA_JOBS", 5))) as ex:
        for r in ex.map(search, J):
            print(r, flush=True)
            R.append(r)
            f.write_text(json.dumps(dict(tolerance_mm3=TOL, results=R), indent=1), encoding="utf-8")
