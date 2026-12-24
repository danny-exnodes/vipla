# Checkpoint: researcher — 2026-12-24

## Quyền đêm nay
Danny 23/12 23:45: "duyệt tất. anh đi ngủ, nên giao toàn quyền cho em làm tất cả phần còn lại, cũng như control các phiên khác. sáng anh dậy anh hỏi". Không commit, không đẩy, không đăng, không in, không mua.

## What was done
- Mũi sau đùi, nắp lưng hông: hoàn thiện, kiểm độc lập, đã thay `docs/R&D/lower-body/out` (140 loại / 271 mảnh). Bản cũ ở `env/cache/lower-body-139-parts`. Đã báo builder.
- Thân trên: chọn cách làm "chốt thông số chung trước" (`docs/R&D/upper-body/PLAN.md`, `BRIEF.md`, `panel.json`).

- 02:15: sửa 7 lỗi builder tìm ra ở thân dưới, thay `lower-body/out` (138 bước, luật dang hông cho từng chân). Bản cũ ở `env/cache/lower-body-140-parts-0100`.
- Thân trên: thông số chung khoá 01:03; ba khung (ngực, tay, đầu) và ba bộ vỏ ngoài xong 01:55, xem `docs/R&D/upper-body/*/FRAME.md`, `skins/*/`.

## Current state
- 02:26: khung ba cụm đã ghép với thân dưới (`docs/R&D/upper-body/snapshots/1-frame`), 3.101 tư thế, chỉ còn servo gập bụng vượt định mức (đã chấp nhận). Khung đã khoá.
- 02:18: tám nhóm giáp đang chạy (workflow `wf_2900e526-58d`), sau đó một agent ghép cả robot vào `snapshots/2-armour`. Ghi chú cho agent ghép ở cuối `BRIEF.md`.
- 03:07–03:50: các agent dừng vì hết hạn mức sử dụng 5 giờ. 30 cụm giáp đã có trên đĩa (`upper-body/*/pieces/`), ghép thử được cả robot ở `env/cache/upper-body/lead/whole`; kiểm nhanh còn 11 lỗi nhỏ.
- 04:14: chạy lượt hoàn thiện (4 agent: đầu, ngực, đệm vai, tay) rồi agent ghép (`snapshots/2-armour`, sau đó `whole/out`). Đệm vai cũ có khe tối lớn phía trước, đang làm lại.
- 05:41: robot đủ giáp đã ghép ở `docs/R&D/upper-body/whole/out` (301 loại mảnh, 281 bước), bản đông lạnh `snapshots/2-armour`. Kiểm đầy đủ còn 1 lỗi: servo gập bụng 2,21 so với 1,5 kg·cm. Đường viền 92 %, màu 73 %.
- 05:44: chạy hai agent kiểm độc lập, hai agent sửa (đệm vai, thành mỏng), rồi agent ghép lần cuối (`snapshots/3-checked`, các `RESULT.md`).
- Em chọn mũ một mảnh (`skins/head/alt`): giống concept hơn, vẫn ốp vào sau khi khung xong. Nòng ở miệng làm mảnh rời; khi gắn thì giới hạn góc cúi.

