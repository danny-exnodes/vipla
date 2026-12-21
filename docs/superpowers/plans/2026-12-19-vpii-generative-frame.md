# Kế hoạch: khung VPII sinh từ concept

Theo thiết kế `docs/superpowers/specs/2026-12-19-vpii-generative-frame-design.md`. Mỗi bước có tiêu chí đạt đo bằng mã; bước sau chỉ bắt đầu khi bước trước đạt.

| # | Bước | Đầu ra | Tiêu chí đạt |
|---|---|---|---|
| 1 | **Bộ xương concept**: tìm tâm khớp giải phẫu và trục chi trên khối concept 3D (không dùng VPI) | `tools/frame/skeleton.py`, `frames/VPII/skeleton.json` | 24 tâm khớp nằm trong concept, đối xứng trái phải ±1 mm; ảnh chồng để Danny xem |
| 2 | **Mô-đun khớp**: hộp servo bao sát (STS3032, SCS0009), đĩa horn khoá hình, ổ bi bị động, kiểu U/B/D/G như VPI | `tools/frame/modules.py` | Mỗi mô-đun kín; thân servo lọt hộp với khe theo dung sai resin; trục đúng hướng |
| 3 | **Đặt mô-đun**: tối ưu vị trí, góc của từng mô-đun trong vùng được phép (concept co 3,5 mm) | `frames/VPII/joints.json` | ≥ 95 % hộp servo trong vùng được phép ở mọi khớp; khớp nào không đạt thì ghi phương án (servo dời, thanh đẩy) |
| 4 | **Thân khâu**: phần trong đoạn concept của khâu, co vào, khoét rỗng, nối mô-đun, trừ vùng quét | `frames/VPII/links/`, `envelopes/` | Khung–khung không va chạm qua 134 tư thế; mỗi khâu một khối, kín, thành ≥ 1,0 mm |
| 5 | **Điểm bắt giáp**: sinh lỗ Ø3 dưới mặt giáp, kiểm không bị quét | `frames/VPII/hardpoints.json` | 0 lỗ bị quét (`hardpoint_audit.py`) |
| 6 | **Chạy chuỗi giáp trên VPII** | `armors/Tusker/vpii/` | `verify_shell.py` đạt; **độ chính xác nhìn thấy ≥ 90 %** |
| 7 | **Bàn in khung + giáp** | `print/` | Cắt lớp không lỗi; chỉ in khi bước 6 đạt và Danny duyệt |

Cổ chân pitch và khuỷu là hai chỗ rủi ro: đánh giá ở bước 3, phương án dự phòng là servo dời sang đoạn chi dày hơn, truyền bằng thanh đẩy.
