# Phương pháp thiết kế giáp: học từ các hãng mô hình và hướng mới của Vipla

Ngày 2026-12-19. Mục tiêu do Danny đặt lúc đó: **chưa in khi bản vẽ chưa đạt độ chính xác ≥ 90 % so với concept.** Ngày 2026-12-24 Danny cho bỏ mốc này với bản nháp: vẫn đo, nhưng không chặn việc in.

## 1. Đo "độ chính xác" thế nào

Hai thước đo, cả hai đo bằng mã, so với khối concept đã nắn lên khung (`armors/Tusker/sculpt/fit2/concept_on_frame.stl`):

| Thước đo | Công cụ | Ý nghĩa |
|---|---|---|
| Độ phủ bề mặt | `tools/armor-shell/coverage.py` | Tỉ lệ điểm trên mặt concept có mảnh giáp thật cách ≤ 1,5 mm. Tính cả mặt khuất (lòng bàn chân, kẽ khớp) |
| **Độ chính xác nhìn thấy** | `tools/armor-shell/visual_accuracy.py` | Nhìn từ 8 hướng quanh thân như người xem; mỗi tia trúng concept phải trúng mô hình thật (giáp + khung) tại cùng chỗ, lệch ≤ 2 mm. Chỗ hở lộ khung, thiếu mảnh, lệch dáng đều tính là sai. **Đây là thước đo cho mốc 90 %** |

## 2. Giới hạn trên: giáp cứng không thể vượt ~80–82 %

Mỗi khâu có một "vùng cấm": mọi chỗ các khâu khác quét qua trong 134 tư thế kiểm tra. Một mảnh giáp cứng gắn vào khâu nào thì không được chạm vùng cấm của khâu đó. Đo trên 20 000 điểm của mặt concept (`env/selftest/fidelity_*.npy`):

| Vùng | Gắn vào khâu gần nhất | Gắn vào bất kỳ khâu nào trong 45 mm |
|---|---|---|
| Chân dưới (0–140) | 75,3 % | 76,9 % |
| Đùi (140–250) | 84,5 % | 87,7 % |
| Hông, bụng (250–320) | 73,1 % | 79,4 % |
| Ngực, tay (320–410) | 77,3 % | 79,0 % |
| Đầu (410+) | 98,4 % | 98,7 % |
| **Toàn thân** | **79,0 %** | **81,7 %** |

Nghĩa là: **dù có lỗ bắt ở mọi chỗ, giáp cứng gắn vào khâu cũng chỉ phủ được tối đa ~82 % concept** với tầm chuyển động hiện tại. Phần còn lại là chỗ các khâu đi qua nhau khi cử động (quanh khớp, eo, hông). Muốn vượt 90 % phải có giáp không cứng theo một khâu.

## 3. Các hãng làm thế nào (nghiên cứu ngày 2026-12-19)

| Cách | Ai dùng | Nguồn |
|---|---|---|
| Giáp gắn lên khung trong có khớp (body-on-frame) | Bandai PG/MG | https://en.wikipedia.org/wiki/Gunpla |
| Lắp khung trước, rồi ấn giáp lên | Bandai (Scopedog) | https://collectiondx.com/?p=21412 |
| **Giáp mang giáp**: tấm này giữ tấm kia (giáp đùi nối khớp hông với váy) | Bandai MG Wing Gundam | https://hobbylink.tv/build-mg-wing-gundam-3/ |
| **Giáp liên động / trượt theo khớp** (giáp đùi trượt khi gối gập ~90°, giáp gối di chuyển theo khớp) | Bandai MG 3.0, RG Hi-ν, MG Liberty Astray, MGSD Kshatriya | https://pilot-exiagundam.blogspot.com/2021/09/review-rg-1144-rx-93-2-hi-gundam-bandai.html · https://www.toy-people.com/en/?p=117596 · https://www.toy-people.com/en/?p=115586 |
| Khớp bằng kẹp chữ C, khớp cầu đúc liền thay ống lót | Bandai (Witch from Mercury), MOSHOW | https://geekculture.co/?p=277150 · https://www.toy-people.com/en/?p=69426 |
| Đúc nhiều màu trên một runner, chi tiết xếp như ghép hình | Bandai | https://otakumode.com/news/68cb6d6c61b4e70028e39da1 |
| Cuống phun giấu ở mặt khuất (undergate) | Bandai MG/RG mới | https://gunpla101.com/how-to-remove-nub-marks-and-avoid-stress-marks-on-gunpla |
| Khung hợp kim lắp sẵn, chỉ việc gắn giáp | Motor Nuclear, ZZA | https://www.toy-people.com/en/?p=111966 |
| Kit resin: cắt tượng thành phần, ghim chốt, nam châm | Garage kit | https://www.wikiwand.com/en/Garage_kit · https://tattlestold3d.com/blogs/news/what-is-a-garage-kit-a-buyers-guide-to-resin-sculpture-figures |
| Chuẩn điểm cắm chung Ø3 mm cho mọi phụ kiện | Kotobukiya M.S.G. / Frame Arms | https://gundamplanet.com/msg-mj01-mecha-supply-01-flexible-arms-type-a.html |
| Khe lắp resin: 0,1–0,15 mm định vị, 0,15–0,2 mm tháo lắp; resin dai cho ngàm | Formlabs, Snapmaker | https://formlabs.com/blog/how-to-3d-print-interlocking-joints/ · https://www.snapmaker.com/blog/3d-printing-tolerances |
| Nam châm 2×1, 3×1 mm cho giáp mỏng; đánh dấu cực | Kit mech in 3D | https://www.myminifactory.com/object/3d-print-200877 · https://www.printables.com/model/1055046-armored-mech |