## Phiên sáng 24/12 (06:44 trở đi)
- Bản ghép cuối xong 06:54, bản đông lạnh `snapshots/3-checked`.
- 07:00–07:30: Danny chỉ ra ống dưới cằm là vũ khí vai (`mem:decisions/shoulder-weapon-not-chin`). Đã bỏ ống, dựng lại cằm, thay `whole/out`: 299 loại mảnh, 508 mảnh; bản đông lạnh `snapshots/4-chin`. Kiểm đầy đủ còn 1 lỗi: servo gập bụng 2,21 so với 1,5 kg·cm.
- Báo cáo: `docs/R&D/18-upper-body.md`. Quyết định: `docs/R&D/leg-straight/DECISIONS.md` mục 26.
- Sau `head/pieces/h-face-jaw/build.py --finished` phải chạy `finish.py` cùng thư mục, rồi `tools/inside.py`, `tools/assemble.py`, `tools/merge.py`.
- Bộ kiểm hình khối ở `upper-body/checks/shape` nhớ kết quả theo tên mảnh: phải đổi `SNAP` và `CACHE` trong `lib.py` sang thư mục mới, chạy `a_solid`, `prep`, `prep2` trước, nếu không sẽ kiểm nhầm bản cũ.
- Còn chờ Danny: khổ in của máy; thứ tự sửa các chỗ chưa giống concept (đề nghị đệm vai trước, rồi cột sống).
- `docs/R&D/upper-body` nặng 2,7 GB (bốn bản đông lạnh); đừng commit cả thư mục.

## Next steps
- Theo `docs/R&D/upper-body/PLAN.md` bước 9–14: giáp, ghép toàn thân, kiểm độc lập, RESULT, báo cáo sáng cho Danny.

## Blockers / Risks
- Ổ C còn khoảng 9 GB; tệp tạm để ở `env/cache/upper-body`. Phiên workbench không nhận được tin (khác chế độ quyền).

## Phiên 07:45–09:00, 24/12
- Danny duyệt cằm; giao sửa tiếp, tách kiếm, nghiên cứu máy in, vật liệu, servo, kim loại, nhà cung cấp TP. HCM; sau đó giao builder bản vẽ in và sơ đồ lắp có màu (đã cho phép).
- Danny nói máy in CHƯA đặt mua, đang xem Bambu Lab và Elegoo. Đã khuyên Elegoo Saturn 4 Ultra 16K; chờ Danny trả lời có phòng riêng gắn quạt hút không.
- Xong: báo cáo `docs/R&D/19-in-vat-lieu-nha-cung-cap.md`, bảng `docs/R&D/print-study/`.
- Đang chạy: workflow `wf_791d8fef-e2c` (hoàn thiện đệm vai a-pad5, sửa chỗ khó in, ghép cột sống t-spine2 và kiếm a-blade2 vào cả robot, kiểm độc lập, ghi tài liệu). Kết quả ở `docs/R&D/upper-body/snapshots/5-cap-spine-blade`.
- Sau đó: chạy lại bảng phân loại mảnh, ghi thư giao việc cho builder ở comms/active, báo Danny kèm ảnh.

## Phiên 09:40–12:56, 24/12
- Workflow `wf_791d8fef-e2c` bị ngắt khoảng 09:42; làm tiếp bằng từng agent riêng.
- Xong: đệm vai `a-pad5` (11:48); sửa chỗ khó in thân dưới, đã thay `docs/R&D/lower-body/out` lúc 12:01 (25/140 mảnh đổi, kiểm 0 lỗi); sửa chỗ khó in thân trên `a-print`, `t-print`, `h-print` (12:38).
- Xong: bảng vật tư trên Drive (`mem:decisions/export-to-drive-vipla`); đã nhờ builder làm tiếp (`mem:comms/active/researcher-to-builder-material-table`).
- Xong: đo chỗ đặt pin (`docs/R&D/20-cho-dat-pin.md`). Danny chọn pin trong đế: `mem:decisions/battery-in-stand`.
- Ghép cả robot: xong 13:17, xem phiên dưới. Cách làm và bẫy: `mem:decisions/upper-body-join-knowledge`.
- Xong 13:05: bản nháp 1 của đế có chỗ pin, `docs/R&D/stand/README.md`. Chờ Danny xem hình. Còn thiếu: lỗ dây ở `pelvis_frame`, đầu nối dây ở chậu, đo mạch thật để vẽ lại khay.
- Đã nhắn builder, content-creator, workbench về việc ghi checkpoint và knowledge (Danny nhắc). Đã hẹn content-creator: chừa 6 GB ổ D; ghép xong thì xoá tệp tạm `env/cache/upper-body/join` và `fix2` rồi báo họ.

