"""Demo module made with wb/joints.py: a box whose lid turns 0-90 degrees on a plain 2 mm steel pin and snaps shut. Millimetres.

    "$VIPLA_PY" build.py            -> out/ (same folder format as lower-body/out) and test-pieces/ (one print test per joint)
    "$VIPLA_PY" build.py --params FILE --out FOLDER      -> only the module, in FOLDER; FILE = {name: value}. The page calls it this way (wb/api_params.py)
World: z up, y front, x right; the lid is closed in the saved pose. The pin stands in a blind hole; a cap with a hexagonal split peg closes the other end."""
import argparse
import json
import math
import os
import pathlib
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent


def _library():
    """The folder with the connector library wb/: docs/R&D/workbench for this folder and for a copy of it in docs/R&D/<name>. The page builds in a copy of the module far away and names the module in WB_MODULE."""
    above = [p for at in (HERE, pathlib.Path(os.environ.get("WB_MODULE", HERE))) for p in at.parents]
    for d in [*(p / "workbench" for p in above), *above]:
        if (d / "wb/joints.py").is_file():
            return str(d)
    sys.exit(f"the folder workbench with the connector library wb/ was not found beside {HERE} or above it")


if (lib := _library()) not in sys.path:
    sys.path.insert(0, lib)
import trimesh  # noqa: E402

from wb import joints as J  # noqa: E402
from wb.joints import _add, _box, _move  # noqa: E402

PARAMS = json.loads((HERE / "params.json").read_text(encoding="utf-8"))
DEFAULTS = {n: p["value"] for n, p in PARAMS.items()}
WAYS = {"lid": (0, 0, 1), "hinge_pin": (1, 0, 0), "hinge_cap": (1, 0, 0)}      # assembly order after the box, and the way out of each part
LIMIT = 0.05
EAR = 6.0                                                    # width of an ear of the hinge


def checked(params):
    """All sizes. Raises ValueError for a name that is not in params.json, a value outside its range, and sizes that together leave a wall under the limit."""
    for n, v in params.items():
        if n not in PARAMS:
            raise ValueError(f"{n}: no such size, there are {', '.join(PARAMS)}")
        lo, hi = PARAMS[n]["min"], PARAMS[n]["max"]
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
            raise ValueError(f"{n}: {v!r} is not a number from {lo} to {hi}")
    p = {**DEFAULTS, **params}
    end = EAR - (p["cap_peg_length"] + 0.3)                  # what the hole of the cap leaves of the ear; a longer peg goes right through, then there is no wall
    walls = {"wall behind the hook of the lid (wall, gap, finger_catch)": p["wall"] + p["gap"] - p["finger_catch"] - 0.15,        # the pocket of snap_finger is 0.15 deeper than the hook
             "ear beside the hole of the cap (cap_peg_d)": 3 - (p["cap_peg_d"] / 2 + J.AIR + 0.12) * 2 / 3 ** 0.5,               # corner of the hexagonal groove; the ear ends 3 mm from its middle
             "front wall below the window of the hook (height, gap, finger_length, finger_catch)": p["height"] + p["gap"] - p["finger_length"] - p["finger_catch"] - 1.0,      # the pocket ends 1.0 + catch below the edge
             "ear at the end of the hole of the cap (cap_peg_length)": end if end > 1e-9 else math.inf}
    thin = [f"{n}: {t:.2f} mm is left, {J.WALL_LIMIT} mm is wanted" for n, t in walls.items() if t < J.WALL_LIMIT - 1e-9]
    if thin:
        raise ValueError("; ".join(thin))
    return p


def _x_cyl(r, x0, x1, y, z):
    return J._cyl(r, 0, x1 - x0, n=64).rotate((0, 90, 0)).translate((x0, y, z))


def _hull(*m):
    return type(m[0]).batch_hull(list(m))


