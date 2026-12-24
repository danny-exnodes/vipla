# Quyết định của Danny cho chân đứng thẳng khớp concept (2026-12-22)

1. Bỏ giới hạn lộ khung 2 %. Ưu tiên giống concept nhất có thể; làm phần chân trước.
2. Tư thế duỗi thẳng phải đúng concept 100 %, kể cả cách tách lớp màu và giáp.
3. Thứ tự: chân đứng thẳng đủ giáp, khung, servo → mô phỏng chuyển động để có góc mở tối đa từng khớp → giải pháp trượt cho giáp ngoài.
4. **Chấp nhận sơn và decal.** (Thay giả định cũ "chỉ nhựa màu, không sơn".)
5. **Khi các ảnh concept mâu thuẫn, lấy ảnh chếch phía trước làm chuẩn** (`vipla_space_s7002_v07_e8001_full.png`, cận cảnh hông và đùi dùng `vipla_space_s7002_v07_e8001.png`). Ảnh ngang và ảnh sau chỉ quyết định phần ảnh này không thấy.

Đang hiểu từ các quyết định trên, đã báo Danny: chụp gối nhỏ, không phủ lên giáp đùi (theo concept), thay yêu cầu trước đó "chụp gối nằm ngoài giáp đùi trước".

## Bổ sung 2026-12-22 (tối): Danny trả lời "đồng ý"
Câu trả lời là cho báo cáo 09 cùng các đề xuất trong đó. Đang hiểu là:
6. Cho phép giao thiết kế chân này cho builder.
7. Tư thế duỗi thẳng đạt, được bắt đầu mô phỏng chuyển động.
8. Ở hông, khi hai chân trong ảnh chếch trước không khớp nhau, theo **chân phải**, và đắp chỗ lõm ở mép trước trên của đùi.

## Bổ sung 2026-12-22 (khuya): Danny đồng ý
9. Sửa khung gối và thiết kế lại cụm đẩy cổ chân trong `docs/R&D`, giữ nguyên hình dáng ngoài, rồi mô phỏng lại. Giáp trượt làm sau.
   Góc mục tiêu cho khung chưa được Danny đặt; đang dùng giả định: gập gối 100°, mũi chân lên/xuống 20°, nghiêng 10° mỗi bên.

## 2026-12-23: Danny
10. Chuyển khung mới cho builder. Sau đó làm giáp trượt, gối trước rồi cổ chân (làm ở `../leg-sliding/`).
    Góc mục tiêu vẫn là giả định của researcher; Danny chưa đưa số khác.
11. Góc mục tiêu cho giáp trượt: gập gối 100°, mũi chân lên/xuống 20°, nghiêng 10° mỗi bên. (Builder báo lại ngày 23/12 là Danny đã đồng ý trực tiếp ở phiên builder; bản ghi gốc: `mem:decisions/leg-concept-match-adopted`.)
12. (23/12, Danny nói trực tiếp với researcher) Đẩy nhanh tiến độ: góc quay của khớp được lệch tối đa 10 % so với mục tiêu, tức gập gối từ 90°, mũi chân từ 18°, nghiêng từ 9°.
13. Chấp nhận lộ khung khi chuyển động. Tinh chỉnh và nâng cấp thêm mảnh giáp module để ở bước sau.
    Đang hiểu: tư thế đứng thẳng vẫn phải khớp concept như đã duyệt. Câu hỏi về đường ghép mới 30 mm sau đùi chưa được trả lời, nên không thêm.
14. (23/12, Danny) Chỗ giáp vướng khi gập được **khoét sâu thêm** để tăng biên độ, chấp nhận lộ khung; ví dụ phía sau đùi cho bắp chân chui vào. Giáp trượt nào làm quá lâu thì để sang bước nghiên cứu sau. Mỗi chỗ khoét phải ghi lại làm đầu vào cho bước giáp trượt: `../leg-sliding/OPEN-FOR-SLIDING.md`.
    Đang hiểu: được khoét thấy được ở phía sau và chỗ khuất; ảnh chếch trước (ảnh chuẩn) vẫn giữ như đã duyệt.

## 2026-12-23 (chiều)
15. Danny giao researcher làm tiếp hông và khung chậu (builder chuyển lời, nguyên văn: "để researcher làm tiếp phần hông và khung chậu"). Làm ở `../hip-pelvis/`; `../leg-sliding/build/out` giữ cố định vì bản in và video của builder khoá theo đó.
    Góc hông chưa có số của Danny. Đang giả định: nâng trước 45°, ra sau 10°, dang 20°, khép 5°; cho lệch 10 % như gối.
