# Đánh số chi tiết và runner

## Runner

- Mỗi runner là **một** màu nhựa. Nhóm mảnh theo màu trước, rồi mới theo vùng cơ thể.
- Mỗi runner mang một chữ cái. Khung dùng A–F, giáp bắt đầu từ G.
- Không dùng chữ I, O, Q vì dễ nhầm với 1 và 0.
- Runner rộng tối đa 220 mm. Nếu dài quá bàn in thì tách thành `X1`, `X2`, hoặc in rời từng mảnh.

## Số chi tiết

- Số chi tiết = chữ cái runner + số thứ tự: `G1`, `G2`, … `H1`.
- Bên phải đánh số trước, bên trái đánh số ngay sau.
- Số trên bản vẽ runner, bản vẽ từng mảnh và hướng dẫn lắp phải khớp nhau.

## Linh kiện mua sẵn

| Mã | Loại |
|---|---|
| `S01`–`S24` | Servo, theo ID khớp |
| `BR` | Ổ bi |
| `V` | Vít. `V2` = vít M2×6 tự ren; `V5` = trục bản lề Ø2 (nếu không in liền) |
| `DT` | Điện tử |
| `ST` | Giá đỡ |

## Điểm bắt giáp trên khung

| Ký hiệu trong `hardpoints.json` | Nghĩa |
|---|---|
| `D3.1x5` | Lỗ Ø3,1 sâu 5 mm, cho chốt Ø3 in liền trên giáp |
| `M2-pilot-D1.8x5` | Lỗ mồi Ø1,8 sâu 5 mm cho vít M2 tự ren |

## Cần xác nhận

Docstring `runner.py` gốc ghi khung dùng A–D và giáp từ E, khác với README gốc (A–F, G). Bộ này theo README. Số runner thật của khung VPI: `?`.
