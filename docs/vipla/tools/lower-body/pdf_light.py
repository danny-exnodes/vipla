"""Bản nhẹ của một PDF do make_drawings.py sinh, để đưa lên Drive (công cụ nối Drive chỉ nhận tệp dưới khoảng 7 MB). Chỉ nén lại ảnh; chữ và nét vẽ giữ nguyên.

    "$VIPLA_PY" docs/vipla/tools/lower-body/pdf_light.py <vào.pdf> <ra.pdf> [--scale 0.85] [--quality 72] [--colors 48]

Chỉ đọc được PDF kiểu matplotlib (bảng xref cổ điển, không nén đối tượng). Đọc lại tệp ra: số tờ, số ảnh phải bằng tệp vào, nếu không thì dừng."""
import argparse
import re
import zlib
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image


def objects(b):
    """{số: (đầu, luồng hoặc None)} theo bảng xref, không dò chuỗi trong luồng nhị phân."""
    x = int(re.search(rb"startxref\s+(\d+)\s+%%EOF\s*$", b).group(1))
    m = re.match(rb"xref\s+0 (\d+)\s+", b[x:x + 40])
    rows = b[x + m.end():].split(b"\n", int(m.group(1)))[:int(m.group(1))]
    at = {i: int(r[:10]) for i, r in enumerate(rows) if r[17:18] == b"n"}
    raw = {}
    for i, p in at.items():
        h = re.match(rb"%d 0 obj\r?\n" % i, b[p:p + 30])
        raw[i] = p + h.end()
    num = lambda i: int(re.match(rb"\s*(\d+)", b[raw[i]:raw[i] + 30]).group(1))
    O = {}
    ends = sorted([*at.values(), x])
    for i, p in raw.items():
        stop = next(e for e in ends if e > p)
        s = b.find(b"stream\n", p, stop)
        L = re.search(rb"/Length (\d+) 0 R", b[p:s]) if s > 0 else None
        if L:
            O[i] = (b[p:s], b[s + 7:s + 7 + num(int(L.group(1)))], int(L.group(1)))
        else:
            O[i] = (b[p:b.rfind(b"endobj", p, stop)], None, None)
    return O, b[x:]


