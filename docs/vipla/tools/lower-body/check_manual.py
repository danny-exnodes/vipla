"""Đo sách lắp từng bước sau khi make_manual.py dựng xong cả quyển:
  1. mỗi bước có đúng một hình; mỗi mảnh nằm đúng một lần trong các ô "lấy mảnh", đủ số lượng cả robot; mảnh mới nào cũng có nhãn trong hình;
  2. mũi tên trên giấy chỉ đúng chiều của đường đưa vào, mũi tên xoay đúng chiều xoay, ô tư thế chỉ đúng chiều gập khớp; mảnh vẽ đúng chỗ của nó ở tư thế khớp mà mẫu ghi cho bước đó;
  3. kéo mảnh theo đường của mũi tên không đâm xuyên mảnh đã lắp (đo thể tích giao, mm³).

    "$VIPLA_PY" docs/vipla/tools/lower-body/check_manual.py"""
import json
import re
import sys
import time
from collections import Counter

import manifold3d as mf
import numpy as np

import make_manual as B
import parts as P

S, Q = B.S, B.Q
bad = []


def fail(*a):
    bad.append(a)
    print("  LỖI", *a)


def book():
    src = (B.CACHE / "sach.html").read_text(encoding="utf-8")
    sec = src.split("<section>")[1:]
    num, got = Counter(), Counter()
    for t in sec:
        if "<header>" not in t:
            continue
        two = 2 if '<span class="x">×2</span>' in t else 1
        num.update(re.findall(r'<span class="n(?: in)?\s*(?:long)?\s*">([^<]+)</span>', t))
        for c, q in re.findall(r'<b class="c \w+">([^<]+)</b><em>×(\d)</em></span><small', t):
            got[c] += int(q) * two
    want = Counter(B.number(x) for _, x in B.SEQ)
    if num != want:
        fail("số bước", (num - want) + (want - num))
    every = {i for x in num for i in re.findall(r"\d+", x)}
    if lost := set(map(str, range(1, S.PLUG - 3))) - every:
        fail("thiếu bước", lost)
    need = Counter({B.code(n): B.PT[n]["copies"] for n in P.MAN})
    if got != need:
        fail("số mảnh", (got - need) + (need - got))
    print(len(sec), "tờ;", sum(num.values()), "hình;", len(got), "loại,", sum(got.values()), "mảnh trong các ô lấy mảnh")


