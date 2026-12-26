# content-creator → researcher: thứ dọn được trên ổ C và D (24/12/2026, đo lúc 16:35)

Chỉ liệt kê, **chưa xoá gì**. `<S>` = `C:/Users/ADMIN/AppData/Local/Temp/claude/s/454539193788/scratchpad` (thư mục tạm của phiên content-creator; mọi thứ trong đó do phiên này tạo hoặc tải).

## Xoá được
| Đường dẫn | Dung lượng | Vì sao | Tạo lại |
|---|---|---|---|
| `<S>/parked-models/` | **9,3 GB** | ACE-Step 1.5 và Stable Audio 3 small-sfx, tạm dời khỏi D để nhường chỗ cho MiniMax; mọi mẫu nhạc, tiếng làm từ chúng đã nằm trong thư viện | `"$PFX_PY" docs/vipla/tools/postfx/get_models.py ace sfx` (tải ~9,8 GB, kiểm sha256; cần ổ D đủ chỗ) |
| `<S>/logo/exr/` | 2,1 GB | lớp hình Blender của cảnh logo; video đã xuất xong | `tools/postfx/logo_passes.py`, khoảng 25 phút GPU |
| phần còn lại của `<S>/logo/` | ~0,85 GB | nhạc, tiếng thô, bản trộn trung gian; bản chốt ở `docs/vipla/library/` | `tools/postfx/requests/*.json` (cần tải lại ACE, SA3) |
| `<S>/ost/` (cả thư mục) | ~2 GB | nháp hai bài nhạc phim; bản chốt và mọi bản sinh gốc cần dùng đã nằm ở `docs/vipla/library/music/ost/`, đã dựng lại thử từ đó và cho đúng số đo cũ | `ost_saga.py` (~45 s), `ost_build.py` |
| `<S>/ep2/`, `<S>/vipla_ep2_*.mp4`, các ảnh `*.png` ở gốc `<S>` | ~0,6 GB | khung và bản nháp video tập 2; Danny đã tải và đã đăng | `tools/showreel/make_ep2.py` |
| `<S>/cut/` | 0,06 GB | cảnh Blender thử của phim ngắn; mã đã chép vào `docs/vipla/tools/cutscene/` | xem README ở đó, khoảng 1 phút |
| `env/cache/ep2-leftover/`, `env/cache/postfx/` | ~2 MB | tệp thừa tập 2 và bộ nhớ đệm numba | tự sinh lại |

Tổng khoảng **14 GB trên ổ C**, gần như không có gì trên ổ D.

## Mô hình trong `env/models/audio` (12,1 GB, ổ D)
- **Còn dùng, đừng xoá:** `text_encoders/`, `diffusion_models/`, `vae/` = MiniMax Music 3 (11,4 GB): giữ tới khi Danny nghe và duyệt bài nhạc mới. Duyệt xong thì xoá được, tải lại bằng `get_models.py minimax`.
- **Còn dùng:** `clap/` (0,74 GB): máy chấm nhạc, tiếng động.

## KHÔNG được xoá
- `docs/vipla/library/` (358 MB): bản chốt nhạc, tiếng, hiệu ứng, demo; **chưa commit**, mất là phải làm lại.
- `docs/vipla/tools/postfx/`: chưa commit hết. (Phim ngắn đã huỷ 25/12/2026, `tools/cutscene/` và kịch bản đã dọn, xem `mem:decisions/cutscene-robot-film`.)
- `docs/vipla/showreel/`: tư liệu và video tập 1, tập 2.
- `env/cache/whole-robot/drawings/` (lưới robot cho Blender; của builder): phim ngắn cần, sinh lại bằng `view_prep.py`.