16. (23/12, ý của Danny, nói trực tiếp) Hai tay, hai chân, hông và đầu là **các cụm hoạt động độc lập**, nối nhau bằng chốt và lỗ như khung Gundam; không làm một khung chung phức tạp, để đỡ bước ghép và thử toàn thân. Bản nháp giao diện: `../13-module-interfaces.md`.
17. (23/12, Danny) **Tuyệt đối không dùng ốc vít, không keo; toàn bộ liên kết kiểu Gundam** (chốt, lỗ, ngàm, khớp bấm). Đồng ý cho sửa các chỗ dán keo ở chân. Bản ghi: `mem:decisions/no-glue-no-screws`.

Researcher tự chọn, chờ Danny xem (23/12): ảnh chếch trước và ảnh ngang lệch nhau khoảng 14 mm về độ sâu của tấm trước chậu. Khung chậu dựng đối xứng, lấy độ sâu theo ảnh ngang và khối 3D của concept; nhìn từ góc máy của ảnh chuẩn, mặt trước chậu sẽ lệch khoảng 9 mm sang phải người xem.
18. (23/12, Danny) Đồng ý lấy độ sâu của chậu theo ảnh ngang. Giao researcher **tự nghiên cứu và tự quyết phần hông, chậu**; không cần hỏi từng điểm thiết kế. Các quy tắc chung vẫn giữ (không vít, không keo, cụm độc lập, khớp concept).

Researcher tự quyết theo quyền ở mục 18 (23/12): **giữ độ rộng thế đứng của hai chân** theo ảnh chuẩn chếch trước, dù ảnh sau cho thấy chân sát vào hơn khoảng 5 mm mỗi bên. Kéo chân vào 5 mm sẽ làm hai đùi chỉ cách nhau 0,8 mm, mất góc khép và phải làm lại khung chậu. Khe đen phía sau được xử lý bằng cách nới giáp mông vào trong. Danny có thể đổi lại.

19. (23/12, Danny, qua builder) Ống chân chia **hai nửa** ốp hai bên khung; đường ghép che bằng mảng giáp nhỏ đè lên, chỗ còn lộ được thêm mảnh carbon. Bản ghi: `mem:decisions/armor-split-halves`.
20. (23/12, Danny, nói trực tiếp với researcher, nguyên văn) "concept là ảnh đẹp, nhưng nó chưa phỏng đoán được các mối ghép nằm đâu, nên trong quá trình làm, anh cho phép tụi em đưa ý tưởng thêm cho các mảnh giáp phụ, năm lớp ngoài cùng, mục đích che đi các đường mối ghép nhiều nhất có thể. học cách làm của gundam nhé"
    Áp dụng cho mọi cụm: được tự thêm giáp phụ lớp ngoài cùng dù concept không có, miễn là để che mối ghép. Phần khác vẫn theo concept.
21. (23/12, Danny) Ống chân: chọn **kiểu B**, thêm mảnh giáp ngoài có tạo hình rõ để che hết đường ghép; không làm kiểu A. Hình dáng cụ thể còn chờ Danny duyệt qua ảnh.
22. (23/12, Danny) **Duyệt hình dáng ống chân hai nửa** (`../shin-halves/`), kể cả điểm màu 89,4 %. Nguyên văn: "duyệt, thậm chí bản mới còn đẹp hơn, có điểm nhấn hơn. cho phép ghi lại kiến thức và cách làm này, áp dụng cho cả mô hình". Cách làm chung: `../17-split-armour-and-cover-pieces.md`.
23. (23/12, Danny) Màu mũi nhọn sau và nẹp trước: researcher **được tự chọn**. Researcher chọn màu kim loại.
24. (23/12, Danny) Đồng ý **chia đôi vòng ốp cổ chân** (`ankle_column`) trong cùng đợt.
25. (23/12, 23:45, Danny) **Duyệt mũi kim loại sau đùi và nắp lưng hông** (`../thigh-hip-covers/`). Nguyên văn: "duyệt tất. anh đi ngủ, nên giao toàn quyền cho em làm tất cả phần còn lại, cũng như control các phiên khác. sáng anh dậy anh hỏi"
    Màu nắp lưng hông: researcher chọn màu kim loại, đúng phương án đã đề nghị trong câu hỏi.
    Phạm vi researcher tự hiểu cho đêm 23–24/12: gộp hai mảnh vào thân dưới; dựng ngực, bụng, tay, đầu trong `../upper-body/`; điều phối các phiên khác. Không commit, không đẩy lên GitHub, không đăng gì ra ngoài, không mua, không in.

