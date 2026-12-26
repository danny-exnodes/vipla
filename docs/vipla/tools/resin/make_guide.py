"""Tài liệu kỹ thuật: in 3D bộ VPII Tusker trên Elegoo Saturn 4 Ultra bằng resin Jamghe ABS Art Engineer (PDF A4 dọc, tiếng Việt).

    "$VIPLA_PY" docs/vipla/tools/resin/make_guide.py      → armors/Tusker/whole-robot/drawings/VPII-Tusker-print-guide.pdf

Nội dung viết ở đây. Số liệu về bàn in, giá đỡ, mảnh thử đọc từ print/ (plates.json, plates-supported/check.json, supports.csv, test-pieces.csv), không gõ tay.
Con số về máy và resin đều kèm số nguồn trong ngoặc vuông, danh sách nguồn ở trang cuối. Chỗ chưa biết ghi dấu ?.
Hình: tự vẽ (SVG) và ảnh dựng của render_supports.py trong env/cache/whole-robot/drawings/supports/xem; không lấy hình của hãng."""
import csv
import json
import pathlib
import re
import subprocess

from PIL import Image, ImageChops

ROOT = pathlib.Path(__file__).resolve().parents[4]
B, W = ROOT / "docs/vipla/brand", ROOT / "docs/vipla/armors/Tusker/whole-robot"
TMP, XEM = ROOT / "env/cache/print-guide", ROOT / "env/cache/whole-robot/drawings/supports/xem"
OUT = W / "drawings/VPII-Tusker-print-guide.pdf"
CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe"
DATE = "25/12/2026"
TMP.mkdir(parents=True, exist_ok=True)
uri = lambda p: pathlib.Path(p).resolve().as_uri()
vn = lambda x, n=1: f"{x:.{n}f}".replace(".", ",")

# ------------------------------------------------------------------ số liệu của bộ in
PL = json.loads((W / "print/plates.json").read_text(encoding="utf-8"))
CK = json.loads((W / "print/plates-supported/check.json").read_text(encoding="utf-8"))
assert CK["dat"], "bàn có giá đỡ chưa đạt bộ kiểm"
rows = lambda f: list(csv.DictReader(open(W / "print" / f, encoding="utf-8-sig", newline="")))
SP, TP = rows("plates-supported/supports.csv"), rows("test-pieces/test-pieces.csv")
FIT = [r for r in SP if int(r["chan_tren_mat_ghep"]) and "in-thu" not in r["ban"]]
INFO = {b["ban"]: b for b in PL["in_truoc"] + PL["ban"]}
MAIN = [b for b in CK["ban"] if b.startswith("ban-")]
ML = sum(CK["ban"][b]["resin_cm3"] for b in MAIN)
N_MAIN, N_WAIT = sum(CK["ban"][b]["manh"] for b in MAIN), sum(len(b["manh"]) for b in PL["ban"] if "servo" in b["ban"])

# ------------------------------------------------------------------ nguồn
SRC = [
    ("m16", "Hãng", "Elegoo, sách hướng dẫn Saturn 4 Ultra 16K, bản V2", "https://123-3d.nl/pdf/DKI00322_Manual_EN.pdf (bản V1 chỉ khác một thông số: Rest Time After Retract mặc định 1 s, bản V2 ghi 1,2 s)"),
    ("m12", "Hãng", "Elegoo, sách hướng dẫn Saturn 4 Ultra (12K)", "https://3dprinteq.dk/wp-content/uploads/01-User-Manual-For-Saturn-4-Ultra-English-Version.pdf"),
    ("wfm", "Hãng", "Elegoo Wiki, lỗi Foreign matter detected", "https://wiki.elegoo.com/en/saturn/saturn-4-ultra-16k/foreign-matter-detected"),
    ("wlv", "Hãng", "Elegoo Wiki, lỗi Auto-leveling failed", "https://wiki.elegoo.com/en/saturn/saturn-4-ultra-16k/self-test-auto-leveling-failed"),
    ("wx", "Hãng", "Elegoo Wiki, lỗi X-axis Motor Status, bản firmware B", "https://wiki.elegoo.com/en/saturn/saturn-4-ultra-16k/self-test-x-axis-motor-status"),
    ("wst", "Hãng", "Elegoo Wiki, màn hình đứng ở logo, hai loại bo mạch", "https://wiki.elegoo.com/en/saturn/touch-screen-is-stuck-at-elegoo-logo"),
    ("wtk", "Hãng", "Elegoo Wiki, lỗi Resin Tank khi tự kiểm", "https://wiki.elegoo.com/en/saturn/resin-tank-status-failure-during-self-test"),
    ("wms", "Hãng", "Elegoo Wiki, lỗi Mechanical sensor", "https://wiki.elegoo.com/en/saturn/saturn-4-ultra-16k/self-test-mechanical-sensor-error"),
    ("wht", "Hãng", "Elegoo Wiki, sấy ấm khay resin (16K)", "https://wiki.elegoo.com/en/saturn/saturn-4-ultra-16k-introduction-to-resin-preheating-function"),
    ("wpw", "Hãng", "Elegoo Wiki, màn hình cảm ứng không lên (viết cho bản 12K)", "https://wiki.elegoo.com/en/saturn/s4u-unable-to-power-on-touchcreen-not-work-after-powering-on"),
    ("wpb", "Hãng", "Elegoo Wiki, nút Print không bấm được", "https://wiki.elegoo.com/en/saturn/s-4-u-m-5-u-the-print-button-not-working"),
    ("wus", "Hãng", "Elegoo Wiki, USB và cách đặt tên tệp", "https://wiki.elegoo.com/troubleshooting/lcd-printer/usb-drive-not-inserted"),
    ("wwf", "Hãng", "Elegoo Wiki, kết nối Wi-Fi", "https://wiki.elegoo.com/en/saturn/saturn-4-ultra-16k/wifi-connection"),
    ("wnt", "Hãng", "Elegoo Wiki, gửi tệp in qua mạng (viết cho bản 12K)", "https://wiki.elegoo.com/en/how-to-enable-remote-printing-via-network-connection"),
    ("wuv", "Hãng", "Elegoo Wiki, đèn UV không sáng, thử màn LCD", "https://wiki.elegoo.com/en/saturn/saturn-4-ultra-16k/uv-light-does-not-turn-on"),
    ("wlc", "Hãng", "Elegoo Wiki, lỗi màn LCD", "https://wiki.elegoo.com/en/saturn/saturn-4-ultra-16k/lcd-display-failure"),
    ("wbp", "Hãng", "Elegoo Wiki, tấm in dùng được cho dòng Saturn 4", "https://wiki.elegoo.com/en/saturn/saturn-4-ultra/build-plate-compatibility-guide"),
    ("wns", "Hãng", "Elegoo Wiki, tiếng động lạ khi in", "https://wiki.elegoo.com/en/troubleshooting/lcd-printer/abnormal-noise-during-printing"),
    ("wfl", "Hãng", "Elegoo Wiki, thay màng, khay bắt ốc", "https://wiki.elegoo.com/en/saturn/release-film-replacement"),
    ("wfk", "Hãng", "Elegoo Wiki, thay bộ khung màng, khay cài bốn khoá", "https://wiki.elegoo.com/en/saturn/saturn-4-series-how-to-replace-the-release-film-kit"),
    ("wfw", "Hãng", "Elegoo Wiki, tải firmware", "https://wiki.elegoo.com/en/download-center/firmware/saturn"),
    ("wsl", "Hãng", "Elegoo Wiki, xuất tệp bằng SatelLite", "https://wiki.elegoo.com/lcd-slicing-software/elegoo-satellite-export-different-sliced-file-formats"),
    ("wrf", "Hãng", "Elegoo Wiki, hỏi đáp về resin", "https://wiki.elegoo.com/en/filaments-resins/resins/faq"),
    ("faq", "Hãng", "Elegoo, hỏi đáp dòng Saturn 4 (viết năm 2024, trước bản 16K)", "https://www.elegoo.com/en-gb/blogs/3d-printer-user-guide/saturn-4-series-frequently-asked-questions"),
    ("pfa", "Hãng", "Elegoo, màng PFA cho Saturn 4 Ultra", "https://www.elegoo.com/en-gb/collections/parts-accessories/products/elegoo-pfa-release-liner-for-saturn-2-3d-printer"),
    ("gs", "Hãng", "Elegoo, bắt đầu in resin", "https://www.elegoo.com/blogs/3d-printer-user-guide/getstarted-in-resin-printing"),
    ("cc", "Hãng", "CHITUBOX, chỉnh thông số in", "https://docs.chitubox.com/en-US/chitubox/latest/configure-print-settings"),
    ("cq", "Hãng", "CHITUBOX, bắt đầu nhanh", "https://docs.chitubox.com/en-US/chitubox/latest/quick-start"),
    ("cb", "Hãng", "CHITUBOX Basic V2, công cụ và dò đảo", "https://docs.chitubox.com/en-US/chitubox-basic/latest/ui-and-features/gadgets"),
    ("j26", "Hãng", "Jamghe, bảng kỹ thuật dòng Engineering, bản 23/04/2026", "https://cdn.shopify.com/s/files/1/0728/9120/3877/files/Engineering_Resin_TDS_20260423pdf.pdf"),
    ("j23", "Hãng", "Jamghe, bảng kỹ thuật Art Engineering, bản 2023, đo trên máy Mars 3", "https://filament2print.com/en/index.php?controller=attachment&id_attachment=2069"),
    ("j22", "Hãng", "Jamghe, bảng kỹ thuật ABS like Resin, bản 2022 (hãng gọi là ABS like, engineering like; coi là cùng loại vì độ bền kéo và độ cứng trùng nhau, dù độ bền va đập hai bảng ghi khác nhau)", "https://filament2print.com/en/index.php?controller=attachment&id_attachment=2071"),
    ("jsd", "Hãng", "Jamghe, phiếu an toàn hoá chất, bản 01/01/2026", "https://cdn.shopify.com/s/files/1/0728/9120/3877/files/3D_Printer_Resin-MSDS.pdf"),
    ("jw", "Hãng", "Jamghe, resin bị lợn cợn khi trời lạnh", "https://www.jamghe.com/blogs/news/how-to-solve-sandy-resin-and-use-well-in-winter"),
    ("me", "Nơi bán", "Meme 3D, thông số nhựa Art Engineering cho Saturn 4 Ultra", "https://www.meme3d.com/thong-so-nhua-may-in-3d-resin-elegoo-kiem-tra-do-phoi-sang/"),
    ("fl", "Hãng", "Formlabs, hoàn thiện sau in", "https://formlabs.com/support/SLA-basic-finishing/"),
    ("fld", "Hãng", "Formlabs, bỏ resin thừa", "https://formlabs.com/support/Disposing-of-resin/"),
    ("sir", "Hãng", "Siraya Tech, hướng dẫn resin Blu", "https://siraya.tech/pages/blu-user-guide"),
    ("sit", "Hãng", "Siraya Tech, mẫu thử phơi sáng", "https://siraya.tech/pages/siraya-tech-test-model"),
    ("lq", "Hãng", "Liqcreate, bù co trong CHITUBOX", "https://www.liqcreate.com/supportarticles/chitubox-shrinkage-compensation-resin/"),
    ("ni", "Cơ quan y tế", "NIOSH 2024-103, an toàn khi in 3D", "https://www.cdc.gov/niosh/docs/2024-103/pdfs/2024-103.pdf"),
    ("nih", "Cơ quan y tế", "NIH (Mỹ), quy trình an toàn in SLA", "https://ors.od.nih.gov/sr/dohs/Documents/3d-printing-sop-for-sla.docx"),
    ("hse", "Cơ quan y tế", "HSE (Anh), tờ P40 về mực acrylate khô bằng UV", "https://www.hse.gov.uk/PUBNS/guidance/p40.pdf"),
    ("tmu", "Trường đại học", "Toronto Metropolitan University, an toàn in SLA", "https://www.torontomu.ca/content/dam/facilities-management-development/environmental-health-safety/docs/sla-printing-safety.pdf"),
    ("ics", "Cơ quan y tế", "Thẻ an toàn hoá chất ICSC 0554, cồn isopropyl", "https://www.inchem.org/documents/icsc/icsc/eics0554.htm"),
    ("lbv", "Luật", "Luật Bảo vệ môi trường, văn bản hợp nhất 181/2026/VBHN-LQ-VPQH, Điều 83", "https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/12/181-vbhn-vpqh.signed.pdf"),
    ("nd", "Luật", "Nghị định 08/2022/NĐ-CP, văn bản hợp nhất 49/VBHN-BNNMT", "https://luatvietnam.vn/tai-nguyen/van-ban-hop-nhat-49-vbhn-bnnmt-0-hop-nhat-nghi-dinh-quy-dinh-chi-tiet-mot-so-dieu-cua-luat-bao-ve-moi-truong-432560-d5.html"),
    ("tt", "Luật", "Thông tư 02/2022/TT-BTNMT, Điều 24 và 35", "https://luatminhkhue.vn/van-ban/thong-tu-02-2022-tt-btnmt.aspx"),
    ("ph", "Cộng đồng", "printer-hub, các lỗi hay gặp ở Saturn 4 Ultra (viết cho bản 12K, ở đây chỉ dùng phần cơ khí giống nhau)", "https://printer-hub.ru/en/posts/elegoo-saturn-4-ultra-known-issues"),
    ("ph16", "Cộng đồng", "printer-hub, các lỗi hay gặp ở Saturn 4 Ultra 16K", "https://printer-hub.ru/en/posts/elegoo-saturn-4-ultra-16k-known-issues"),
    ("phf", "Cộng đồng", "printer-hub, thay màng và thử thủng", "https://printer-hub.com/posts/elegoo-fep-acf-film-replacement"),
    ("cnx", "Cộng đồng", "CNX Software, bài thử máy Saturn 4 Ultra 16K", "https://www.cnx-software.com/2025/02/22/elegoo-saturn-4-ultra-16k-review-a-resin-3d-printer-tested-with-mercury-plus-3-0/"),
    ("dw", "Cộng đồng", "3Dwork, bài thử 16K; hình sơ đồ vùng phơi sáng trong bài vẽ cho bản 12K", "https://3dwork.io/en/elegoo-saturn-4-ultra-16k-review/"),
    ("hpa", "Cộng đồng", "HP Academy, bài học chỉnh phơi sáng Saturn 4 Ultra", "https://www.hpacademy.com/courses/practical-3d-printing/practical-skills-sla-printer-calibration/"),
    ("nt", "Trường đại học", "NTUST, hướng dẫn dùng Saturn 4 Ultra", "https://ttda.ad.ntust.edu.tw/wiki/en/3D-Printing/Resin/S4U/"),
    ("hd", "Cộng đồng", "Hackaday, bản in resin bị dính", "https://hackaday.com/2020/06/04/3d-printering-sticky-resin-prints-and-how-to-fix-them"),
    ("tdp", "Cộng đồng", "3DPrinterly, gỡ giá đỡ bản in resin", "https://3dprinterly.com/how-do-you-remove-supports-from-resin-3d-prints/"),
    ("ff", "Cộng đồng", "Diễn đàn Formlabs, lỗ nhỏ đi sau khi in", "https://forum.formlabs.com/t/after-printing-holes-do-not-have-the-same-measurements-anymore/15777"),
]
IDX, USED = {s[0]: i + 1 for i, s in enumerate(SRC)}, set()