def shapes(p):
    """{"solids": as printed, "bent": parts with their springs pressed in, "pivot", "strain"}"""
    W, D, H, w, gap = p["width"] / 2, p["depth"] / 2, p["height"], p["wall"], p["gap"]
    py, pz, ear, knuckle = -D - 4, H - 2, EAR, W - 8 - gap        # pivot; width of an ear; half length of the knuckle
    hole, seat = J.PIN_HOLES[2.0] / 2, W - 2 - ear + 0.8
    # ears: left one with a blind hole, right one open to the outside and carrying the cap
    def ear_at(x0, x1):
        return _add(_hull(_x_cyl(2, x0, x1, py, pz), _box((x0, -D - 0.5, 5), (x1, -D, H - 1)), _box((x0, py - 2, 8), (x1, py, 12))), _box((x0, -D - 0.6, 5), (x1, -D + 0.1, H - 1)))
    e0, e1 = W - 2 - ear, W - 2.0
    box = _add(_box((-W, -D, 0), (W, D, H)) - _box((-W + w, -D + w, w), (W - w, D - w, H + 1)), ear_at(-e1, -e0), ear_at(e0, e1))
    box = box - _x_cyl(hole, -e1 + 1, e1 + 1, py, pz)
    # cap over the end of the pin
    F = np.array([[0, 0, -1, e1], [0, 1, 0, -D - 3], [1, 0, 0, 10.0], [0, 0, 0, 1.0]])
    peg = J.split_peg(F, d=p["cap_peg_d"], length=p["cap_peg_length"], hexagon=True)
    plate = _hull(_x_cyl(2, e1, e1 + 1.5, py, pz), _box((e1, py - 2, 8), (e1 + 1.5, -D - 1, 12)))
    # lid with knuckle and front finger
    top, t = H + gap, 1.2
    front = D + gap + t / 2
    F = np.array([[0, -1, 0, 0], [-1, 0, 0, front], [0, 0, -1, top], [0, 0, 0, 1.0]])
    hook = J.snap_finger(F, length=p["finger_length"], thick=t, width=p["finger_width"], catch=p["finger_catch"])
    lid = _add(_box((-W, py - 2, top), (W, front + t / 2, top + p["lid_thick"])), _hull(_x_cyl(2, -knuckle, knuckle, py, pz), _box((-knuckle, py - 2, top), (knuckle, py + 2, top + 0.5)))) - _x_cyl(hole, -W, W, py, pz)
    pin = _x_cyl(1.0, -e1 + 1.05, e1 - 0.05, py, pz)
    solids = dict(box=box - peg.socket_cut - hook.socket_cut, lid=_add(lid, hook.plug), hinge_pin=pin, hinge_cap=_add(plate, peg.plug))
    return dict(solids=solids, bent=dict(lid=_add(lid, hook.bent), hinge_cap=_add(plate, peg.bent)), pivot=[0.0, py, pz], strain=dict(lid=hook.strain, hinge_cap=peg.strain),
                bend=dict(lid=p["finger_catch"] - J.AIR + J.SPARE, hinge_cap=J._deflection(p["cap_peg_d"] / 2, 0.12, True)))


def _open(g, pivot, deg):
    a, (_, y, z) = math.radians(deg), pivot
    c, s = math.cos(a), math.sin(a)
    return _move(g, [[1, 0, 0, 0], [0, c, -s, y - c * y + s * z], [0, s, c, z - s * y - c * z], [0, 0, 0, 1]])


def check_motion(S):
    """Lid from 0 to 90 degrees against the other parts: hook pressed out, and as printed (the catch must stop it)."""
    rest = [g for n, g in S["solids"].items() if n != "lid"]
    over = lambda g, deg: sum(float((_open(g, S["pivot"], deg) ^ o).volume()) for o in rest)
    angles = np.arange(0, 90.1, 0.25)                        # the steps in which the check follows a declared catch: its end must not lie between two of them
    bent, printed = [over(S["bent"]["lid"], a) for a in angles], [over(S["solids"]["lid"], a) for a in angles]
    return dict(bent_worst_mm3=max(bent), rest_mm3=printed[0], catch_worst_mm3=max(printed), catch_until_deg=float(max((a for a, v in zip(angles, printed) if v > J.PASS_MM3), default=0)))


def _order(S):
    done, steps = {"box": S["solids"]["box"]}, []
    for n, way in WAYS.items():
        g = S["bent"].get(n, S["solids"][n])
        worst, other, at = max((round(float((g.translate(tuple(s * v for v in way)) ^ o).volume()), 4), b, round(float(s), 2)) for s in np.arange(0, 60, 0.1) for b, o in done.items())
        step = dict(group="demo", step=dict(lid="lid from above, finger bent out until its hook snaps into the window", hinge_pin="steel pin from the right through ear, lid and ear into the blind hole",
                                            hinge_cap="cap over the end of the pin, its split peg snaps into the ear")[n], parts=[n], way_out_world=list(way), worst_overlap_mm3=worst, between=[n, other] if worst else None,
                    at_mm=at if worst else None, ok=worst <= LIMIT, contacts=[])
        if n in S["strain"]:
            step["snap"] = [dict(part=n, hook="front finger" if n == "lid" else "split peg", bend_mm=round(S["bend"][n], 2), strain_percent=round(S["strain"][n], 2))]
        steps.append(step)
        done[n] = S["solids"][n]
    return dict(limit_mm3=LIMIT, base="box: stands on the bench, everything is mounted on it", bought_or_joined_parts="hinge_pin is a plain steel pin 2.0", steps=len(steps), clear=sum(s["ok"] for s in steps),
                worst=max(s["worst_overlap_mm3"] for s in steps), parts_not_placed=[], not_tested="room for fingers and tools, force of the snaps; not printed yet", order=steps)