26. (24/12, 06:51, Danny, kèm ảnh cắt từ concept) "chỗ ngay cằm trên concept là vũ khí gắn trên vai, em đang bị nhầm lẫn thành cằm robot. tạm thời bỏ qua vũ khí này, chỉnh lại cằm nhé"
    Ống trắng đầu vàng dưới cằm trong concept là **vũ khí gắn trên vai**, không thuộc phần đầu. Đã bỏ khỏi mô hình và dựng lại cằm theo concept. Hai mảnh cũ còn giữ ở `../upper-body/head/pieces/h-face-mouth/`, chưa có thiết kế vũ khí vai.

27. (24/12, 07:40, Danny) "cằm ổn, cho sửa tiếp. đồng thời tìm phương án tách kiếm ra làm 2 phần rồi ghép lại. sau khi xong gửi builder chuẩn bị bản vẽ để in và hoàn thiện sơ đồ lắp ghép có màu. còn phần em nghiên cứu máy in và phân loại vật liệu cho anh nhé, mảnh nào in thường, mảnh nào in resin, servo như nào, mảnh nào là kim loại, sao đó tìm đơn vị cung cấp ở hồ chí minh"
    **Cằm đã duyệt.** Việc: sửa đệm vai rồi cột sống; tách lưỡi dao làm hai phần; giao builder bản vẽ in và sơ đồ lắp có màu (đã có phép); researcher làm máy in, phân loại vật liệu, nhà cung cấp ở TP. Hồ Chí Minh.
28. (24/12, 08:13, Danny) "anh đang tham khảo 2 mẫu bambolab và elegoo. chưa đặt, em nghiên cứu và tư vấn dùm anh"
    **Máy in chưa đặt mua** (thay cho ghi chú 21/12 "máy in đang đặt"). Danny cân nhắc Bambu Lab và Elegoo, chờ tư vấn.
    Researcher tự quyết (24/12, chờ Danny xem): đệm vai chọn kiểu vỏ lồng `a-pad5` (vòm liền một mảnh, quay quanh trục ẩn, chốt chạy trong rãnh nên nâng và hạ đều chắc) thay cho `a-pad4` (cam đẩy, lộ hai mấu đen khi đứng yên, hạ xuống chỉ nhờ trọng lượng). Kiếm chọn cắt xéo ở z 324, lõi cắm có gờ bấm (`a-blade2`). Cột sống `t-spine2`.

## Đêm 23–24/12: researcher tự quyết theo mục 25, chờ Danny xem
- Cách làm thân trên: ba phương án, một agent chấm. Chọn "contracts" (32 điểm; "frame-first" 27, "skin-first" 24): khoá trục, servo và chỗ nối giữa các cụm trước, rồi các nhóm làm song song. Lý do đầy đủ: `../upper-body/PLAN.md`.
- Mũ là **một mảnh liền**, chụp từ trên xuống, không chia đôi. Khác quy tắc "vỏ ôm khung chia hai nửa", vì chia đôi thì có đường ghép giữa trán.
- ~~Ống ngậm dưới cằm tháo ra được.~~ Researcher hiểu sai concept, đã bỏ theo mục 26.
- Đĩa tai gắn vào cổ, chỉ quay ngang theo đầu, không gật theo mũ.
- Tấm trắng ở ngón tay là vùng nổi để sơn trên bàn tay, không phải mảnh rời.
- Đệm vai chia hai phần: đỉnh đứng yên trên vai, phần dưới đi theo bắp tay. Tay dang ngang tối đa 81° thay vì 90° (mất đúng 10 %).
- Khuỷu có thêm đĩa vòng kim loại, nắp sau và trống đen có gân; cổ có thêm ống gân đen. Mảnh thêm ngoài concept, theo mục 20.
- Chấp nhận servo gập bụng quá tải ở vài tư thế (2,21 so với mức 1,5 kg·cm): chỉ giữ lâu trong khoảng ghi ở `../upper-body/whole/loads.json`.
