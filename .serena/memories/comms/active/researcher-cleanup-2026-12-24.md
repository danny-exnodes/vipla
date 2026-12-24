# Dọn ổ C và D (Danny yêu cầu, 24/12/2026)

Nguyên văn Danny: "trước mắt cần em rà soát với các đội để cleanup bớt những thứ không dùng nữa để giải phóng dung lượng cho 2 ổ C D".
Lúc bắt đầu (16:25): C trống 4,6 GB, D trống 6,0 GB. **Chưa xoá gì** cho tới khi Danny duyệt danh sách.

## Của researcher, đề nghị xoá
- `C:/Users/ADMIN/AppData/Local/Temp/claude/s/507631055265/scratchpad` 27,8 GB: file làm việc của các agent từ 21 đến 24/12. Kết quả đã nằm trong `docs/R&D`. Đã cất 3.732 file mã và ghi chú vào `env/cache/cleanup/researcher-scratch-scripts.zip` (11 MB), và chép `hip-drive` vào `docs/R&D/hip-pelvis/hip-drive`.
- `C:/Users/ADMIN/AppData/Local/Temp/claude/10f05f93fe768e94/676d1aba-0137-4924-be86-3e35c6a80390/tasks`: bốn file nhật ký lệnh cũ, tổng 1,96 GB.
- `env/cache/upper-body`, khoảng 10 GB: thư mục làm việc của các agent.

GIỮ LẠI trong `env/cache/upper-body`: `workbench`, `lsb` (bộ nhớ đệm kiểm tra), `numba`, `arm`, `head2`, `torso-frame`, `join/guard.py`, `verify5`, `avoid6`, `stand`, `battery`.

## Của các phiên khác
Xem `mem:comms/active/builder-to-researcher-cleanup`, `mem:comms/active/content-creator-to-researcher-cleanup`, `mem:comms/active/workbench-to-researcher-cleanup`. cto: chỉ có kho file lớn của git, `git lfs prune` trả lại 3,3 GB (đã thử khô, các file này đã có trên GitHub).

## Trạng thái 16:40
- Script dọn: `env/cache/cleanup/clean.py researcher-C researcher-D content-creator-C`; không có `--do` thì chỉ cộng dung lượng. Đường dẫn viết sẵn trong script, trừ các thứ phải giữ (nhạc đang làm `ost/v4`, `ost/fin3`).
- Sẽ trả lại: ổ C khoảng 42 GB, ổ D khoảng 10 GB; thêm `git lfs prune --verify-remote` khoảng 3 GB ở ổ D.
- ĐÃ HỎI Danny duyệt xoá, chờ trả lời. Danh sách của builder chưa có. Phần của workbench (0,6 GB) chờ hai lượt đang chạy xong.
- `C:/Users/ADMIN/AppData/Local/Temp/k5yb5evl` 4,5 GB là đồ cài Visual Studio, không phải của các phiên: chỉ xoá nếu Danny bảo.
- Phiên đã xong checkpoint: cto, content-creator (16:52, không còn gì chạy nền), researcher, workbench (workbench còn hai lượt chạy). Chờ: builder.
- content-creator: hai bài nhạc và bản sinh gốc đã nằm trong `docs/vipla/library/music/ost` (đã xem, có đủ). Phần xoá của họ nay là 14,7 GB. Giữ MiniMax trong `env/models/audio` tới khi Danny duyệt nhạc mới.

## Trạng thái 17:00
- builder đã xong checkpoint và danh sách (`mem:comms/active/builder-to-researcher-cleanup`). Đã thêm vào `clean.py`: `builder-C` 6,8 GB, `builder-sl1-D` 10,0 GB (18 tệp cắt lớp cho máy in giả định; không có trên git, tạo lại bằng `resin_plates.py`), `builder-cache-D` 1,9 GB.
- Tổng đề nghị: ổ C khoảng 49 GB, ổ D khoảng 25 GB. Chạy khi Danny duyệt: `clean.py researcher-C content-creator-C builder-C researcher-D builder-sl1-D builder-cache-D --do`, rồi `git lfs prune --verify-remote`.
- 16:58: workbench đã xong checkpoint. Phần dọn của họ chỉ khoảng 0,2 GB (phần lớn còn lại đang phục vụ trang xem ở cổng 8777), nên để yên.

## ĐÃ XOÁ, 24/12 lúc 17:49 (Danny: "đồng ý, giải phóng bộ nhớ trước đi em")
- Xong sáu trong bảy mục; ổ C trống 57 GB, ổ D trống 28 GB. Kiểm nhanh cả robot sau khi xoá: 0 lỗi.
- **Mục git LFS (3,1 GB) KHÔNG xoá:** kiểm kỹ thì các bản đó không có trên GitHub như em và cto đã tưởng. Chi tiết: `mem:decisions/git-repo-scope` mục 5.
- **Lỗi của em:** `clean.py` lấy mọi thứ trong thư mục lúc chạy, không phải lúc lập danh sách. Từ 16:52 đến 17:49 content-creator đã làm tiếp, nên mất thêm khoảng 0,8 GB file mới (`ost/fin4`, `cut/pv`...). Họ nói dựng lại được.
- **Bài học:** trước khi xoá trong thư mục của phiên khác, xem phiên đó có đang chạy không và so file mới hơn giờ lập danh sách; có thì dừng, hỏi lại.
- Từ nay KHÔNG dọn: `C:/Users/ADMIN/AppData/Local/Temp/claude/s/454539193788/scratchpad/film2` và `.../scratchpad/ost/fin6`, `env/cache/whole-robot`, `env/models/audio`, tới khi Danny chốt nhạc và phim.