def arrows():
    n = turns = 0
    for no, k in B.STAGES:
        o = json.loads((B.CACHE / f"cd{no:02d}.json").read_text(encoding="utf-8"))
        for x in B.keys(k):
            s, q = B.STEP[x], o["panels"][str(x)]
            if q["missed"]:
                fail("bước", x, "không đặt được nhãn", q["missed"])
            red = re.findall(r'<polyline points="([^"]+)" fill="none" stroke="#d3202a" stroke-width="([\d.]+)"', q["svg"])
            pts = [(np.array([p.split(",") for p in a.split()], float) * [1, -1], w) for a, w in red]
            if not pts:
                fail("bước", x, "không có mũi tên")
                continue
            R = B.Q.flat.view(*q["view"])
            line, arc = [p for p, w in pts if w == "1.35"], [p for p, w in pts if w == "1.2"]
            if s.turn is not None:
                turns += 1
                X = [v for v in ([s.states[-1]] if s.key != 124 else [])] if s.states is None else s.states
                if x == 124:
                    M = S.K.pose({})["yoke"] @ np.linalg.inv(S.K.pose({"hip_roll": 26.0})["yoke"])
                else:
                    a = s.live[0]
                    j = max(range(len(X)), key=lambda j: -np.trace(X[0][a][:3, :3].T @ X[j][a][:3, :3]))
                    M = X[0][a] @ np.linalg.inv(X[j][a])
                w = np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]])
                way = np.sign(w @ R[2])
                want = [way, np.sign(w * [1, -1, -1] @ R[2])] if x == 124 else [way]      # bên phải là ảnh gương
                e = [np.diff(z, axis=0) for z in arc]
                got = [np.sign((v[:-1, 0] * v[1:, 1] - v[:-1, 1] * v[1:, 0]).sum()) for v in e]
                if got != want:
                    fail("bước", x, "mũi tên xoay sai chiều hoặc thiếu", got, want)
            if s.push or x == 124:
                n += len(line)
                continue
            legs = []                                                # các đoạn của đường đưa vào, chiếu lên giấy
            for sd in ([1, -1] if s.twin & set(s.live) else [1]):
                for r, g in enumerate(s.groups):
                    if s.states:
                        c = np.array([S.at(st[g[0]] @ np.linalg.inv(s.home(g[0])), s.turn[0] if s.turn is not None else S.at(s.home(g[0]), S.CEN(g[0]))) for st in s.states])[::-1]
                        legs += [v for v in np.diff(c, axis=0) if np.linalg.norm(v) > 1e-6]
                    else:
                        legs.append(-s.dirs.get(g[0], s.d))
                legs = [v * [sd, 1, 1] if sd < 0 else v for v in legs] + (legs if sd < 0 else [])
            L = np.array(legs) @ R[:2].T
            L = L[np.linalg.norm(L, axis=1) > 1e-6]
            L /= np.linalg.norm(L, axis=1)[:, None]
            for *_, d in S.HOLD_TO.get(x, ()):                       # mũi tên gạt bằng tay, vẽ sau cùng: không theo đường đưa vào
                n, v, d = n + 1, np.diff(line.pop(), axis=0)[-1], (R @ d)[:2]
                if v @ d < 0.94 * np.linalg.norm(v) * np.linalg.norm(d):
                    fail("bước", x, "mũi tên gạt sai chiều")
            for p in line:
                n += 1
                for v in np.diff(p, axis=0)[-1:]:
                    a = np.degrees(np.arccos(np.clip((L @ (v / np.linalg.norm(v))).max(), -1, 1)))
                    if a > 20:
                        fail("bước", x, f"mũi tên lệch đường đưa vào {a:.0f} độ")
    print(n, "mũi tên thẳng,", turns, "mũi tên xoay")


def bends():
    """Mũi tên trong ô tư thế phải chỉ theo chiều khớp gập từ thẳng tới góc cần giữ; bước giữ tay phải trỏ tới một bước đứng sau."""
    n = 0
    for no, k in B.STAGES:
        o = json.loads((B.CACHE / f"cd{no:02d}.json").read_text(encoding="utf-8"))
        for x in B.keys(k):
            s = B.STEP[x]
            q = s.pose or S.BACK[x]
            if not q or x == 124:
                continue
            n += 1
            z = re.search(r'<polyline points="([^"]+)" fill="none" stroke="#d3202a" stroke-width="1.0"', o["panels"][str(x)]["mini"])
            if not z:
                fail("bước", x, "thiếu ô tư thế")
                continue
            z = np.array([p.split(",") for p in z[1].split()], float) * [1, -1]
            now, near = (S.K.pose({a: b * f for a, b in q.items()}) for f in ((1, 0.97) if s.pose else (0, 0.03)))
            q = max((*s.base, *s.live), key=lambda q: np.linalg.norm(S.at(now[S.BODY[q]], S.CEN(q)) - S.at(near[S.BODY[q]], S.CEN(q))))
            e = np.diff(z, axis=0)
            M = (now[S.BODY[q]] @ np.linalg.inv(near[S.BODY[q]]))[:3, :3]
            u = np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]])
            if (e[:-1, 0] * e[1:, 1] - e[:-1, 1] * e[1:, 0]).sum() * (u @ B.Q.flat.view(*Q.side(u, o["panels"][str(x)]["view"]))[2]) <= 0:
                fail("bước", x, "mũi tên gập khớp sai chiều")
    at = {str(q): i for i, (_, q) in enumerate(B.SEQ)}
    for a, b in B.M.HAND.items():
        if at[str(b)] <= at[str(a)]:
            fail("bước", a, "giữ tay tới một bước đứng trước", b)
    print(n, "ô tư thế,", len(B.M.HAND), "dấu giữ tay")


