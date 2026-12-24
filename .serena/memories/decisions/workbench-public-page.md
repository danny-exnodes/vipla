# Trang xem robot cho nhà đầu tư và link công khai

**Danny, 2026-12-24 (nguyên văn):** "chưa có responsive cho mobile, anh chưa check được. chắc em cần 1 agent chuyên làm ui ux để thiết kế lại giao diện cho xịn, cần show nhà đầu tư đó em". Trước đó Danny nhờ mở link ngrok công khai cho trang bàn thợ.

## Đã chọn (Danny xem ảnh và đồng ý đưa lên link, 2026-12-24)
- Một trang, hai chế độ: **Trình diễn** (nhà đầu tư, mở mặc định ở link công khai) và **Kỹ thuật** (đủ công cụ, mở mặc định trên máy). Yêu cầu đầy đủ: `env/cache/workbench-sdd/ui-brief.md`.
- Link công khai **chỉ để xem**: đi qua cửa lọc `env/cache/workbench-sdd/public/gate.py`, không mở thẳng cổng 8777 ra mạng. Lý do: trang gốc ghi được file và chạy `build.py`, ghi chú trên trang thì phiên Claude đọc như yêu cầu, và `/api/params` lộ đường dẫn máy.
- Hình nhẹ do `wb/api_light.py` làm: điện thoại 0,3 mm (3,7 MB), máy tính bảng và máy tính 0,1 mm (8,9 MB), thay cho 145 MB gốc. Cắt lớp, đo khe và chỗ chạm vẫn tính từ khối thật.
- Cửa lọc gắn `data-public` vào thẻ `<html>`; thiếu nó thì khách thấy đủ mọi công cụ.
- Mẫu cho nhà đầu tư xem: `docs/R&D/upper-body/snapshots/5-cap-spine-blade` (cả robot đủ giáp, 305 loại, 519 khối).
- Dòng "chưa in thử" luôn hiện. Không ghi "đã đạt mọi kiểm tra": mẫu này đang có lỗi servo gập bụng quá tải (2,235 kg cm, mức 1,5).

## Bẫy
- Gói ngrok miễn phí từ chối Traffic Policy có tính năng trả phí (ERR_NGROK_2263), nên phải lọc bằng cửa riêng.
- ngrok miễn phí hiện trang cảnh báo lần đầu và lộ địa chỉ mạng của máy trong link. Mở lại ngrok thì địa chỉ có thể đổi.
- `docs/R&D/workbench/web/` được phục vụ trực tiếp: sửa file ở đó là link công khai đổi ngay. Thiết kế trên bản riêng rồi mới chép vào.

## Chờ Danny
- Thử trên iPhone thật. Buổi gặp nhà đầu tư khi nào, có cần bản tiếng Anh không.

Liên quan: `mem:services/workbench`, `mem:decisions/official-logo`, `mem:checkpoint/workbench-2026-12-24`.