def _save(g, file):
    q = g.to_mesh()
    trimesh.Trimesh(np.asarray(q.vert_properties)[:, :3], np.asarray(q.tri_verts), process=False).export(file)


def build(params, out):
    S = shapes(checked(params))
    out = pathlib.Path(out)
    (out / "stl").mkdir(parents=True, exist_ok=True)
    motion = check_motion(S)
    what = dict(box="tough resin; two ears for the hinge pin, window for the hook of the lid, hexagonal hole for the cap", lid="tough resin; turns on the hinge pin, front finger snaps into the window of the box",
                hinge_pin="plain steel pin 2.0 in holes 2.04; blind hole at the left end, hinge_cap at the right end", hinge_cap="tough resin; hexagonal split peg snaps into the right ear, keeps the pin in")
    parts = []
    for n, g in S["solids"].items():
        _save(g, out / "stl" / f"{n}.stl")
        colour, link = dict(box="white", lid="gold", hinge_pin="light", hinge_cap="black")[n], "lid" if n == "lid" else "box"
        parts.append(dict(file=f"{n}.stl", name=n, colour=colour, zone="demo", link=link, ref=n, bodies=len(g.decompose()), kind="frame", what=what[n], volume_mm3=round(float(g.volume()), 1), triangles=int(g.num_tri()),
                          paint={n: [colour, ""]}, module="demo", side="middle", copies=1, watertight=bool(trimesh.load(out / "stl" / f"{n}.stl").is_watertight)))
    kin = dict(frame="world mm; z up, y front, x right", zero="lid closed = 0 in the saved pose", sign="right-hand rule about 'axis' in world coordinates",
               joints=dict(lid=dict(parent="box", child="lid", point=S["pivot"], axis=[1, 0, 0], range=[0, 90], positive_turn_moves="front edge of the lid up +z",
                                    catch=dict(parts=["lid", "box"], until_deg=motion["catch_until_deg"], bend_mm=round(S["bend"]["lid"], 2), strain_percent=round(S["strain"]["lid"], 2), note="snap: as printed the hook overlaps the box between 0 and this angle; it bends out of the way"))),
               bodies=dict(box=dict(what="fixed", parts=["box", "hinge_pin", "hinge_cap"]), lid=dict(what="turns on the hinge pin", parts=["lid"])),
               limits_deg=dict(lid=dict(range=[0, 90], plus="lid opens")))
    man = dict(frame=kin["frame"], note="Demo of the connector library; not printed yet", sources=dict(demo="docs/R&D/workbench/demo/build.py"), parts=parts)
    for n, d in (("manifest", man), ("kinematics", kin), ("build-order", _order(S))):
        (out / f"{n}.json").write_text(json.dumps(d, indent=1), encoding="utf-8")


def test_pieces(out):
    """Two small blocks per joint: '--plug' and '--socket'. For the steel pins the plug block has the holes for bought pins, for a servo tray the servo itself is the test."""
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    E = np.eye(4)
    for n, j in dict(split_peg=J.split_peg(E), split_peg_hex=J.split_peg(E, hexagon=True), press_peg=J.press_peg(E), steel_pins=J.steel_pins(E), quarter_turn=J.quarter_turn(E), snap_finger=J.snap_finger(E),
                     servo_tray_STS3032=J.servo_tray(E, "STS3032"), servo_tray_SCS0009=J.servo_tray(E, "SCS0009")).items():
        host, other = J.blocks(j)
        _save(host - j.plug if j.bought else _add(host, j.plug), out / f"{n}--plug.stl")
        if j.mate is None:
            _save(other, out / f"{n}--socket.stl")


test_pieces.__test__ = False                                 # not a pytest test

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--params", type=pathlib.Path)
    ap.add_argument("--out", type=pathlib.Path)
    a = ap.parse_args()
    if bool(a.params) != bool(a.out):
        ap.error("--params and --out belong together")
    if a.out:
        try:
            build(json.loads(a.params.read_text(encoding="utf-8")), a.out)
        except ValueError as e:
            sys.exit(str(e))
    else:
        build(DEFAULTS, HERE / "out")
        test_pieces(HERE / "test-pieces")
        print(check_motion(shapes(DEFAULTS)))
