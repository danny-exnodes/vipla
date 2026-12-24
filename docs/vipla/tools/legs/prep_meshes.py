"""STL chân đời 4 → npz cho Blender: đỉnh gộp, nhãn vùng sơn từng tam giác, toạ độ trải carbon; và ma trận khâu cho các tư thế.

    "$VIPLA_PY" docs/vipla/tools/legs/prep_meshes.py      → env/cache/legs4/ (không vào git)"""
import json
import sys

import parts as P

P.low()
import numpy as np  # noqa: E402

CACHE = P.ROOT / "env/cache/legs4"
BUILD = P.ROOT / "docs/R&D/leg-sliding/build"
sys.dont_write_bytecode = True
sys.path[:0] = [str(BUILD), str(P.ROOT / "docs/vipla/tools/armor-modules")]
REC = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])


def main():
    from assemble import carbon_uv                                   # chỉ hàm trải carbon; không ghi gì trong docs/R&D
    CACHE.mkdir(parents=True, exist_ok=True)
    for n, p in P.MAN.items():
        b = (P.LEG / "stl" / p["file"]).read_bytes()
        r = np.frombuffer(b, REC, int(np.frombuffer(b, "<u4", 1, 80)[0]), 84)
        V, i = np.unique(r["v"].reshape(-1, 3), axis=0, return_inverse=True)
        t = i.reshape(-1, 3)
        ok = (t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])
        x = dict(v=V, t=t[ok].astype(np.int32), lab=r["a"][ok].astype(np.int32))
        if any(c == "carbon" for c, _ in p["paint"].values()):
            x["uv"] = carbon_uv(V)
        np.savez(CACHE / f"{n}.npz", **x)
    import check_leg4_motion as M
    link = {n: b for b, q in M.B.items() for n in q}
    code = P.codes()
    doc = dict(parts={n: dict(link=link[n], kind=p["kind"], colour=p["colour"], paint=p["paint"], group=P.group(n), code=code[n], vn=P.VN.get(n, n), what=p["what"], hold=P.HOLD.get(n)) for n, p in P.MAN.items()}, links=sorted(M.B))
    (CACHE / "parts.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    print(len(link), "khối,", sum(f.stat().st_size for f in CACHE.glob("*.npz")) // 2**20, "MB")


if __name__ == "__main__":
    main()
