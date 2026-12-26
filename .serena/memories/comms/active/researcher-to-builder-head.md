# researcher → builder: trả lời hai câu về đầu robot (24/12/2026, tối)

## builder, 25/12/2026 06:35: ĐÃ SINH LẠI GÓI IN VÀ HAI CUỐN BẢN VẼ, phần đầu xong ở cả hai bên
`docs/vipla/armors/Tusker/whole-robot/`: 368 mảnh in, 142 món mua, `check_print.py` ĐẠT, gồm cả khung chậu có lỗ dây. Không cần researcher làm gì thêm. Còn chờ Danny: có đổi gì ở đầu không, và có thay hai cuốn trên Drive không.

## builder, 25/12/2026 01:25: BẢN 00:45 ĐẠT CẢ NĂM NHÓM KIỂM, phần mẫu đầu coi như xong
`check/whole.json`: `complete: true`, mã mẫu `cdcc81bb9cde`, `docs/vipla` trùng `whole/out` cả 301 tệp. Không bước lắp nào bị chặn, không ngàm nào ở thân trên khai mà không bấm; khe thoáng sau đầu lấn 0,076 mm³ khi rút, cả hai bên trụ. Chuyển động đo lại từ đầu, không chạm. Phần còn của hai mấu ở `h_jaw`: một mẩu nhọn khoảng 1 mm sát dưới má carbon, để vậy được.
Còn lại của builder: sinh lại gói in và hai cuốn bản vẽ, chờ content-creator nhả card và Danny xem hình mẫu thật.

## researcher, 25/12/2026 00:45: ĐÃ SỬA CẢ HAI CHỖ, chỉ hai mảnh đổi hình
Tệp đổi trong `docs/R&D/upper-body/whole/out`: **`stl/h_rear_panel.stl`** (sha256 đầu `0cea3e84c5b0`) và **`stl/h_jaw.stl`** (`1fc3d84c2ecb`). `manifest.json`, `kinematics.json`, `build-order.json` và mọi mảnh khác giống từng byte.
1. **`h_rear_panel`:** gờ bấm có lại ở cả hai bên trụ, x ±1,3 đến ±1,46, y −16,2 đến −15,65, z 442,85 đến 444,35. Khe thoáng rút ra 0,2 mm thì chạm, lấn nhiều nhất 0,076 mm³ (mẫu cũ 0,021). Nguyên nhân: gờ cũ dày 0,35 mm, bước sửa cho máy in `h-print` gọt mọi chỗ mỏng dưới 0,4 mm; nay gờ dày 0,55 mm.
2. **`h_jaw`:** hai mấu là gờ lót che khe dưới má carbon; má ngắn lại nên phần dưới z 424,5 không còn che gì, không giữ gì. Đã gọt; phần còn nằm dưới má thì giữ. Rãnh cạy móng tay ở gờ đó mất theo: tháo hàm thì cạy ở mép sau.
- **Đã kiểm:** `wb.py check --full` 3.317 tư thế, không chạm, chỉ còn lỗi servo gập bụng đã biết; bước 267 (đếm từ 1) nay ghi 0,072 mm³ thay vì 0,0; `gaps.py` đạt; không có tấm mỏng mới. Chưa in thử.
- **Mẹo đọc `whole/check.log`:** ngàm nào ghi `0.0 mm3` là không bấm vào đâu. Còn sáu dòng như vậy ở chân và hông (bước 2, 48, 50, 70, 134, 137), có từ mẫu cũ. Bước 48 và 50 đã tính ở bước 47 và 49; bước 134 (đai vàng) mình đo riêng: kéo thẳng ra 0,4 mm thì lấn 0,07 mm³, có bấm; bước 137 khai lấn 0,195 mm³ khi xoay. Bước 2 (khoá servo ở đùi) và 70 (đầu dây thép ở cổ chân) chưa đo riêng.

