"""Tạo file Excel bảng vật tư từ hai CSV và báo cáo 19. Chạy: bang_vat_tu.py <file ra .xlsx>
BẢN ĐẦU, sáng 24/12/2026. Bảng trên Drive nay là nguồn chính và nhiều hơn (tờ Công cụ hậu kỳ, giá mới): đừng tải file này đè lên. Chép từ Drive về kho: dong_bo_tu_drive.py."""
import csv, re, sys
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.formatting.rule import FormulaRule

HERE = Path(__file__).resolve().parents[1]
rd = lambda n: list(csv.DictReader(open(HERE / n, encoding="utf-8-sig")))
parts, buy = rd("phan-loai-manh.csv"), rd("mua-kim-loai-servo.csv")
report = (HERE.parent / "19-in-vat-lieu-nha-cung-cap.md").read_text(encoding="utf8")

HEAD, BAND, INPUT = (PatternFill("solid", fgColor=c) for c in ("1F2A44", "E8ECF4", "FFF7D6"))
line = Border(bottom=Side(style="thin", color="D0D5DF"))
F = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k)
wb = Workbook()

def sheet(title, headline, note, heads, widths, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    ws["A1"], ws["A2"] = headline, note
    ws["A1"].font, ws["A2"].font = F(size=14, bold=True), F(color="555555")
    for i, w in enumerate(widths, 1): ws.column_dimensions[L(i)].width = w
    if heads:
        for i, h in enumerate(heads, 1):
            c = ws.cell(4, i, h); c.font, c.fill = F(bold=True, color="FFFFFF"), HEAD
            c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        ws.row_dimensions[4].height = 32
        ws.freeze_panes = "C5"
    return ws

def style(ws, r0, r1, cols, right=(), fmt={}, inputs=()):
    for r in range(r0, r1 + 1):
        for c in range(1, cols + 1):
            x = ws.cell(r, c); x.border = line
            x.font = F(color="0000FF" if c in inputs else "000000", underline="single" if x.hyperlink else None)
            x.alignment = Alignment(wrap_text=True, vertical="top", horizontal="right" if c in right else "left")
            if c in fmt: x.number_format = fmt[c]

tong = sheet("Tổng hợp", "Bảng vật tư robot VPII Tusker", "", None, [46, 18, 18, 18, 18, 60], first=True)

# ---------- Cần mua
H = ["STT", "Món", "Nhóm", "Quy cách (mm)", "Số cần dùng", "Dự phòng", "Đơn vị mua", "Mua đợt 1", "Mua đợt 2", "Mua đợt 3",
     "Tổng số mua", "Đơn giá (đồng)", "Thành tiền (đồng)", "Trạng thái", "Nơi mua", "Trang đã xem", "Ngày xem giá", "Lưu ý", "Dùng cho mảnh"]
ws = sheet("Cần mua", "Danh sách cần mua",
           "Chữ xanh là số nhập tay, sửa được. Ô đơn giá màu vàng là chưa có giá: điền vào thì tổng tiền tự tính lại.",
           H, [6, 40, 15, 26, 10, 14, 14, 9, 9, 9, 10, 15, 17, 15, 28, 34, 12, 50, 36])
MEME = "https://www.meme3d.com/san-pham/may-in-3d-resin-elegoo-saturn-4-ultra-16k-lcd/"
JAM = "https://www.meme3d.com/san-pham/nhua-in-3d-resin-abs-jamghe-engineering-like/"
D = "24/12/2026"
rows = [  # món, nhóm, quy cách, cần, dự phòng, đơn vị, đợt 1, 2, 3, giá, nơi, link, ngày, lưu ý, mảnh
 ["máy in resin Elegoo Saturn 4 Ultra 16K", "Máy in, resin", "khổ in 211 x 118 x 220", 1, "", "cái", 1, None, None, 13500000, "Meme 3D, Cát Lái", MEME, D, "chưa đặt; giá gồm VAT; cần phòng riêng có quạt hút", ""],
 ["máy rửa và sấy Mercury XS", "Máy in, resin", "", 1, "", "cái", 1, None, None, 3500000, "Meme 3D, Cát Lái", MEME, D, "giá khi mua kèm máy in; mua riêng 4.000.000", ""],
 ["resin Jamghe ABS Art Engineer, 1 lít", "Máy in, resin", "", 3, "", "chai", 2, 1, None, 280000, "Meme 3D, Cát Lái", JAM, D, "mua trước 1 đen, 1 trắng để in thử", "mọi mảnh resin"],
 ["màng đáy khay resin, bộ 5 tấm", "Máy in, resin", "", 1, "", "bộ", 1, None, None, 750000, "Meme 3D, Cát Lái", MEME, D, "", ""],
 ["găng nitrile, kính, cồn rửa", "Máy in, resin", "", None, "", "", None, None, None, None, "", "", "", "chưa tính số lượng, chưa tìm giá", ""],
 ["quạt hút cho chỗ đặt máy in", "Máy in, resin", "", None, "", "", None, None, None, None, "", "", "", "chờ chọn chỗ đặt máy", ""],
]
def nhom(b):
    if b["loai"] == "nâng cấp": return "Đổi sang kim loại"
    return {"S": "Servo", "điện": "Điện"}.get(b["nhom"], "Kim loại")
UP = {"thứ tự 1": "bạc xoay cổ chân, tiện đồng thau (ưu tiên 1)", "thứ tự 2": "mặt bích hông, phay CNC nhôm (ưu tiên 2)",
      "thứ tự 3": "ống cách ở hông, tiện nhôm (ưu tiên 3)", "thứ tự 4": "mặt bích khớp gập bụng, phay CNC nhôm (ưu tiên 4)"}
def num(s): return int(s) if re.fullmatch(r"\d+", s or "") else (s or "")
for b in buy:
    if b["loai"] == "cắt": continue
    n, d = b["so_goi_mua"] or (b["so_can"] if b["loai"] == "nâng cấp" else ""), b["dot_mua"]
    n = int(n) if n.isdigit() else None
    q = [None] * 3
    if n is not None:
        m = re.match(r"(\d+) cái ở đợt 1", d)
        if m: q[0], q[1] = int(m[1]), n - int(m[1])
        else: q[int(re.search(r"đợt (\d)", d)[1]) - 1] = n
    g = re.match(r"(\d+) đồng / ([^(]+)", b["gia_da_thay"])
    price = int(g[1]) if g else None
    if "27 đô la" in b["gia_da_thay"]: price = "USD"
    rows.append([UP.get(b["mon"][:8], b["mon"]), nhom(b), b["quy_cach_mm"].replace("then 20 răng", "trục 20 răng").replace("then 25 răng", "trục 25 răng"),
                 num(b["so_can"]), num(b["du_phong"]), g[2].strip() if g else "", *q, price, b["mua_o_dau"], b["link"], b["ngay_xem"], b["luu_y"], b["dung_cho_manh"].replace(" ", ", ")])
for m in ("sơn lót, sơn màu, lớp phủ bóng", "decal nước và decal vân carbon", "đế trưng bày"):
    rows.append([m, "Hoàn thiện", "", None, "", "", None, None, None, None, "", "", "", "chưa tính số lượng; nơi bán xem tờ Nhà cung cấp", ""])
r0 = 5
for i, x in enumerate(rows):
    r = r0 + i
    mon, nh, qc, can, dp, dv, a, b_, c_, gia, noi, link, ngay, luu, manh = x
    vals = [f"=ROW()-{r0-1}", mon, nh, qc, can, dp, dv, a, b_, c_, f"=SUM(H{r}:J{r})", "='Tổng hợp'!B7*'Tổng hợp'!B8" if gia == "USD" else gia,
            f'=IF(OR(L{r}="",K{r}=0),"",K{r}*L{r})', "Chưa mua", noi, link, ngay, luu, manh]
    for c, v in enumerate(vals, 1): ws.cell(r, c, v if v != "" else None)
    if link: ws.cell(r, 16).hyperlink = link
r1 = r0 + len(rows) - 1; END = 200
style(ws, r0, r1, len(H), right={1, 5, 6, 8, 9, 10, 11, 12, 13}, fmt={12: "#,##0", 13: "#,##0"}, inputs={5, 6, 8, 9, 10, 12})
for r in range(r0, r1 + 1):
    if ws.cell(r, 12).value is None: ws.cell(r, 12).fill = INPUT
    if str(ws.cell(r, 12).value).startswith("="): ws.cell(r, 12).font = F(color="008000")
ws.auto_filter.ref = f"A4:{L(len(H))}{r1}"
dv = DataValidation(type="list", formula1='"Chưa mua,Đã hỏi giá,Đã đặt,Đã nhận"', allow_blank=True); ws.add_data_validation(dv); dv.add(f"N{r0}:N{END}")

# ---------- Cắt chốt
H2 = ["STT", "Món", "Kích thước cắt (mm)", "Số cần", "Dự phòng", "Số phải cắt", "Cắt từ", "Dùng cho mảnh", "Lưu ý"]
wc = sheet("Cắt chốt và dây", "Danh sách cắt chốt và uốn dây", "Vật liệu của các dòng này đã tính trong tờ Cần mua. Mọi chốt đều trơn, không ren.", H2, [6, 28, 26, 9, 10, 10, 30, 44, 60])
cut = [b for b in buy if b["loai"] == "cắt"]
for i, b in enumerate(cut):
    r = 5 + i
    for c, v in enumerate([f"=ROW()-4", b["mon"], b["quy_cach_mm"], int(b["so_can"]), int(b["du_phong"]), f"=D{r}+E{r}", b["mua_o_dau"].replace("cắt từ ", "").replace("cắt và uốn từ ", ""), b["dung_cho_manh"].replace(" ", ", "), b["luu_y"]], 1): wc.cell(r, c, v)
rc = 4 + len(cut)
style(wc, 5, rc, len(H2), right={1, 4, 5, 6}, inputs={4, 5})
wc.auto_filter.ref = f"A4:{L(len(H2))}{rc}"

# ---------- Mảnh
G = {"R2": "Resin dai", "R1": "Resin giống ABS", "M1": "Kim loại mua sẵn", "M2": "Kim loại phải gia công", "S": "Servo", "F": "In sợi nhựa"}
C = {"leg": "Chân", "hip": "Hông", "torso": "Thân", "arm": "Tay", "head": "Đầu", "stand": "Giá đỡ"}
H3 = ["STT", "Tên mảnh", "Cụm", "Nhóm vật liệu", "Số mảnh", "Kích thước (mm)", "Thể tích một mảnh (cm3)", "Thể tích cả robot (cm3)", "Màu", "Cách làm", "Đổi vật liệu được không", "Lý do", "Lưu ý"]
wp = sheet("Danh sách mảnh", "Danh sách mảnh và vật liệu", "Số liệu từ mô hình máy tính sáng 24/12/2026, trước khi thay đệm vai, cột sống và kiếm. Chưa in mảnh nào.", H3, [6, 26, 10, 22, 9, 22, 13, 13, 22, 34, 48, 60, 60])
for i, p in enumerate(parts):
    r = 5 + i
    for c, v in enumerate([f"=ROW()-4", p["ten"], C[p["cum"]], G[p["nhom"]], int(p["so_luong"]), p["kich_thuoc_mm"], float(p["the_tich_cm3"]), f"=E{r}*G{r}", re.sub(r" \(.*\)", "", p["mau"]), p["cach_lam"], p["thay_duoc_khong"], p["ly_do"], p["luu_y"]], 1): wp.cell(r, c, v if v != "" else None)
rp = 4 + len(parts)
style(wp, 5, rp, len(H3), right={1, 5, 7, 8}, fmt={7: "0.00", 8: "0.00"})
wp.auto_filter.ref = f"A4:{L(len(H3))}{rp}"

# ---------- Nhà cung cấp
H4 = ["STT", "Tên", "Loại", "Địa chỉ", "Điện thoại", "Mua gì ở đó", "Giá đã thấy", "Lưu ý", "Trang đã xem", "Ngày xem"]
wn = sheet("Nhà cung cấp", "Nhà cung cấp", "Đã mở trang để đọc, chưa gọi điện nơi nào. Gọi trước khi đi vì nhiều trang ghi lẫn địa chỉ cũ và mới.", H4, [6, 30, 24, 44, 26, 44, 50, 46, 40, 12])
sec, r = "", 5
for ln in report[report.index("## Nhà cung cấp ở TP."):report.index("Các nơi đã xem nhưng")].splitlines():
    if ln.startswith("### "): sec = ln[4:]
    m = re.match(r"\| \[(.+?)\]\((.+?)\) \| (.*) \|$", ln)
    if not m: continue
    t = [x.strip() for x in m[3].split(" | ")]; assert len(t) == 7, ln
    for c, v in enumerate([f"=ROW()-4", m[1], sec, t[0], t[1], t[2], t[3], t[6], m[2], t[4]], 1): wn.cell(r, c, v)
    wn.cell(r, 9).hyperlink = m[2]; r += 1
rn = r - 1
style(wn, 5, rn, len(H4), right={1}); wn.auto_filter.ref = f"A4:{L(len(H4))}{rn}"
for r in range(5, rn + 1): wn.cell(r, 5).number_format = "@"

# ---------- Tổng hợp
T = tong
T["A2"] = "Cập nhật 24/12/2026. Giá là giá thấy trên trang web ngày đó, chưa gọi cửa hàng nào, chưa mua món nào."
def head(r, xs):
    for c, h in enumerate(xs, 1):
        x = T.cell(r, c, h); x.font, x.fill, x.alignment = F(bold=True, color="FFFFFF"), HEAD, Alignment(wrap_text=True, vertical="center", horizontal="left" if c == 1 else "center")
def put(r, xs, fmts=None, bold=False, inputs=()):
    for c, v in enumerate(xs, 1):
        x = T.cell(r, c, v); x.border = line
        x.font = F(bold=bold, color="0000FF" if c in inputs else "000000"); x.alignment = Alignment(wrap_text=True, vertical="top", horizontal="left" if c in (1, 6) else "right")
        if fmts and 1 < c < 6: x.number_format = fmts
M = lambda c: f"'Cần mua'!${c}${r0}:${c}${END}"
P = lambda c: f"'Danh sách mảnh'!${c}$5:${c}${rp}"
head(4, ["Tiền các món đã có giá", "Đồng"])
put(5, ["Tổng các món đã có giá", f"=SUM({M('M')})"], "#,##0", bold=True)
put(6, ["Số món chưa có giá, chưa nằm trong tổng", f"=COUNTA({M('B')})-COUNT({M('L')})"], "0")
put(7, ["Tỉ giá dùng cho STS3032 (đồng / đô la Mỹ)", 26250], "#,##0", inputs={2})
put(8, ["Giá STS3032 của hãng (đô la Mỹ)", 27], "#,##0", inputs={2})
T["A9"] = "Tổng này thấp hơn tiền thật: chưa gồm phí gửi, thuế nhập servo và các món ô vàng ở tờ Cần mua."; T["A9"].font = F(italic=True, color="555555")
head(11, ["Tiền theo nhóm (đồng)", "Đợt 1", "Đợt 2", "Đợt 3", "Cộng", "Món chưa có giá"])
gs = ["Máy in, resin", "Servo", "Kim loại", "Điện", "Đổi sang kim loại", "Hoàn thiện"]
for i, g in enumerate(gs):
    r = 12 + i
    put(r, [g] + [f"=SUMPRODUCT(({M('C')}=$A{r})*1,{M(q)},{M('L')})" for q in "HIJ"] + [f"=SUM(B{r}:D{r})", f'=COUNTIFS({M("C")},$A{r})-COUNTIFS({M("C")},$A{r},{M("L")},">0")'], "#,##0")
r = 12 + len(gs)
put(r, ["Cộng"] + [f"=SUM({q}12:{q}{r-1})" for q in "BCDEF"], "#,##0", bold=True)
T.cell(r + 1, 1, "Đợt 1: máy in và hàng mẫu để đo, thử. Đợt 2: phần còn lại sau khi mẫu thử đạt. Đợt 3: đổi vài mảnh nhựa sang kim loại sau khi đã lắp thử.").font = F(italic=True, color="555555")
r += 3; head(r, ["Mảnh theo vật liệu", "Số loại", "Số mảnh", "Thể tích (cm3)", "", "Ghi chú"])
note = {"Resin dai": "khung, ổ servo, mảnh có chốt bấm", "Resin giống ABS": "in chung bằng resin dai để khỏi đổi chai", "Kim loại mua sẵn": "ổ bi, đĩa servo", "Kim loại phải gia công": "chốt cắt, dây uốn, thanh truyền, chốt bi", "Servo": "12 STS3032, 10 SCS0009 (thay bằng SC09)", "In sợi nhựa": "không mảnh nào của robot; chỉ hợp cho đế và đồ gá"}
s = r + 1
for g in ("Resin dai", "Resin giống ABS", "Kim loại mua sẵn", "Kim loại phải gia công", "Servo", "In sợi nhựa"):
    r += 1; put(r, [g, f"=COUNTIFS({P('D')},$A{r})", f"=SUMIFS({P('E')},{P('D')},$A{r})", f"=SUMIFS({P('H')},{P('D')},$A{r})", None, note[g]]); T.cell(r, 4).number_format = "#,##0.0"
r += 1; put(r, ["Cộng"] + [f"=SUM({q}{s}:{q}{r-1})" for q in "BCD"] + [None, None], bold=True); T.cell(r, 4).number_format = "#,##0.0"
r += 2; head(r, ["Lượng resin", "Số"])
put(r + 1, ["Phần thêm cho giá đỡ khi in (ước đoán)", 0.4], "0%", inputs={2})
put(r + 2, ["Resin cần cho một robot (ml)", f"=(D{s}+D{s+1})*(1+B{r+1})"], "#,##0")
put(r + 3, ["Số chai 1 lít dự trù mua", "='Cần mua'!K7"], "0"); T.cell(r + 4, 1, "Dự trù nhiều hơn mức cần vì phải in mẫu thử và có thể có bản in hỏng.").font = F(italic=True, color="555555")
assert ws["B7"].value.startswith("resin Jamghe")
r += 6; head(r, ["Việc cần chốt trước khi mua", "", "", "", "", ""])
for t in ("Chỗ đặt máy in resin: cần phòng riêng, có quạt hút ra ngoài.",
          "Hỏi ProE: SC09 còn hàng không, có đặt hộ STS3032 và HL-3606-C001 không.",
          "Hỏi người bán STS3032: trong hộp có đĩa kim loại 25 răng không, phí gửi bao nhiêu.",
          "Tìm xưởng tiện được chốt bi 3 mm, chân 1,6 mm (8 cái). Chưa nơi nào xác nhận làm được."):
    r += 1; T.cell(r, 1, t).font = F(); T.merge_cells(start_row=r, start_column=1, end_row=r, end_column=6); T.cell(r, 1).alignment = Alignment(wrap_text=True)
T.sheet_view.showGridLines = False
wb.save(sys.argv[1])
print(len(rows), "món mua;", len(cut), "dòng cắt;", len(parts), "loại mảnh;", rn - 4, "nhà cung cấp")