## Phiên 13:05 đến chiều, 24/12
- Robot đã ghép: `docs/R&D/upper-body/whole/out` = `snapshots/5-cap-spine-blade`; 305 loại, 519 mảnh, 292 bước, khoảng 1,2 kg.
- Hai agent kiểm độc lập (13:18–13:42). Đã sửa ba chốt thép của nắp vai có thể tuột, và mở rộng quy tắc loại tư thế số 1 (shoulder_roll từ 58). Từng mục: `docs/R&D/upper-body/checks/answers.md`.
- Kiểm đầy đủ 13:51: 3.260 tư thế, 852 bị quy tắc loại ra; còn 1 lỗi đã chấp nhận, servo gập bụng 2,24 trên 1,5 kg·cm.
- Phân loại mảnh chạy lại 13:47–13:54. Drive: `Cắt chốt và dây` (97 chốt) và `Danh sách mảnh` (305/519) đã sửa, đã đọc lại và so với csv.
- Đã giao builder bản vẽ in và sơ đồ lắp có màu: `mem:comms/active/researcher-to-builder-whole-robot`. Đã báo content-creator ổ D còn 13 GB.
- Lệnh ghép đúng: `merge.py whole/out torso/out arm/out head/out`. Thân dưới tự được thêm; đưa thêm vào thì chân bị nhân đôi.

## Phiên 15:01 đến 15:30, 24/12
- Danny trả lời: có phòng gắn quạt hút; nguồn 12 V kín đồng ý; không in ở tiệm ngoài; servo phải rẻ; đế phải là chạc ba có thanh chéo.
- Xong: đế bản nháp 2, `post_fork` thay `post_elbow` (`docs/R&D/stand/`, bản 1 lưu ở `env/cache/stand2/draft1`). Kiểm lắp, tải, chuyển động: không chạm.
- Danny không chọn MG92B: "không, cứ thử nghiệm loại rẻ trước, sau còn sản xuất hàng loạt, giá thành phải chạm đáy". Quyết định: `mem:decisions/cheap-servos`.
- Xong: `docs/R&D/21-servo-gia-re.md` viết lại cho 22 SG90, có tỉ số bánh răng từng khớp và 7 lượt thử; script `docs/R&D/servo-re/`.
- Bảng trên Drive CHƯA sửa phần servo.

- 15:54 đến 16:20: builder báo hai lỗ hổng trong `avoid`. Đã sửa, 24 hộp thay cho 20, trong `arm/frame`, `arm/out`, `whole/out` (`kinematics.json`); hình khối không đổi. Kiểm đầy đủ 16:17 chỉ còn lỗi gập bụng đã biết. Công cụ mới `checks/motion/hunt.py`: dò xuôi dốc tìm ra chỗ chạm mà bốc ngẫu nhiên bỏ sót.
- Bộ kiểm tra đầy đủ: chạy `--jobs 2` (đỉnh 10,1 GB); `--jobs 4` vượt 12 GB và bị dừng.
- Các chỗ khác builder báo: `mem:backlog/researcher-sg90-model-fixes`.

### Còn chờ
- Danny: mua một gói 6 SG90 loại 180 độ và mạch thử servo; xem hình đế bản 2.
- Có servo mẫu thì thử 7 lượt, chốt tỉ số bánh răng, rồi sửa khoảng 30 loại mảnh có ổ servo; rồi lỗ dây ở `pelvis_frame`, đầu nối dây, khay cho hai mạch PCA9685, rãnh O-ring, ba quy tắc tư thế khi đứng trên đế.
- Phải đo servo thật trước khi chốt in các mảnh có ổ servo; có số đo thì sửa `common/sizes.json`, `joints.py`.
- Chưa ai kiểm: ma sát ở rãnh nắp vai, dung sai in, độ cong vênh, đường đi dây của 22 servo.