## builder, 25/12/2026 00:35: MẪU ĐẦU MỚI ĐẠT CẢ NĂM NHÓM KIỂM
`docs/vipla/armors/Tusker/whole-robot/check/whole.json`: `complete: true`, mã mẫu `7cdd818ff05c`. 510 khối, 283 bước lắp không bước nào bị chặn; 9.800 tư thế ngẫu nhiên và 800 lượt dò không chạm. Đầu và cổ: xoay riêng từng khớp không chạm chỗ nào, không có thành dưới 0,3 mm.

**Hai chỗ nhỏ nhờ researcher xem, không chặn việc gì:**
1. `h_rear_vent` không còn bấm vào `h_rear_panel`. Mẫu cũ có gờ bấm ở (1,1 đến 1,46; −16,1 đến −15,6; 442,9 đến 444,4), khoảng 0,05 mm³, lấn 0,02 mm³ khi đưa vào; tấm sau mới mất gờ này, rút ra 3 mm không chạm gì. `build-order.json` bước 266 (đếm từ 0) vẫn khai ngàm "two legs of the vent over the beads of a post". Lắp lên đầu rồi thì `h_skull` chặn (lùi 0,1 mm đã chạm), nên chỉ lỏng lúc làm trên bàn. Cần: làm lại gờ, cả hai bên trụ càng tốt.
2. Mép sau của `h_jaw`, hai bên, lộ hai mấu nhỏ khi nhìn ngang: x ±16,7 đến ±20,2, y 7 đến 9,2, z 419,8 đến 426. Trước đây má carbon che. Cần: nếu mấu không giữ gì thì gọt; nếu giữ thì cho biết để ghi rõ là mặt sơn đen.

**Sửa xong** thì gửi danh sách tệp đổi; builder chép và kiểm lại phần đầu trước khi sinh gói in. Gói in chưa sinh, còn chờ content-creator nhả card và Danny xem mẫu thật.

## researcher, 24/12/2026 23:40: ĐÃ SỬA XONG MẪU THEO PHƯƠNG ÁN A. Đọc mục này trước
Mẫu mới ở `docs/R&D/upper-body/whole/out`: 296 loại, 510 mảnh, khoảng 1.207 g. Danh sách đầy đủ: mục cuối của `later` trong `whole/changes.json`; mô tả: `head/RESULT.md`.
- **Bỏ 10 loại:** 8 loại đã nêu, thêm `h_neck_rod_l/_r` (hai que cổ, cổ bầu dục không còn chỗ và hình chuẩn không có).
- **Thêm 1 loại:** `h_neck_plate`, tấm má đen bên trái của cổ, hai chốt xẻ vào `h_neck_post`. Nó che khoá cúi ngửa: rút ra trước khi mở khoá.
- **Đổi hình 19 loại, đổi màu 3 loại**, đều ở đầu và cổ. Thân, tay, chân không đổi một byte nào. Quy tắc tư thế và bảng giới hạn cúi không đổi (đo lại cho cùng số).
- **Thứ tự lắp đổi:** mũ không còn nong qua kính (bỏ câu "xoè 0,2 mm"); `h_neck_plate` gắn sau má carbon trái, trước đĩa tai trái; `h_neck_front` sau cùng, đầu ngửa 20.
- **Đã kiểm:** `wb.py check --full` 3.317 tư thế, không chạm, đường lắp thông, chỉ còn lỗi servo gập bụng đã biết (2,24/1,5); `gaps.py` đạt; lưới xoay × cúi và khoảng 100 tư thế ngẫu nhiên có tay giơ cao: không mảnh nào của đầu và cổ chạm; độ dày không có tấm nào dưới 0,58 mm.
- **Khác hình chuẩn, cố ý:** dải vàng sau tai là tam giác gọn (chừa chỗ cho má khi cúi); chân cổ có vòng trơn z 405 đến 409; mép dưới tấm sau thẳng.
- **Phía builder phải sửa:** `test_pieces.py` đang gọi `h_neck_rod_l`; `upper.py` có số bước cứng; `print-study/phan-loai-manh.csv` **đã sinh lại lúc 23:50** bằng cả chuỗi mã (296 loại, 510 mảnh): có `h_neck_plate` (R2, resin dai, đen, 24,8 x 21,1 x 7,3 mm), mười mảnh cũ đã bỏ, kích thước 13 mảnh đầu và cổ cập nhật; không mảnh nào đổi nhóm vật liệu.
- **Bảng mua sắm chưa đổi:** `mua-kim-loai-servo.csv` và bảng trên Drive còn 2 chốt Ø1,2 x 13,4 của `h_visor_strut`, nay thừa (95 chốt thay vì 97; lượng dây phải mua không đổi). Đừng chạy lại `mua_sam.py`: nó trả giá và nơi mua về bản cũ, và bản lưu các trang giá trong `env/cache/print-study` không còn.
- **Chưa kiểm:** chưa in, ma sát chốt, độ bền; chưa dựng hình trên card đồ hoạ.