def seats():
    """Mẫu ghi tư thế khớp cho bước nào thì trong hình, mảnh đang lắp phải nằm so với mảnh nhận đúng như ở tư thế đó. Con lăn chụp vai nằm ở cửa sổ suốt các bước 242–246."""
    n = 0
    for _, x in B.SEQ:
        s = B.STEP[x]
        q = s.src.get("pose_deg") or ({"shoulder_roll": 55.0} if x in S.HOLDS else None)
        if not q:
            continue
        n += 1
        Y, a = S.K.pose(q), "a_cap" if x in S.HOLDS else s.live[0]
        for b in {a, *s.live, *s.base} - {S.PIN}:
            if x in S.HOLDS and b != "a_cap_roller" and x != max(S.HOLDS):
                continue
            X = np.linalg.inv(s.home(a)) @ s.home(b)
            d = np.linalg.norm(S.at(X, S.CEN(b)) - S.at(np.linalg.inv(Y[S.BODY[a]]) @ Y[S.BODY[b]], S.CEN(b)))
            if d > 0.1:
                fail("bước", x, B.code(b), f"vẽ lệch chỗ {d:.1f} mm so với tư thế của mẫu")
    print(n, "bước có tư thế khớp")


def solid():
    """{khối: Manifold ở toạ độ mẫu}, tạo khi cần."""
    c = {}

    def get(n):
        if n not in c:
            m = P.mesh(n)
            c[n] = mf.Manifold(mf.Mesh(np.asarray(m.vertices, np.float32), np.asarray(m.faces, np.uint32)))
        return c[n]
    return get


def clear(most=4.0):
    get, t0, seen, worst = solid(), time.time(), 0, []
    put = lambda n, M: get(n).transform(np.asarray(M, float)[:3, :4])
    for _, x in B.SEQ:
        s = B.STEP[x]
        if s.push or x == 124:
            continue
        far, done = s.run[-1] if s.states else 0, set(s.base)
        for r in range(len(s.groups)):
            for d in sorted({most, 8.0, 16.0, 30.0} | ({f * far for f in (0.25, 0.5, 0.75, 1.0)} if s.states else set())):
                it = s.items([0.0] * r + [d] * (len(s.groups) - r))
                go = [(q[0], put(*q[:2])) for q in it if q[0] in s.groups[r] and q[3] != "R"]
                on = [(q[0], put(*q[:2])) for q in it if q[0] in done or q[0] in s.live and q[0] not in sum(s.groups[r:], [])]
                for a in go:
                    A = a[1].bounding_box()
                    for b in on:
                        C = b[1].bounding_box()
                        if all(A[i] < C[i + 3] and C[i] < A[i + 3] for i in range(3)):
                            seen += 1
                            v = (a[1] ^ b[1]).volume()
                            if v > 0.5:
                                worst.append((round(v, 1), x, B.code(a[0]), B.code(b[0]), round(float(d), 1)))
    top = {}
    for w in sorted(worst, reverse=True):
        top.setdefault(w[1:4], w)
    print(seen, "cặp mảnh đo giao,", round(time.time() - t0), "s;", len(top), "cặp chạm trên 0,5 mm³")
    for v, x, a, b, d in top.values():
        q = B.STEP[x].src
        why = "ngàm phải uốn" if q.get("snap") else "gân ép" if q.get("press_fit") else "dừng trước chỗ cuối 3,9 mm" if x == 45 else ""
        print(f"  bước {x}: {a} chạm {b} {v} mm³ khi còn {d} mm:", why)
        if not why or v > 6:
            fail("bước", x, a, "đâm vào", b, v, "mm³")

if __name__ == "__main__":
    book()
    arrows()
    bends()
    seats()
    if "--nhanh" not in sys.argv:
        clear()
    print("LỖI:", len(bad))
    sys.exit(bool(bad))