Chưa xác minh được: kỹ thuật cụ thể của E-Model, CangDao, Snaa, Yolopark; dung sai và khuôn trượt của Bandai.

Điểm chung rút ra: **các hãng thiết kế khung và giáp cùng nhau.** Khung có sẵn điểm bắt ở đúng chỗ giáp cần, và ở quanh khớp họ dùng giáp liên động thay cho giáp cứng.

## 4. Phương pháp cho Vipla, xếp theo tác động

| # | Phương pháp | Giải quyết | Trạng thái |
|---|---|---|---|
| 1 | **Thiết kế khung và giáp cùng nhau**: khung sinh điểm bắt từ giáp mong muốn (ngược với hiện nay) | Lỗ bắt thiếu, vỏ concept quá sát khung | Cần bên sinh khung: CR-002 |
| 2 | **Giáp liên động sinh bằng mã**: ở mỗi khớp, tấm giáp phủ kẽ khớp được gắn bằng một bản lề hoặc rãnh trượt vào khâu này và tì vào khâu kia, góc của nó tính từ góc khớp; mã kiểm va chạm qua cả 134 tư thế | Phần ~18–20 % concept nằm trong vùng cấm (vượt giới hạn giáp cứng) | Đề xuất mới, chưa làm |
| 3 | **Vòng kẹp tạo điểm bắt** (adapter): chi tiết in riêng kẹp quanh khâu, có ổ chốt Ø3 chuẩn chìa ra chỗ giáp cần | Khâu không có lỗ (vai, cổ, khớp hông, cổ chân) mà không cần sửa khung | Đề xuất, chưa làm; chưa thấy hãng nào dùng (chưa xác minh) |
| 4 | **Giáp mang giáp** trong cùng khâu: mảnh không có chốt treo vào mảnh có chốt | Mảnh sát khung | Đã làm (chốt nối, vỏ ôm khâu) |
| 5 | **Nam châm** 2×1 mm ở chỗ không đủ sâu cho chốt | Vỏ sát khung | Đề xuất; cần chỗ đặt nam châm phía khung |
| 6 | **Chuẩn điểm bắt Ø3 duy nhất** cho khung, adapter và phụ kiện | Đơn giản hoá thiết kế, mở hệ phụ kiện | Đã dùng Ø3; cần đưa vào CR-002 |
| 7 | Mặt tách, giá đỡ, cuống ở mặt khuất | Bề mặt nhìn thấy giống concept | Đã làm (mặt ngoài lên khi in) |

### Điểm mới có thể thành lợi thế của hãng

- **Từ concept 2D ra bộ giáp lắp được bằng mã, có kiểm số liệu.** Các hãng làm bằng tay qua nhiều vòng chạm khắc và thử khuôn. Chuỗi của Vipla (concept → khối 3D → nắn lên khung → giáp + chốt → kiểm 134 tư thế → bàn in) chạy tự động và đo được độ chính xác.
- **Vùng cấm và giới hạn trên tính trước khi thiết kế**: biết trước concept nào làm được bao nhiêu phần trăm với một khung cho trước, trước khi tốn công.
- **Giáp liên động sinh bằng mã** (mục 2) chưa thấy ai công bố làm tự động; nếu làm được sẽ là phương pháp riêng.