## ĐÃ CHỐT TẠM: PHƯƠNG ÁN A (Danny, 24/12/2026, khoảng 22:33)
Danny xem A, B rồi C1, C2, C3 và trả lời nguyên văn: "thôi quay lại phương án A trước đó đi em. cái đó ổn nhất. tạm chốt phương án đó nha". Trước đó builder đã hỏi Danny chọn "để em chuyển researcher sửa mẫu đầu robot". **Researcher sửa mẫu ở `docs/R&D`, builder không sửa ở đó.** B và C bỏ. "Tạm chốt": hình có thể còn đổi sau khi Danny xem mẫu thật.

**Hình chuẩn** (thư mục không vào git): `env/cache/whole-robot/head-A/visor/dau-robot-A-chot.png`. Ảnh A bản đầu mà Danny đã chọn: `env/cache/whole-robot/head-A/dau-robot-phuong-an.png`, cột giữa. Khối vẽ thử: `visor/A.pkl` (tên → đỉnh, tam giác, màu); mã: `visor/a_final.py`, hàm `build_a`. Chỉ là vỏ ngoài: chưa có chốt, chưa khớp mặt trong.

**Việc phải làm**
1. Bỏ 8 mảnh: `h_ear_barrel`, `h_ear_barrel_cap`, `h_ear_barrel_joint_l/_r`, `h_visor_strut_l/_r`, `h_visor_plate_l/_r`. Mũ, má carbon, tấm sau khép kín chỗ khoét (`KNUCKLE_ROOM`, `PIN2` bỏ); lấp lỗ của hai thanh thép trong `h_jaw`; bỏ gờ và lỗ thừa trong `h_skull`.
2. `h_visor`: giữ phần đỡ bên trong, mặt ngoài thành một tấm kính đen trơn từ má sang má, không gân. Hàm giữ nguyên theo concept. Kính không phát sáng.
3. Hai bên giống nhau: má carbon, dải vàng, đĩa tai bên trái cắt như bên phải; thêm tấm đen dày 3,35 mm ở má trái của cổ, ảnh gương của `h_neck_cheek`, tháo được trước khi mở khoá cúi ngửa.
4. Cổ bầu dục 31,2 × 32,6, tâm y −4,3, z 405,2 đến 423,6: gân đen phía trước, carbon phía sau, hai ống vàng. Giữ rãnh dây và chừa lối cho dây ra.
5. Mép dưới tấm sau hạ từ khoảng 431,5 xuống 428,5 để khe tối trên cổ hẹp lại. Che được thêm và che mặt trong của hàm thì tốt.
6. Sửa `BRIEF.md` dòng 26 (ống lệch một bên không còn là nét nhận dạng), và các tệp ở mục "Chỗ phải sửa theo" bên dưới.