def indexed(head, data):
    """Ảnh bảng màu của matplotlib: (ảnh P)."""
    w, h = (int(re.search(rb"/%s (\d+)" % k, head).group(1)) for k in (b"Width", b"Height"))
    raw = np.frombuffer(zlib.decompress(data), np.uint8)
    bits = int(re.search(rb"/BitsPerComponent (\d+)", head).group(1))
    row = (w * bits + 7) // 8
    if len(raw) != h * (row + 1) or bits != 8:
        return None
    R, prev, out = raw.reshape(h, row + 1), np.zeros(row, np.uint8), np.empty((h, row), np.uint8)
    for y in range(h):
        f, line = R[y, 0], R[y, 1:]
        if f == 0:
            prev = line
        elif f == 2:
            prev = line + prev
        elif f == 1:
            prev = np.cumsum(line, dtype=np.uint64).astype(np.uint8)
        else:
            cur = np.zeros(row, np.int32)
            for k in range(row):
                a, u, c = (int(cur[k - 1]) if k else 0), int(prev[k]), (int(prev[k - 1]) if k else 0)
                pa, pb, pc = abs(u - c), abs(a - c), abs(a + u - 2 * c)
                cur[k] = (int(line[k]) + ((a + u) // 2 if f == 3 else a if pa <= pb and pa <= pc else u if pb <= pc else c)) & 255
            prev = cur.astype(np.uint8)
        out[y] = prev
    s = re.search(rb"/Indexed /DeviceRGB (\d+)\s*\(", head)
    pal, k, n = bytearray(), s.end(), (int(s.group(1)) + 1) * 3
    esc = {ord("n"): 10, ord("r"): 13, ord("t"): 9, ord("b"): 8, ord("f"): 12}
    while len(pal) < n:
        c = head[k]
        if c == 92:
            o = re.match(rb"[0-7]{1,3}", head[k + 1:k + 4])
            pal.append(int(o.group(0), 8) & 255 if o else esc.get(head[k + 1], head[k + 1]))
            k += 1 + (len(o.group(0)) if o else 1)
        else:
            pal.append(c)
            k += 1
    im = Image.fromarray(out)
    im.putpalette(bytes(pal))
    return im


def main():
    a = argparse.ArgumentParser()
    a.add_argument("src"), a.add_argument("dst")
    a.add_argument("--scale", type=float, default=0.85), a.add_argument("--quality", type=int, default=72), a.add_argument("--colors", type=int, default=48)
    a = a.parse_args()
    b = Path(a.src).read_bytes()
    O, tail = objects(b)
    n = [0, 0, 0]
    for i, (head, data, ln) in list(O.items()):
        if data is None or b"/Image" not in head:
            continue
        if b"DCTDecode" in head:
            im = Image.open(BytesIO(data))
            im = im.resize((max(1, round(im.width * a.scale)), max(1, round(im.height * a.scale))), Image.LANCZOS)
            o = BytesIO()
            im.save(o, "JPEG", quality=a.quality, subsampling=2, optimize=True, progressive=True)
            new, head2 = o.getvalue(), re.sub(rb"/Width \d+", b"/Width %d" % im.width, re.sub(rb"/Height \d+", b"/Height %d" % im.height, head))
            n[0] += 1
        elif b"/Indexed" in head and (im := indexed(head, data)) is not None:
            q = im.convert("RGB").quantize(a.colors, dither=Image.Dither.NONE)
            px = np.asarray(q)
            pal = np.array(q.getpalette()[:3 * (int(px.max()) + 1)], np.uint8).reshape(-1, 3)
            pal[pal.min(1) >= 249] = 255                                  # nền trắng phải trắng hẳn, không thành ô xám nhạt
            ways = {8: px.tobytes()}
            if len(pal) <= 16:
                even = np.pad(px, ((0, 0), (0, q.width % 2)))
                ways[4] = (even[:, ::2] << 4 | even[:, 1::2]).astype(np.uint8).tobytes()
            bits, new = min(((k, zlib.compress(v, 9)) for k, v in ways.items()), key=lambda t: len(t[1]))
            head2 = b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace [ /Indexed /DeviceRGB %d <%s> ] /BitsPerComponent %d /Filter /FlateDecode /Length %d 0 R >>\n" % (q.width, q.height, len(pal) - 1, pal.tobytes().hex().encode(), bits, ln)
            n[1] += 1
        else:
            n[2] += 1
            continue
        if len(new) + len(head2) < len(data) + len(head):
            O[i] = (head2, new, ln)
            O[ln] = (b"%d\n" % len(new), None, None)
    out, at = bytearray(b[:b.index(b"\n", 9) + 1]), {}
    for i in sorted(O):
        at[i] = len(out)
        head, data, _ = O[i]
        out += b"%d 0 obj\n" % i + head + (b"stream\n" + data + b"\nendstream\n" if data is not None else b"" if head.endswith(b"\n") else b"\n") + b"endobj\n"
    x, size = len(out), max(O) + 1
    out += b"xref\n0 %d\n" % size + b"".join(b"%010d 00000 n \n" % at[i] if i in at else b"0000000000 65535 f \n" for i in range(size))
    out += tail[tail.index(b"trailer"):tail.index(b"startxref")] + b"startxref\n%d\n%%%%EOF\n" % x
    Path(a.dst).write_bytes(out)
    O2, _ = objects(bytes(out))
    pages = lambda O: sum(re.search(rb"/Type /Page\b(?!s)", h) is not None for h, d, _ in O.values() if d is None)
    pics = lambda O: sum(b"/Subtype /Image" in h for h, d, _ in O.values() if d is not None)
    if (pages(O), pics(O)) != (pages(O2), pics(O2)) or not pages(O):
        raise SystemExit(f"DỪNG: tệp ra khác tệp vào: {pages(O)}/{pages(O2)} tờ, {pics(O)}/{pics(O2)} ảnh")
    print(a.dst, pages(O2), "tờ,", pics(O2), f"ảnh (JPEG {n[0]}, bảng màu {n[1]}, giữ nguyên {n[2]}); {len(b) / 1e6:.1f} -> {len(out) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
