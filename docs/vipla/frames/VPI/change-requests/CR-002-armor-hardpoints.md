# CR-002: điểm bắt giáp của khung VPI không dùng được

| | |
|---|---|
| Ngày | 2026-12-18 |
| Người yêu cầu | Danny (phát hiện khi làm giáp Tusker) |
| Gửi tới | Bên giữ mã parametric sinh khung (cloud) |
| Trạng thái | **Danny duyệt 2026-12-19.** Chờ gửi cho bên sinh khung (người gửi và kênh gửi: `?`) |
| Liên quan | [CR-001](CR-001-screwless-joints.md) (đổi lỗ mồi M2 thành lỗ chốt) |

## 1. Vấn đề

Khi sinh giáp Tusker bằng mã (`tools/armor-shell/`), 26 trên 251 điểm bắt giáp không dùng được, và thêm một số lỗ nằm khuất dưới bao của chính khâu. Vì vậy vai và bụng chưa có giáp, còn lưng và mũ phải gắn tạm bằng cách khác.

Số liệu đo bằng mã trên dữ liệu bàn giao (đo lại bằng `tools/armor-interface/hardpoint_audit.py` và `tools/armor-shell/make_shell.py`):

### 1a. Lỗ bị khâu khác quét qua khi chuyển động

Một đế giáp thử Ø8, nhô 3 mm khỏi mặt khung, chạm khâu khác ở ít nhất một trong 134 tư thế:

| Lỗ | Bị khâu nào quét | Ghi chú |
|---|---|---|
| `chest.+X.0`, `.+X.1` | `abdomen` | `.+X.0` chạm ngay ở tư thế đứng yên |
| `chest.+X.2`, `.+X.3`, `chest.-X.10`, `.-X.11` | `shyoke_R/L` | Cả hai mặt bên ngực nằm trong vùng vai quét |
| `chest.+Y.4`, `chest.-Y.12` | `abdomen` | Khi gập ngực |
| `pelvis.+X.2`, `.+X.4`, `pelvis.-X.13`, `.-X.15` | `farm_R/L` | Cẳng tay quét qua hông |
| `neck.-Z.0`, `.-Z.1` | `chest` | Lỗ mồi M2 |
| `hipyoke_R/L.+Z.*` | `pelvis` | Lỗ mồi M2 |
| `ankle_R/L.+Z.*` | `shin_R/L` | Lỗ mồi M2 |

### 1b. Lỗ nằm khuất dưới bao của chính khâu

Bao của khâu (servo, horn, ổ bi…) nhô ra quá mặt lỗ, nên trụ đỡ của giáp không chạm được tới lỗ:

| Lỗ | Bao nhô quá mặt lỗ | Hệ quả |
|---|---|---|
| `head.+Y.1`, `.+Y.2` | 14,9 mm | Mũ không bắt được mặt trước |
| `head.-Y.4` | 6,9 mm | Mũ không bắt được mặt sau |
| `chest.-Y.14` … `.-Y.17` | 23,0 mm | Giáp lưng không bắt thẳng vào khung; hiện gắn vào giáp ngực bằng 3–4 chốt nối |
| `shyoke_R/L.+X.*` (M2) | 24,4 mm | **Vai không có giáp** |

## 2. Yêu cầu

| # | Yêu cầu |
|---|---|
| R1 | Dời các lỗ ở mục 1a ra khỏi vùng quét, hoặc bỏ chúng và thêm lỗ ở chỗ không bị quét trên cùng mặt |
| R2 | Với mỗi lỗ ở mục 1b: đưa lỗ lên mặt ngoài cùng của bao (thêm trụ nhô từ khung), sao cho không có gì của khâu nhô quá mặt lỗ trong bán kính 4 mm |
| R3 | Vai: ít nhất 2 lỗ chốt `D3.1x5` trên mặt ngoài của `shyoke`, không bị bao che, cách nhau ≥ 15 mm |
| R4 | Mũ: ít nhất 2 lỗ chốt không bị che trên mỗi nửa (trước/sau hoặc trái/phải) |
| R5 | Bụng (`abdomen`) và hai bên hông (`pelvis` ±X): mỗi mặt ít nhất 2 lỗ không bị quét và không nằm sau phần nhô theo hướng lắp |
| R6 | Bàn giao kèm danh sách lỗ đã kiểm bằng đế thử Ø8 × 3 mm qua 134 tư thế (có thể dùng `hardpoint_audit.py`) |

## 3. Tiêu chí nghiệm thu

1. `hardpoint_audit.py` trên khung mới: 0 lỗ bị quét.
2. `make_shell.py` với `armors/Tusker/shell/style.json`: vai, mũ, bụng, hông bên đều có ≥ 2 chốt bắt khung; không mảnh nào bị bỏ.
3. `verify_shell.py`: mọi tiêu chí đạt.

## 4. Bổ sung 2026-12-19: giáp resin theo concept

Khi nắn khối 3D của concept lên khung (`armors/Tusker/resin/REPORT.md`), chỉ 44 % bề mặt concept thành được mảnh gắn chắc. Ngoài các lỗ ở mục 1:

| # | Yêu cầu thêm | Lý do (số đo) |
|---|---|---|
| R7 | Lỗ bắt giáp cho bắp tay trên (`uarm`), vai (`shyoke`), cổ, khớp hông (`hipyoke`), cổ chân: lỗ chốt `D3.1x5`, ít nhất 2 lỗ trên mỗi mặt cần phủ | Hiện chỉ có lỗ mồi M2 bị quét hoặc bị che: các vùng này không có giáp |
| R8 | Ở bắp tay (`uarm2`), bàn chân, mặt trước cẳng tay: đưa lỗ ra trên trụ nhô sao cho từ mặt lỗ tới mặt ngoài của concept còn ≥ 3,8 mm | Concept ôm sát khung ở đây; trụ đỡ chốt resin cần 3,8 mm |
| R9 | Xem lại servo hông và gối nếu muốn chân dày như concept | Giáp chân theo concept: 52 g mỗi chân ở thành 1,25 mm resin, ngân sách hiện 45 g |
