"""Ma trận các khâu theo khung hình cho cảnh chuyển động (S11) và bước lồng vòng chặn dây (gối gập 90°).

    "$VIPLA_PY" docs/vipla/tools/legs/prep_motion.py      → env/cache/legs4/motion.json. Góc luôn nằm trong giới hạn đã kiểm: gối 0–90, gập ±18, nghiêng ±9."""
import json
import sys

import parts as P

P.low()
import numpy as np  # noqa: E402

sys.path.insert(0, str(P.ROOT / "docs/vipla/tools/armor-modules"))
import check_leg4_motion as M  # noqa: E402

E = lambda x: float((1 - np.cos(np.pi * np.clip(x, 0, 1))) / 2)
bump = lambda t, a, b, c, d: E((t - a) / (b - a)) - E((t - c) / (d - c))            # lên trong a–b, giữ, xuống trong c–d


def angles(t, side):
    """Khung t (0–479) → (gối, gập cổ chân, nghiêng). Hai chân lệch nhịp ở phần gập gối."""
    o = 0 if side == "L" else 105
    k = 90 * bump(t, 10 + o, 65 + o, 75 + o, 130 + o)
    p = 18 * bump(t, 10 + o, 65 + o, 75 + o, 130 + o)                               # gập gối kèm mũi chân xuống
    p += -18 * bump(t, 250, 275, 285, 310) + 18 * bump(t, 310, 335, 345, 370)
    r = 9 * bump(t, 375, 395, 402, 422) - 9 * bump(t, 422, 442, 449, 469)
    return k, p, r


def main():
    mat = lambda T: {b: np.round(X[:3], 5).tolist() for b, X in T.items()}
    d = dict(knee={int(k): mat(M.pose(k, 0, 0)[0]) for k in range(0, 91, 3)}, move={})
    for s in "LR":
        d["move"][s] = [mat(M.pose(*angles(t, s))[0]) for t in range(0, 480, 2)]
    a = np.array([angles(t, "L") for t in range(480)])
    assert a[:, 0].max() <= 90 and abs(a[:, 1]).max() <= 18 and abs(a[:, 2]).max() <= 9
    (P.ROOT / "env/cache/legs4/motion.json").write_text(json.dumps(d), encoding="utf-8")
    print("ok", a.max(0), a.min(0))


if __name__ == "__main__":
    main()
