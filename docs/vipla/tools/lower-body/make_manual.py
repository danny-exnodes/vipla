"""Sách lắp ráp từng bước của VPII Tusker, A4 ngang, kể bằng hình như sách của Bandai và LEGO: mỗi bước một hình nét, ô mảnh cần lấy, mảnh đang lắp viền cam, mũi tên đỏ chỉ chiều đưa vào và chiều xoay. Chữ chỉ có ở chỗ phải lưu ý mạnh.

    "$VIPLA_PY" docs/vipla/tools/lower-body/view_prep.py          (nếu mẫu đổi)
    "$VIPLA_PY" docs/vipla/tools/lower-body/make_manual.py [--only 1,24,84]      → <bộ>/drawings/VPII-Tusker-step-by-step.pdf và bản nhẹ -light.pdf

--only: chỉ dựng vài công đoạn (số thứ tự như sơ đồ lắp ghép A3), ra env/cache để xem nhanh; 0 = các tờ đầu sách. Chữ và dấu nhắc ở manual_text.py, chọn cảnh ở manual_scene.py, mũi tên và nhãn ở manual_panel.py, nét vẽ ở manual_draw.py.
Mọi mã, số lượng, chiều đưa vào lấy từ tệp mẫu. Hình giữ trong env/cache, chỉ vẽ lại khi đầu vào đổi. PDF in bằng Chrome."""
import argparse
import csv
import hashlib
import html
import json
import re
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

import parts as P

P.low()
import manual_panel as Q  # noqa: E402
import manual_scene as S  # noqa: E402
import manual_text as M  # noqa: E402

T, ORDER, PT, CODE, CACHE, IMG, code = S.T, S.ORDER, Q.PT, Q.CODE, Q.CACHE, Q.IMG, Q.code
PDF = P.OUT / "drawings/VPII-Tusker-step-by-step.pdf"
DATE = "25/12/2026"
CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe"
esc = html.escape
W, H, EDGE, TOP, GAP = 297, 210, 9, 22.5, 2.5                         # A4 ngang; lề; mép trên của phần hình; khe giữa các ô
BOX, NOTE = 17.0, 8.0                                                 # cao của ô mảnh cần lấy và của dòng lưu ý
STAGES = [(no, k) for no, k in enumerate([k for k, s in enumerate(T.STEPS) if s[1]], 1)]


# ------------------------------------------------------------------ chia bước, chia tờ
def keys(k):
    """Các hình của công đoạn k: số bước, việc ghép sẵn đứng trước, bỏ bước vẽ chung."""
    return [q for i in T.STEPS[k][1] for q in ((f"{i}a", i) if f"{i}a" in S.MADE else (i,)) if q not in M.SAME]


def number(key):
    return {S.PLUG: "✱2", f"{S.PLUG}a": "✱1"}.get(key) or "–".join(str(x) for x in (key, *[a for a, b in M.SAME.items() if b == key]))


def sheets(k):
    """Bốn hình một tờ. Tờ cuối còn một hoặc ba hình thì ô thừa vẽ cụm đã xong (khoá "xong")."""
    q = keys(k)
    o = [q[i:i + 4] for i in range(0, len(q), 4)]
    if len(o[-1]) in (1, 3):
        o[-1] = o[-1] + ["xong"]
    return o


