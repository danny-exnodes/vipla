# Checkpoint: researcher — 2026-12-21

Phiên chỉ nghiên cứu + ghi tài liệu (Danny giao). KHÔNG sửa file của phiên builder.

## What was done
- Đợt 1: tra cứu web 4 luồng (bằng sáng chế Bandai, kit Nhật, hãng Trung Quốc, quy tắc in 3D).
- Đợt 2 (Danny yêu cầu): gom mọi thứ vào `docs/R&D`; tải + xem 138 hình bằng sáng chế; 44 ảnh kit thật kiểm chứng đề xuất ba lớp; 30 ảnh runner.
- Hội đồng 4 ghế (cơ cấu, chế tạo, sản phẩm, phản biện) xét đề xuất ba lớp của Danny (khung / giáp trượt mặt phẳng / giáp chi tiết module trên lớp trượt).

## Files changed
- Tạo `docs/R&D/` : README.md, 01-frame-armor-joint-research.md (chuyển từ docs/vipla/research/, file của chính phiên này), 03-council-review.md, sources/ (4), council/ (4), figures/{patents,layers,runners}.
- Không sửa file nào khác.

## Current state
- Cả 4 ghế: CHẤP NHẬN CÓ SỬA ĐỔI. Giữ khung + "lớp mang + module tách màu"; bỏ "lớp 2 trượt toàn thân" (không ảnh Motor Nuclear nào chứng minh; trượt chỉ có ích ở sau gối, váy hông); ba lớp chồng đều không vừa bề dày 2,0–3,5 mm (cần 3,2; có chốt 3,9).
- Kiến trúc đề xuất: L0 FRAME / L1 JOINT (giáp khớp đồng trục, nơi duy nhất chuyển động) / L2 SHELL (lớp mang trơn) / L3 ACCENT (module màu, loại A/B/C). Chưa duyệt, chưa thử.
- Đính chính: nắp JP5025033B1 ở SAU gối (bản tổng hợp đợt 1 ghi sai, đã ghi chú đầu file).
- Ghế phản biện đọc được số mới của builder: độ chính xác 83,2 % (không phải 86,0), không keo 8/8. Chưa tự kiểm.

## Next steps
- Chờ Danny trả lời 3 câu (03-council-review.md §9): lớp 2 trên kit thật chuyển động thế nào (video); mục tiêu chính của ba lớp; có cho in mẫu thử trước mốc 90 % không.
- Nếu Danny duyệt: chuyển §7 (thứ tự việc, mẫu thử, tiêu chí dừng) cho builder qua comms.

## Phiên 2 cùng ngày: Danny trả lời
- Lớp trượt TỊNH TIẾN ở gối, hông, bắp tay, bắp đùi; module chi tiết gắn trên lớp trượt. Mục tiêu chính: che phủ toàn bộ khung. Chi tiết chỉ trên vỏ (phần lộ qua khe để sau). CHO PHÉP in mẫu kỹ thuật trước mốc 90 %.
- QUY TẮC: phải xin phép Danny MỖI LẦN muốn chuyển việc cho builder.
- Ghi tại `docs/R&D/04-owner-decisions-and-revised-direction.md` (hướng đã chỉnh: đẩy bằng tiếp xúc + lò xo hồi là phương án thử trước; 6 việc H1–H6 chờ phép). Chưa gửi gì cho builder.
- Còn thiếu từ Danny: video kit thật (cái gì đẩy lớp trượt), ngưỡng khung lộ, máy in + resin, phép cho H1–H6.

## Phiên 3 cùng ngày: chuyển giao cho builder
- Builder nhắn xin tài liệu (độ khớp bên đó 84,0 %). Danny duyệt mức C, TRỪ bước in thật (máy in đang đặt).
- Đã gửi builder qua SendMessage: quyết định của Danny, danh sách file docs/R&D, phát hiện theo vùng, số liệu resin, H1–H6 (H4/H5 chỉ dựng file, không in). Tin đã vào hộp thư builder, chưa có xác nhận đã đọc.
- Quy tắc mới (Danny): builder HỎI thì researcher trả lời ngay, không cần xin phép. Researcher TỰ CHỦ ĐỘNG giao việc mới thì vẫn phải xin phép. Không mở khoá bước in thật (máy in đang đặt).

## Phiên 4: builder báo xong H1, H2, H3, H6 (chỉ thông báo, không hỏi)
- Lộ khung 8,95 % đứng / 9,9 % xấu nhất → gần hết là hở TĨNH (vai có thanh càng thò ra, mặt trước gối, mu bàn chân, cổ tay, eo, cổ). Lớp trượt chỉ giải ~1 điểm.
- Tịnh tiến: hông ≤ 4 mm, vai/bắp tay trên ≤ 5,5 mm (khả thi); gối, khuỷu > 40 mm từ 45° (không khả thi → lớp quay).
- Giải thích của researcher: Bandai gối/khuỷu là khớp kép nên trượt ngắn; VPII một trục.
- H6: ba "khe chốt" là ba khe khác nhau (builder đính chính hội đồng).
- Ghi tại docs/R&D/05-builder-h1-h3-findings-review.md. Không trả lời builder (không có câu hỏi).

## Blockers / Risks
- Máy in, resin, mô-men servo, khối lượng robot đều `?`/giả định.
- Tài liệu dự án lệch nhau (khe chốt 0,2/0,05/0,1; khe giáp–khung 0,3/0,6; allow_glue; 134 vs 290 tư thế) — liệt kê ở 03 §2, chưa ai sửa.
- IP: nhiều cơ cấu hay còn bảo hộ; chưa tra ở VN.
- Ảnh bên thứ ba trong figures/layers, figures/runners: chỉ tham khảo nội bộ.
- PDF lạc ngoài dự án: `C:\Users\ADMIN\.claude\projects\D--Projects-Danny-en-gunpla\676d1aba-0137-4924-be86-3e35c6a80390\tool-results\webfetch-1797824541884-bc63w5.pdf` (chưa xoá).
