# Checkpoint: workbench — 2026-12-24 (bản cuối, cập nhật sau khi thêm tiếng Anh; không còn lượt nào đang chạy)

## What was done
- 12 việc của `docs/R&D/workbench/PLAN.md` đã dựng, lõi đã chốt (pytest 1.161 đạt lúc 16:55). Báo cáo đóng việc: `env/cache/workbench-sdd/final-close-report.md`.
- Giao diện mới (Trình diễn, Kỹ thuật) cài lúc 17:15. Buổi tối thêm **tiếng Anh** cho mọi phần khách xem (`mem:decisions/workbench-public-page`).
- Sửa lỗi trang trắng: một file script bị từ chối (502) khi nhiều yêu cầu tới cùng lúc. Hàng chờ kết nối của hai máy chủ Python tăng từ 5 lên 128; trang và cửa lọc tự hỏi lại.

- 18:47, sau `/clear`: thêm **nhạc nền** (OST bản 4, lặp liên tục) và nút loa cho mặt Trình diễn, đã lên link công khai và vào bản một file (24 MB). Mới: `web/js/music.js`, `tests/music.test.mjs`, `web/brand/ost-4.m4a` (git bỏ qua). Sửa: `wb/server.py`, `showcase/build.py`, `README.md`, `web/index.html`, `web/show.css`, `web/js/show.js`, `web/js/en.js`, `tests/test_server.py`. Chưa nghe trên iPhone thật.

## Files changed
- cto đã commit thư mục này ở `59247e4` (trừ `SPEC.md`). **Sau đó còn thay đổi chưa commit:** `README.md`, `wb/server.py`, `web/**`, `tests/api.test.mjs`, `tests/lang.test.mjs`, `web/js/en.js`, `web/js/lang.js`.

## Current state
- Trang chạy hai thứ tiếng trên link công khai. Đạt: 54 bài thử trang, 95 bài của `test_server.py`, quét cửa lọc, 5 lần mở qua link thật không lỗi. **Chưa chạy lại cả bộ pytest** sau khi thêm một dòng vào `wb/server.py`. **Chưa thử trên điện thoại thật.**
- Sáu công cụ chỉ có trên máy (Ghi chú, Thông số, Bản lưu, Sửa tay, Bàn in, Độ bền) bên trong vẫn chỉ có tiếng Việt; khách không thấy các công cụ này.
- Kiểm tra đủ: `demo`, thân dưới đang dùng: đạt. `1-frame`, `5-cap-spine-blade`: KHÔNG đạt vì servo gập bụng (`mem:backlog/upper-body-crunch-servo-and-steps`).

## Trang và cổng (bật lại từ gốc kho, `env/venv/Scripts/python.exe -B`)
- 8777: `docs/R&D/workbench/wb.py serve "docs/R&D/upper-body/snapshots/5-cap-spine-blade" --port 8777 --jobs 2`, chờ `/api/light` báo `"state": "done"`.
- 8778, cửa chỉ xem: `env/cache/workbench-sdd/public/gate.py 8777 8778`, rồi `ngrok http 8778`. Link ở `env/cache/workbench-sdd/public/LINK.txt` (không ghi vào kho công khai). Thêm `#en` hoặc `#vi` để mở sẵn thứ tiếng.
- Trang nháp: `ui/tools/dev.py 8777 8791`, mở `/?public#en`.
- Đóng phiên hoặc tắt máy thì link tắt, ngrok mở lại có thể ra địa chỉ khác. `/clear` không tắt (theo nhật ký phiên bản, chưa thử).
- Mã việc nền: trang `by43f8s6p` (khởi động lại 18:45 để có kiểu file nhạc), cửa lọc `bl2vu05f3`, ngrok `btlvz849z`, giữ máy thức `bqgl1mz9c`. Phiên mới thử `http://127.0.0.1:8777/api/tools`, `http://127.0.0.1:8778/api/tools` và link trước tiên. Danny bảo dừng thì tắt cả bốn.

## Next steps
1. **Giao cho nhà đầu tư ngày 2026-12-25.** Bản Trình diễn trong một file đã làm theo lời Danny ("lưu local thôi, rồi gửi file anh xem"): `docs/R&D/workbench/showcase/VPII-Tusker-showcase.html`, dựng lại bằng `showcase/build.py` khi trang 8777 đang chạy; git bỏ qua file này. Đã gửi, chờ Danny xem. Không đưa lên mạng khi Danny chưa chọn chỗ.
2. Danny thử trên iPhone, sửa theo góp ý; sau đó chụp lại `docs/R&D/workbench/shots/` (đang là giao diện cũ).
3. Gửi vỏ ngoài trước để mạng yếu thấy robot sớm (nay 28 giây).

## Danny đã dặn
- Tên mảnh và bước lắp giữ tiếng Anh. Tự làm đến khi hoàn thiện, làm nhanh. Chỉ ghi trong `docs/R&D/workbench/` và `env/`; không commit; không keo, không vít.

## Blockers / Risks
- Vật chắn 2-4 mm nằm giữa hai góc thử vẫn lọt. `check` không đo độ dày.
- `SPEC.md` dòng 3 và 10 có tên người, cần bỏ trước khi đưa lên kho công khai.
