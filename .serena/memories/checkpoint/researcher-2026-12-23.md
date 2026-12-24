# Checkpoint: researcher — 2026-12-23

## What was done
- Báo cáo 09–16. Mới nhất: thân dưới (chân, hông, chậu) thành MỘT bộ, 133 loại mảnh, 257 mảnh, 0 vít, 0 keo, 131 bước lắp: `docs/R&D/lower-body/out`, `docs/R&D/16-lower-body-merged.md`.
- Kiểm tra độc lập tìm ra vỏ mông tự tuột; đã sửa `buttock_rim` và thử lại.
- Viết kế hoạch bộ công cụ + trang xem 3D cho một phiên riêng: `docs/R&D/workbench/SPEC.md`, `PLAN.md`.

## Danny quyết (nói trực tiếp với researcher, 23/12)
- Không vít, không keo: `mem:decisions/no-glue-no-screws`. Góc được lệch tới 10 %; chấp nhận lộ khung khi chuyển động; giáp trượt làm sau.
- Tay, chân, hông, đầu là cụm độc lập nối bằng chốt và lỗ.
- Cần làm luôn trang xem 3D có công cụ như Claude 3D Builds (chưa có gói để dùng), không cần khung chat; Danny tự khởi chạy phiên riêng.
- Bản đầy đủ: `docs/R&D/leg-straight/DECISIONS.md`.

## Files changed
- `docs/R&D/`: 13–16, README, `leg-snap/`, `hip-pelvis/`, `lower-body/`, `workbench/`. Chưa commit.

## Current state
- Mẫu mới nhất là `lower-body/out`; `leg-straight`, `leg-sliding` chỉ để đối chiếu. Chưa in, chưa thử tải.
- Đã báo builder nhập từ `lower-body/out`.

## Next steps
- Cụm tay: dựng bằng bộ công cụ sau khi đợt 1 của workbench xong. Sau đó ngực và bụng, đầu.
- Giáp trượt: chỉ khi Danny yêu cầu (`OPEN-FOR-SLIDING.md` ở leg-sliding và hip-pelvis).

## Blockers / Risks
- `rear_plate` chỉ giữ bằng ma sát; `servo_lock` chưa tính độ bền; răng trục SCS0009 là giả định; chốt chẻ tới 3,9 % trên giới hạn 4 %.
- Servo gối 1,37 lần ở 6 V (1,05 ở 4,8 V). Không có chốt chặn góc: phần mềm phải khoá.
- Ổ D còn khoảng 4 GB. Máy tự ngủ sau 1 giờ: việc dài phải giữ máy thức.
- Serena MCP không tự nối vào phiên này; ghi qua một server Serena chạy riêng.

## 20:15: ống chân hai nửa, đề xuất hình dáng
- Xong `docs/R&D/shin-halves/` (look, fit, bản ghép); `lower-body/out` chưa đổi. Chi tiết: `mem:comms/active/builder-to-researcher-shin-halves`.
- Đang chờ Danny duyệt hình và màu (điểm màu cả chân 89,4 %, dưới 90 %, do mảnh thêm).
- Sau khi duyệt: chốt `crest_blade` còn lỏng, thành dưới 0,6 mm, khe cạy, bỏ ngàm `cup_liner_*`, độ bền `shin_bone`, dây servo; rồi gộp vào lower-body và báo builder.
- 20:40: Danny DUYỆT hình ống chân, cho tự chọn màu (chọn kim loại), đồng ý chia đôi `ankle_column`. Đang làm bản hoàn chỉnh vào `docs/R&D/lower-body/out`.
- 23:40: ống chân hai nửa và vòng cổ chân chia đôi đã xong, gộp vào `lower-body/out` (139 loại / 269 mảnh), kiểm độc lập hai lượt. Báo cáo: `docs/R&D/16-lower-body-merged.md`, bài học: `docs/R&D/17-split-armour-and-cover-pieces.md`.
- Chờ Danny duyệt `docs/R&D/thigh-hip-covers/` (mũi sau đùi, nắp lưng hông). Duyệt xong: hoàn thiện chốt, khe cạy, gộp vào bản sao rồi mới thay `lower-body/out`.