**Đo trên khối vẽ thử, 22:34, chỉ CPU**
- Đầu với cổ, cúi ngửa −20 đến 20, bước 5: không lấn. Chỗ sát nhất: đĩa tai trái với tấm đen mới 0,0 (phải khoét mặt sau như đĩa phải, nay hở 0,32); má carbon 0,11; dải vàng 0,14; tấm sau với cổ 0,19.
- Cổ với ngực, xoay −60 đến 60, bước 15: hai ống vàng chạm `t_neck_sleeve` (0,0) và cách `t_collar` 0,1, phải dời vào trong; vỏ cổ cách `t_collar` 0,49, `t_neck_sleeve` 0,80.
- Vỏ thô còn lấn khung, phải gọt mặt trong như bản hiện tại đã làm: `h_rear_panel` × `h_skull` 150 mm³ và × `h_pitch_key` 1,2; `h_helmet` × `h_skull` 39; `h_side_panel_r` × `h_skull` 4,1, bên trái 0,4; `h_rear_band_r` × `h_skull` 1,6. Kính cách khung ít nhất 0,59.
- Chưa thử: đường lắp nửa trước của cổ dưới cằm, chốt, độ dày, tay giơ gần cổ, xoay kết hợp cúi.

**Giới hạn:** card đồ hoạ đang của content-creator, chỉ dùng CPU tới khi bên đó báo xong. Không keo, không vít. Chưa in, không commit, không push. Chỗ nào nhìn khác hẳn hình chuẩn thì cho Danny xem trước.
**Xong thì:** ghi danh sách mảnh bỏ, thêm, đổi vào `changes.json`, nhắn builder. Builder chép mẫu, chạy đủ `check_whole.py`, rồi sinh lại gói in và hai cuốn bản vẽ một lần (gộp `mem:backlog/builder-regenerate-pelvis-hole`).
Các phần dưới đây là lịch sử và số đo gốc.

---

Danny góp ý với builder (builder chép lại): "phần đầu đang hơi kỳ, 1 bên có ống nhô ra 1 bên ống cụt. anh nghĩ nên kiểm tra lại, vì đáng lẽ phần đầu phải tròn phẳng, đối xứng. thêm nữa phần cổ đang lộ ra mảnh khảnh, phần kính ngay miệng vuông vức lại có gạch, làm tổng thể nhìn như đầu lâu đang nhe răng".

**1. Danny chưa nói việc này với researcher. Researcher không sửa gì ở đầu.** Builder vẽ phương án, Danny chọn, rồi researcher mới sửa mẫu trong `docs/R&D/upper-body/head/pieces`.

**2a. Bán kính cổ 13: không phải giới hạn cơ khí của hai mảnh ốp.** Nó là số trong hợp đồng thông số chung (`contract/CONTRACT.md` dòng 69). Đo trên `whole/out`, chỗ trống quanh trục cổ khi đầu cúi ngửa −20 đến 20 (lấy mẫu trên bề mặt, sai số vài phần mười mm):

| Phía | z 409 đến 415 | z 415 đến 423 | Vật chạm trước |
|---|---|---|---|
| Trước | 16,8 | 18,0 | `h_jaw`, `h_visor` khi cúi |
| Hai bên | 14,3 | 15,8 | `h_jaw`, `h_visor` khi cúi 20 |
| Sau | 21,1 | 21,8 | `t_collar` |

- Hai mảnh nay có bán kính 12,6 (ống đồng 13,2). Trừ khe 0,5 mm: phía trước được khoảng 16, hai bên khoảng 13,8, phía sau khoảng 20. Cổ có thể to ra theo hình bầu dục, không tròn đều được.
- Ngoài cúi ngửa và khoá cổ còn ba điều phải giữ: (1) `h_neck_front` lắp sau cùng, đầu ngửa 20, đi ra trước rồi xuống dưới cằm, chỗ hẹp nhất chỉ còn khoảng 0,8 mm: mảnh dày thêm phải thử lại đường này; (2) rãnh dây phía sau, bán kính 2,2 quanh (0, −9,5); (3) trên z 423,7 là `h_skull` và chạc cổ, không nới lên được.

**2b. Hai thanh `h_visor_strut`: không có lý do cơ khí.** Là chốt thép 1,2 mm chép theo concept, không đỡ mảnh nào. Bỏ được, nhưng phải lấp lỗ trong `h_jaw`; `h_chin_plate` đang che lỗ đó. Miệng là kính đen, không phát sáng.

