"""Một hình của sách lắp từng bước (make_manual.py): cảnh nét, mũi tên, vòng xoay, nhãn mã, ô nhỏ cả cụm. Đơn vị mm giấy, y đi xuống."""
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image

import parts as P

P.low()
import flat  # noqa: E402
import manual_draw as D  # noqa: E402
import manual_scene as S  # noqa: E402

CACHE = P.CACHE / "manual"
IMG = CACHE / "img"
PT = json.loads((P.CACHE / "parts.json").read_text(encoding="utf-8"))
CODE = P.codes()
ME = D.Mesh(PT)
VER = hashlib.sha256(b"".join((Path(__file__).parent / f).read_bytes() for f in ("manual_draw.py", "manual_scene.py", "manual_panel.py", "flat.py", "pose.py"))).hexdigest()[:12]
code = lambda n: "/".join(CODE[n].values())


RED = "#d3202a"
ICON_W = 9.4                                                          # cạnh ô biểu tượng, mm giấy
PILL = {"cụm": RED} | dict(A="#3f5f84", G="#a87619", H="#23282f", S="#b3261e", CK="#66717c")


def head(p, d, w):
    """Đầu mũi tên tam giác, mũi ở p, chỉ theo d."""
    d = d / np.linalg.norm(d)
    n = np.array([-d[1], d[0]])
    return [p, p - d * w * 1.25 + n * w * 0.72, p - d * w * 0.9, p - d * w * 1.25 - n * w * 0.72]


