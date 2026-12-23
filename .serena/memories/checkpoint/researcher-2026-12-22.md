# Checkpoint: researcher — 2026-12-22

## What was done
- Danny giao đợt nghiên cứu mới: khung xương các hãng, cơ chế dẫn động, bố trí servo. Giai đoạn 1: robot gắn GIÁ ĐỠ, servo chỉ mô phỏng chuyển động, không giữ thăng bằng.
- Đo cơ cấu gối từ video kit của Danny (Bandai RG Strike Freedom, KHÔNG phải Motor Nuclear). 3 luồng tra cứu: khung Bandai, khung hãng khác, servo.

## Files changed
- Tạo docs/R&D/06-inner-frame-mechanics-and-servo-layout.md; figures/{owner-kit,vpii-frame-study,frames-bandai,frames-other,servo-drive}; figures/.gitignore. Sửa README, thêm đính chính đầu 04 và 05.

## Current state
- Cơ cấu trượt đùi = tay quay–con trượt do khối gối kéo; tấm TRƯỚC tiến về gối để che (L≈1,76e, d≈1,30e, RMS 0,05e). Con số >40 mm của H2 không áp dụng.
- Phương án (chưa thử): gối 2 trục cách 16 mm, lùi 8 mm, 1 STS3032 trong đùi + thanh đẩy 6:9 + cung răng; 16 servo thay 22 (cổ chân, cổ tay thụ động).
- Tải treo: gối ~0,85–1,0 kg·cm, hông ~2 kg·cm (định mức STS3032 1,5).

## Danny quyết (2026-12-22)
- Gối HAI TRỤC. Cổ chân, cổ tay VẪN gắn servo → 22 servo (bỏ ý 16 servo). Kho GitHub giữ nguyên, Danny tự đổi. Cho phép gửi phương án cho builder.
- Đã kiểm chỗ servo cổ chân, cổ tay, khuỷu (06 §5.2); cẳng tay chật nhất. ĐÃ GỬI builder qua SendMessage (việc K1–K3, chỉ dựng file).

## Đợt hông + khớp khác (cùng ngày)
- docs/R&D/07-rg-frame-hip-and-other-joints.md: hông RG có trục gập trên tay lắc; giáp ống chân trước trượt theo cổ chân; VPII nên dời trục hông gập ra trước 7–12 mm (chậu nhường 22,6 % → 15–10 %).
- LỖI đã gửi builder: servo gối dọc cách trục 42 mm VA khâu hông. Đúng: nằm ngang, 30–34 mm. ĐANG CHỜ DANNY cho phép báo builder.

- Tối ưu servo (07 §4.4): 2 servo cổ chân cùng trong ống chân (SCS0009, hai thanh đẩy phối hợp); khuỷu nằm ngang trong bắp tay (nên SC-2304), 1 cặp răng; cổ tay trong cẳng tay. Hông giới hạn 45° (Danny: giáp vướng, không cần rộng). Danny cho tự chọn phương án cổ chân, khuỷu.
- CHƯA gửi builder các thay đổi này; đang xin phép (Danny chưa trả lời câu xin gửi).

- Danny xác nhận với builder: gối HAI TRỤC (không giữ một trục). Builder đã dựng chân đời 3 hai trục.
- Danny giao (qua builder) so giáp chân đời 3 với concept → docs/R&D/08-leg-concept-match.md, đã trả lời trong comms. Chờ Danny trả lời 3 câu.

## Hướng mới (chiều 22/12): chân đứng thẳng khớp concept
- Quyết định của Danny: `docs/R&D/leg-straight/DECISIONS.md` (bỏ giới hạn 2 %, chấp nhận sơn + decal, ảnh chếch phía trước làm chuẩn, mô phỏng rồi mới giáp trượt).
- Đã căn camera ba ảnh concept, bản đồ mảnh, soát chân đời 3: `docs/R&D/leg-straight/`. Bảng số của 08 SAI tỉ lệ, đã đính chính và báo builder.
- Chân thử dựng xong ở `docs/R&D/leg-straight/build/`; Danny đồng ý giao builder tối 22/12. Tiếp theo xem `mem:checkpoint/researcher-2026-12-23`.

## Next steps
- Builder hỏi thì trả lời ngay. Đọc kết quả K1–K3 khi builder báo.

## Blockers / Risks
- Kho GitHub vipla đang PUBLIC và đã có ảnh bên thứ ba (figures/layers, figures/runners). Ảnh mới đã chặn bằng .gitignore. Chờ Danny quyết ảnh cũ.
- Chỗ đặt servo khuỷu chưa chốt; máy in đang đặt.