def c(*keys):
    """Số nguồn đặt sau con số hoặc câu lấy từ nguồn đó."""
    USED.update(keys)
    return "<sup>[" + ", ".join(str(IDX[k]) for k in keys) + "]</sup>"


# ------------------------------------------------------------------ hình
def shot(name, w=1400, box=None, pad=30):
    """Ảnh dựng: cắt sát vật, thu nhỏ, lưu JPEG nền trắng."""
    im = Image.open(XEM / f"{name}.png").convert("RGB")
    if box:
        im = im.crop(box)
    x0, y0, x1, y1 = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).point(lambda v: 255 if v > 8 else 0).getbbox()
    im = im.crop((max(x0 - pad, 0), max(y0 - pad, 0), min(x1 + pad, im.width), min(y1 + pad, im.height)))
    im.thumbnail((w, w))
    q = TMP / f"{name}.jpg"
    im.save(q, quality=88)
    return uri(q)


INK, GOLD, GREY, PALE, RED = "#131418", "#B5832A", "#6b717b", "#f3f4f6", "#b3261e"
svg = lambda w, h, body, css="": f'<svg viewBox="0 0 {w} {h}" style="width:100%;{css}" font-family="B" font-size="13" fill="{INK}">{body}</svg>'
txt = lambda x, y, s, a="start", sz=13, col=INK, wt=400: f'<text x="{x}" y="{y}" text-anchor="{a}" font-size="{sz}" fill="{col}" font-weight="{wt}">{s}</text>'
box = lambda x, y, w, h, f="#fff", s=INK, r=3, sw=1.6: f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{s}" stroke-width="{sw}"/>'
line = lambda x1, y1, x2, y2, s=INK, sw=1.6, d="": f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{s}" stroke-width="{sw}" stroke-dasharray="{d}"/>'
dot = lambda x, y, n: f'<circle cx="{x}" cy="{y}" r="10.5" fill="{INK}"/>' + txt(x, y + 4.5, n, "middle", 12.5, "#fff", 600)
ARROW = f'<defs><marker id="m" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{GOLD}"/></marker></defs>'
arrow = lambda x1, y1, x2, y2, sw=3: f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{GOLD}" stroke-width="{sw}" marker-end="url(#m)"/>'


def machine():
    """Máy nhìn từ trước, nắp mở: vẽ lại đơn giản."""
    b = f'<path d="M150,20 L330,20 L352,60 L352,150 L128,150 L128,60 Z" fill="#fff" stroke="{GREY}" stroke-width="1.6" stroke-dasharray="6 4"/>'       # nắp mở
    b += box(158, 90, 164, 250, PALE) + box(228, 98, 24, 236, "#fff")
    b += box(206, 190, 68, 34, "#fff") + f'<path d="M216,190 q24,-20 48,0" fill="none" stroke="{GOLD}" stroke-width="5"/>'
    b += f'<path d="M166,224 L314,224 L306,246 L174,246 Z" fill="#fff" stroke="{INK}" stroke-width="1.6"/>' + "".join(line(x, 246, x, 260) for x in (186, 214, 266, 294)) + box(174, 260, 132, 6, INK)
    b += f'<path d="M148,296 L332,296 L320,336 L160,336 Z" fill="#fff" stroke="{INK}" stroke-width="1.6"/>' + f'<path d="M153,312 L327,312 L321,333 L159,333 Z" fill="{GOLD}" opacity=".35"/>'
    b += box(134, 290, 20, 14, GOLD) + box(326, 290, 20, 14, GOLD) + box(326, 246, 16, 20, "#fff") + f'<circle cx="331" cy="256" r="4" fill="{INK}"/>'
    b += box(172, 339, 136, 5, GREY, GREY) + f'<path d="M118,346 L362,346 L362,470 L118,470 Z" fill="#fff" stroke="{INK}" stroke-width="1.8"/>' + box(286, 366, 58, 84, INK, INK, 5)
    b += box(362, 372, 7, 46, PALE)
    for n, x, y, u, v in ((1, 90, 60, 128, 80), (2, 90, 120, 228, 130), (3, 90, 184, 216, 188), (4, 90, 240, 170, 236), (5, 90, 298, 134, 298), (6, 90, 344, 172, 342), (7, 400, 256, 343, 256), (8, 400, 318, 324, 322), (9, 400, 372, 370, 388), (10, 400, 430, 344, 420)):
        b += line(x, y, u, v, GOLD, 1.4) + dot(x, y, n)
    return svg(480, 480, b)


def level():
    b = f'<path d="M30,30 L330,30 L306,150 L54,150 Z" fill="#fff" stroke="{INK}" stroke-width="2"/><path d="M40,80 L320,80 L306,148 L54,148 Z" fill="{GOLD}" opacity=".35"/>'
    return svg(480, 170, b + line(34, 50, 326, 50, RED, 1.8, "6 4") + line(47, 114, 313, 114, RED, 1.8, "6 4") + txt(338, 54, "MAX: không vượt", col=RED) + txt(338, 84, "Mức nên đổ") + txt(338, 118, "MIN và 1/3 khay", col=RED))


def zones():
    """Sơ đồ nhìn trong phần mềm cắt lớp, mép trước ở dưới."""
    b = box(10, 10, 440, 236, PALE)
    for i in range(1, 4):
        b += line(10 + 110 * i, 10, 10 + 110 * i, 246, GREY, 1, "5 4")
    b += line(10, 128, 450, 128, GREY, 1, "5 4")
    for r, y in (("A", 69), ("B", 187)):
        for k in range(4):
            z = 4 - k + (4 if r == "B" else 0)
            b += box(27 + 110 * k, y - 38, 76, 76, "#fff") + txt(65 + 110 * k, y - 2, f"{r}{k + 1}", "middle", 25, INK, 800) + txt(65 + 110 * k, y + 22, f"vùng {z}", "middle", 13, GOLD, 600)
    return svg(460, 276, b + f'<path d="M180,246 L280,246 L266,268 L194,268 Z" fill="{INK}"/>' + txt(230, 262, "Front", "middle", 12, "#fff", 600))


def baths():
    b = ARROW
    for x, t, s, f in ((6, "Cồn 1", "đã dùng, khuấy nhẹ", .5), (158, "Cồn 2", "sạch, khoảng 1 phút", .22), (310, "Thổi, để khô", "ít nhất 30 phút", 0), (462, "Sấy UV", "xoay đều các mặt", 0)):
        b += box(x, 20, 118, 92, "#fff") + (f'<rect x="{x + 3}" y="48" width="112" height="61" fill="{GOLD}" opacity="{f}"/>' if f else "")
        b += txt(x + 59, 130, t, "middle", 14, INK, 600) + txt(x + 59, 148, s, "middle", 12, GREY)
    b += "".join(arrow(x, 66, x + 26, 66) for x in (127, 279, 431))
    b += "".join(f'<path d="M{x},{y} l14,-20 l14,20 z" fill="{INK}"/>' for x, y in ((50, 96), (202, 96), (355, 90), (507, 90)))
    b += "".join(line(521 + dx, 32, 521 + dx * 1.7, 58, GOLD, 2.4) for dx in (-22, 0, 22)) + "".join(line(332 + k * 26, 36, 344 + k * 26, 52, GREY, 2) for k in range(3))
    return svg(586, 156, b)


def tip():
    """Cắt chân đỡ: chừa một chút, giũa phẳng."""
    b = ARROW
    for i, t in enumerate(("Cắt cách mặt 0,5 mm", "Giũa hoặc chà cho phẳng", "Thử lắp, chưa vừa thì gọt tiếp")):
        x = 10 + 196 * i
        b += box(x, 14, 160, 34, "#d9b98a", INK, 2)
        if i == 0:
            b += f'<path d="M{x + 74},48 L{x + 86},48 L{x + 91},78 L{x + 91},118 L{x + 69},118 L{x + 69},78 Z" fill="#aeb4bd" stroke="{INK}" stroke-width="1.4"/>' + line(x + 36, 56, x + 124, 56, RED, 2, "5 3")
        elif i == 1:
            b += f'<path d="M{x + 74},48 L{x + 86},48 L{x + 87},55 L{x + 73},55 Z" fill="#aeb4bd" stroke="{INK}" stroke-width="1.2"/>' + box(x + 26, 58, 108, 12, GREY, INK, 2) + arrow(x + 40, 88, x + 118, 88)
        else:
            b += box(x + 20, 52, 120, 30, "#fff", INK, 2) + arrow(x + 80, 116, x + 80, 90)
        b += txt(x + 80, 140, t, "middle", 12.5, INK, 500)
    return svg(580, 150, b)


def flow():
    n = [("Lắp máy", "trang 5, 6"), ("Resin", "trang 7"), ("Cắt lớp", "trang 8, 9"), ("In tệp mẫu", "trang 10"), ("Tìm phơi sáng", "trang 11, 12"), ("Rửa, sấy, gọt", "trang 13 đến 15"), ("Hai bàn thử", "trang 16"), ("Bàn chính", "trang 17")]
    b = ARROW
    for i, (t, s) in enumerate(n):
        x, y = 4 + (i % 4) * 172, 6 + (i // 4) * 84
        b += box(x, y, 142, 58, INK if i in (4, 6) else "#fff", INK, 4) + txt(x + 71, y + 26, f"{i + 1}. {t}", "middle", 14, "#fff" if i in (4, 6) else INK, 600) + txt(x + 71, y + 45, s, "middle", 11.5, "#D9A63F" if i in (4, 6) else GREY)
        if i % 4 < 3:
            b += arrow(x + 145, y + 29, x + 169, y + 29)
    b += f'<path d="M591,64 L591,77 L75,77 L75,87" fill="none" stroke="{GOLD}" stroke-width="3" marker-end="url(#m)"/>'
    return svg(664, 152, b)


# ------------------------------------------------------------------ khối nội dung
P = []
steps = lambda *s, start=1: f'<ol class="st" start="{start}" style="counter-reset:s {start - 1}">' + "".join(f"<li>{x}</li>" for x in s) + "</ol>"
warn = lambda s: f'<div class="warn">{s}</div>'
note = lambda s: f'<div class="note">{s}</div>'
table = lambda head, body, cls="": f'<table class="{cls}"><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join("<tr>" + "".join(f"<td>{x}</td>" for x in r) + "</tr>" for r in body) + "</table>"
ul = lambda *s: "<ul>" + "".join(f"<li>{x}</li>" for x in s) + "</ul>"
two = lambda a, b, w="1fr 1fr": f'<div class="two" style="grid-template-columns:{w}"><div>{a}</div><div>{b}</div></div>'


def page(title, body, lead="", zoom=1.13):
    P.append(f'<section><div class="in" style="zoom:{zoom}"><h1>{title}</h1>' + (f'<p class="lead">{lead}</p>' if lead else "") + body + "</div>@@FOOT@@</section>")


logo = lambda k, col: uri(B / f"logo/v2/files/vipla-{k}_{col}.svg")
P.append(f'''<section class="cover"><img class="cl" src="{logo('logo', 'color-dark')}"><div class="pic"><img src="{shot('ban-den-01-0', 1700)}"></div>
<div class="ct"><h1>Hướng dẫn in 3D<br>VPII Tusker</h1><p>Máy Elegoo Saturn 4 Ultra 16K<br>Resin Jamghe ABS Art Engineer</p><p class="d">Bản đầu, {DATE}. Chưa in thử lần nào trên máy thật.</p></div></section>''')

page("Đi theo thứ tự này", flow() + f'''
<h2>Máy của mình: Saturn 4 Ultra 16K</h2>
<p>Cửa hàng còn bán bản 12K, tên gần giống hệt. Hồ sơ máy, thời gian phơi sáng và firmware của bản 12K <b>không dùng được</b> cho máy này. Lấy thông số trên mạng thì xem có chữ 16K không. Tên máy đọc ở <b>Device info</b> trên màn hình{c("cnx")}.</p>
{table(["Mục", "Máy này"], [["Tên trong CHITUBOX", "ELEGOO Saturn 4 Ultra 16K"], ["Vùng in" + c("m16"), "211,68 × 118,37 × 220 mm. Mọi bàn trong bộ đều nằm gọn trong vùng này"], ["Điểm ảnh" + c("m16"), "15120 × 6230"], ["Sấy ấm khay resin" + c("wht"), "có sẵn, 30 °C"]], "k")}
<h2>In được gì ngay bây giờ</h2>
{table(["Nhóm", "Số mảnh", "Trạng thái"], [["Bàn phơi sáng <code>in-thu-0</code>", "8 miếng", "In đầu tiên, để tìm thời gian phơi sáng"], ["Hai bàn thử <code>in-thu-1</code>, <code>in-thu-2</code>", str(len(TP)), "In sau khi có thời gian phơi sáng"], [f"{len(MAIN)} bàn chính <code>ban-den</code>, <code>ban-trang</code>", str(N_MAIN), "Tệp đã sẵn. Chờ hai bàn thử đạt rồi mới in. Nên chờ cả kết quả thử servo SG90 (trang 17)"], ["Bàn <code>ban-cho-servo</code>", str(N_WAIT), "<b class='r'>Chưa in.</b> Các mảnh này sẽ đổi hình theo servo SG90"]])}
{warn("<b>Bộ này chưa từng được in.</b> Độ vừa của chốt và lỗ là số tính trên máy. Đừng in bàn chính khi hai bàn thử chưa đạt: hỏng một bàn chính mất nhiều giờ và nhiều resin.")}''',
     "Đọc trang 3 (an toàn) và trang 4 (đồ dùng) trước, rồi đi tám bước này. Hai ô đen là chỗ quyết định bộ in có vừa hay không, đừng bỏ qua.")

page("An toàn", f'''
{warn(f"Resin lỏng gây kích ứng da, có thể gây dị ứng da và làm hỏng mắt. Phiếu an toàn của Jamghe xếp mức <b>Nguy hiểm</b>{c('jsd')}. Đã dị ứng thì thường bị lại ở lần chạm sau, nên phòng ngay từ lần đầu.")}
<h2>Luôn làm</h2>
{ul(f"Đeo <b>găng nitrile</b> và <b>kính bảo hộ</b> khi rót resin, tháo bản in, rửa, cắt giá đỡ{c('ni')}, và <b>mỗi khi cầm mảnh chưa sấy UV</b>. Găng rách hoặc dính resin thì thay ngay{c('nih')}. Đã tháo ra thì bỏ, không đeo lại{c('hse')}.",
    f"Mở cửa sổ và bật quạt hút. Hướng dẫn của HSE cho loại hoá chất tương tự là thay hơn 5 lần không khí mỗi giờ{c('hse')}. Không ngủ, không ngồi làm việc cạnh máy đang in.",
    f"Đeo khẩu trang và găng mỗi khi dùng máy{c('m16', 'j22')}. Khẩu trang vải và N95 chỉ chặn bụi, <b>không chặn hơi resin và hơi cồn</b>: khi rót resin, rửa bằng cồn hoặc phòng không thoáng thì đeo mặt nạ có phin lọc hơi hữu cơ{c('tmu')}.",
    f"Không ăn uống ở khu in và rửa{c('ni')}. Giữ trẻ em và vật nuôi ở ngoài.",
    f"Không nhìn thẳng vào đèn sấy UV hoặc màn hình đang phơi sáng{c('tmu')}.")}
<h2>Dính resin</h2>
{table(["Chỗ dính", "Làm ngay"], [["Da", f"Rửa bằng xà phòng và nước ít nhất 15 phút{c('jsd', 'tmu')}. <b>Không lau da bằng cồn</b>{c('hse')}."], ["Mắt", f"Rửa nước liên tục ít nhất 15 phút, tháo kính áp tròng, rồi đi khám{c('jsd', 'tmu')}."], ["Quần áo", "Cởi ra, giặt riêng. Không mặc tiếp."]])}
<h2>Cồn rửa rất dễ cháy</h2>
{ul(f"Cồn isopropyl bắt cháy từ 11,7 °C{c('ics')}, tức là ở nhiệt độ phòng lúc nào cũng có thể bén lửa.",
    "Rửa xa bếp, ổ cắm đang đánh lửa, máy sưởi. Không hút thuốc. Đậy nắp thùng ngay khi rửa xong.",
    f"Để sẵn bình chữa cháy bột hoặc CO₂ trong tầm tay{c('ics')}. Trong phòng chỉ giữ lượng cồn đủ dùng.")}
{note("Hỏi nơi bán phiếu an toàn (SDS) đi kèm đúng chai đã mua. Phiếu trong nguồn ở trên là phiếu chung cho resin của Jamghe.")}''')

page("Chuẩn bị chỗ và đồ dùng", f'''
<h2>Chỗ đặt máy</h2>
{ul(f"Bàn chắc và phẳng, đo bằng thước thuỷ. Xa quạt, máy nén, máy giặt: rung làm hỏng bước tự cân bằng{c('wlv')}.",
    f"Trong nhà, khô, không có nắng chiếu vào, nhiệt độ <b>25 đến 30 °C</b>{c('m16', 'j22')}.",
    f"Điện 220 V dùng được. Chỉ cắm bộ nguồn kèm máy, trên nhãn ghi 24 V 6 A{c('m16')}. Cắm nhầm cục nguồn khác là hỏng máy.",
    "Chừa chỗ phía trên để mở nắp, và một mặt bàn riêng để rửa, trải giấy hoặc khay silicone.")}
<h2>Cần có trước khi in</h2>
{table(["Việc", "Đồ dùng"], [
    ["Bảo hộ", "Găng nitrile, kính, khẩu trang chống bụi, mặt nạ có phin lọc hơi hữu cơ, khăn giấy, túi rác riêng, bình chữa cháy bột hoặc CO₂"],
    ["Resin", "Jamghe ABS Art Engineer, <b>2 lít đen, 1 lít trắng</b> cho một robot, tính cả bàn thử, giá đỡ và phần dự phòng. Mỗi màu thêm một chai rỗng có nắp, không lọt sáng, để đựng resin đã dùng"],
    ["Rửa", f"Cồn isopropyl từ 95 % trở lên{c('m16', 'j26')}. Ethanol từ 95 % thì Elegoo cho dùng{c('m16')}, Jamghe không nhắc tới. Hai hộp có nắp kín, bình xịt, bàn chải mềm, ống tiêm để bơm cồn qua lỗ, thùng đựng cồn cũ"],
    ["Khô và sấy", "Quạt hoặc bơm khí, bình nước trong suốt, hộp sấy UV 405 nm có bàn xoay. Loại máy: <b>?</b> (chưa chọn)"],
    ["Gỡ giá đỡ", "Kìm cắt sát, dao nhỏ, giũa kim, giấy nhám 220, 400, 800"],
    ["Đo", "Thước cặp đọc được 0,01 mm"], ["Thử bàn 1 và 2", "Chốt thép Ø1,0 · 1,2 · 1,6 · 2 · 3 · 4 mm, ổ bi ngoài 9 mm, chốt bi Ø3 thân Ø1,6, dây thép Ø1,2, que Ø0,8, thanh Ø1,5, ống vuông 10 × 10 × 1. Độ dài: cột <code>can_them</code> trong <code>test-pieces.csv</code>"],
    ["Doa lỗ", "Dao doa cầm tay 1,98 · 2,98 · 3,98 mm"],
    ["Máy tính", f"USB từ 16 GB trở xuống, định dạng FAT32{c('wus')}. Phần mềm CHITUBOX hoặc SatelLite"]], "k")}
<p class="s">Dao cạy, phễu lọc, khay hứng, ít găng và khẩu trang có sẵn trong hộp máy{c("m16")}.</p>
{warn(f"<b>Đọc nhãn chai resin.</b> Tên trên trang của hãng là <b>Art Engineering, High Toughness ABS-Like</b>. Jamghe còn bán <i>ABS Like</i>, <i>Water Washable ABS Like</i> và <i>Engineering PRO</i>, là các loại khác, thông số và độ bền khác{c('j26')}. Chốt bấm của robot tính theo loại Art Engineering.")}''')

page("Mở hộp, lắp máy", two(machine(), table(["", "Bộ phận"], [[1, "Nắp che tia UV"], [2, "Trục Z"], [3, "Tay gạt khoá tấm in"], [4, "Tấm in: bản in treo ngược ở đây"], [5, "Hai núm vặn giữ khay resin"], [6, "Màn LCD, nằm dưới đáy khay"], [7, "Camera"], [8, "Khay resin, đáy là màng trong"], [9, "Cổng USB, công tắc, ổ nguồn"], [10, "Màn hình cảm ứng"]], "sm"), "1.15fr 1fr") + steps(
    "<b>Lấy máy ra, tháo hết xốp và băng dính.</b> Giữ thùng 30 ngày để còn đổi trả" + c("m16") + ".",
    "<b>Tháo ốc vận chuyển ở khay resin</b> bằng dụng cụ kèm máy" + c("m16") + ", nhấc khay ra để riêng. Hai núm vặn trong hộp dụng cụ để dành cho bước 5.",
    "<b>Bóc ba lớp phim bảo vệ:</b> trên màn LCD, trên tấm in, trên màng của khay" + c("cnx") + ". Chỉ bóc lớp phim che. Để nguyên màng của khay, và để nguyên <b>tấm kính cường lực viền đen</b> dán trên màn LCD" + c("ph") + ". Không chạm vật cứng vào hai chỗ này.",
    "<b>Tháo nắp ống kính camera</b> nếu có" + c("ph") + ".",
    "<b>Lắp khay resin</b> vào đúng chiều, vặn hai núm đều nhau, vừa tay, không siết mạnh" + c("ph") + ".",
    "<b>Đẩy tấm in vào khối nối, gạt tay khoá xuống hết cỡ</b>" + c("m16") + ". Tay khoá chưa hết cỡ là nguyên nhân hay gặp của lỗi cân bằng.",
    "Lau tấm in bằng khăn giấy thấm cồn, để khô.") + note(f"Không dán tấm nam châm hay tấm dẻo lên tấm in. Hãng nói các tấm này làm sai cảm biến lực dùng để tự cân bằng, và hỏng do gắn thêm thì không được bảo hành{c('wbp')}."))

page("Bật máy lần đầu", steps(
    f"Cắm bộ nguồn vào ổ ở hông phải máy. <b>Rút USB ra trước khi bật máy.</b> Bật xong, đợi máy lên hẳn rồi mới cắm USB{c('wpw')}.",
    f"Chọn ngôn ngữ, chọn Wi-Fi (bỏ qua được){c('cnx')}. Máy chỉ bắt sóng <b>2,4 GHz</b>{c('wwf')}.",
    f"<b>Đợi máy tự kiểm, không chạm vào máy</b>{c('m16')}. Dấu xanh là tốt. Có dấu chấm than đỏ thì xem trang 18.",
    f"Máy tự cân bằng trước mỗi lần in, lần đầu <b>không cần chỉnh tay</b>{c('m16')}.",
    f"<b>Firmware: máy chạy tốt thì đừng cập nhật</b>, máy hỏi thì bỏ qua. Có hai loại bo mạch: loại có tụ điện chỉ dùng firmware có chữ B{c('wx', 'wfw')}, nạp bằng USB; loại không có tụ mới cập nhật qua mạng{c('wst')}. Cần cập nhật thì gửi hãng số phiên bản ở <b>Device info</b> và hỏi trước. Không nạp firmware của bản 12K.") + f'''
<h2>Các mục trên màn hình</h2>
{table(["Mục", "Có gì" + c("cnx", "m16", "wuv")], [
    ["<b>Print</b>", "Chọn tệp từ <i>USB File</i> hoặc <i>Local file</i>, xem lịch sử in"],
    ["<b>Tool</b>, trang 1", "<i>Manual</i> (nâng hạ trục), <i>Screen exposure</i> (thử màn LCD), <i>Tank cleaning</i> (gom vụn trong khay), <i>Emergency stop</i>"],
    ["<b>Tool</b>, trang 2", "<i>Device self-test</i> (tự kiểm, số lần dùng màng), <i>Resin calibration</i> (tìm phơi sáng)"],
    ["<b>Settings</b>", "<i>WiFi</i>, <i>Print mode</i> (nhanh, chậm), <i>Accessibility features</i> (sấy khay, chỉnh phẳng bằng tay), <i>Version upgrade</i>"],
    ["<b>Device info</b>", "Tên máy, phiên bản, địa chỉ mạng"]], "k")}
<p class="s">Tên mục lấy từ sách hướng dẫn và bài thử của bản 16K. Firmware mới có thể đổi vài tên.</p>
<h2>Đặt sẵn hai thứ</h2>
{ul(f"<b>Print mode: chậm (slow).</b> Bộ này nhiều chốt nhỏ và chân đỡ mảnh. Hướng dẫn của NTUST: lớp bị rách hoặc tách thì chuyển từ nhanh sang chậm{c('nt')}; ở đây mình để chậm ngay từ đầu cho chắc. 50 lớp đầu máy luôn chạy chậm{c('m16')}.",
    f"<b>Bật Tank heating</b> khi phòng dưới 25 °C (mức 25 °C là mình đặt): trước khi in máy làm ấm khay lên 30 °C, có thể mất khoảng 30 phút{c('wht')}. Chỉ sấy khi resin nằm giữa vạch MIN và MAX{c('m16')}. Đừng bật <i>Resin preheating</i> khi khay chưa có resin: mục đó làm nóng ngay{c('wht')}. Đã bật khi tìm phơi sáng thì khi in thật cũng phải bật, vì resin ấm khô nhanh hơn.")}''')

page("Đổ resin", two(steps(
    f"<b>Lắc chai thật kỹ, rồi để yên 30 phút</b> cho bọt nổi lên{c('j22')}.",
    f"Resin và phòng ở <b>25 đến 30 °C</b>. Trời lạnh thì ngâm chai đậy kín trong nước ấm, lau khô chai rồi mới mở.",
    f"<b>Bật máy, đợi tự kiểm xong và khay đứng yên hẳn rồi mới đổ.</b> Lúc tắt, khay nằm nghiêng nên nhìn vạch MAX bị sai{c('ph')}. Lỡ đổ lúc máy tắt thì chỉ đổ thấp hơn MAX nhiều.",
    "Nhìn màng: trong, không vụn, không xước sâu.",
    "Rót chậm vào góc khay, không để resin tràn ra mép.",
    "Đóng nắp. Đậy chai lại, cất chỗ tối.") , level() + f'''<p class="s" style="margin-top:3mm">Trên MIN, ít nhất một phần ba khay, không quá MAX{c('m16', 'm12')}.</p>''' + note(f"Đầu mỗi lần in máy tự đo mực resin. Thiếu so với lượng tệp cần thì máy báo và chờ châm thêm{c('m16')}."), "1.1fr 1fr") + f'''
<h2>Đổi màu, đổi loại</h2>
{ul(f"Bộ này dùng hai màu. Đổi màu thì đổ resin cũ qua phễu lọc vào <b>chai riêng có ghi nhãn</b> (trang 21), thấm sạch khay bằng khăn sợi mịn, không chà khăn giấy lên màng, rồi mới rót màu mới{c('m16')}.",
    f"Không trộn resin khác hãng hoặc khác loại{c('wrf')}.",
    "<b>Mỗi màu phải tìm thời gian phơi sáng riêng</b> (trang 11): màu đen cần lâu hơn màu trắng.")}
<h2>Châm thêm giữa chừng</h2>
{steps("Bấm tạm dừng, đợi tấm in nâng lên khỏi resin" + c("nt") + ".", "Rót chậm, không quá MAX. Đóng nắp, bấm in tiếp.")}
<h2>Nghỉ in</h2>
{ul(f"Quá 48 giờ không in: đổ resin qua phễu lọc vào chai riêng đã ghi nhãn, đậy kín{c('m16')}.", f"Resin để lạnh bị lợn cợn thì chưa hỏng: lắc kỹ, ngâm chai đậy kín trong nước 50 đến 60 °C{c('jw')}, rồi chờ nguội về 25 đến 30 °C mới đổ.", f"Hạn dùng theo hãng là 24 tháng, giữ ở 25 đến 30 °C, kín và tối{c('j26')}.")}
{warn(f"<b>Nguồn chưa thống nhất về nhiệt độ resin.</b> Bảng kỹ thuật 2026 của Jamghe ghi 40 đến 50 °C là tốt nhất{c('j26')}, còn bài viết 2020 của Jamghe và trang hỏi đáp của Elegoo đều ghi 25 đến 30 °C{c('jw', 'wrf')}. Bộ này theo mức 25 đến 30 °C.")}''')

page("Cắt lớp: nạp bàn vào phần mềm", f'''
<p>Máy không đọc tệp STL. Phần mềm cắt lớp đổi STL thành tệp <code>.goo</code> hoặc <code>.ctb</code> cho đúng máy{c("wus")}. Dưới đây là các bước trong CHITUBOX. Bản mới, bản Basic V2 và SatelLite của Elegoo{c("wsl")} đặt nút khác chỗ nhau.</p>
{steps("<b>Thêm máy.</b> Chọn <i>ELEGOO Saturn 4 Ultra <b>16K</b></i>. Ngay cạnh có <i>ELEGOO Saturn 4 Ultra</i> là bản 12K, rất dễ bấm nhầm. Không sửa <i>Resolution</i> và <i>Size</i>" + c("cq") + ".",
       "<b>Mở bàn cần in</b> bằng <i>Open</i> (Ctrl+O). Lấy tệp có đuôi <code>-co-gia-do.stl</code>. Riêng bàn phơi sáng là <code>in-thu-0-phoi-sang.stl</code>.",
       "<b>Nhìn bàn:</b> mọi mảnh nằm trong khung, đế giá đỡ nằm sát mặt bàn. Lòi ra ngoài thì dừng, xem lại tên máy. Nằm vừa cũng chưa chắc đúng, vì khung của bản 12K to hơn: phải đọc tên máy, có chữ <b>16K</b> mới đúng. Đế chưa sát thì bấm <i>Put on the plate</i>, trong mục <i>Move</i> của bản Basic V2" + c("cb") + ". Không có nút này thì cắt lớp rồi xem lớp đầu, đủ các đế là được.",
       "<b>Đặt thông số</b> theo trang sau.",
       "<b>Bấm Slice.</b> Kéo thanh lớp từ dưới lên, xem lớp đầu có đủ các đế, giữa chừng không có mảnh nào mất.",
       "Đọc bảng tóm tắt: <b>tên máy</b>, lượng resin, giờ in.",
       "Lưu vào ổ cứng máy tính trước, mở lại xem một lần, rồi chép sang USB. Tên tệp chỉ dùng chữ không dấu và số" + c("wus") + ", ví dụ <code>den01.goo</code>.")}
{warn("<b>Không bấm các nút này.</b> Bàn đã có giá đỡ và đã xếp chỗ sẵn:" + ul("<i>Auto Support</i>, <i>Add Raft</i>: máy sẽ mọc thêm giá đỡ đè lên giá đỡ cũ, bịt lỗ chốt.", "<i>Auto Layout</i>, <i>Orient</i>, xoay, phóng to thu nhỏ: sai hướng in và sai kích thước lỗ.", "<i>Hollow</i>, <i>Delete All Islands</i>: mất chi tiết.", "<i>On Plate</i> trong SatelLite: có thể xoay cả bàn."))}
<h2>Phần mềm báo có đảo?</h2>
<p>Bộ kiểm của mình đã cắt lớp {len(CK["ban"])} bàn bằng hai phần mềm khác và không còn đảo lớn nào. Vẫn còn các chấm dưới {vn(CK["dao_bo_qua_duoi_mm2"], 0)} mm² tự dính vào mảnh trong vòng 0,5 mm, nên phần mềm có thể tô đỏ vài chấm nhỏ. Bỏ qua được. Thấy đảo to bằng đầu đũa thì dừng lại, báo người vẽ mẫu.</p>
<h2>Gửi qua Wi-Fi thay cho USB</h2>
<p>Máy in bắt mạng 2,4 GHz, máy tính chỉ cần nối cùng bộ phát đó. Đọc <i>Network address</i> trong <b>Device info</b>. Trong CHITUBOX, cắt lớp xong bấm <i>Network Sending</i>; lần đầu bấm <i>Download and Install</i> để cài ChituManager, rồi <i>Add Printer</i>, nhập địa chỉ, gửi tệp{c("wnt")}. Không thấy nút đó thì bấm biểu tượng <i>Network Management Center</i> ở góc trên bên phải{c("m16")}. Tệp lớn thì USB chắc hơn.</p>''')

E16 = dict(den=2.6, khac=2.1, bot=50)
page("Cắt lớp: thông số để bắt đầu", f'''
{table(["Thông số", "Tên trong CHITUBOX" + c("cc"), "Đặt"], [
    ["Dày lớp", "Layer Height", "0,05 mm"],
    ["<b>Phơi lớp thường, resin đen</b>", "Exposure Time", f"<b>{vn(E16['den'])} s</b>"],
    ["<b>Phơi lớp thường, resin trắng</b>", "Exposure Time", f"<b>{vn(E16['khac'])} s</b>"],
    ["Phơi lớp đáy", "Bottom Exposure Time", f"{E16['bot']} s"],
    ["Số lớp đáy", "Bottom Layer Count", "5"],
    ["Số lớp chuyển tiếp", "Transition Layer Count, Linear", "4"],
    ["Nghỉ trước khi bóc", "Rest Time Before Release", "0,5 s"],
    ["Nghỉ sau khi bóc", "Rest Time After Release", "0 s"],
    ["Nghỉ trước khi phơi", "Rest Time After Retract", "1 s"],
    ["Kiểu chờ", "Waiting Mode During Printing", "Resting Time"],
    ["Làm mịn mép", "Image Blur", "tắt, giống nhau cho mọi bàn"],
    ["Bù kích thước", "Tolerance, Shrinkage Compensation", "tắt"]])}
<p class="s">Thời gian phơi, lớp đáy, lớp chuyển tiếp và thời gian nghỉ: Meme 3D công bố cho đúng nhựa Art Engineering trên bản 16K{c("me")}. Resin trắng lấy theo dòng "các màu khác" của bảng đó.</p>
{warn("<b>Đây là chỗ bắt đầu, chưa phải thông số chốt.</b> Nơi công bố cũng ghi chỉ để tham khảo" + c("me") + ". Phải in bàn phơi sáng ở trang 11 rồi mới chốt số cho máy, màu resin và nhiệt độ phòng của mình.")}
<h2>Các nguồn khác nhau ở đâu</h2>
{table(["Nguồn", "Lớp thường", "Lớp đáy", "Ghi chú"], [
    ["Meme 3D, nhựa này, máy này" + c("me"), "1,9 đến 2,6 s", "50 s", "Dùng làm mốc"],
    ["Jamghe, nhựa này" + c("j26"), "2,5 đến 3,5 s", "25 đến 35 s", "Đo trên máy Mars 3. Bảng 2022 của hãng lại ghi 3 s và đáy 50 s" + c("j22")],
    ["Elegoo, mặc định của máy" + c("m16"), "2,3 s", "32 s", "Cho resin chung"]], "sm")}
<p class="s">Nghỉ trước khi phơi cũng khác nhau: Meme 3D ghi 1 s{c("me")}, sách của máy ghi 1,2 s{c("m16")}, bảng 2023 của Jamghe ghi 2 đến 3 s{c("j23")}. Bắt đầu với 1 s; vỏ mỏng bị thủng lỗ hoặc đế bị dày thì tăng lên 2 s.</p>
<h2>Vài điều về máy này</h2>
{ul(f"Máy bóc lớp bằng cách nghiêng khay. <b>Không có và không cần chỉnh</b> khoảng nâng, tốc độ nâng{c('m16')}.",
    f"Lớp đáy quá lâu thì đế bám rất chặt, còn mảnh dễ rời khỏi chân đỡ{c('ph', 'ph16')}. Gặp vậy thì giảm lớp đáy mỗi lần 5 s.",
    f"Phơi quá tay làm <b>chốt to ra, lỗ nhỏ lại</b>{c('wrf')}. Vì vậy chỉnh phơi sáng trước, chỉ bù kích thước khi phơi sáng đã đúng{c('lq')}.")}''', zoom=1.04)

page("In một tệp", two(f'''<h2>Trước khi bấm in</h2>{ul("Khay: không vụn, hai núm chặt, mực resin đủ.", "Tấm in: sạch, khô, tay khoá gạt hết.", "Không còn chai, khăn, dụng cụ trên máy.", "Nắp đóng. Quạt hút bật.", "USB đã cắm sau khi máy lên hẳn.")}''',
    f'''<h2>Lần đầu tiên</h2><p>In <b>tệp mẫu có sẵn trong USB của máy</b> trước{c("m16")}. Tệp này do hãng cắt sẵn với thời gian phơi chung. Nếu hỏng thì xem cách lắp, tay khoá và nhiệt độ resin trước; cũng có thể do resin này cần phơi lâu hơn.</p><p>In mẫu tốt rồi mới sang bàn phơi sáng.</p>''') + steps(
    "<b>Print › USB File</b>, chọn tệp, bấm in.",
    f"Máy chỉnh cảm biến, đo resin, rồi tự cân bằng. <b>Không chạm máy, không mở nắp cho tới khi lớp đầu bắt đầu</b>{c('wnt')}.",
    "Đứng nghe 10 phút đầu. Tiếng bóc đều, nhẹ là bình thường. Tiếng nổ to, tiếng gõ thì tạm dừng xem.",
    "Sau khoảng 30 phút, tạm dừng một lần: tấm in nâng lên, soi đèn xem <b>đủ các đế đã bám trên tấm in</b>. Thiếu đế nào nghĩa là mảnh đó đang dính dưới màng. Dừng hẳn và dọn khay (trang 19).",
    "Tiếp tục in. Ghé xem mỗi giờ, nhất là bàn cao.",
    "In xong, để resin nhỏ giọt vài phút, rồi <b>tháo, rửa và sấy theo trang 13, 14</b>. Tệp mẫu cũng làm như vậy.") + f'''
<h2>Đừng trông hết vào máy</h2>
{ul(f"Camera chỉ nhận ra lỗi bong, cong khi bản in <b>cao hơn 100 mm</b>{c('m16')}. Trong {len(MAIN)} bàn chính chỉ " + ", ".join(f"<code>{b}</code>" for b in MAIN if CK["ban"][b]["cao_mm"] > 100) + " cao hơn mức đó.",
    f"Cảm biến không thấy vụn thấp hơn <b>2 mm</b>{c('faq')}. Chốt nhỏ gãy rơi trong khay thì máy không báo, phải nhìn bằng mắt hoặc lọc resin.",
    f"Có chuyện gấp (tràn resin, khói, kẹt): <b>tắt công tắc nguồn</b>{c('m16')}.",
    f"<b>Mất điện giữa chừng:</b> có điện lại thì không bấm in tiếp, vì có máy thử đã đâm tấm in xuống màn khi in tiếp{c('ph16')}. Nâng tấm in bằng <b>Tool › Manual</b>, tháo ra, dọn khay (trang 19) rồi in lại từ đầu.")}
{note("Tên và chỗ của nút tạm dừng, dừng hẳn trên màn hình khi đang in: <b>?</b>. Không nguồn nào đọc được có hình màn hình này. Lần in mẫu đầu tiên, tìm hai nút đó và ghi vào phiếu ở trang 22.")}''')

seq = lambda m: [round(m + .6 - .2 * i, 1) for i in range(8)]
ZL = ["A4", "A3", "A2", "A1", "B4", "B3", "B2", "B1"]
page("Tìm thời gian phơi sáng", two(zones() + f'<p class="s">Bàn <code>in-thu-0-phoi-sang.stl</code> nhìn trong phần mềm. Số vùng theo sơ đồ của 3Dwork{c("dw")}.</p>',
    f'''<p>Tám miếng giống hệt nhau, mỗi vùng một miếng, không có giá đỡ. Máy phơi mỗi vùng một thời gian khác nhau trong cùng một lần in{c("m16", "m12")}.</p><p>Tốn khoảng 18 ml resin. Làm <b>một lần cho mỗi màu</b>, và làm lại khi đổi chai khác loại, thay màn LCD, hoặc nhiệt độ phòng đổi nhiều.</p>''', "1.25fr 1fr") + steps(
    "Cắt lớp <code>in-thu-0-phoi-sang.stl</code> với thông số trang 9, <b>tắt</b> làm mịn mép.",
    f"Trên máy: <b>Tool</b> › trang 2 › <b>Resin calibration</b>{c('m16')}.",
    "Bấm ô lưới ở giữa, chọn <b>8 vùng</b>. Bấm dấu <b>+</b>, chọn tệp vừa cắt.",
    f"Nhập thời gian theo bảng. <b>Vùng 1 lâu nhất, các vùng sau bằng hoặc ngắn hơn</b>{c('m16')}.",
    "Bấm nút tam giác để in. Rửa và làm khô như trang 13, <b>chưa sấy UV vội</b>.") + "<h2>Thời gian nhập cho từng vùng (giây)</h2>" + table(["Vùng", *range(1, 9)], [
    ["Miếng (dự kiến)", *ZL],
    ["Resin đen", *[vn(x) for x in seq(E16["den"])]], ["Resin trắng", *[vn(x) for x in seq(E16["khac"])]]], "num") + f'''
<p class="s">Vùng 4 là thông số của trang 9, mỗi vùng cách nhau 0,2 s{c("hpa")}.</p>
{warn(f"<b>Số vùng trên màn hình có thể ngược với phần mềm.</b> Biểu tượng của máy đặt vùng 1 ở góc trái{c('m16')}, còn sơ đồ của 3Dwork đặt vùng 1 ở góc sau bên phải{c('dw')}. Vì vậy mỗi miếng có khắc tên A1 đến B4. Vùng 1 phơi lâu nhất nên <b>lưỡi to nhất, lỗ nhỏ nhất</b>. In xong, đo lưỡi của bốn miếng góc A1, A4, B1, B4: đúng sơ đồ thì A4 to nhất. Nếu là góc khác thì góc đó là vùng 1: vùng 2, 3, 4 đi tiếp dọc hàng đó; vùng 5 ở hàng kia, sát vùng 1, rồi 6, 7, 8 đi cùng chiều. Không rõ góc nào to nhất thì đo lại, chưa đánh số vội.")}''')

page("Đọc miếng phơi sáng", two(f'<img class="fig" src="{shot("thu0-0", 1300, (0, 180, 910, 1120))}">', table(["Chỗ", "Có gì"], [["Lưỡi ở mép dưới", "rộng đúng 10,00 mm"], ["Rãnh ở mép trên", "rộng đúng 10,00 mm"], ["Năm lỗ tròn", "cho chốt thép Ø1,0 · 1,2 · 1,6 · 2 · 3, lỗ rộng hơn chốt 0,10 mm"], ["Bốn khe", "rộng 0,1 · 0,2 · 0,3 · 0,4 mm"], ["Bốn vách mỏng", "dày 0,2 · 0,3 · 0,4 · 0,6 mm"], ["Bốn trụ", "Ø2,0 · 1,6 · 1,0 · 0,6 mm"]], "sm") + '<p class="s">Phía dính tấm in có vát bậc cao 0,6 mm, vì mấy lớp đáy phơi rất lâu nên luôn phình ra. Kẹp thước ở phía mặt có khắc chữ, tránh phần vát.</p>', "1fr 1.1fr") + steps(
    "<b>Đeo găng tới hết bước 6 vì miếng chưa sấy.</b> Rửa sạch, bơm cồn qua lỗ và khe, để khô hẳn. Resin đọng trong lỗ làm kết quả sai.",
    "Đo <b>lưỡi</b> và <b>rãnh</b> của cả tám miếng bằng thước cặp, kẹp nhẹ, mỗi chỗ ba lần. Ghi vào phiếu trang 22.",
    "Lấy <b>lưỡi trừ rãnh</b>. Số dương là phơi quá tay, số âm là phơi thiếu.",
    "Chọn miếng có hiệu gần 0 nhất. Hai miếng ngang nhau thì lấy miếng phơi lâu hơn, vì chân đỡ và chốt chắc hơn.",
    "Thử lại bằng chốt thép: miếng đã chọn phải cho cả năm chốt vào bằng tay, không cần búa, không lỏng lẻo.",
    "Sấy UV cả tám miếng như nhau, tạm lấy 2 phút mỗi mặt (trang 14), đo lại, ghi vào phiếu. <b>Số sau khi sấy mới là số dùng để lắp:</b> miếng khác có hiệu gần 0 hơn thì đổi sang miếng đó.") + table(["Thấy gì", "Nghĩa là", "Làm gì"], [
    ["Chốt không vào lỗ, khe 0,2 bị bít, lưỡi trên 10,05", "Phơi quá tay", "Lấy miếng có thời gian ngắn hơn"],
    ["Trụ Ø1,0 hoặc vách 0,4 bị mất, cong, lưỡi dưới 9,95", "Phơi thiếu", "Lấy miếng có thời gian dài hơn"],
    ["Cả tám miếng đều quá tay hoặc đều thiếu", "Khoảng thử chưa đúng", "In lại: đều quá tay thì bớt 0,6 s ở mọi vùng, đều thiếu thì thêm 0,6 s ở mọi vùng"],
    ["Lưỡi và rãnh đúng mà lỗ vẫn chật", "Resin còn đọng trong lỗ", "Rửa lại, thông bằng chốt nhỏ hơn"],
    ["Khe 0,1 bị bít, trụ Ø0,6 bị cong", "Thường gặp với resin dai", "Bỏ qua"]], "sm") + note(f"Các mức 10,05 và 9,95 là mức mình tự đặt theo khe lắp chốt của robot (0,05 mm mỗi bên), chưa thử trên vật thật. Sau khi chọn được số, in bàn <code>in-thu-1</code> bằng đúng số đó để kiểm bằng chốt thật.")
     + f'<p class="s">Nguồn chưa thống nhất nên đo trước hay sau khi sấy{c("hpa", "sit")}, nên ở đây đo cả hai lần.</p>', zoom=1.06)

page("Tháo bản in và rửa", '<h2>Tháo khỏi máy</h2>' + steps(
    f"Đeo găng, kính. Đợi hết nhỏ giọt. Luồn <b>khay hứng</b> vào song song với khay resin, vặn hai núm{c('m16')}.",
    f"Gạt tay khoá lên, rút tấm in ra, giữ ngang. <b>Không để rơi trúng màn LCD</b>{c('m16')}.",
    f"Đậy nắp máy, <b>mang tấm in sang bàn rửa</b>. Xịt cồn, lau resin bám trên tấm in{c('j26')}. Không nhúng cả tấm in vào hộp cồn: resin chui vào khối lò xo tự cân bằng{c('ph16')}.",
    "Luồn dao cạy vào <b>mép đế</b> (mép dưới có vát sẵn), bẩy nhẹ từng góc, không cạy ở mảnh. Hướng dao ra xa tay. Riêng bàn phơi sáng không có đế: luồn dao vào góc miếng, tránh lưỡi và rãnh.",
    "Tách từng mảnh kèm giá đỡ, xếp vào khay theo đúng chỗ trên hình bàn. <b>Mảnh không khắc mã</b>, lẫn nhau rất khó nhận ra: mỗi bàn có một ảnh cùng tên, đuôi <code>.png</code>, ghi mã từng chỗ. Đặt tấm in ngửa lên, xoay cho khớp ảnh, so hình vài mảnh to trước khi tách.") + "<h2>Rửa, làm khô, sấy</h2>" + baths() + steps(
    f"<b>Hộp cồn 1:</b> khuấy nhẹ khoảng 1 phút cho trôi resin bám ngoài. <b>Hộp cồn 2</b> (sạch): khoảng 1 phút{c('j22')}, chải nhẹ các rãnh.",
    f"Nếu có máy siêu âm (không bắt buộc): đặt mảnh trong hộp cồn đậy nắp, thả vào bể nước 1 đến 2 phút, <b>tắt chế độ làm nóng</b>, không đổ cồn thẳng vào bể{c('j26')}.",
    f"<b>Bơm cồn qua từng lỗ chốt</b> bằng ống tiêm{c('ff')}. Resin đọng trong lỗ sẽ khô cứng khi sấy và làm lỗ chật. Hai đế <b>H59, H60</b> (<code>ban-den-04</code>) có hốc nhỏ dễ đọng resin: bơm cồn vào cả các hốc đó.",
    f"<b>Tổng thời gian trong cồn không quá 5 phút</b>. Đây là mức của Siraya cho một loại resin dai tương tự{c('sir')}, Jamghe không ghi giới hạn. Ngâm lâu thì mảnh hút cồn, phồng lên, hỏng chốt nhỏ{c('hd')}.",
    f"Thổi khô các lỗ, để khô ít nhất <b>30 phút</b>{c('fl', 'gs')}. Cồn còn sót gây đốm trắng hoặc nứt khi sấy{c('j22')}.",
    f"Sờ bằng tay đeo găng: còn dính thì rửa và làm khô lại{c('sir')}, không cố sấy cho hết dính{c('hd')}.", start=6) + note(f"Cồn hộp 1 đục, mảnh rửa xong vẫn dính thì đổi: lấy hộp 2 xuống làm hộp 1, rót cồn mới vào hộp 2{c('hd')}. Cồn cũ là chất thải nguy hại, xem trang 21."))

page("Sấy UV và gỡ giá đỡ", f'''
<h2>Sấy bao lâu</h2>
<p>Jamghe ghi 30 đến 60 giây, sấy trong nước, cả hai mặt{c("j26")}. Hãng ghi thời gian tuỳ độ mạnh của hộp sấy; hộp hãng dùng khi thử mạnh 200 mW/cm². Hộp sấy gia đình thường yếu hơn nhiều, nên phải tìm thời gian riêng: <b>?</b></p>
{steps(f"Bắt đầu với <b>2 phút mỗi mặt</b> trên các mảnh của bàn <code>in-thu-1</code>. Đây là số mình tự chọn để thử, không phải của hãng.",
       "Đeo găng, ấn que nhựa vào chỗ khuất: còn lún thì sấy thêm từng 2 phút. Còn dính thì rửa, để khô như trang 13 rồi mới sấy lại.",
       "Bấm thử chốt của mảnh thử. Chốt gãy ngay, không kịp uốn, mặt gãy phẳng thì có thể đã sấy quá tay: lấy mảnh khác, giảm thời gian.",
       "Ghi thời gian đã chọn vào phiếu trang 22 và dùng cho mọi mảnh dày tương tự.")}
{ul(f"Sấy trong bình nước trong suốt giúp mảnh mỏng đỡ cong{c('j22')}. Cồn phải khô hẳn trước khi thả vào nước. Sấy xong thổi khô cả trong lẫn ngoài{c('j26')}.",
    f"Sấy thiếu hoặc sấy quá đều làm giảm độ bền{c('wrf')}. Không cố tình sấy thiếu cho chốt dẻo: mảnh vẫn tự cứng dần khi để ngoài sáng.",
    "Mảnh xong rồi cất chỗ không có nắng.")}
<h2>Gỡ giá đỡ trước hay sau khi sấy</h2>
<p>Nguồn chưa thống nhất. Formlabs khuyên <b>sấy xong mới gỡ</b> để mảnh khỏi cong{c("fl")}. Elegoo gỡ <b>trước khi rửa và sấy</b>{c("gs")}. Cộng đồng cũng khuyên gỡ trước khi sấy, vì lúc đó chân còn mềm{c("tdp")}.</p>
{table(["Loại mảnh", "Cách làm mặc định"], [["Vỏ giáp to, tấm mỏng, thanh dài", "Sấy khi còn giá đỡ, gỡ sau"], ["Mảnh nhỏ, đặc, nhiều chốt", "Gỡ trước, rồi sấy"], ["Mảnh của hai bàn thử", "Mỗi cặp thử một cách, ghi lại cách nào ít sứt hơn"]])}
<h2>Cách gỡ</h2>
{two(steps("Cắt các thanh giằng trước, để từng chân đứng riêng.", "Cắt từng chân bằng kìm cắt sát, <b>chừa lại khoảng 0,5 mm</b>. Không bẻ, không giật cả chùm: đầu chạm sẽ bứt theo một miếng của mảnh.", "Đi từ chân ngoài vào, giữ mảnh ở chỗ dày. Đeo kính, vụn bắn xa."),
     f'<img class="fig" src="{shot("in-thu-1-0", 900, (1700, 450, 2200, 1250))}"><p class="s">Chân đỡ (xám) chạm mảnh (cam) bằng đầu nhỏ 0,4 mm, ở mặt ghép là 0,3 mm.</p>', "1.5fr 1fr")}''', zoom=1.09)

nfit = sum(int(r["chan_tren_mat_ghep"]) for r in FIT)
top = sorted(FIT, key=lambda r: -int(r["chan_tren_mat_ghep"]))[:12]
page("Gọt mặt ghép và doa lỗ", tip() + f'''
<p style="margin-top:3mm">Robot lắp bằng chốt và ngàm, không keo, không ốc. Một vết chân đỡ cao 0,2 mm trên mặt ghép cũng đủ làm mối nối không vào hết. Giá đỡ đã tránh mặt ghép ở chỗ nào tránh được. Còn lại <b>{nfit} điểm trên {len(FIT)} mảnh</b> của bàn chính buộc phải chạm, cần gọt kỹ.</p>
{steps("Mở <code>supports.csv</code>, xem cột <code>chan_tren_mat_ghep</code>. Số khác 0 là mảnh phải gọt mặt ghép.",
       "Gọt bằng giũa kim, rồi nhám 400, tới khi móng tay không còn vướng. Gọt vết chân, không gọt cả mặt.",
       "Chốt và lưỡi bấm: gọt theo chiều dọc chốt, không gọt ngang.",
       "Lắp thử từng cặp. Không vào thì tìm chỗ bóng lên vì cọ, gọt đúng chỗ đó.")}
<h2>Mảnh có nhiều điểm phải gọt nhất</h2>
{table(["Mã", "Mảnh", "Bàn", "Số điểm"] * 2, [[*sum(([r["ma"], f"<code>{r['khoi']}</code>", r["ban"].replace("ban-", ""), r["chan_tren_mat_ghep"]] for r in (top[i], top[i + 6])), [])] for i in range(6)], "sm n")}
<h2>Lỗ</h2>
{ul("Thông từng lỗ bằng chốt thép nhỏ hơn một cỡ trước khi đo.",
    "<b>Chỉ doa lỗ ép chốt thép của mặt bích hông:</b> mảnh thử T25 (<code>in-thu-2</code>), rồi A61, A62 (<code>ban-den-02</code>), sau này thêm khung chậu A63. Dao 1,98 · 2,98 · 3,98 mm cho chốt Ø2, Ø3, Ø4, nhỏ hơn chốt 0,02 mm. Quay tay chậm, rút ra gạt phoi.",
    f"Bảng 2022 của Jamghe cho dòng ABS kỹ thuật ghi khoan và ta rô được{c('j22')}. Khoan bằng tay, không dùng máy tốc độ cao vì nóng chảy lỗ.",
    "Lỗ có chốt nhựa bấm thì không doa khi chưa thử. Doa rộng ra là không làm nhỏ lại được.")}
{warn("<b>Chà nhám ướt.</b> Nhúng nước khi chà để bụi resin không bay, vẫn đeo khẩu trang chống bụi và găng. Thu bụi bằng khăn ướt, không thổi.")}''', zoom=1.06)

ques = {}
for r in TP:
    ques.setdefault((r["ban"], r["mau_noi"]), dict(ma=[], q=r["cau_hoi"], can=r["can_them"]))["ma"].append(r["ma"])
short = lambda q: q.split(". Chốt bấm vào")[0]
r1 = [[", ".join(v["ma"]), short(v["q"]), v["can"] or ""] for (b, _), v in ques.items() if b == "in-thu-1"]
page("Hai bàn thử", f'''
<p>In <code>in-thu-1</code> trước ({CK["ban"]["in-thu-1"]["lop"]} lớp, khoảng {vn(CK["ban"]["in-thu-1"]["resin_cm3"], 0)} ml). Đạt rồi mới in <code>in-thu-2</code> ({CK["ban"]["in-thu-2"]["lop"]} lớp, khoảng {vn(CK["ban"]["in-thu-2"]["resin_cm3"], 0)} ml). Lần đầu in cả hai bàn bằng <b>resin đen</b>, với <b>đúng thông số sẽ in robot</b>. Tới lúc đổi sang resin trắng thì in lại bàn 1 bằng màu trắng.</p>
<h2>Bàn 1: thước lỗ và các kiểu chốt chính</h2>
{table(["Mã", "Câu phải trả lời", "Cần thêm"], r1, "sm k")}
<p class="s">Riêng các cặp chốt chẻ: bấm vào có gãy không, giữ được không, rút ra bấm lại 5 lần còn giữ không?</p>
<h2>Đọc thước lỗ T1</h2>
{two('<img class="fig" src="' + shot("in-thu-1-2", 900) + '">', ul("Mỗi hàng là một cỡ chốt. Năm cột là lỗ rộng hơn chốt 0 · 0,03 · 0,06 · 0,10 · 0,15 mm.", "Với mỗi cỡ, ghi <b>lỗ chặt nhất đẩy được bằng tay</b> và <b>lỗ đầu tiên thấy rơ</b>.", "Bốn lỗ to là ổ bi Ø9: ổ 9,00 · 9,03 · 9,06 · 9,10.", "Thước in nghiêng 45° như phần lớn lỗ thật, nên kết quả dùng được cho robot."), "1fr 1.3fr")}
<h2>Bàn 2: {len([1 for k in ques if k[0] == "in-thu-2"])} kiểu ngàm, khoá, lưỡi lò xo</h2>
<p>Danh sách câu hỏi đầy đủ nằm trong <code>test-pieces.csv</code>. Năm chỗ cần để vài ngày rồi đo lại xem còn chặt không: T12, T14-T15 ở bàn 1; T66-T67, T68-T70, T71 ở bàn 2.</p>
{table(["Kết quả", "Làm gì"], [["Mọi chốt vào được, giữ được, không gãy", "Đạt. In bàn chính với đúng thông số này"], ["Chốt nào cũng chật như nhau", "Giảm phơi lớp thường 0,1 đến 0,2 s, in lại bàn 1"], ["Chốt nào cũng lỏng như nhau", "Tăng phơi 0,1 đến 0,2 s. Vẫn lỏng thì phải sửa khe trong mẫu"], ["Chỉ một kiểu chốt hỏng, còn lại tốt", "Không đổi phơi sáng. Chụp ảnh, ghi mã, sửa kiểu chốt đó trong mẫu"], ["Chốt gãy ngay, không kịp uốn", "Giảm thời gian sấy UV, thử lại. Kiểm tra lại nhãn chai resin"]], "sm")}''', zoom=1.0)

thumb = lambda b: f'<img src="{shot(b + "-2", 520)}">'
page("Bàn chính", f'''
<p>{len(MAIN)} bàn, {N_MAIN} mảnh, tổng khoảng <b>{vn(ML / 1000, 2)} lít</b> resin tính cả giá đỡ ({vn(sum(CK["ban"][b]["resin_cm3"] for b in MAIN if "den" in b), 0)} ml đen, {vn(sum(CK["ban"][b]["resin_cm3"] for b in MAIN if "trang" in b), 0)} ml trắng). Mua dư, vì khay luôn phải còn ít nhất một phần ba và còn hao khi rửa, khi in hỏng.</p>
<div class="plates">''' + "".join(f'<div>{thumb(b)}<b>{b}</b><span>{CK["ban"][b]["manh"]} mảnh · cao {vn(CK["ban"][b]["cao_mm"], 0)} mm<br>{CK["ban"][b]["lop"]} lớp · {vn(CK["ban"][b]["resin_cm3"], 0)} ml</span></div>' for b in MAIN) + f'''</div>
{warn("<b>Nên chờ thử servo SG90 xong rồi mới in các bàn chính.</b> Nếu gối, hông, vai hoặc bụng phải thêm bánh răng thì vài mảnh trong các bàn này cũng đổi hình.")}
<h2>Thứ tự nên in</h2>
{steps("<b><code>ban-den-07</code></b>: thấp nhất và ít resin nhất trong nhóm đen, hỏng cũng ít thiệt.",
       "Các bàn đen còn lại, từ thấp tới cao. <code>ban-den-01</code> cao nhất, để cuối.",
       "Lắp thử các cặp mảnh đen đã có. Khung chậu, khung ngực, xương đùi, xương ống chân còn ở bàn chờ servo nên chưa lắp cả khung được.","Rửa khay, đổi sang resin trắng, <b>tìm lại phơi sáng cho màu trắng</b>, in lại <code>in-thu-1</code> bằng resin trắng. Đạt rồi mới in các bàn trắng.")}
{ul("Giờ in: đọc trong phần mềm sau khi cắt lớp. Số lớp quyết định giờ in, số mảnh trên bàn thì không.",
    "Trước mỗi bàn, so lượng resin phần mềm báo với lượng trong khay.",
    "In hỏng một vài mảnh thì không cần in lại cả bàn: ghi lại mã mảnh để xuất một bàn riêng cho các mảnh đó.")}''')

page("Máy báo lỗi", f'''
{table(["Màn hình hiện", "Nguyên nhân hay gặp", "Làm gì"], [
    ["<b>Foreign matter detected</b>", f"Vụn trong khay, tấm in bẩn hoặc chưa khoá, bàn rung, ánh sáng mạnh chiếu vào resin, <b>resin đặc vì lạnh</b>{c('wfm')}", "Kiểm tay khoá và hai núm. Lọc resin, lau tấm in. Làm ấm resin lên 25 đến 30 °C. Không ép in tiếp"],
    ["<b>Auto-leveling failed</b>", f"Bàn không phẳng, rung, tấm in chưa khoá hết, ốc tấm in lỏng, lỏng dây cảm biến{c('wlv')}", "Kiểm theo đúng thứ tự đó, rồi in lại"],
    ["Thiếu hoặc quá mức resin", f"Dưới một phần ba khay, trên MAX, hoặc tệp cần nhiều hơn lượng đang có{c('m16')}", "Châm hoặc múc bớt. Mức đã đúng mà vẫn báo thì rút USB, tắt máy rồi bật lại cho máy tự kiểm, không chạm máy. Đừng bấm mũi tên tròn (trang 20)"],
    ["<b>Mechanical sensor</b>", f"Mặt đặt không vững, lỏng cáp{c('wms')}", "Tháo tấm in, đổ resin ra chai, tắt máy, rút điện. <b>Hai người</b> khiêng máy xuống sàn phẳng (nặng 16 kg), lắp khay trống, bật lại để so"],
    ["<b>Resin Tank</b>", f"Khay lắp sai chiều, chưa vặn, tiếp điểm sấy bẩn{c('wtk')}", "Tắt máy, nhấc khay ra. Lau tiếp điểm ở đáy khay và trên máy bằng khăn không xơ thấm cồn, <b>đợi cồn khô hẳn</b>. Lắp đúng chiều, vặn hai núm, rồi mới bật"],
    ["<b>X-axis Motor Status</b>", f"Resin rò vào trục nghiêng khay, ốc trục lỏng, sai firmware, hỏng công tắc hành trình hoặc motor{c('wx')}", "Tắt máy, rút điện, không in tiếp, dù có thấy resin rò hay không. Chụp ảnh, liên hệ hãng"],
    ["Nút <b>Print</b> không bấm được", f"Tệp cắt cho sai máy, hoặc tệp hỏng khi chép{c('wpb')}", "Cắt lại với đúng hồ sơ <i>Saturn 4 Ultra 16K</i>, chép lại bằng USB FAT32"],
    ["Không thấy tệp", f"USB không phải FAT32 hoặc quá 16 GB, tên tệp có dấu hoặc ký hiệu, chép thẳng STL{c('wus')}", "Đổi tên không dấu, chép tệp .goo hoặc .ctb. Chép hết tệp trong USB ra máy tính rồi mới định dạng lại FAT32"],
    ["Không thấy Wi-Fi", f"Bộ phát chỉ bật 5 GHz{c('wwf')}", "Bật băng tần 2,4 GHz"]])}
<h2>Resin tràn vào máy</h2>
{steps("<b>Tắt công tắc, rút điện.</b>", f"Không chạy <i>Tank cleaning</i>: tia UV sẽ làm resin khô cứng ngay trên màn LCD{c('phf')}.", "Đeo găng, kính. Tấm in đã ở <b>cao hơn khay</b>: rút tấm in ra trước, rồi vặn hai núm, nhấc khay ngang sang khay hứng, thấm resin bằng khăn giấy. Tấm in <b>còn nằm trong khay</b>: không kéo, không nhấc khay, chỉ thấm resin quanh máy, chụp ảnh hỏi hãng.", f"Tràn nhiều thì phải mở nắp trước để lau{c('m16')}. Chưa làm bao giờ thì cứ để máy rút điện, chụp ảnh gửi hãng hỏi. <b>Trong máy còn resin thì chưa cắm điện lại.</b>")}
<h2>Chỉnh phẳng bằng tay: chỉ khi thật cần</h2>
<p>Chỉ làm khi tự cân bằng cứ báo lỗi, hoặc bản in chỉ bám một bên. Vào <b>Settings › Accessibility features › Manual leveling</b> và làm theo từng bước máy hướng dẫn{c("m16")}.</p>''', zoom=1.03)

page("Bản in hỏng", f'''
{table(["Thấy gì", "Thử theo thứ tự"], [
    ["Không có gì trên tấm in", f"Lau tấm in. Tăng thời gian lớp đáy{c('m16')}, mỗi lần 5 s (số mình tự chọn). Kiểm nhiệt độ resin. Soi màng xem có tấm mỏng khô cứng phủ kín không"],
    ["Đế bám một bên, góc bị bong", f"Kiểm tay khoá tấm in, kiểm tấm in có cân với màn không (chỉnh phẳng, trang 18), rồi tăng lớp đáy{c('wrf')}"],
    ["Đế còn, mảnh rơi khỏi chân đỡ", f"Làm ấm resin, để chế độ chậm, giảm lớp đáy 5 s nếu đế bám quá chặt{c('ph')}. Vẫn rơi mới tăng phơi lớp thường 0,2 s, và phải in lại <code>in-thu-1</code> để thử độ vừa"],
    ["Lớp bị tách, bị lệch", f"Kiểm hai núm khay, tấm in, màng chùng{c('m16')}. Chuyển sang chế độ chậm{c('nt')}. Máy có bị rung không"],
    ["Vỏ mỏng bị thủng lỗ nhỏ", f"Resin chưa kịp chảy vào: tăng <i>Rest Time After Retract</i> lên 2 đến 3 s, làm ấm resin. Lọc vụn, thử màng"],
    ["Đế dày hơn bình thường, chân đế loe ra", f"Phơi khi resin chưa kịp dàn ra: tăng <i>Rest Time After Retract</i>{c('ph')}. Bàn có giá đỡ thì chỉ đế bị, thường bỏ qua được"],
    ["Tiếng nổ to khi bóc", f"Lọc resin, làm ấm resin, xem có mảnh dính màng không{c('wns')}"],
    ["Bề mặt dính, đục trắng", "Rửa chưa sạch hoặc chưa khô đã sấy. Rửa lại, để khô 30 phút"],
    ["Lỗ chật ở mọi mảnh", "Phơi quá tay, hoặc resin đọng trong lỗ. Xem trang 12"],
    ["Mảnh cong sau khi sấy", "Sấy khi còn giá đỡ, xoay đều, chia thành nhiều lần ngắn"]])}
<h2>Dọn khay sau mỗi lần hỏng</h2>
{warn("<b>Bắt buộc.</b> Một mẩu resin cứng còn sót sẽ bị tấm in ép xuống màng và màn LCD ở lần in sau" + c("m16") + ".")}
{steps(f"Đeo găng, kính. <b>Tháo tấm in ra trước</b> (trang 13), vặn hai núm, nhấc khay ra. Đổ resin qua phễu lọc{c('m16')} vào chai riêng đã ghi nhãn (trang 21), xem trong phễu có mảnh vụn nào.",
       "Soi màng trước đèn. Có mảng khô dính thì <b>ấn nhẹ từ mặt dưới màng</b> cho bong ra, hoặc gỡ bằng miếng nhựa mềm. <b>Không dùng dao cạo kim loại</b>.",
       f"Nhiều vụn nhỏ: lau khô đáy khay, lắp khay lại, rót resin đã lọc phủ màng vài mm, chạy <b>Tool › Tank cleaning</b>, vụn dính vào một tấm mỏng, nhấc một góc rồi lột cả tấm{c('phf')}. Chỉ làm khi khay không rò. Thời gian phơi: hãng không công bố, <b>?</b>, thử 20 s trước.",
       "Lau khay bằng khăn mềm, lắp lại, vặn đều hai núm.")}''')

page("Bảo trì", f'''
{table(["Khi nào", "Việc"], [
    ["Trước mỗi lần in", f"Lau tấm in. Nhìn màng, mực resin, hai núm khay. Nghe tiếng máy khi tự kiểm{c('m16')}"],
    ["Sau mỗi lần in", f"Lau tấm in, lau resin dính ngoài khay, đậy nắp, tắt máy, rút điện{c('m16')}"],
    ["Mỗi tuần, khi in nhiều", "Lọc resin trong khay. Đưa màng ra trước đèn xem vết xước, vết mờ"],
    ["Mỗi tháng", "Đổ resin về chai riêng, tắt máy, rút điện, nhấc khay ra. Lau phần rãnh hứng với tới được, không tháo máy. Lau tiếp điểm sấy ở cả đáy khay và trên máy" + c("m16") + ", để khô hẳn rồi mới bật. Kiểm hai núm"],
    ["Hai đến ba tháng", f"Lau trục vít Z bằng khăn không xơ, tra mỡ{c('m16')}. Có tiếng rít thì tra sớm hơn"],
    ["Nghỉ quá 48 giờ", f"Đổ resin qua phễu lọc về chai riêng, lau khay, để khô{c('m16')}"]])}
<h2>Màng ở đáy khay</h2>
{ul(f"Là hàng hao mòn. Máy đếm số lần bóc và nhắc khi gần <b>60.000 lần</b>{c('m16')}. Xem số đếm ở <b>Tool › Device self-test</b>. Đừng bấm mũi tên tròn ở đó khi chưa thay màng: số đếm sẽ về 0.",
    f"Đừng chờ số đếm nếu màng đã <b>mờ trắng, xước, hoặc chùng</b>{c('m16')}. Cả {len(MAIN)} bàn chính cộng lại là " + f"{sum(CK['ban'][b]['lop'] for b in MAIN):,}".replace(",", ".") + " lớp, nên một màng đủ cho cả bộ nếu không bị xước.",
    f"Loại màng: Elegoo PFA cho Saturn 4 Ultra, 273 × 176 mm, dày 0,127 mm{c('pfa')}.",
    f"<b>Lật đáy khay xem kiểu nào rồi mới mua màng.</b> Kiểu bắt ốc: mua tấm màng rời{c('wfl')}. Kiểu cài bốn khoá: mua cả bộ khung màng{c('wfk')}. Thay xong nhớ bấm nút làm mới ở trang tự kiểm để số đếm về 0.")}
<h2>Thử màng có thủng không</h2>
{steps("Đổ hết resin, lau sạch trong khay, lau khô mặt ngoài.", "Đặt khay lên khăn giấy trắng khô, xa máy.", f"Đổ nước sạch vừa phủ màng, không nhúng khay, <b>không để ướt tiếp điểm sấy ở đáy khay</b>, đợi 10 đến 15 phút{c('phf')}.", "Khăn ướt là thủng: thay màng. Khô thì đổ nước vào thùng nước tráng (trang 21), không đổ xuống cống, lau khô hẳn khay rồi mới dùng lại.")}
<h2>Màn LCD</h2>
{ul(f"Tuổi thọ hãng ghi khoảng 2.000 giờ{c('m16')}. Kính bảo vệ dính resin thì lau ngay bằng khăn mềm thấm chút cồn. Kính xước hoặc nứt thì <b>đừng tự bóc</b>: thử màn, hình còn đủ thì in tiếp được, hình thiếu thì hỏi hãng{c('ph', 'ph16')}.",
    f"Thử màn: <b>tháo khay và tấm in ra trước</b>, rồi vào <b>Tool › Screen exposure</b>, chọn hình lưới hoặc toàn màn{c('wuv')}. Hình thiếu mảng, có vạch: có thể do màn, do cáp lỏng hoặc sai firmware{c('wlc')}, chụp ảnh gửi hãng trước khi mua màn mới. Không nhìn thẳng vào ánh sáng.",
    "Chạy thử màn khi khay còn resin sẽ làm resin đông thành tấm dưới đáy khay.")}''', zoom=1.06)

page("Rác thải và cất giữ", f'''
{warn(f"<b>Không đổ resin, cồn đã rửa, nước tráng xuống cống hay bồn cầu.</b> Lọc hoặc phơi nắng cũng không biến chúng thành nước thải thường{c('wrf')}.")}
{table(["Loại", "Cách xử lý"], [
    ["Mảnh hỏng, giá đỡ đã cắt", f"Rửa sạch, sấy hoặc phơi nắng cho cứng hẳn. Sau đó Formlabs coi là rác rắn thường{c('fld')}"],
    ["Khăn giấy, găng dính resin", f"Trải ra phơi nắng cho resin khô cứng, gom vào túi riêng. Ở Việt Nam, giẻ lau và đồ bảo hộ dính chất nguy hại mà chưa phân định thì phải gom như chất thải nguy hại{c('tt')}. Khăn thấm cồn: để vào hộp kim loại có nắp, không vò cục để trong phòng, gửi cùng cồn đã rửa"],
    ["Cồn đã rửa", "Thùng nhựa cứng, nắp kín, dán nhãn, không đổ quá 90 %" + c("tt") + ". Gửi đơn vị thu gom chất thải nguy hại. <b>Không để bay hơi trong phòng</b> vì dễ cháy"],
    ["Nước tráng, nước sấy", "Thùng riêng, nắp kín, dán nhãn, gửi cùng cồn đã rửa"],
    ["Resin cũ, resin bẩn", f"Đeo găng, đổ từng lớp mỏng vào hộp trong có nhãn, phơi nắng 1 đến 10 ngày tới khi cứng hết{c('fld')}. Lớp dày có thể nóng lên khi đông, làm từng ít một. <b>Resin lẫn cồn thì không phơi</b>: bỏ vào thùng cồn đã rửa"],
    ["Chai rỗng", "Đậy nắp, gom chung với chất thải nguy hại"]])}
<h2>Luật ở Việt Nam</h2>
<p>Luật Bảo vệ môi trường, Điều 83: nơi phát sinh chất thải nguy hại phải để riêng, không trộn với rác thường, và giao cho cơ sở có giấy phép{c("lbv")}. Nghị định 08/2022 cho lưu giữ tối đa một năm kể từ khi phát sinh{c("nd")}. Nơi thu gom ở địa phương của mình: <b>?</b>, cần hỏi phường hoặc sở. Phần này để tham khảo, cần người rành luật xem lại trước khi mở xưởng.</p>
<h2>Cất resin</h2>
{ul("Đậy kín, để tối, xa nguồn nhiệt, xa tầm tay trẻ em.",
    "Resin đã dùng: lọc rồi đổ vào <b>chai riêng ghi nhãn</b> (tên, màu, ngày), không đổ ngược vào chai mới còn nguyên.",
    "Ghi ngày mở chai lên nhãn. Trước khi dùng lại thì lắc kỹ và để yên 30 phút.")}
<h2>Cất mảnh in</h2>
{ul("Mỗi bàn một hộp, dán nhãn mã. Không để nắng chiếu, vì mảnh sẽ cứng dần và giòn hơn.",
    "Tấm mỏng để nằm phẳng, không đè vật nặng.",
    "Không dùng mảnh in resin để đựng đồ ăn, thức uống.")}''')

blank = lambda n, cols: "".join("<tr>" + "<td>&nbsp;</td>" * cols + "</tr>" for _ in range(n))
page("Phiếu ghi", f'''
<h2>Máy và resin</h2>
<table class="form"><tr><td>Máy: Saturn 4 Ultra 16K</td><td>Firmware:</td><td>Nút tạm dừng nằm ở:</td></tr><tr><td>Resin, màu:</td><td>Số lô, ngày mở chai:</td><td>Hộp sấy UV, công suất:</td></tr></table>
<h2>Bàn phơi sáng</h2>
<p class="s">Ngày: ........ Màu: ........ Nhiệt độ phòng: ....... °C. Resin: ....... °C. Vùng 1 là miếng: ☐ A4 ☐ khác: ........</p>
<table class="form num"><tr><th>Vùng</th>{"".join(f"<th>{i}</th>" for i in range(1, 9))}</tr>{"".join(f"<tr><td>{t}</td>" + "<td>&nbsp;</td>" * 8 + "</tr>" for t in ("Miếng", "Phơi (s)", "Lưỡi (mm)", "Rãnh (mm)", "Lưỡi trừ rãnh", "Chốt vào được", "Lưỡi sau sấy", "Rãnh sau sấy"))}</table>
<p>Đã chọn: phơi lớp thường <b>........ s</b>, lớp đáy <b>........ s</b>, sấy UV <b>........ phút mỗi mặt</b>.</p>
<h2>Mỗi lần in</h2>
<table class="form"><tr><th style="width:13%">Ngày</th><th style="width:17%">Bàn</th><th>Phơi thường, đáy (s)</th><th>Nhiệt độ</th><th>Giờ in</th><th style="width:33%">Kết quả, mã mảnh hỏng</th></tr>{blank(13, 6)}</table>
<h2>Thước lỗ T1</h2>
<table class="form num"><tr><th>Chốt thép</th><th>Ø1,0</th><th>Ø1,2</th><th>Ø1,6</th><th>Ø2,0</th><th>Ø3,0</th><th>Ø4,0</th></tr><tr><td>Lỗ chặt nhất đẩy được bằng tay</td>{"<td></td>" * 6}</tr><tr><td>Lỗ đầu tiên thấy rơ</td>{"<td></td>" * 6}</tr></table>''', zoom=1.0)


def sources():
    miss = [s[0] for s in SRC if s[0] not in USED]
    assert not miss, ("nguồn không dùng tới", miss)
    li = [f"<li><b>{k}.</b> {t}. <span>{u}</span></li>" for _, k, t, u in SRC]
    cut = 26
    page("Nguồn và chỗ chưa biết", f'''<h2>Còn phải thử hoặc hỏi</h2>
{ul("Phơi sáng đúng cho máy, màu và phòng của mình: <b>?</b>, làm theo trang 11, 12.", "Thời gian sấy UV: <b>?</b>, tuỳ hộp sấy.", "Khe lắp của chốt khi in thật: <b>?</b>, chờ hai bàn thử.", "Thời gian của <i>Tank cleaning</i>, vị trí nút tạm dừng: <b>?</b>, không tìm thấy tài liệu của hãng.", "Tên trên nhãn chai có đúng là Art Engineering không: xem khi nhận hàng.")}
<h2>Nguồn</h2><p class="s">Mở ngày {DATE}. "Cộng đồng" là bài viết hoặc diễn đàn, chưa được hãng xác nhận. Câu không có số nguồn là cách làm chung hoặc quy ước của bộ Tusker.</p><ol class="src">{"".join(li[:cut])}</ol>''', zoom=1)
    page("Nguồn (tiếp)", f'<ol class="src" start="{cut + 1}">{"".join(li[cut:])}</ol>', zoom=1)


sources()

# ------------------------------------------------------------------ xuất
CSS = '''
@font-face{font-family:B;font-weight:400;src:url(FONT/BeVietnamPro-Regular.ttf)}@font-face{font-family:B;font-weight:500;src:url(FONT/BeVietnamPro-Medium.ttf)}
@font-face{font-family:B;font-weight:600;src:url(FONT/BeVietnamPro-SemiBold.ttf)}@font-face{font-family:B;font-weight:800;src:url(FONT/BeVietnamPro-ExtraBold.ttf)}
@page{size:210mm 297mm;margin:0}*{box-sizing:border-box;margin:0;padding:0}
body{font:400 9.6pt/1.46 B;color:#131418;-webkit-print-color-adjust:exact;print-color-adjust:exact}
section{position:relative;width:210mm;height:297mm;overflow:hidden;padding:15mm 17mm 17mm;break-after:page}
h1{font-weight:800;font-size:23pt;line-height:1.15;letter-spacing:-.4pt;margin-bottom:3.5mm}h2{font-weight:600;font-size:12pt;line-height:1.3;margin:4.2mm 0 1.6mm}
.lead{font-size:11pt;color:#3d424b;margin-bottom:4mm}p{margin-bottom:1.6mm}.s{font-size:8.4pt;color:#565c66;margin-top:1.2mm}b{font-weight:600}.r{color:#b3261e}
sup{font-size:6.4pt;line-height:0;color:#8a6118;margin-left:.3mm}code{font:500 .92em B;background:#eef0f3;border-radius:1mm;padding:.1mm 1.1mm;white-space:nowrap}
ul{padding-left:4.6mm}ul li{margin:.9mm 0}ul li::marker{color:#B5832A}
ol.st{list-style:none;counter-reset:s}ol.st>li{counter-increment:s;position:relative;padding-left:8mm;margin:1.5mm 0;min-height:5.4mm}
ol.st>li:before{content:counter(s);position:absolute;left:0;top:.1mm;width:5.4mm;height:5.4mm;border-radius:50%;background:#131418;color:#fff;font-weight:600;font-size:8.2pt;line-height:5.4mm;text-align:center}
.warn,.note{border-radius:1.4mm;padding:2.4mm 3.6mm;margin:3mm 0}.warn{background:#fdf3e0;border:.35mm solid #B5832A}.note{background:#f3f4f6}
table{border-collapse:collapse;width:100%;margin:1mm 0 1.5mm}th{font-weight:600;text-align:left;font-size:8.4pt;color:#565c66;vertical-align:bottom}th,td{padding:1.25mm 2.6mm 1.25mm 0;border-bottom:.22mm solid #d9dce1;vertical-align:top}
table.sm{font-size:8.7pt}table.sm th,table.sm td{padding:.85mm 2.2mm .85mm 0}table.num th:not(:first-child),table.num td:not(:first-child){text-align:center}
table.k td:first-child,table.n td{white-space:nowrap}table.form td,table.form th{border:.22mm solid #a9afb8;padding:1.15mm 1.6mm;font-size:8.6pt}
.two{display:grid;gap:7mm;align-items:start}.two h2:first-child{margin-top:0}.in{display:flow-root}.fig{width:100%;max-height:62mm;object-fit:contain;display:block}
.plates{display:grid;grid-template-columns:repeat(4,1fr);gap:2.4mm 4mm;margin:2.5mm 0}.plates div{border:.22mm solid #d9dce1;border-radius:1.4mm;padding:1.6mm}.plates img{width:100%;height:21mm;object-fit:contain;display:block}.plates b{font-size:8.6pt}.plates span{display:block;font-size:7.8pt;line-height:1.35;color:#565c66}
ol.src{padding-left:7mm;font-size:8pt;line-height:1.34}ol.src li{margin:.9mm 0}ol.src span{color:#565c66;overflow-wrap:anywhere}
.foot{position:absolute;left:17mm;right:17mm;bottom:7.5mm;display:flex;justify-content:space-between;align-items:center;font-size:7.8pt;color:#6b717b}.foot img{height:6mm}
.cover{background:#131418;color:#fff;padding:0}.cover .cl{position:absolute;left:15mm;top:13mm;height:42mm}.cover .pic{position:absolute;left:17mm;right:17mm;top:66mm;height:118mm;background:#fff;border-radius:2mm;display:flex;align-items:center;justify-content:center}.cover .pic img{max-width:94%;max-height:92%}
.cover .ct{position:absolute;left:17mm;bottom:20mm}.cover h1{font-size:43pt;letter-spacing:-1.2pt;line-height:1.06;margin-bottom:6mm}.cover p{font-size:15pt;line-height:1.4;color:#D9A63F;font-weight:500}.cover .d{font-size:10pt;color:#c9ccd2;margin-top:5mm;font-weight:400}
'''.replace("FONT", uri(B / "guideline/fonts"))
foot = lambda i: f'<div class="foot"><img src="{logo("mark", "color-light")}"><span>VPII Tusker · Hướng dẫn in 3D · {DATE}</span><span>{i}</span></div>'
H = "".join(h.replace("@@FOOT@@", foot(i + 1)) for i, h in enumerate(P))
JS = "<script>document.fonts.ready.then(()=>{document.querySelectorAll('section:not(.cover)').forEach((s,i)=>{const f=s.querySelector('.foot').getBoundingClientRect().top;let b=0;[...s.children].forEach(e=>{if(!e.classList.contains('foot'))b=Math.max(b,e.getBoundingClientRect().bottom)});s.dataset.du=Math.round((f-b)/3.7795)})})</script>"
f = TMP / "guide.html"
f.write_text(f'<!doctype html><html lang="vi"><meta charset="utf-8"><title>VPII Tusker - Hướng dẫn in 3D</title><style>{CSS}</style><body>{H}{JS}</body></html>', encoding="utf-8")
run = lambda *a: subprocess.run([CHROME, "--headless=new", "--disable-gpu", f"--user-data-dir={ROOT / 'env/cache/chrome-print'}", "--allow-file-access-from-files", "--virtual-time-budget=15000", *a, f.as_uri()], capture_output=True, check=True, timeout=120)
left = [int(x) for x in re.findall(r'data-du="(-?\d+)"', run("--dump-dom").stdout.decode("utf-8", "replace"))]
print("chỗ trống cuối mỗi trang (mm), từ trang 2:", left)
OUT.unlink(missing_ok=True)
run("--no-pdf-header-footer", "--generate-pdf-document-outline", f"--print-to-pdf={OUT}")
n = len(re.findall(rb"/Type\s*/Page[^s]", OUT.read_bytes()))
print(OUT.name, n, "trang,", round(OUT.stat().st_size / 1e6, 1), "MB")
assert n == len(P) and len(left) == n - 1 and min(left) >= 0, "có trang bị tràn"
for want, title in ((5, "Mở hộp"), (7, "Đổ resin"), (8, "Cắt lớp: nạp"), (10, "In một tệp"), (11, "Tìm thời gian"), (13, "Tháo bản in"), (15, "Gọt mặt"), (16, "Hai bàn"), (17, "Bàn chính"), (18, "Máy báo"), (19, "Bản in hỏng"), (21, "Rác thải"), (22, "Phiếu ghi")):
    assert f"<h1>{title}" in P[want - 1], ("số trang dẫn chiếu sai", want, title)