class Ink:
    """Lớp mũi tên và nhãn vẽ đè lên hình, SVG, đơn vị mm giấy, y đi xuống."""
    def __init__(s, w, h):
        s.w, s.h, s.o, s.used, s.n = w, h, [], [], 0                 # n: số thứ tự của mũi tên vừa vẽ

    def arrow(s, pts, w=1.35, hd=4.2):
        p = np.array(pts, float)
        L = np.linalg.norm(np.diff(p, axis=0), axis=1)
        hd = min(hd, max(2.4, 0.6 * L.sum()))
        tip = s.tip = p[-1]
        keep = [len(p) == 2 or i == 0 or np.linalg.norm(v - tip) > hd for i, v in enumerate(p[:-1])]      # cung nhiều điểm: bỏ các điểm nằm dưới đầu mũi tên
        body = np.r_[p[:-1][keep], [tip]]
        d = tip - body[-2]
        body[-1] = tip - d / np.linalg.norm(d) * hd * 0.95
        a = " ".join(f"{x:.2f},{y:.2f}" for x, y in body)
        b = " ".join(f"{x:.2f},{y:.2f}" for x, y in head(tip, d, hd))
        s.o.append(f'<polyline points="{a}" fill="none" stroke="#fff" stroke-width="{w + 1.1}" stroke-linejoin="round"/><polygon points="{b}" fill="#fff" stroke="#fff" stroke-width="1.1" stroke-linejoin="round"/>'
                   f'<polyline points="{a}" fill="none" stroke="{RED}" stroke-width="{w}" stroke-linejoin="round"/><polygon points="{b}" fill="{RED}"/>')
        for u, v in zip(p[:-1], p[1:]):
            s.used += [u + (v - u) * t for t in np.linspace(0, 1, 2 + int(np.linalg.norm(v - u) / 0.8))]

    def guide(s, a, b):
        s.o.append(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="#fff" stroke-width="1"/><line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="{RED}" stroke-width=".45" stroke-dasharray="1.6 1.1"/>'
                   f'<circle cx="{b[0]:.2f}" cy="{b[1]:.2f}" r=".85" fill="{RED}" stroke="#fff" stroke-width=".4"/>')

    def num(s, p, d, t, m=None):
        """Số thứ tự của mũi tên, đứng ngay sau đuôi; m: bóng của mảnh, mảnh nhỏ thì số lùi ra sau mảnh cho khỏi che."""
        s.n = max(s.n, t)
        o = 0
        if m is not None and m.any():
            y, x = np.nonzero(m)
            v = np.c_[x, y] / D.PAPER - p
            v = v[np.abs(v @ [-d[1], d[0]]) < 3.5]
            o = max(-(v @ d).min(), 0) if len(v) else 0
        o = np.array(p) - np.array(d) * ((o if o < 11 else 0) + 2.6)
        s.o.append(f'<circle cx="{o[0]:.2f}" cy="{o[1]:.2f}" r="2.1" fill="#fff" stroke="{RED}" stroke-width=".6"/><text x="{o[0]:.2f}" y="{o[1] + 1.15:.2f}" font-size="3.2" font-weight="800" text-anchor="middle" fill="{RED}">{t}</text>')
        s.used += [o + [a, b] for a in (-1.5, 0, 1.5) for b in (-1.5, 0, 1.5)]

    def label(s, x, y, w, h, t, g, a, b):
        c = PILL[g]
        s.o.append(f'<line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="#fff" stroke-width="1.2"/><line x1="{a[0]:.2f}" y1="{a[1]:.2f}" x2="{b[0]:.2f}" y2="{b[1]:.2f}" stroke="{c}" stroke-width=".45"/><circle cx="{a[0]:.2f}" cy="{a[1]:.2f}" r=".55" fill="{c}"/>'
                   f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{0 if g == "cụm" else 1}" fill="{c}" stroke="#fff" stroke-width=".35"/><text x="{x + w / 2:.2f}" y="{y + h * 0.735:.2f}" font-size="{4.5 if g == "cụm" else 3.25}" font-weight="{800 if g == "cụm" else 600}" text-anchor="middle" fill="#fff">{t}</text>')


def turn_arc(ink, s, R, px, near_to):
    """Mũi tên cong quanh trục xoay, vẽ ở chỗ cuối của mảnh."""
    p, u, deg, r = s.turn
    r = max(r * 1.28, 8.5 / s.k)
    real, deg = deg, np.sign(deg) * max(abs(deg), 70)                # góc nhỏ thì vẽ cung dài hơn thật cho ra một vòng xoay; con số bên cạnh là góc thật
    e = np.linalg.svd(u[None])[2][1:]
    best = None
    for a0 in np.arange(0, 360, 15):
        a = np.radians(a0 + np.linspace(0, deg, 25))
        q = p + r * (np.cos(a)[:, None] * e[0] + np.sin(a)[:, None] * np.cross(u, e[0]))
        z = px(q)
        L = np.linalg.norm(np.diff(z, axis=0), axis=1)
        near = min((np.linalg.norm(z - v, axis=1).min() for v in ink.used), default=9) if ink.used else 9
        f = L.sum() + 2.5 * min(near, 4) + 6 * L[-4:].mean() / max(L.mean(), 1e-6) + 0.12 * ((q - p) @ R[2]).mean() * s.k - 0.7 * max(0, near_to(z) - 3) - 30 * ((z < 3) | (z > [ink.w - 3, ink.h - 3])).any()
        if best is None or f > best[0]:
            best = (f, z)
    z = best[1]
    ink.arrow(z[::3] if len(z[::3]) > 2 else z, w=1.2, hd=3.8)
    if ink.n:
        ink.num(z[0], (z[2] - z[0]) / max(np.linalg.norm(z[2] - z[0]), 1e-9), ink.n + 1)
    t = "¼ vòng" if abs(abs(real) - 90) < 2 else f"{abs(real):.0f}°"
    m = z[len(z) // 2]                                               # chữ đứng gần giữa cung nhất mà không chạm mũi tên nào
    U = np.array(ink.used)
    best = None
    for d in np.arange(3.5, 14, 1):
        for a in np.radians(np.arange(0, 360, 20)):
            o = m + d * np.array([np.cos(a), np.sin(a)])
            hit = (np.abs(U - o) < [7.4, 3.8]).all(1).sum() + 50 * ((o < [8, 4]) | (o > [ink.w - 8, ink.h - 4])).any()
            if best is None or hit * 5 + d < best[0]:
                best = (hit * 5 + d, o)
    o = best[1]
    ink.o.append(f'<text x="{o[0]:.2f}" y="{o[1] + 1:.2f}" font-size="3.1" font-weight="800" text-anchor="middle" fill="{RED}" stroke="#fff" stroke-width=".9" paint-order="stroke">{t}</text>')
    ink.used += [o + [a, b] for a in np.arange(-6, 6.1, 1) for b in (-1.5, 0, 1.5)]


def swing(ink, s, px):
    """Hai mũi tên cong đưa hai càng hông từ tư thế nghiêng về 0°, mỗi bên một mũi tên quanh trục của nó."""
    p, u, deg, _ = s.turn
    M = s.place(0.0)
    v = np.concatenate([P.mesh(n).vertices[::7] @ m[:3, :3].T + m[:3, 3] for n, m in M.items() if n in s.live]) - p
    v = v - np.outer(v @ u, u)
    e = v[np.argsort(-np.linalg.norm(v, axis=1))[:40]].mean(0)       # đầu xa trục nhất
    r = np.linalg.norm(e) + 4 / s.k
    e /= np.linalg.norm(e)
    a = np.radians(np.linspace(0, deg, 14))
    q = p + r * (np.cos(a)[:, None] * e + np.sin(a)[:, None] * np.cross(u, e))
    for sd in (1, -1):
        z = px(q * [sd, 1, 1])
        ink.arrow(z, w=1.2, hd=3.8)
        o = z[7] + (z[7] - px((p * [sd, 1, 1])[None])[0]) / np.linalg.norm(z[7] - px((p * [sd, 1, 1])[None])[0]) * 4.5
        ink.o.append(f'<text x="{o[0]:.2f}" y="{o[1] + 1:.2f}" font-size="3.6" font-weight="800" text-anchor="middle" fill="{RED}" stroke="#fff" stroke-width=".9" paint-order="stroke">{abs(deg):.0f}°</text>')


def side(u, view):
    """Hướng nhìn của ô tư thế: vuông góc với trục khớp u, cùng phía với hình lớn."""
    q = max(((0, 180), (90, -90)), key=lambda q: abs(flat.view(q[0], 0)[2] @ u))
    return min(q, key=lambda a: abs((a - view[0] + 180) % 360 - 180)), 0


BEND = 24.0                                                           # cạnh ô tư thế, mm giấy


def bend(s, name, view=(90, 0)):
    """Ô tư thế: cả cụm nhìn dọc trục khớp, khớp đã ở đúng góc, mũi tên chỉ chiều gập từ tư thế thẳng; bước vừa thôi gập thì vẽ chiều đưa về 0°. Vẽ ra tệp, trả về phần SVG."""
    q = s.pose or S.BACK[s.key]
    X0, X1 = (S.K.pose({}), S.K.pose(q)) if s.pose else (S.K.pose(q), S.K.pose({}))
    ns = [n for n in {**s.base, **dict.fromkeys(s.live)}]
    M = {n: X1[S.BODY[n]] @ np.linalg.inv(X0[S.BODY[n]]) for n in ns}
    ang = {n: np.degrees(np.arccos(np.clip((np.trace(m[:3, :3]) - 1) / 2, -1, 1))) for n, m in M.items()}
    deg = max(abs(v) for v in q.values())
    go = [n for n in ns if abs(ang[n] - deg) < 0.5]
    n = max(go, key=lambda n: P.mesh(n).area)
    m = M[n]
    u = np.array([m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]])
    u /= np.linalg.norm(u)
    V = np.concatenate([P.mesh(q).vertices[::11] @ X1[S.BODY[q]][:3, :3].T + X1[S.BODY[q]][:3, 3] for q in go])
    p, *_ = S.turning(m, n, X0[S.BODY[n]])
    R = flat.view(*side(u, view))
    w = V.mean(0) - p
    w -= u * (u @ w)
    p = p + u * (u @ (V.mean(0) - p))
    r = np.linalg.norm(w)
    c, k = (R @ (p + 0.45 * w))[:2], BEND / max(2.9 * r, 45, min(1.25 * np.ptp(V @ R[:2].T, axis=0).max(), 130))
    r = max(1.25 * r, 8 / k)
    lo = c - BEND / k / 2
    im, _ = D.picture(ME, [(q, X1[S.BODY[q]], False) for q in ns], R, lo, (BEND, BEND), k, plain=True)
    Image.fromarray(im).save(IMG / f"{name}.png", optimize=True)
    a = np.radians(np.linspace(-max(deg, 50), 0, 18))
    e = w / np.linalg.norm(w)
    q = (p + r * (np.cos(a)[:, None] * e + np.sin(a)[:, None] * np.cross(u, e))) @ R.T
    ink = Ink(BEND, BEND)
    ink.arrow(np.c_[(q[:, 0] - lo[0]) * k, BEND - (q[:, 1] - lo[1]) * k], w=1.0, hd=3.0)
    return "".join(ink.o) + f'<rect x="0" y="0" width="9.4" height="5.2" fill="#ffc53d"/><text x="4.7" y="3.95" font-size="3.9" font-weight="800" text-anchor="middle" fill="#131418">{deg if s.pose else 0:.0f}°</text>'


def panel(key, stage, size, view, xs, fresh, origin, n_icon, badge):
    """Dựng hình của một bước ra tệp, trả về phần SVG đè lên hình. fresh: mảnh phải ghi mã; origin = (công đoạn làm ra cụm đang lắp, cụm nhận), ghi số đỏ; n_icon: số biểu tượng phải chừa chỗ; badge: số bước nằm đè lên góc hình."""
    s = S.Step(key, stage)
    s.k = None
    R = flat.view(*view)
    it = s.items(xs)
    rest = s.items([0.0] * len(s.groups))
    seat, mov = [q for q in rest if q[2]], [q for q in it if q[2]]
    (c, d), (a, b) = s.region(xs, R)
    A, B = S.box(ME, it, R)
    lo, k, crop = S.frame(np.minimum(a, c), np.maximum(b, d), A, B, size, S.TIGHT.get(key, 32.0))
    for what, dr, *out in s.push:                                    # chừa chỗ cho mũi tên đẩy
        p = np.array(what) if not isinstance(what, str) else S.at(next(q[1] for q in it if q[0] == what), S.CEN(what))
        t = np.ptp(P.mesh(what).bounds, axis=0).max() / 2 if isinstance(what, str) else 0
        v = R @ (np.array(dr, float) / np.linalg.norm(dr)) * (t + 15 / k) * (1 if out else -1)
        e = (R @ p + v)[:2]
        A, B, c, d = np.minimum(A, e), np.maximum(B, e), np.minimum(c, e), np.maximum(d, e)
    if s.push:
        lo, k, crop = S.frame(np.minimum(a, c), np.maximum(b, d), A, B, size)
    s.k = k
    im, I = D.picture(ME, [q[:3] for q in it], R, lo, size, k)
    full = I
    if s.glass:                                                      # khối che chỗ lắp: vẽ mờ, nhìn xuyên qua
        j = [j for j, q in enumerate(it) if q[0] not in s.glass]
        a, I = D.picture(ME, [it[i][:3] for i in j], R, lo, size, k)
        I = np.where(I >= 0, np.array(j)[I], -1)
        im = (0.62 * a + 0.38 * im).round().astype(np.uint8)
    w, h = size
    px = lambda p: np.c_[((np.asarray(p) @ R.T)[:, 0] - lo[0]) * k, h - ((np.asarray(p) @ R.T)[:, 1] - lo[1]) * k]
    ink = Ink(w, h)
    g = D.PAPER
    own = lambda ns, sd: np.isin(I, [j for j, q in enumerate(it) if q[0] in ns and (q[3] == "R") == sd])
    inside = lambda m, p: 0 <= int(p[1] * g) < m.shape[0] and 0 <= int(p[0] * g) < m.shape[1] and m[int(p[1] * g), int(p[0] * g)]
    sides = [False, True] if s.twin & set(s.live) else [False]

    def go(track, m, no=0):
        """Mũi tên theo đường track (mm giấy, từ chỗ đang vẽ tới chỗ cuối), bắt đầu từ mép mảnh. no: số thứ tự, khi bước có nhiều động tác."""
        t = np.r_[0, np.linalg.norm(np.diff(track, axis=0), axis=1).cumsum()]
        q = lambda x: np.array([np.interp(x, t, track[:, j]) for j in (0, 1)])
        ins = [x for x in np.arange(0, t[-1] + 1e-6, 0.25) if inside(m, q(x))]
        st = (ins[-1] if ins else 0) + 0.9
        P_ = [q(min(st, t[-1]))] + [q(x) for x in corners(track, t) if x > st + 1.5] + [track[-1]]
        P_ = [v for i, v in enumerate(P_) if i in (0, len(P_) - 1) or i == len(P_) - 2 or np.linalg.norm(P_[i + 1] - v) > 3]      # hai chỗ gãy sát nhau là một
        while len(P_) > 2:                                           # chỗ gãy quá nhẹ hoặc đoạn cuối quá ngắn: coi như đường thẳng
            u, v = P_[-2] - P_[-3], P_[-1] - P_[-2]
            if np.linalg.norm(v) < (0.5 if key in S.LAST else 1.6) or u @ v > 0.82 * np.linalg.norm(u) * np.linalg.norm(v):
                P_.pop(-2)
            else:
                break
        if len(P_) > 2:
            u0 = (P_[1] - P_[0]) / max(np.linalg.norm(P_[1] - P_[0]), 1e-9)
            last = np.linalg.norm(P_[-1] - P_[-2])
            v = (P_[-1] - P_[-2]) / last
            if last >= 7.5:                                          # đầu mũi tên dừng trước chỗ lắp, chấm đỏ mới là chỗ lắp
                cut = min(4.5, last - 5.5)
                ink.arrow([*P_[:-1], P_[-1] - v * cut])
                ink.guide(ink.tip + v * 0.8, P_[-1])
                if no:
                    ink.num(P_[0], u0, no, m)
            else:                                                    # đoạn cuối ngắn: mũi tên thứ hai, vẽ dài hơn thật cho thấy chiều
                u = (P_[-2] - P_[-3]) / max(np.linalg.norm(P_[-2] - P_[-3]), 1e-9)
                ink.arrow([*P_[:-2], P_[-2] - u * 0.6])
                ink.num(P_[0], u0, 1, m)
                ink.arrow([P_[-2] + v * 5.4, P_[-2] + v * 13])
                ink.num(P_[-2] + v * 5.4, v, 2)
            return
        dr = (track[-1] - track[0]) / max(np.linalg.norm(track[-1] - track[0]), 1e-9)
        free = t[-1] - st
        if free >= 6.5:
            e = max(5.5, min(free - 4.5, 15.0))
            ink.arrow([P_[0], P_[0] + (P_[-1] - P_[0]) * e / max(np.linalg.norm(P_[-1] - P_[0]), 1e-9)])
            ink.guide(ink.tip + dr * 0.8, track[-1])
            if no:
                ink.num(P_[0], dr, no, m)
            return
        n = np.array([-dr[1], dr[0]])                                # mảnh còn che chỗ của nó: đặt mũi tên bên cạnh mảnh
        y, x = np.nonzero(m)
        o = (np.c_[x, y] / g - track[0]) @ n if len(x) else np.zeros(1)
        best = None
        for sg in (1, -1):
            off = (o.max() if sg > 0 else o.min()) + sg * 3.2
            c0 = track[0] + n * off
            e0, e1 = c0 - dr * 3.9, c0 + dr * 7.1
            bad = max(0, 3 - min(*e0, *e1, w - e0[0], w - e1[0], h - e0[1], h - e1[1])) + 0.02 * abs(off)
            if best is None or bad < best[0]:
                best = (bad, e0, e1)
        ink.arrow(best[1:])
        if no:
            ink.num(best[1], dr, no)
    if s.push:
        for what, dr, *out in s.push:
            dr = np.array(dr, float) / np.linalg.norm(dr)
            v = (R @ dr)[:2] * [1, -1]
            if np.hypot(*v) < 0.25:
                continue
            v /= np.hypot(*v)
            e = None
            if isinstance(what, str):
                m = own([what], False)
                y, x = np.nonzero(m)
                pts = np.c_[x, y] / g if len(x) else px((S.CEN(what) @ dict((q[0], q[1]) for q in it)[what][:3, :3].T + dict((q[0], q[1]) for q in it)[what][:3, 3])[None])
                c0 = pts.mean(0)
                e = c0 + v * (((pts - c0) @ v).min() - 0.8) if not out else c0 + v * (min(((pts - c0) @ v).max(), 99 if key in S.PULL else 6) + 11)
            else:
                e = px(what[None])[0] - v * 1.2
            ink.arrow([e - v * 10, e])
    elif s.key != 124:
        for c, r, p, more in s.anchors():
            end = 0.0 if r == 0 or s.dirs else xs[r - 1]                       # lớp sau dừng ở lớp trước, không vẽ xuyên qua nó
            L = np.linspace(xs[r], end, 161)
            C = np.array([s.track(c, p, x) for x in L])
            two = [px(C), px(C * [-1, 1, 1])]
            if key not in S.BOTH and min(np.linalg.norm(two[1] - v, axis=1).min() for v in two[0]) < 2.5:      # hai bên đi qua cùng một chỗ, tức là làm lần lượt: chỉ vẽ mũi tên của một bên
                two.pop()
            for sd in sides if set(c) & s.twin else [False]:
                if sd < len(two):
                    m = own(c, sd)
                    for q in more:                                   # chốt phụ của cùng mảnh: chỉ một nét đứt tới lỗ của nó
                        z = px(np.array([s.track(c, q, x) for x in L]) * [1 - 2 * sd, 1, 1])
                        z = z[max([j for j, v in enumerate(z) if inside(m, v)], default=-1) + 1:]
                        if len(z) > 9 and np.linalg.norm(z[-1] - z[0]) > 5 and np.linalg.norm(z[-1] - two[sd][-1]) > 3 and np.ptp((z - z[0])[:, 0] * (z[-1] - z[0])[1] - (z - z[0])[:, 1] * (z[-1] - z[0])[0]) < 2 * np.linalg.norm(z[-1] - z[0]):
                            ink.guide(z[0], z[-1])
                    go(two[sd], m, r + 1 if s.dirs else int(s.turn is not None))
    for n, p, dr in S.HOLD_TO.get(key, ()):
        a = px(s.track([n], p, xs[0])[None])[0]
        v = (R @ dr)[:2] * [1, -1] / np.linalg.norm((R @ dr)[:2])
        ink.arrow([a + v * 1.5, a + v * 11.5])
    if key == 124:
        swing(ink, s, px)
    elif s.turn is not None:
        seen_at = px(np.concatenate([(P.mesh(n).vertices[::9] @ m[:3, :3].T + m[:3, 3]) for n, m, *_ in seat]))
        turn_arc(ink, s, R, px, lambda z: np.median([np.linalg.norm(seen_at - a, axis=1).min() for a in z[::6]]))
    # ô nhỏ: cả cụm, khung đỏ là vùng đang vẽ
    small = ""
    pose_f = IMG / f"{key}.jpg"
    busy = np.zeros((int(h * 2), int(w * 2)), bool)
    live = np.array([bool(q[2]) for q in it])
    lm = (I >= 0) & live[I]
    y, x = np.nonzero(lm)
    busy[np.clip((y / g * 2).astype(int), 0, busy.shape[0] - 1), np.clip((x / g * 2).astype(int), 0, busy.shape[1] - 1)] = True
    seats = px(np.concatenate([(P.mesh(n).vertices[::7] @ m[:3, :3].T + m[:3, 3]) for n, m, *_ in seat]))
    seats = seats[(seats[:, 0] >= 0) & (seats[:, 0] < w) & (seats[:, 1] >= 0) & (seats[:, 1] < h)]
    for p in ink.used:
        if 0 <= p[0] < w and 0 <= p[1] < h:
            j = np.array(p[::-1]) * 2
            busy[max(int(j[0]) - 3, 0):int(j[0]) + 4, max(int(j[1]) - 3, 0):int(j[1]) + 4] = True
    keep = busy.copy()                                               # chỗ của mảnh cũng không được che
    keep[np.minimum((seats[:, 1] * 2).astype(int), keep.shape[0] - 1), np.minimum((seats[:, 0] * 2).astype(int), keep.shape[1] - 1)] = True
    if crop:
        A2, B2 = np.minimum(A, lo), np.maximum(B, lo + np.array(size) / k)
        iw = min(27.0, 0.27 * w)
        k2 = min(iw / (B - A)[0], 0.36 * h / (B - A)[1], 0.7 * k)
        sz = (B - A) * k2 + 2.4
        lo2 = A - 1.2 / k2
        im2, _ = D.picture(ME, [q[:3] for q in it], R, lo2, sz, k2)
        spots = []
        for cx, cy in ((w - sz[0] - 0.6, 0.6), (0.6, h - sz[1] - 0.6), (w - sz[0] - 0.6, h - sz[1] - 0.6), (14.0, 0.6)):
            i0, j0 = int(cy * 2), int(cx * 2)
            spots.append((keep[i0:i0 + int(sz[1] * 2) + 1, j0:j0 + int(sz[0] * 2) + 1].sum(), len(spots), cx, cy))
        _, _, cx, cy = min(spots)
        Image.fromarray(im2).save(IMG / f"{key}-nho.png", optimize=True)
        u = (lo - lo2) * k2
        q0, q1 = np.clip(u, 0.3, sz - 0.3), np.clip(u + np.array(size) / k * k2, 0.3, sz - 0.3)
        small = (f'<div class="mini" style="left:{cx:.2f}mm;top:{cy:.2f}mm;width:{sz[0]:.2f}mm;height:{sz[1]:.2f}mm"><img src="{(IMG / f"{key}-nho.png").as_uri()}"><i style="left:{q0[0]:.2f}mm;top:{sz[1] - q1[1]:.2f}mm;width:{q1[0] - q0[0]:.2f}mm;height:{q1[1] - q0[1]:.2f}mm"></i></div>')
        busy[int(cy * 2):int((cy + sz[1]) * 2) + 2, int(cx * 2):int((cx + sz[0]) * 2) + 2] = True
        keep[int(cy * 2):int((cy + sz[1]) * 2) + 2, int(cx * 2):int((cx + sz[0]) * 2) + 2] = True
    if badge:                                                        # góc trên trái: số bước
        busy[:22, :34] = keep[:22, :34] = True
    if (s.pose or S.BACK[key]) and key != 124:                                        # ô tư thế: góc trống nhất
        c = [(keep[int(y * 2):int((y + BEND) * 2) + 1, int(x * 2):int((x + BEND) * 2) + 1].sum(), i, x, y) for i, (x, y) in enumerate(((1, h - BEND - 1), (w - BEND - 1, h - BEND - 1), (w - BEND - 1, 1), (1, 1), (w - 2 * BEND - 12, 1), (w - BEND - 1, h / 2 - BEND / 2), (1, h / 2 - BEND / 2)))]
        _, _, x, y = min(c)
        small += f'<div class="mini" style="left:{x:.2f}mm;top:{y:.2f}mm;width:{BEND}mm;height:{BEND}mm"><img src="{(IMG / f"{key}-tu-the.png").as_uri()}"><svg class="o" viewBox="0 0 {BEND} {BEND}">{bend(s, f"{key}-tu-the", view)}</svg></div>'
        busy[int(y * 2):int((y + BEND) * 2) + 2, int(x * 2):int((x + BEND) * 2) + 2] = keep[int(y * 2):int((y + BEND) * 2) + 2, int(x * 2):int((x + BEND) * 2) + 2] = True
    spot = None
    if n_icon:                                                       # hàng biểu tượng: góc trống nhất
        iw, ih = n_icon * ICON_W, ICON_W
        c = [(keep[int(y * 2):int((y + ih) * 2), int(x * 2):int((x + iw) * 2)].sum(), i, x, y) for i, (x, y) in enumerate(((1, h - ih - 1), (w - iw - 1, h - ih - 1), (w - iw - 1, 1), (1, 1)))]
        spot = [float(v) for v in min(c)[2:]]
        busy[int(spot[1] * 2):int((spot[1] + ih) * 2) + 1, int(spot[0] * 2):int((spot[0] + iw) * 2) + 1] = True
    # nhãn
    Sh = flat.Sheet(w, h, 0.5)
    Sh.used = flat.nd.binary_dilation(busy, iterations=2)[:Sh.H, :Sh.W]
    old = (I >= 0) & ~live[I]
    y, x = np.nonzero(old)
    om = np.zeros_like(Sh.used)
    om[np.clip((y / g * 2).astype(int), 0, Sh.H - 1), np.clip((x / g * 2).astype(int), 0, Sh.W - 1)] = True
    missed = []
    jobs = []
    area = np.bincount(I[I >= 0], minlength=len(it))
    for j, q in enumerate(it):
        if q[0] in fresh:
            jobs.append((1, area[j], q[0], j, q[3], ""))
    for t, on in zip(origin, (True, False)):                         # số công đoạn đặt trên khối thấy rõ nhất của cụm
        c = [j for j, q in enumerate(it) if bool(q[2]) == on]
        if t and c:
            j = max(c, key=lambda j: area[j])
            jobs.append((0, area[j], it[j][0], j, it[j][3], str(t)))
    for _, _, n, j, sd, tag in sorted(jobs, key=lambda v: v[:4]):
        m = (full if n in s.glass else I) == j
        t = tag or ((CODE[n][sd] if n in s.twin else code(n)) if len(CODE[n]) == 2 else code(n))
        y, x = np.nonzero(m)
        if len(x) < 6:
            missed.append(t)
            continue
        o = np.zeros_like(Sh.used)
        o[np.clip((y / g * 2).astype(int), 0, Sh.H - 1), np.clip((x / g * 2).astype(int), 0, Sh.W - 1)] = True
        e = flat.nd.binary_erosion(o, iterations=2)
        o = e if e.sum() > 6 else flat.nd.binary_erosion(o) if flat.nd.binary_erosion(o).sum() > 4 else o
        lw, lh = (2.6 * len(t) + 3.2, 6.0) if tag else (2.12 * len(t) + 2.4, 4.7)
        r, U = None, Sh.used
        for block, far in ((om & ~flat.nd.binary_dilation(o, iterations=3), 16), (False, 45)):      # ưu tiên chỗ giấy trắng gần mảnh; hết thì đè lên mảnh cũ
            Sh.used = U | block
            r = Sh.label(o, (0, 0), lw, lh, gap=2.2, far=far, halo=2.0)
            if r:
                break
        Sh.used = U
        if r is None:
            missed.append(t)
            continue
        (lx, ly), a_, b_ = r
        ys = lambda p: (p[0], h - p[1])
        x0, x1 = int(lx * 2) - 1, int((lx + lw) * 2) + 2
        y0, y1 = int((h - ly - lh) * 2) - 1, int((h - ly) * 2) + 2
        Sh.used[max(y0, 0):y1, max(x0, 0):x1] = True
        L = np.linspace(0, 1, 60)[:, None]
        ln = (np.array(ys(a_)) * (1 - L) + np.array(ys(b_)) * L) * 2
        Sh.used[np.clip(ln[:, 1].astype(int), 0, Sh.H - 1), np.clip(ln[:, 0].astype(int), 0, Sh.W - 1)] = True
        ink.label(lx, h - ly - lh, lw, lh, t, "cụm" if tag else PT[n]["group"], ys(a_), ys(b_))
    Image.fromarray(im).save(pose_f, quality=86, subsampling=0)
    return dict(svg="".join(ink.o), mini=small, spot=[round(float(v), 1) for v in np.mean(ink.used, 0)] if ink.used else None, icons=spot, missed=missed)


def corners(track, t):
    """Quãng đường tới các chỗ gãy của đường đi trên giấy."""
    x = np.arange(0, t[-1], 0.5)
    if len(x) < 6:
        return []
    q = np.stack([np.interp(x, t, track[:, j]) for j in (0, 1)], 1)
    v = q[3:] - q[:-3]
    a = np.arctan2(v[:, 1], v[:, 0])
    L = np.linalg.norm(v, axis=1)
    out, ref = [], a[0]
    for j in range(1, len(a)):
        if L[j] > 0.3 and abs((a[j] - ref + np.pi) % (2 * np.pi) - np.pi) > 0.45:
            out.append(x[j] + 0.75)
            j2 = min(j + 4, len(a) - 1)
            ref = a[j2]
            if len(out) > 1 and out[-1] - out[-2] < 2.5:
                out.pop()
    return [c for c in out if 1.0 < c < t[-1] - 0.4]


def thumb(n):
    """Ảnh nhỏ của một mảnh cho ô "Lấy mảnh"."""
    f = IMG / f"manh-{n}.png"
    key = hashlib.sha256((VER + repr(PT[n]["paint"]) + repr(PT[n]["out"])).encode() + (P.CACHE / f"mesh/{n}.npz").read_bytes()).hexdigest()[:16]
    k = f.with_suffix(".txt")
    if f.exists() and k.exists() and k.read_text() == key:
        return
    o = np.array(PT[n]["out"] or (0, 1, 0))
    v = max(((40, 18), (-40, 18), (140, 18), (-140, 18), (40, -28), (140, -28), (40, 45), (140, 45)), key=lambda c: float(flat.view(*c)[2] @ o) + (0.3 if c == (40, 18) else 0))
    R = flat.view(*v)
    it = [(n, np.eye(4), True)]
    A, B = S.box(ME, it, R)
    s = min(19.4 / (B - A)[0], 9.1 / (B - A)[1], 4.0)
    sz = np.array([20.0, 9.6])
    im, _ = D.picture(ME, it, R, (A + B) / 2 - sz / s / 2, sz, s, plain=True)
    Image.fromarray(im).save(f, optimize=True)
    k.write_text(key)


def fit(it, R, size, room, most=4.5):
    """Khung vừa cả cụm: (góc dưới trái, tỉ lệ)."""
    A, B = S.box(ME, it, R)
    size = np.array(size, float)
    k = min(*((size - room) / (B - A)), most)
    return (A + B) / 2 - size / k / 2, k


def whole(name, it, view, size, room=(14, 12), most=4.5):
    """Hình cụm đã xong: mọi mảnh đủ màu, không viền cam."""
    R = flat.view(*view)
    lo, k = fit(it, R, size, room, most)
    im, _ = D.picture(ME, [q[:3] for q in it], R, lo, size, k, plain=True)
    Image.fromarray(im).save(IMG / f"{name}.jpg", quality=86, subsampling=0)


LOC = (9.0, 16.4)


def robot():
    """Cả robot ở tư thế đứng thẳng, cả hai bên."""
    X = S.K.pose({})
    L = [(n, X[S.BODY[n]]) for n in P.MAN if n not in ("stand_tube", "stand_plug")]
    return L + [(n, D.MIRROR @ m) for n, m in L if P.MAN[n]["copies"] == 2]


_base = {}


def base():
    """Hình nền của ô chỉ chỗ: vẽ một lần, dùng cho mọi công đoạn."""
    if not _base:
        R, L = flat.view(0, 6), robot()
        f = IMG / f"robot-{VER}.npz"
        if not f.exists():
            lo, k = fit(L, R, LOC, (0.8, 0.8))
            np.savez(f, im=D.picture(ME, [(n, m, False) for n, m in L], R, lo, LOC, k)[0], lo=lo, k=k)
        z = np.load(f)
        _base.update(R=R, L=L, im=z["im"], lo=z["lo"], k=float(z["k"]))
    return _base


SMALL = D.Mesh(PT)
SMALL.m = ME.m


def locate(name, live):
    """Hình nhỏ cả robot, chỗ đang làm tô cam (nhìn xuyên qua mảnh che)."""
    R, L, im, lo, k = base().values()
    im = im.astype(float)
    white = im.min(2) > 250
    H, W = im.shape[:2]
    px = k * D.PAPER
    m = np.zeros((H, W), bool)
    for n, M_ in L:
        if n in live:
            z, p, _ = SMALL.map(n, M_, R, px)
            r, c = np.nonzero(z > -1e8)
            r, c = r + int(round(H - (p[1] - lo[1]) * px)) - z.shape[0], c + int(round((p[0] - lo[0]) * px))
            ok = (r >= 0) & (r < H) & (c >= 0) & (c < W)
            m[r[ok], c[ok]] = True
    if m.sum() < 120:
        m = flat.nd.binary_dilation(m, iterations=2)
    im = np.where(white[..., None], im, im * 0.86)
    im[m] = im[m] * 0.25 + np.array([240, 106, 10]) * 0.75
    Image.fromarray(im.clip(0, 255).astype(np.uint8)).save(IMG / f"{name}.png", optimize=True)