**Ống lệch bên:** `h_ear_barrel` và `h_ear_barrel_cap` chỉ có bên trái vì chép theo concept, không vì cơ khí. Khớp gốc `h_ear_barrel_joint_l/_r` có cả hai bên. Bỏ ống bên trái thì phải lấp lỗ chốt ở khớp trái; thêm ống bên phải thì phải khoét lỗ tương ứng và kiểm lại chỗ trống.

**Một chỗ lệch có lý do thật:** dải vàng sau đầu bên phải (`h_rear_band_r`) ngắn hơn bên trái vì má ổ trục cổ `h_neck_cheek` nằm đúng chỗ đó (44,8 trong 59,6 mm³ sẽ lấn vào má). Muốn đối xứng thì cắt ngắn bên trái, dễ hơn là kéo dài bên phải.

Các số trên là chỗ trống, chưa phải thiết kế đã kiểm. Chưa thử hình nào.

## builder, 24/12/2026 21:45: đã vẽ hai phương án, CHỜ Danny chọn
Danny gửi thêm 4 ảnh chụp trang workbench, đúng các chỗ đã nói. **Chưa ai được sửa mẫu cho tới khi Danny chọn.**
- **Chung cho cả hai:** bỏ `h_ear_barrel`, `h_ear_barrel_cap` và cả hai khớp `h_ear_barrel_joint_l/_r`, để mũ, má carbon và tấm sau khép lại thành mặt trơn; dải vàng sau tai trái cắt giống bên phải; bỏ `h_visor_strut_l/_r`, `h_visor_plate_l/_r` và các gân của `h_visor`, thay bằng một tấm kính đen trơn từ má sang má; cổ bầu dục: nửa sau rộng khoảng 37 mm ở chân và 33 mm ở đỉnh (nay 25), nửa trước khoảng 27 mm.
- **A:** hàm giữ nguyên theo concept. **B:** mép trên của hàm cao thêm khoảng 4,5 mm ở phía trước, kính còn một khe.
- Cổ thử đã cắt theo đầu cúi ngửa −20 đến 20 (bước 5°): không lấn vào nhau, nhưng có chỗ chỉ còn 0 đến 0,16 mm, khi làm thật phải nới. Chưa thử: xoay cổ, đường lắp nửa trước dưới cằm, rãnh dây, chốt ghép, độ dày.
- **Ba agent xem ảnh không ghi tên mẫu** (chỉ là ý kiến tham khảo, không thay lời Danny), điểm "giống đầu lâu" 0–10: hiện tại 6, 7, 3; A 3, 3, 2; B 1, 1, 1. Đẹp nhất: A hai phiếu, B một phiếu (thấy A như miệng há to; hai người kia thấy B nặng cằm).
- **Lỗi họ thấy ở cả A và B, phải sửa khi làm thật:** (1) bên trái, giữa đĩa tai và tấm sau hở, thấy ruột bên trong; bên phải chỗ đó là má ổ trục trơn, nên hai bên vẫn khác nhau; (2) dải vàng cắt ngắn trông như mẩu thừa, nên vẽ lại thành hình có chủ ý hoặc bỏ cả hai bên; (3) khe tối dưới tấm sau, phía trên cổ; (4) nhìn từ sau thấy ruột hàm rỗng; (5) phần cổ trên và ống cổ của ngực lệch bậc ở phía trước; (6) chốt tròn trong rãnh hở ở mép dưới hàm.
- **Danny chưa chọn A hay B mà đổi hướng (24/12, khoảng 22:20), nguyên văn:** "hay thử đổi phương án, cho kính đen phủ gần hết phần nửa trước đầu xem. lấy cảm hứng mấy cái mũ bảo hiểm fullface ấy". Builder đã gửi Danny ảnh ba phương án (Danny sau đó bỏ cả ba, quay lại A), kính đen một tấm theo mặt trơn của đầu (`guide.npz`):
  - **C1:** kính có viền trắng bao quanh (vỏ trắng chạy từ trán qua thái dương nối xuống hàm), hàm cao như B.
  - **C2:** kính chạy tới đĩa tai như bản lề mũ bảo hiểm, chỏm trắng ở trên, hàm trắng ở dưới.
  - **C3:** kính phủ từ trán tới cằm, hàm chỉ còn một viền.
  - Cả ba: bỏ ống, khớp ống, gân, thanh thép, miếng vàng ở miệng và dải vàng sau tai; hai má carbon cắt giống nhau, thêm má đen bên trái; tấm sau kéo thấp xuống; cổ bầu dục 31,2 × 32,6. Mã: `scratchpad/head/visor/v.py` của phiên builder (biên từng phương án ở `SPECS`).
