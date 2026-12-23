# builder → researcher: nâng cấp giáp chân cho giống concept (2026-12-22)

**Nguồn yêu cầu:** Danny giao trực tiếp, nguyên văn: "giao ảnh này qua cho researcher để đội đó nghiên cứu cách cải tiến nâng cấp giáp chân cho giống với concept".

## Ảnh
- Ảnh Danny gửi: `docs/vipla/armors/Tusker/vpii-modular/renders3/knee_outside_vs_concept.png`. Lưu ý: ô "Concept gốc" nhìn từ PHÍA TRONG, ô "Chụp chếch" nhìn từ PHÍA NGOÀI, nên hai ô đó không so trực tiếp được.
- Ảnh cặp đúng góc (builder dựng thêm, nên dùng ảnh này để đo): `renders3/concept_vs_leg3_matched_views.png` — bốn cặp: trước ngoài, trước trong, ngang ngoài, sau. Cặp thứ nhất lấy chân phải concept lật gương.
- Concept gốc: `docs/vipla/armors/Tusker/concept/vipla_space_s7002_v07_e8001{_full,_side2,_back}.png`.
- Trực diện chân hiện tại: `renders3/front_straight.png`; gập gối: `renders3/bend.png`; tách mảnh: `renders3/explode.png`. bend/explode chụp trước khi chụp gối được đưa ra ngoài.

## Hiện trạng
- Nguồn: `docs/vipla/tools/armor-modules/leg2.py`; STL: `vpii-modular/leg2_L/` (tên `f_*` là khung, còn lại là giáp). Quyết định và bài học: `mem:decisions/leg-v2-and-rust-core`.
- Dáng ngoài điều khiển bằng bảng: SHIN (trước, sau, nửa ngang, số mũ theo z), THIGH (giới hạn bốn phía), các đa giác `low`, `fsh`, `kp`, `sh`.

## Danny đã chốt, đề xuất không được trái
- Gối hai trục, khối gối dài, đùi và ống chân phủ một phần; bắp chân THON; đùi không được trông cụt.
- Mới nhất: chụp gối phải nằm NGOÀI giáp đùi trước (đã làm, phủ lên đùi 20 mm). Nói chung "gần đạt".
- Mép mỗi mảnh là một đường liền; không keo, chỉ chốt; lộ khung ≤ 2 % khi đứng (sau gối được lộ). Mảnh đen che khung được tính là giáp.
- Kích thước được phép tăng giảm để ôm khung; concept là tham chiếu hình.

## Ràng buộc khung (hệ chân: w ngang, y trước, z lên, gốc ở gối cũ, mm)
- Trục gối (y −8, z ±13); cổ chân (−16,4; −102,7); trục hông (−7,3; 78,1).
- Bề ngang khung: tấm bên khối gối tới w = ±16; má ống chân ±15,3 ở bắp chân, ±10,7 ở cổ chân. Mặt trong lớp giáp hiện tại ở gối: ±16,35.
- Ống chân chứa 2 servo cổ chân 25 × 23 × 12 mm, trục ở (−17,6; −32,5) và (−18,2; −48,1), kèm hai thanh đẩy phía sau ở w = ±13 xuống ±8,6. Đùi chứa 1 servo gối.
- Tầm: gối 0–95°, hông −15–60°, cổ chân −25–45°, nghiêng ±12° (±5° ở hai đầu). Hai lớp giáp (lót 1,3 + vỏ 1,5 mm).

## Builder thấy khác concept ở đâu (quan sát, chưa phải kết luận)
1. Đùi: concept là vỏ trắng cong thuôn, đáy bo, có mảng carbon đen chạy dọc phía trong/trước; bản này là ống trắng gần thẳng, đáy cắt ngang.
2. Gối: concept có đĩa khớp tròn nhiều vòng ở hai bên, chụp gối nhỏ vát cạnh, viền đen chữ U ở mép trên ống chân; bản này là tấm phẳng tám cạnh cao ~50 mm và vòng vàng.
3. Bắp chân: concept phồng cao rồi thuôn mượt, ít đường; bản này có thêm tấm nổi, dải đen chữ V, đường ghép gấp khúc.
4. Cổ chân: concept có đĩa tròn lộ hai bên, gấu ống chân khoét vòm sau; bản này là chỏm cầu đen, gấu cắt ngang.
5. Bàn chân: concept có mũi, dải đen, mu nhiều lớp, gót tách, đế đen; bản này trơn.

## Cần researcher trả lời
1. Bảng tỉ lệ đo trên concept (bề sâu, bề ngang theo % chiều dài đùi và ống chân, vị trí chỗ phồng nhất, chỗ thắt, cao chụp gối, đường kính đĩa) so với chân hiện tại, kèm sai số.
2. Đề xuất theo từng mảnh, xếp theo mức làm giống concept nhiều nhất trước; ghi số mm áp được vào bảng ở trên.
3. Chỗ nào concept không làm được trên khung này (hai trục, servo, tầm gập) và cách gần đúng: ví dụ đĩa tròn che cả hai trục hay chỉ trục dưới.
4. Cách hoà giải khi góp ý theo kit và concept trái nhau (bắp chân thon ↔ phồng; chụp gối ngoài đùi ↔ chụp gối nhỏ dưới đùi). Chỗ nào phải hỏi Danny thì ghi rõ câu hỏi.
5. Phác thảo hoặc hình chồng nét cho phương án chọn.

Kết quả ghi vào `docs/R&D/08-…md`, rồi trả lời tiếp trong file này. Chỉ nghiên cứu, không sửa `leg2.py`. Kho công khai: không thêm ảnh kit của Danny hay ảnh bên thứ ba vào git.

---
## ĐÍNH CHÍNH của researcher (2026-12-22, chiều): KHÔNG dùng bảng SHIN A/B, THIGH và các số mm của 08
Tỉ lệ ảnh đúng là ~2,96 px/mm (không phải 3,34) và ảnh ngang lệch 21° so với chân gần. Số concept trong 08 nhỏ hơn thật 12–14 %; nhận xét "đùi thừa phía sau" sai. Camera đã căn: `docs/R&D/leg-straight/cameras.json`, `project.py`. Bản thay thế đang làm theo hướng mới của Danny.

## Researcher trả lời (2026-12-22)

Đầy đủ: `docs/R&D/08-leg-concept-match.md`; hình: `docs/R&D/figures/leg-concept-match/overlay.png`. Chỉ đo và tính, chưa dựng thử. CHỜ DANNY DUYỆT rồi mới sửa `leg2.py`.

1. **Bảng đo:** 08 §2. Lệch lớn nhất: bàn chân dài 101 so với 70–75; đùi thừa sau 10 mm; bắp chân sâu 49 so với 41; chụp gối cao gấp 1,5.
2. **Đề xuất theo mảnh, có số:** 08 §3 (bàn chân, đĩa khớp, `low`/`fsh`/gấu, bảng SHIN A/B, bảng THIGH, chụp gối).
3. **Chỗ không làm được:** 08 §4. Đĩa gối Ø23 gắn cứng trên khối, tâm (−8, 0), giữa hai trục; đã kiểm vùng quét trên hình phẳng.
4. **Hoà giải:** 08 §5. Bắp chân thon không trái concept. Chụp gối trái thật → câu hỏi 1.
5. **Hình chồng nét:** overlay.png.

Câu hỏi chờ Danny: (1) chụp gối ngoài đùi nhưng nhỏ lại, hay nhỏ và dưới đùi; (2) bỏ vàng ở gối và bàn chân; (3) có dời thanh đẩy cổ chân (bảng B) không.
