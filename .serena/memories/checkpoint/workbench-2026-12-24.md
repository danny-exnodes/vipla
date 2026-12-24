# Checkpoint: workbench — 2026-12-24 (bản cuối, cập nhật sau khi cài giao diện mới; không còn lượt nào đang chạy)

## What was done
- 12 việc của `docs/R&D/workbench/PLAN.md` đã dựng; ba lượt thử độc lập, ba lượt sửa. Lõi đã chốt: pytest 1.161 đạt, 0 trượt; node 47 đạt, 0 bỏ qua (sau khi cài giao diện mới).
- `RESULT.md`, `README.md`, `PLAN.md` xong phần lõi. Báo cáo đóng việc: `env/cache/workbench-sdd/final-close-report.md`.
- Link công khai chỉ xem, vá nhanh cho điện thoại; **giao diện mới xong bản đầu** (`mem:decisions/workbench-public-page`), ảnh đã gửi Danny.

## Files changed
- `docs/R&D/workbench/**`, `env/requirements.txt`, `env/requirements.lock.txt`. **Chưa commit, chỉ có trên máy này.**

## Current state
- **Giao diện mới đã cài và đang chạy trên link công khai (Danny đồng ý lúc khoảng 17:15).** 47 bài thử trang đạt; thử qua link thật bằng điện thoại giả lập: đủ 5 phần trình diễn và chế độ Kỹ thuật, mô hình hiện sau 4,4 giây. Trang cũ còn ở `env/cache/workbench-sdd/ui/web-before/`, cửa lọc cũ `public/gate_old.py`. Mục "State" trong `ui/DESIGN.md`: cách làm trang, phần thiếu.
- Kiểm tra đủ: `demo`, thân dưới đang dùng: đạt. `1-frame`, `5-cap-spine-blade`: KHÔNG đạt vì servo gập bụng (`mem:backlog/upper-body-crunch-servo-and-steps`). Bộ mẫu cũ: hai đế giày chạm 18 mm³.
- Tốc độ (SPEC R4, máy đang bận 18-58 %): đạt hết trừ kiểm tra nhanh sau khi đổi `thigh_bone` (23-32 giây, đích 15); `foot_base` sát mốc; đổi 10 khớp cùng lúc có 4/75 lần quá 1 giây.

## Trang và cổng (bật lại từ gốc kho, `env/venv/Scripts/python.exe -B`)
- 8777, giữ khi Danny còn xem: `docs/R&D/workbench/wb.py serve "docs/R&D/upper-body/snapshots/5-cap-spine-blade" --port 8777 --jobs 2`
- 8778, cửa chỉ xem: `env/cache/workbench-sdd/public/gate.py 8777 8778`, rồi `ngrok http 8778`. Link nằm ở `env/cache/workbench-sdd/public/LINK.txt` (không ghi vào kho công khai).
- 8790 và 8791 (trang nháp) đã tắt; cách bật lại ở `ui/DESIGN.md`. Bật lại 8777 thì chờ `/api/light` báo `done` rồi mới đưa link.
- **`/clear` không làm tắt các trang này** theo nhật ký phiên bản Claude Code (máy đang dùng 2.1.358: "only foreground tasks are now cleared"); chưa thử trên máy này. **Đóng hẳn phiên hoặc tắt máy thì tắt theo**, ngrok mở lại có thể ra địa chỉ khác.
- Mã việc nền: trang `b1q6h49q5`, cửa lọc `b00n5aefm`, ngrok `btlvz849z`, giữ máy thức `bqgl1mz9c`. Phiên mới việc đầu tiên: thử `http://127.0.0.1:8777/api/tools`, `http://127.0.0.1:8778/api/tools` và link; cái nào không trả lời thì bật lại. Danny bảo dừng thì tắt cả bốn.

## Next steps
1. Danny thử trên iPhone, sửa theo góp ý. Sau đó mới chụp lại `docs/R&D/workbench/shots/` (ảnh đang là giao diện cũ) và sửa phần trang xem trong `README.md`, `RESULT.md`.
2. Việc hay nhất kế tiếp: gửi vỏ ngoài trước để mạng yếu thấy robot sớm (nay 28 giây).
3. Dọn theo `mem:comms/active/workbench-to-researcher-cleanup` sau khi Danny duyệt.

## Danny đã dặn
- Tự làm đến khi hoàn thiện, làm nhanh. Chỉ ghi trong `docs/R&D/workbench/` và `env/`; không commit; không keo, không vít; tối đa khoảng 8 tiến trình.

## Chờ Danny
- Kết quả thử giao diện mới trên iPhone. Buổi gặp nhà đầu tư khi nào, có cần bản tiếng Anh không. Tên mảnh Anh hay Việt. Có thử Rust cho phần tìm mảnh tuột không.

## Blockers / Risks
- Vật chắn 2-4 mm nằm giữa hai góc thử vẫn lọt. 44/89 loại mảnh in của bộ mẫu có chỗ mỏng hơn 0,6 mm; `check` không đo độ dày.
- `SPEC.md` dòng 3 và 10 có tên người, cần bỏ trước khi đưa lên kho công khai (SPEC chỉ sửa khi Danny cho phép).