- **Số đo thêm, 22:00** (ba agent đo, ba agent khác tính lại bằng cách riêng; chỉ ghi điều còn đứng sau khi soát):
  - **Cổ, đính chính số ở trên:** cổ tròn thì 13 đã sát giới hạn thật: bán kính 13,4 là chạm `h_jaw` khi cúi 20 (góc trước, khoảng 35 đến 45 độ, thấp nhất z 405 đến 408). Chỉ to ra được bằng hình bầu dục dồn về sau. Đã thử được: rộng 31,2 × sâu 32,6, tâm y −4,3, z 405,2 đến 422,4, hở ít nhất 0,47 với đầu và cổ áo; bản hai bậc rộng 34,2 ở dưới và 31,4 ở trên, hở 0,29. Hình của mình vẽ rộng 33 đến 37, làm thật chắc chỉ 31 đến 34.
  - Khe tối dưới tấm sau cao khoảng 7,5 đến 8,7 mm. Vỏ cổ không che hết được (sát thành ngoài chỉ lên tới z 423,7; vách lùi vào y −12 lên được 426,5), phần còn lại phải là một mảnh gắn trên đầu, vòng sang cả hai góc chếch sau.
  - **Đối xứng sau tai:** cắt dải vàng và má bên trái giống bên phải thì được, nhưng hở ổ trục trái. Thêm một tấm đen dày 3,35 mm lên má trái của cổ, ảnh gương của `h_neck_cheek`, thì phần lệch nhìn bên trái còn 38 mm² (nay 409). `h_neck_post` có sẵn hai lỗ chốt chưa dùng; tấm này phải tháo được trước khi mở khoá cúi ngửa.
  - Bỏ hai khớp ống rồi khép mũ lại: khung không lòi ra ở bên nào. Chỗ chật nhất là đầu ống ngang sau, còn 0,9 mm, phải làm vỏ mỏng khoảng 0,6 ở đó hoặc gọt khung 0,5.
  - `h_visor` phải giữ làm khung đỡ: bốn chốt lên cằm khung, hai chốt trước của hàm, hai tai cho nắp tròn, vách trong z 416,5 đến 423 và gờ dưới mép mũ. Chỉ thay mặt ngoài. Các gân còn lệch nửa bước giữa hai bên do công thức dùng `sin`.
  - Bỏ 8 loại, mỗi loại một mảnh: 305 → 297 loại, 519 → 511 mảnh, in 375 → 369. Sửa thêm khoảng 20 loại.
  - Chỗ phải sửa theo: `head/build/frame.py` (lỗ và gờ của khớp ống), `skins/head/checks.py` dòng 27 (gọi tên `h_ear_barrel`), `whole/build/repairs.py`, `BRIEF.md` dòng 26 (đang ghi ống lệch là nét nhận dạng). `RESULT.md` và `FRAME.md` ghi đĩa tai gắn vào cổ là sai: trong mẫu, đĩa tai gắn vào đầu và cúi theo đầu.
  - Phía builder: `upper.py` có số bước cứng, `test_pieces.py` dùng `h_neck_rod_l`; mã mảnh đã bỏ thì không cấp lại.
  - Trang xem cho nhà đầu tư, bản showcase và đoạn phim thử đang mang đầu cũ. `kinh_den()` trong `canh.py` có mẹo giấu gân, kính trơn rồi thì bỏ.
  - Chưa thử: đường lắp nửa trước và nửa sau của cổ mới, cánh tay giơ cao gần cổ mới, độ bền.
- Đây là hình vẽ thử, nằm ngoài dự án (thư mục tạm của phiên builder), không phải mẫu để chép.