def grid(n):
    """[(x, y, rộng, cao)] của n ô trên tờ."""
    w, h = W - 2 * EDGE, H - 10 - TOP
    a, b = (w - GAP) / 2, (h - GAP) / 2
    return [(EDGE + i * (a + GAP), TOP, a, h) for i in range(2)] if n == 2 else [(EDGE + (i % 2) * (a + GAP), TOP + (i // 2) * (b + GAP), a, b) for i in range(4)]


STEP, FRESH, SEQ = {}, {}, []                                         # {bước: cảnh}, {bước: mảnh lần đầu xuất hiện}, [(công đoạn, bước)]
_seen = set()
for _no, _k in STAGES:
    for _q in keys(_k):
        s_ = STEP[_q] = S.Step(_q, _k)
        FRESH[_q] = [n for n in dict.fromkeys([*s_.live, *s_.base]) if n not in _seen]
        _seen |= set(FRESH[_q])
        SEQ.append((_no, _q))
if _lost := set(P.MAN) - _seen:
    raise SystemExit(f"DỪNG: khối không xuất hiện trong hình nào: {sorted(_lost)}")


def came_from(key):
    """(công đoạn làm ra cụm đang đưa vào, công đoạn làm ra cụm nhận): số đỏ gắn vào cụm được lấy lại từ công đoạn trước; None nếu là việc đang làm dở."""
    i = next(j for j, q in enumerate(SEQ) if q[1] == key)
    no, s = SEQ[i][0], STEP[key]
    last = lambda ns: max((n for n, q in SEQ[:i] if set(STEP[q].live) & ns), default=None)
    before = {*STEP[SEQ[i - 1][1]].base, *STEP[SEQ[i - 1][1]].live} if i else set()
    a = last(set(s.live)) if not set(FRESH[key]) & set(s.live) and not s.push and key != 124 else None
    b = last(set(s.base)) if s.base and not set(FRESH[key]) & set(s.base) and not set(s.base) & before else None
    return a if a != no and not set(s.live) <= before else None, b if b != no else None


# ------------------------------------------------------------------ biểu tượng, lưu ý
ICON = dict(
    bam='<path d="M2 14h7v3l-1.2 2h8.4L15 17v-3h7v8H2z"/><path d="M10 2h4v9.5l1.8 3.2L12 18.4l-3.8-3.7L10 11.5z"/><path d="M5 10.5L2.6 8.8M19 10.5l2.4-1.7M6.6 6.6L5 4M17.4 6.6L19 4" stroke="currentColor" stroke-width="1.5" fill="none"/>',
    ep='<path d="M9 1.5h6v8h4.2L12 17 4.8 9.5H9z"/><path d="M2 18.6h20V22H2z"/>',
    lat='<path d="M3.6 10a9 9 0 0 1 15.4-3.4M20.4 14A9 9 0 0 1 5 17.4" fill="none" stroke="currentColor" stroke-width="2.6"/><path d="M21.6 1.8v7.4h-7.4zM2.4 22.2v-7.4h7.4z"/>',
    tay='<path d="M7 12.4V5.6a1.45 1.45 0 0 1 2.9 0V11h.5V3.4a1.45 1.45 0 0 1 2.9 0V11h.5V4.6a1.45 1.45 0 0 1 2.9 0V12h.5V7.6a1.4 1.4 0 0 1 2.8 0V15c0 4.4-2.6 7.4-6.6 7.4-3.4 0-5-1.6-6.6-4.4L3.4 13.4a1.45 1.45 0 0 1 2.4-1.6z"/>',
    zero='<path d="M3 11h18v11H3zM1 14h22v3H1z"/><path d="M6 6.4a2.6 2.6 0 0 1 5.2 0V11H6z"/><path d="M8.6 6.4H21" stroke="currentColor" stroke-width="2.6"/>',
    giu='<path d="M12 1.6L23.4 22H.6z"/><path d="M12 8.4v7M12 17.4v2.4" stroke="#fff" stroke-width="2.4"/>')
icon = lambda k: f'<svg viewBox="0 0 24 24" fill="currentColor">{ICON[k]}</svg>'
sign = lambda k, t="": f'<span class="ic {k}">{icon(k)}{f"<b>{t}</b>" if t else ""}</span>'
turned = lambda a, b: abs((a[0] - b[0] + 180) % 360 - 180) >= 55 or a[1] * b[1] < 0


def signs(key):
    """Biểu tượng của bước: servo về 0, ép, bấm, giữ tay. Tư thế khớp có ô hình riêng (manual_panel.bend)."""
    s, o = STEP[key], []
    if key in M.ZERO:
        o.append(sign("zero", "0°"))
    if key in M.PRESS or s.src.get("press_fit"):
        o.append(sign("ep"))
    if s.src.get("snap"):
        o.append(sign("bam"))
    if key in M.HAND:
        o.append(sign("tay", f"→ {M.HAND[key]}"))
    return o


BUY = list(csv.DictReader(open(P.OUT / "print/buy-list.csv", encoding="utf-8-sig", newline="")))
BUY_OF = {n: b for b in BUY for n in b["khoi"].split()}
REAM = {c: m.groups() for b in BUY if (m := re.search(r"lỗ trong (\S+) .*?dao (Ø\d+(?:,\d+)?)", b["ghi_chu"])) for c in b["ma"].split()}      # {mã chốt: (mảnh có lỗ, cỡ dao)}


WAIT = {n for b in BUY if "KHÔNG MUA" in b["ghi_chu"] for n in b["khoi"].split()} | set(P.HOLD)                    # chưa in, chưa mua: còn chờ thử servo


def note(key):
    """Lưu ý mạnh của bước, một dòng; rỗng nếu không có."""
    o = [M.WARN[key]] if key in M.WARN else []
    if c := [REAM[x] for n in FRESH[key] for x in CODE[n].values() if x in REAM]:
        o.append(f"Doa lỗ trong {c[0][0]} bằng dao {c[0][1]} trước khi ép.")
    if STEP[key].src.get("ok", True) is not True:
        o.append("Kẹt thì giũa nhẹ, đừng ép mạnh.")
    return re.sub(r"\{(\w+)\}", lambda m: f"<b>{code(m[1])}</b>", " ".join(o))


# ------------------------------------------------------------------ ô mảnh cần lấy
BAN = {}
for _b in json.loads((P.OUT / "print/plates.json").read_text(encoding="utf-8"))["ban"]:
    for _c in _b["manh"]:
        BAN.setdefault(_c, []).append(_b["ban"])


def short(b):
    """Tên bàn in cho gọn: ban-den-05 → đen 5."""
    t, n = b.replace("ban-cho-servo-", "chờ ").replace("ban-", "").replace("trang", "trắng").replace("den", "đen").rsplit("-", 1)
    return f"{t} {int(n)}"


def size_of(n):
    """Quy cách ngắn của món mua, lấy từ buy-list.csv."""
    b = BUY_OF[n]
    q, k = b["quy_cach"].split(", "), b["loai"]
    t = {"servo": q[0].split()[-1], "ổ bi": q[0].split(":")[0], "tay quay servo": q[0].replace("tròn ", ""), "chốt bi": "bi Ø3 – " + q[-1].split()[-2], "dây thép": q[0], "thanh thép dẹt": q[0], "ống giá đỡ": "10 × 10"}.get(k)
    t = t or ("chốt bậc Ø3" if "bậc" in q[0] else q[0].replace("bộ 4 đoạn", "4 đoạn"))
    return t.replace(" mm", "").replace(" × ", "\u00a0×\u00a0")


def place(n):
    if PT[n]["group"] in ("S", "CK"):
        return size_of(n)
    return " + ".join(dict.fromkeys(short(x) for x in sorted({b for c in CODE[n].values() for b in BAN.get(c, [])})))


tag = lambda n: f'<b class="c {PT[n]["group"]}">{code(n)}</b>'


def times(k):
    """Công đoạn này làm hai lần (trái rồi phải)? Cảnh vẽ cả hai bên, hoặc công đoạn có cả mảnh đơn, thì số lượng ghi ở từng mảnh."""
    two = {PT[n]["copies"] == 2 for x in keys(k) for n in STEP[x].src.get("parts", ())}
    return two == {True} and not any(set(STEP[x].live) & STEP[x].twin for x in keys(k))


def parts_box(ns, twice):
    o = "".join(f'<span class="part"><img src="{(IMG / f"manh-{n}.png").as_uri()}"><span class="r">{tag(n)}<em>×{1 if twice else PT[n]["copies"]}</em></span><small class="{"wait" if n in WAIT else ""}">{esc(place(n))}</small></span>' for n in ns)
    return f'<div class="box">{o}</div>'


# ------------------------------------------------------------------ dựng hình của một công đoạn
def sizes(k):
    """{bước: (rộng, cao) của hình}."""
    o = {}
    for sh in sheets(k):
        for x, (_, _, w, h) in zip(sh, grid(len(sh))):
            o[x] = (w - 0.7, h - 0.7) if x == "xong" else (w - 0.7, h - 0.7 - BOX * bool(FRESH[x]) - NOTE * bool(note(x)))
    return o


def job(a):
    """Một công đoạn: chọn hướng nhìn rồi dựng mọi hình. Kết quả giữ theo khoá của đầu vào."""
    no, k = a
    q, size = keys(k), sizes(k)
    need = sorted({n for x in q for n in (*STEP[x].base, *STEP[x].live)})
    n_ic = {x: len(signs(x)) + 1 for x in q}                         # luôn chừa một chỗ cho dấu xoay mô hình
    big = lambda ns: [max(ns, key=lambda n: (PT[n]["group"] == "S", P.mesh(n).area))]
    say = {x: list(dict.fromkeys([*FRESH[x], *re.findall(r"\{(\w+)\}", M.WARN.get(x, "")), *(STEP[x].live if len(STEP[x].live) == 1 else []), *(big(STEP[x].live) if x != 124 and set(STEP[x].live) <= STEP[x].twin and not set(STEP[x].live) & set(FRESH[x]) else [])])) for x in q}      # ghi mã: mảnh mới, mảnh đi một mình, mảnh được nhắc trong lưu ý, và cụm có bản trái, bản phải khác nhau
    h = hashlib.sha256(Q.VER.encode() + repr([(x, say[x], came_from(x), n_ic[x]) for x in q]).encode() + repr([(n, CODE[n]) for n in need]).encode() + repr(size).encode())
    for n in need:
        h.update((P.CACHE / f"mesh/{n}.npz").read_bytes())
    f, key = CACHE / f"cd{no:02d}.json", h.hexdigest()[:16]
    if f.exists() and (o := json.loads(f.read_text(encoding="utf-8")))["key"] == key:
        return o
    for n in {n for x in q for n in FRESH[x]}:
        Q.thumb(n)
    pick = S.choose([S.options(Q.ME, STEP[x], size[x]) for x in q])
    o = dict(key=key, no=no, k=k, panels={})
    for x, (f_, v, xs, _) in zip(q, pick):
        o["panels"][str(x)] = dict(Q.panel(x, k, size[x], v, xs, say[x], came_from(x), n_ic[x], not FRESH[x]), view=v, cost=round(float(f_), 2))
    if "xong" in size:
        Q.whole(f"xong-{no}", STEP[q[-1]].done(), pick[-1][1], size["xong"])
    Q.locate(f"cho-{no}", {n for x in q for n in STEP[x].live})
    Q.ME.maps.clear()
    f.write_text(json.dumps(o, ensure_ascii=False), encoding="utf-8")
    print("công đoạn", no, T.STEPS[k][0], [(x, tuple(v["view"]), v["cost"], *v["missed"]) for x, v in o["panels"].items()], flush=True)
    return o


# ------------------------------------------------------------------ trang
CSS = """
@font-face{font-family:BVP;font-weight:400;src:url(FONT/BeVietnamPro-Regular.ttf)}@font-face{font-family:BVP;font-weight:500;src:url(FONT/BeVietnamPro-Medium.ttf)}
@font-face{font-family:BVP;font-weight:600;src:url(FONT/BeVietnamPro-SemiBold.ttf)}@font-face{font-family:BVP;font-weight:800;src:url(FONT/BeVietnamPro-ExtraBold.ttf)}
@page{size:297mm 210mm;margin:0}*{box-sizing:border-box;margin:0}body{font:400 8.6pt/1.4 BVP;color:#131418;-webkit-print-color-adjust:exact}
section{position:relative;width:297mm;height:210mm;overflow:hidden;break-after:page;background:#fff}
header{position:absolute;left:9mm;right:9mm;top:5.5mm;height:14.5mm;display:flex;align-items:center;gap:4mm;border-bottom:.8mm solid #131418}
header .no{height:14.5mm;min-width:17mm;padding:0 2.5mm;background:#d3202a;color:#fff;font-weight:800;font-size:23pt;line-height:14.5mm;text-align:center}
header h1,header h2{font-size:11pt;font-weight:600}header .r{margin-left:auto;display:flex;align-items:center;gap:3mm;height:100%}header .x{font-weight:800;font-size:23pt;line-height:1}header .lr{font-size:8pt;font-weight:600;line-height:1.2}
header .r img{height:13.9mm;display:block}
footer{position:absolute;left:9mm;right:9mm;bottom:4mm;display:flex;justify-content:space-between;font-size:6.4pt;color:#66717c}footer span:last-child{font-size:9pt;font-weight:600;color:#131418;line-height:1}
.p{position:absolute;border:.35mm solid #aeb8c1;background:#fff}.im{position:absolute;left:0}.im>img{width:100%;height:100%;display:block}svg.o{position:absolute;left:0;top:0;width:100%;height:100%;overflow:visible;font-family:BVP}
.n{position:absolute;left:0;top:0;font-weight:800;font-size:23pt;line-height:12mm;height:12mm;padding:0 2.4mm;min-width:15mm;text-align:center;background:#fff}
.n.long{font-size:15pt}.n.in{height:17mm;line-height:16.6mm;min-width:19mm;position:static;flex:none}
.n.ok{color:#fff;background:#2c7a4b;padding:1.6mm;min-width:0;width:12mm}.n.ok svg{width:8.8mm;height:8.8mm;display:block}
.top{position:absolute;left:0;right:0;top:0;height:17mm;display:flex;background:#fff}.box{background:#dbe9f4;border:.35mm solid #7fa3c0;border-radius:1.6mm;margin:.9mm 0;padding:.3mm .7mm;display:flex;gap:.6mm}
.part{width:23.4mm;display:block;text-align:center;line-height:1.1}.part img{width:20mm;height:8.8mm;max-width:100%;object-fit:contain;display:block;margin:0 auto;mix-blend-mode:multiply}.part .r{display:block;font-size:6.6pt;line-height:1.3;white-space:nowrap}.part em{font-style:normal;font-weight:800;margin-left:.9mm}.part small{display:block;font-size:5.5pt;color:#46505a;white-space:nowrap}.part small.wait{color:#b3261e}
.w{position:absolute;left:0;right:0;bottom:0;height:8mm;background:#fdecea;border-top:.35mm solid #d3202a;display:flex;align-items:center;gap:1.8mm;padding:0 2.2mm;font-size:8.6pt;font-weight:500;line-height:1.15}.w svg,.warn svg{width:5.4mm;height:5.4mm;flex:none;color:#d3202a}
.sg{position:absolute;display:flex}.ic{width:8.8mm;height:8.8mm;margin:.3mm;background:#fff;border:.4mm solid #131418;border-radius:1.4mm;display:flex;flex-direction:column;align-items:center;justify-content:center}.ic svg{width:6.6mm;height:6.6mm}.ic b{font-size:6.6pt;line-height:1;font-weight:800;margin-top:.2mm;white-space:nowrap}.ic b{order:2}.ic:has(b) svg{width:4.7mm;height:4.7mm}
.ic.lat,.ic.tay,.ic.zero{background:#ffc53d}
.c{font-weight:600;white-space:nowrap}.c.A{color:#2f5480}.c.G{color:#8a5f10}.c.H{color:#131418}.c.S{color:#b3261e}.c.CK{color:#4c5660}
.mini{position:absolute;border:.35mm solid #131418;background:#fff}.mini img{width:100%;height:100%;display:block}.mini i{position:absolute;border:.45mm solid #d3202a}
.cover .l{position:absolute;left:0;top:0;bottom:0;width:150mm;background:#e9edf0}.cover .l img{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);height:196mm}.cover .t{position:absolute;left:164mm;right:16mm;top:24mm;bottom:16mm;display:flex;flex-direction:column}
.cover .t h1{font-size:40pt;font-weight:800;line-height:1.05;margin-top:12mm}.cover .t h2{font-size:17pt;font-weight:500;margin-top:2mm}.cover .f{display:flex;gap:9mm;margin-top:14mm}.cover .f b{display:block;font-size:26pt;font-weight:800;line-height:1.1}.cover .f span{font-size:9.5pt}
.warn{display:flex;gap:2.4mm;align-items:center;background:#fdecea;border:.35mm solid #d3202a;padding:2.4mm 3mm;font-size:9.5pt;font-weight:500;line-height:1.35}.cover .warn{margin-top:auto}
.head{position:absolute;left:9mm;top:8mm;font-size:17pt;font-weight:800}
.lg{position:absolute;left:9mm;right:9mm;top:21mm;display:grid;grid-template-columns:repeat(4,1fr);gap:3mm}.lg div.k{border:.35mm solid #aeb8c1;height:35mm;display:flex;flex-direction:column;align-items:center;justify-content:space-between;padding:2mm 2mm 2.4mm;text-align:center;font-size:9pt;font-weight:500;line-height:1.25}.lg .g{flex:1;display:flex;align-items:center;justify-content:center}.lg .ic{transform:scale(1.9)}.lg .warn{text-align:left}
.pre{position:absolute;left:9mm;right:9mm;bottom:12mm;display:grid;grid-template-columns:1fr 1fr 1fr;gap:3mm}
.ch{position:absolute;left:9mm;right:9mm;top:20mm;bottom:11mm;display:grid;grid-template-columns:repeat(6,1fr);grid-template-rows:repeat(3,1fr);gap:2.5mm}.ch div{border:.35mm solid #aeb8c1;position:relative;padding:1.6mm 2mm;font-size:8pt;font-weight:600;line-height:1.2}.ch img{position:absolute;left:1mm;right:1mm;bottom:7mm;width:calc(100% - 2mm);height:36mm;object-fit:contain}.ch .s{position:absolute;left:2mm;right:2mm;bottom:1.4mm;display:flex;justify-content:space-between;font-weight:500}.ch .s b{background:#d3202a;color:#fff;padding:.2mm 1.4mm;font-weight:800}
.cat{position:absolute;left:9mm;top:19mm;width:279mm;display:grid;grid-template-columns:repeat(13,1fr);grid-auto-rows:16.4mm;gap:0}.cat .part{width:auto;padding:.3mm;border:.2mm solid #d5dbe0}.cat .part.wait{background:#fdecea}.cat .hd{background:#131418;color:#fff;font-size:7pt;font-weight:500;line-height:1.15;padding:2mm 1.6mm}.cat .hd b{display:block;font-size:10.5pt;font-weight:800}.cat .hd.wait{background:#d3202a}
.tip{position:absolute;right:9mm;top:6mm;padding:1.4mm 2.4mm;font-size:8.6pt}
""".replace("FONT", (P.ROOT / "docs/vipla/brand/guideline/fonts").as_uri())


def stage_pages(o, chapter, last):
    """Các tờ của một công đoạn. last = {khối: hướng nhìn của hình gần nhất có nó}, để biết khi nào phải xoay mô hình. chapter = (tên, tờ đầu chương?)."""
    no, k = o["no"], o["k"]
    twice = times(k)
    pages, size = [], sizes(k)
    for i, sh in enumerate(sheets(k)):
        body = []
        for x, (cx, cy, cw, ch) in zip(sh, grid(len(sh))):
            iw, ih = size[x]
            put = lambda s: body.append(f'<div class="p" style="left:{cx:.2f}mm;top:{cy:.2f}mm;width:{cw:.2f}mm;height:{ch:.2f}mm">{s}</div>')
            if x == "xong":
                put(f'<div class="im" style="top:0;width:{iw:.2f}mm;height:{ih:.2f}mm"><img src="{(IMG / f"xong-{no}.jpg").as_uri()}"></div><span class="n ok"><svg viewBox="0 0 24 24"><path d="M3 12.5l6 6L21 5.5" fill="none" stroke="#fff" stroke-width="4"/></svg></span>')
                continue
            q, s, new, warn = o["panels"][str(x)], STEP[x], FRESH[x], note(x)
            was = Counter(last[n] for n in s.base if n in last).most_common(1)
            ic = ([sign("lat")] if was and turned(was[0][0], q["view"]) else []) + signs(x)
            last.update(dict.fromkeys((*s.base, *s.live), tuple(q["view"])))
            t = number(x)
            num = lambda c: f'<span class="n {c} {"long" if len(t) > 4 else ""}">{t}</span>'
            put((f'<div class="top">{num("in")}{parts_box(new, twice)}</div>' if new else "")
                + f'<div class="im" style="top:{BOX * bool(new):.2f}mm;width:{iw:.2f}mm;height:{ih:.2f}mm"><img src="{(IMG / f"{x}.jpg").as_uri()}">{q["mini"]}<svg class="o" viewBox="0 0 {iw:.2f} {ih:.2f}">{q["svg"]}</svg>'
                + (f'<span class="sg" style="left:{q["icons"][0]:.2f}mm;top:{q["icons"][1]:.2f}mm;width:{(len(signs(x)) + 1) * Q.ICON_W:.2f}mm;{"justify-content:flex-end" if q["icons"][0] > iw / 2 else ""}">{"".join(ic)}</span>' if ic else "") + "</div>"
                + ("" if new else num("")) + (f'<div class="w">{icon("giu")}<span>{warn}</span></div>' if warn else ""))
        h = "h1" if chapter[1] and not i else "h2"
        pages.append(f'<header><span class="no">{no}</span><{h}>{esc(chapter[0])}</{h}><span class="r">' + ('<span class="x">×2</span><span class="lr">trái<br>phải</span>' if twice else "") + f'<img src="{(IMG / f"cho-{no}.png").as_uri()}"></span></header>' + "".join(body))
    return pages


def chapters():
    """[(tên, [công đoạn])]."""
    o, no = [], {k: n for n, k in STAGES}
    for k, s in enumerate(T.STEPS):
        if not s[1]:
            t = re.sub(r" \(.*\)$", "", s[0])
            o.append((t[0] + t[1:].lower(), []))
        else:
            o[-1][1].append(no[k])
    return o


def front(first):
    """Bìa, ký hiệu, các phần, bàn in, món mua. first = {công đoạn: số tờ}."""
    logo = (P.ROOT / "docs/vipla/brand/logo/v2/files/vipla-logo_dark.svg").as_uri()
    n_all = sum(PT[n]["copies"] for n in PT)
    o = [f'<div class="cover"><div class="l"><img src="{(P.CACHE / "img/cover/front.png").as_uri()}"></div><div class="t"><img src="{logo}" style="height:26mm;align-self:flex-start"><h1>VPII Tusker</h1><h2>Sách lắp ráp từng bước</h2><div class="f"><span><b>{len(STAGES)}</b>công đoạn</span><span><b>{max(i for _, i in SEQ if isinstance(i, int) and i != S.PLUG)}</b>bước</span><span><b>{n_all}</b>mảnh</span></div><div class="warn">{icon("giu")}<span>Mô hình máy tính: chưa in, chưa lắp thử. Hình vẽ theo servo STS3032 và SCS0009, sẽ vẽ lại nếu đổi sang SG90. Bản {DATE}.</span></div></div></div>']
    arrow = lambda d, extra="": f'<svg width="34mm" height="16mm" viewBox="0 0 34 16">{extra}{d}</svg>'
    A = Q.Ink(34, 16)
    A.arrow([(5, 8), (27, 8)], 1.6, 5)
    B = Q.Ink(34, 16)
    B.arrow([(8, 12), (8, 3)], 1.6, 5)
    B.num((8, 12), (0, -1), 1)
    B.arrow([(15, 4), (28, 4)], 1.6, 5)
    B.num((15, 4), (1, 0), 2)
    C = Q.Ink(34, 16)
    C.arrow([(3, 8), (15, 8)], 1.6, 5)
    C.guide((16.5, 8), (30, 8))
    a = np.radians(np.linspace(200, 345, 18))
    E_ = Q.Ink(34, 16)
    E_.arrow(np.c_[17 + 11 * np.cos(a), 13 + 9 * np.sin(a)], 1.6, 5)
    pill = lambda t, c: f'<svg width="34mm" height="12mm" viewBox="0 0 34 12"><rect x="7" y="3" width="20" height="6.4" rx="1.2" fill="{c}"/><text x="17" y="7.7" font-size="4.3" font-weight="600" text-anchor="middle" fill="#fff" font-family="BVP">{t}</text></svg>'
    tile = lambda g, t: f'<div class="k"><span class="g">{g}</span>{t}</div>'
    zoom = '<svg width="34mm" height="18mm" viewBox="0 0 34 18"><rect x="8" y="1" width="18" height="16" fill="#fff" stroke="#131418" stroke-width=".6"/><path d="M12 15l2-11h6l3 11z" fill="#dfe3e7" stroke="#8b949c" stroke-width=".4"/><rect x="13" y="8" width="8" height="6" fill="none" stroke="#d3202a" stroke-width=".9"/></svg>'
    live = '<svg width="34mm" height="18mm" viewBox="0 0 34 18"><path d="M3 15l3-11h7l3 11z" fill="#dfe3e7" stroke="#8b949c" stroke-width=".4"/><path d="M20 14l2-9h7l2 9z" fill="#80a0c4" stroke="#f06a0a" stroke-width="1.5"/></svg>'
    o.append('<div class="head">Ký hiệu</div><div class="lg">' + "".join((
        tile(live, "Viền cam: đang lắp. Xám: đã có"), tile(arrow("".join(A.o)), "Đưa vào theo chiều này"), tile(arrow("".join(B.o)), "Đi đường gãy, đúng thứ tự"), tile(arrow("".join(C.o)), "Nét đứt: tới chỗ nằm"),
        tile(arrow("".join(E_.o)), "Xoay theo chiều này"), tile(pill("G11/G12", Q.PILL["G"]), "Mã mảnh: số lẻ bên phải, số chẵn bên trái"), tile('<span class="no" style="background:#d3202a;color:#fff;font-weight:800;font-size:19pt;padding:0 3mm">14</span>', "Cụm đã lắp ở công đoạn 14"), tile(zoom, "Khung đỏ: chỗ đang phóng to"),
        tile(sign("bam"), "Ấn tới khi bấm khớp"), tile(sign("ep"), "Ép chặt"), tile(sign("lat"), "Xoay mô hình lại như hình"), tile(f'<span style="position:relative;width:21mm;height:21mm;border:.35mm solid #131418"><img src="{(IMG / "legend.png").as_uri()}" style="width:100%"><svg class="o" viewBox="0 0 {Q.BEND} {Q.BEND}">{Q.bend(STEP[76], "legend")}</svg></span>', "Gập khớp tới góc này rồi giữ"),
        tile(sign("tay", "→ 67"), "Còn tuột: giữ tay tới bước 67"), tile(sign("zero", "0°"), "Đưa servo về 0° trước"), tile('<b style="font-size:27pt;font-weight:800">×2</b>', "Làm bên trái như hình, rồi bên phải là ảnh gương"), tile(f'<span style="color:#d3202a">{icon("giu").replace("<svg", "<svg width=13mm height=13mm")}</span>', "Đọc kỹ rồi mới làm"),
    )) + '</div><div class="pre">' + "".join(f'<div class="warn">{icon("giu")}<span>{t}</span></div>' for t in (
        "Không keo, không ốc vít.", f"Chữ đỏ «chờ …» dưới hình mảnh: chưa in, còn chờ thử servo ({len(P.HOLD)} loại).", "Che chốt, lỗ và ngàm trước khi sơn.")) + "</div>")
    cells = "".join(f'<div>{esc(t)}<img src="{(IMG / f"chuong-{i}.jpg").as_uri()}"><span class="s"><b>{L[0]}{f"–{L[-1]}" if len(L) > 1 else ""}</b><span>trang {first.get(L[0], "?")}</span></span></div>' for i, (t, L) in enumerate(chapters(), 1))
    o.append(f'<div class="head">Các phần</div><div class="ch">{cells}</div>')
    return o + catalog()


def catalog():
    """Bảng mảnh bằng hình: mảnh in xếp theo bàn in, món mua xếp theo loại. Mỗi loại một hình; chữ đỏ = còn chờ thử servo."""
    kind = {c: n for n in CODE for c in CODE[n].values()}
    cells = []
    for b in json.loads((P.OUT / "print/plates.json").read_text(encoding="utf-8"))["ban"]:
        g = {}
        for c in b["manh"]:
            g.setdefault(kind[c], []).append(c)
        cells.append(f'<span class="hd {"wait" if "cho" in b["ban"] else ""}">Bàn in<b>{esc(short(b["ban"]))}</b></span>')
        cells += [cell(n, "/".join(sorted(c, key=lambda x: int(re.sub(r"\D", "", x)))), "", "") for n, c in g.items()]
    for t in dict.fromkeys(b["loai"] for b in BUY):
        wait = any(set(b["khoi"].split()) & WAIT for b in BUY if b["loai"] == t)
        cells.append(f'<span class="hd {"wait" if wait else ""}">Mua<b>{esc(t)}</b></span>')
        cells += [cell(n, code(n), f'×{PT[n]["copies"]}', size_of(n)) for b in BUY if b["loai"] == t for n in b["khoi"].split()]
    o, cap = [], 13 * 11
    while cells:
        q = cells[:cap]
        while len(cells) > cap and 'class="hd' in q[-1]:             # tên nhóm không đứng một mình ở cuối tờ
            q.pop()
        cells = cells[len(q):]
        o.append(f'<div class="head">Bảng mảnh</div><div class="warn tip">{icon("giu")}Nền đỏ: chưa in, chưa mua, còn chờ thử servo</div><div class="cat">{"".join(q)}</div>')
    return o


def cell(n, c, q, t):
    return f'<span class="part {"wait" if n in WAIT else ""}"><img src="{(IMG / f"manh-{n}.png").as_uri()}"><span class="r"><b class="c {PT[n]["group"]}">{c}</b>{f"<em>{q}</em>" if q else ""}</span>{f"<small>{esc(t)}</small>" if t else ""}</span>'


def back():
    return ['<div class="cover">' + "".join(f'<img src="{(P.CACHE / f"img/cover/{f}.png").as_uri()}" style="position:absolute;height:186mm;top:10mm;left:{x}mm">' for f, x in (("front", 42), ("back", 164))) + "</div>"]


def chapter_art():
    """Hình của từng phần cho tờ "Các phần" (cụm lớn nhất làm ra trong phần đó; phần cuối là cả robot) và hình nhỏ của mọi mảnh."""
    for n in P.MAN:
        Q.thumb(n)
    C = chapters()
    for i, (_, L) in enumerate(C, 1):
        s = max((STEP[x] for no in L for x in keys(dict(STAGES)[no])), key=lambda s: len(s.base) + len(s.live))
        f, it = IMG / f"chuong-{i}.jpg", s.done() if i < len(C) else [(n, m, True) for n, m in Q.robot()]
        key = hashlib.sha256((Q.VER + repr([(n, np.round(m, 3).tolist()) for n, m, *_ in it])).encode() + b"".join((P.CACHE / f"mesh/{n}.npz").read_bytes()[:4096] for n, *_ in it)).hexdigest()
        t = f.with_suffix(".txt")
        if not (f.exists() and t.exists() and t.read_text() == key):
            Q.whole(f"chuong-{i}", it, (40, 18), (42, 36), (2, 2), 1.6)
            t.write_text(key)


def light(f, src):
    """Bản nhẹ để gửi: ảnh thu nhỏ còn 72 %, nén mạnh hơn."""
    d = CACHE / "img-nhe"
    d.mkdir(exist_ok=True)

    def one(m):
        p = Path(IMG / m[1])
        q = d / (p.stem + ".jpg")
        if not q.exists() or q.stat().st_mtime < p.stat().st_mtime:
            im = Image.open(p).convert("RGB")
            im.resize((round(im.width * 0.72), round(im.height * 0.72)), Image.LANCZOS).save(q, quality=62, optimize=True)
        return q.as_uri()
    f.write_text(re.sub(re.escape(IMG.as_uri()) + r"/([\w%.-]+\.jpg)", one, src), encoding="utf-8")


def book(pages, out, small=None):
    """HTML → PDF; trước đó đo xem có chữ nào tràn khỏi ô."""
    body = "".join(f'<section>{b}<footer><span>VPII Tusker · {DATE}</span><span>{i}</span></footer></section>' for i, b in enumerate(pages, 1))
    js = """<script>document.fonts.ready.then(()=>{let o=[];document.querySelectorAll('.top,.part,.w,.fit,.n,.ic,.lg .k,.warn,.ch div,.t,.cat,.cat .hd').forEach(e=>{let s=e.closest('section'),a=e.getBoundingClientRect(),b=s.getBoundingClientRect();if(e.scrollHeight>e.clientHeight+3||e.scrollWidth>e.clientWidth+3||a.bottom>b.bottom-30)o.push(s.querySelector('footer span:last-child').textContent+': '+e.className+' '+e.textContent.slice(0,50)+' '+(e.scrollHeight-e.clientHeight)+'/'+(e.scrollWidth-e.clientWidth))});document.title='TRAN '+o.length+' | '+o.join(' | ')})</script>"""
    f = CACHE / "sach.html"
    src = f'<!doctype html><html lang="vi"><meta charset="utf-8"><title>VPII Tusker: sách lắp ráp từng bước</title><style>{CSS}</style>{body}</html>'
    f.write_text(src, encoding="utf-8")
    g = CACHE / "do.html"
    g.write_text(src.replace("</html>", js + "</html>"), encoding="utf-8")
    run = lambda *a: subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={P.ROOT / 'env/cache/chrome-print'}", "--allow-file-access-from-files", "--virtual-time-budget=60000", *a], check=True, capture_output=True, timeout=600)
    t = re.search(r"<title>TRAN (\d+) \| (.*?)</title>", run("--dump-dom", g.as_uri()).stdout.decode("utf-8", "replace"), re.S)
    if not t:
        raise SystemExit("DỪNG: không đo được trang")
    print("ô tràn:", t[1], html.unescape(t[2])[:3000])
    out.parent.mkdir(parents=True, exist_ok=True)
    for a, b in ((f, out), (CACHE / "nhe.html", small)):
        if b:
            if b is small:
                light(a, src)
            run("--no-pdf-header-footer", "--generate-pdf-document-outline", f"--print-to-pdf={b}", a.as_uri())
            print(b, len(pages), "tờ", round(b.stat().st_size / 2 ** 20, 1), "MB")
    return int(t[1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    IMG.mkdir(parents=True, exist_ok=True)
    pick = [int(x) for x in a.only.split(",") if x]
    want = [s for s in STAGES if not pick or s[0] in pick]
    Q.base()                                                         # vẽ trước khi chia việc, để hai tiến trình không cùng ghi một tệp
    if len(want) > 3:
        sys.path.insert(0, str(Path(__file__).parent))                # bản R&D nạp kèm có thư mục riêng cũng chứa parts.py: tiến trình con phải thấy thư mục này trước
        with ProcessPoolExecutor(2) as pool:
            got = list(pool.map(job, want, chunksize=1))
    else:
        got = [job(s) for s in want]
    name = {n: (t, n == L[0]) for t, L in chapters() for n in L}
    whole = not pick or 0 in pick
    n0 = len(front({})) if whole else 0
    pages, last, first = [], {}, {}
    for o in got:
        first[o["no"]] = n0 + len(pages) + 1
        pages += stage_pages(o, name[o["no"]], last)
    if whole:
        chapter_art()
        pages = front(first) + pages + back()
    book(pages, CACHE / "xem.pdf" if pick else PDF, None if pick else PDF.with_stem(PDF.stem + "-light"))


if __name__ == "__main__":
    main()
