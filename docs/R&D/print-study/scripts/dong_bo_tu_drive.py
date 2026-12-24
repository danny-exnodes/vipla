"""Chép bảng vật tư trên Google Drive (nguồn chính từ 24/12/2026) về CSV trong kho.
Chạy: PYTHONPATH=env/cache/pylib/xlsx "$VIPLA_PY" dong_bo_tu_drive.py <bản xuất .xlsx từ Drive>
Ghi can-mua.csv, cong-cu-hau-ky.csv, nha-cung-cap.csv; đưa giá, nơi mua, số lượng mới vào mua-kim-loai-servo.csv.
Chạy lại mua_sam.py sẽ trả mua-kim-loai-servo.csv về giá cũ: phải chạy lại file này sau đó."""
import csv, sys
from pathlib import Path
from openpyxl import load_workbook
UP = Path(__file__).resolve().parents[1]
wb = load_workbook(sys.argv[1], data_only=True)
txt = lambda v: "" if v is None else str(int(v)) if isinstance(v, float) and v == int(v) else str(round(v)) if isinstance(v, float) else str(v)

def bang(to, ra):
    ws = wb[to]; dau = [c.value for c in ws[4] if c.value]
    W = [dict(zip(dau, (txt(c.value) for c in r))) for r in ws.iter_rows(min_row=5) if r[1].value]
    with open(UP / ra, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, dau); w.writeheader(); w.writerows(W)
    return W

mua = bang("Cần mua", "can-mua.csv"); cc = bang("Công cụ hậu kỳ", "cong-cu-hau-ky.csv"); ncc = bang("Nhà cung cấp", "nha-cung-cap.csv")

F = UP / "mua-kim-loai-servo.csv"
R = list(csv.DictReader(open(F, encoding="utf-8-sig", newline=""))); cot = list(R[0])
dong = [r for r in R if r["loai"] != "cắt"]; moi = mua[6:6 + len(dong)]          # sáu món đầu là máy in, resin
for r, m in zip(dong, moi):
    assert r["loai"] == "nâng cấp" or r["mon"][:9] == m["Món"][:9], (r["mon"], m["Món"])
    gia, dot = m["Đơn giá (đồng)"], [(i, m[f"Mua đợt {i}"]) for i in (1, 2, 3) if m[f"Mua đợt {i}"] not in ("", "0")]
    r.update(so_can=m["Số cần dùng"], du_phong=m["Dự phòng"], mua_o_dau=m["Nơi mua"], gia_da_thay=f"{gia} đồng / {m['Đơn vị mua']}" if gia else "chưa có giá",
             so_goi_mua=m["Tổng số mua"], thanh_tien_dong=m["Thành tiền (đồng)"], ngay_xem=m["Ngày xem giá"], link=m["Trang đã xem"],
             dot_mua=", ".join(f"{n} cái ở đợt {i}" for i, n in dot), luu_y=m["Lưu ý"])
with open(F, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, cot); w.writeheader(); w.writerows(R)

so = lambda W, k: sum(int(r[k] or 0) for r in W)
a, b, t = so(mua, "Thành tiền (đồng)"), so(cc, "Thành tiền (đồng)"), wb["Tổng hợp"]["B5"].value
assert abs(a + b - t) <= 3, (a, b, t)                                            # tổng trong kho phải khớp tổng trên Drive
print(len(mua), "món mua", a, "|", len(cc), "công cụ", b, "|", len(ncc), "nhà cung cấp | tổng trên Drive", round(t))
