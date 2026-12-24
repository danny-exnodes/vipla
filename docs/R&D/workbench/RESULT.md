# Bàn thợ: số đo thật và giới hạn

Bàn thợ là bộ công cụ kiểm tra và xem các cụm robot trên máy tính. File này ghi nó chạy nhanh tới đâu, tìm được lỗi gì, và **không** thấy được gì. Cách dùng ở [`README.md`](README.md), yêu cầu ở [`SPEC.md`](SPEC.md).

Mọi kết quả là ước tính trên máy tính, **chưa in thử**. Đo ngày 2026-12-23 và 2026-12-24.

## Đo trên cái gì
Thân dưới `lower-body/out` bản 18:51 ngày 23/12: 133 mảnh, 257 khối cả hai bên, 131 bước lắp. Thư mục đó được dựng lại thường xuyên, nên phép đo và bài thử dùng bản chép nguyên trạng ở `env/cache/workbench/reference/lower-body-2026-12-23-1851/out` (88 MB, không nằm trong git). Mất bản chép này thì bài thử báo lỗi, không bỏ qua.

## Thời gian (SPEC R4)
12 tiến trình ở mức ưu tiên dưới bình thường, mỗi tiến trình 2 luồng tính. Máy có 24 luồng.

| Việc | Đích | Lần đo cuối | Đạt |
|---|---|---|---|
| Mở mô hình lần hai | ≤ 2 giây | 0,55–0,64 giây (5 lần) | có |
| Va chạm ở một tư thế mới, một khớp đổi | ≤ 1 giây | trung vị 0,17–0,21, lâu nhất 0,35 giây (75 tư thế) | có |
| Va chạm ở một tư thế mới, mười khớp cùng đổi | ≤ 1 giây | trung vị 0,72–0,89, lâu nhất 1,21 giây; 4 trong 75 tư thế quá 1 giây | gần đạt |
| Đổi `foot_base`, kiểm tra nhanh lại | ≤ 15 giây | 13,8; 14,9; 15,2 giây | sát mức, một lần quá 0,2 giây |
| Đổi `thigh_gold`, kiểm tra nhanh lại | ≤ 15 giây | 11,8; 11,8; 12,2 giây | có |
| Đổi `thigh_bone`, kiểm tra nhanh lại | ≤ 15 giây | 22,7; 23,2; 24,2 giây | **không** |
| Khoét một lỗ trên `thigh_bone`, kiểm tra nhanh lại | ≤ 15 giây | 22,6; 25,7; 32,2 giây | **không** |
| Kiểm tra đủ sau khi đổi `foot_base` | ≤ 60 giây | 26,9; 28,6; 29,7 giây | có |
| Kiểm tra đủ sau khi đổi `thigh_gold` | ≤ 60 giây | 21,7; 26,5; 26,7 giây | có |
| Kiểm tra đủ sau khi đổi `thigh_bone` | ≤ 60 giây | 38,4; 38,8; 39,5 giây | có |
| Kiểm tra đủ sau khi khoét một lỗ trên `thigh_bone` | ≤ 60 giây | 36,0; 36,9; 56,3 giây | có |
| Kiểm tra đủ từ đầu, bộ nhớ kết quả trống | ≤ 5 phút | 193,6; 195,4; 206,2 giây | có |

**Cách đo.** Mỗi lần đo là một tiến trình Python mới, tính cả lúc mở các tiến trình phụ, không tính lúc mở mô hình. "Đổi một mảnh" là dời cả mảnh 0,0056 đến 0,015 mm: hình khác đi mà kết quả vẫn phải đạt. Trước đó bản chưa đổi đã được kiểm tra một lần, như lúc làm việc thật. Mỗi dòng đo ít nhất ba lần. Ghi kèm phần máy đang bận, vì máy bận thì chậm hơn nhiều.

**Lần đo cuối: 24/12, 16:17–16:44, trên mã cuối cùng.** Trong lúc đó các chương trình khác dùng 45–58 % máy khi đo kiểm tra nhanh, và 18–47 % khi đo kiểm tra đủ: hai lượt kiểm tra cả con robot và một lượt dựng âm thanh của phiên khác, trang công khai, trình duyệt của người thiết kế. Chưa có số đo lúc máy rảnh.

**Chỗ không đạt: sửa `thigh_bone` rồi kiểm tra nhanh.** Xương đùi chạm gần hết giáp đùi. Trong khoảng 23 giây, tìm lại đường tuột cho 42 nhóm mảnh mất 9,6 giây, thử lại các bước lắp mất 6,8 giây, phần chuyển động 3,7 giây. Khoét một lỗ nhỏ cũng tốn như dời cả mảnh, vì máy coi cả mảnh là hình mới. Ước tính lúc máy rảnh vẫn mất khoảng 20 giây. Mảnh nào chạm nhiều giáp cũng sẽ như vậy.

**So với trước:** lúc 01:09–02:16 cùng ngày, máy cũng bận, đổi `thigh_bone` rồi kiểm tra nhanh mất 74,4–104,9 giây, kiểm tra đủ mất 117,2–153,5 giây.

## Bộ kiểm tra tìm những gì

| Phép thử | Báo lỗi khi |
|---|---|
| Chồng nhau khi đứng thẳng | Hai mảnh chồng quá 0,05 mm³ mà không được ghi trước, hoặc chồng nhiều hơn số đã ghi |
| Mối ép đã ghi | Chỗ ép đã mất, hoặc còn dưới một nửa thể tích đã ghi |
| Va chạm theo góc khớp | Ở một tư thế nào đó, hai mảnh chồng thêm quá 0,05 mm³ so với lúc đứng thẳng |
| Mảnh giáp tự tuột | Một mảnh, hoặc một nhóm mảnh cùng nhau, dời ra được mà không phải uốn gì |
| Thứ tự lắp | Đường đưa mảnh vào đâm qua mảnh đã đứng đó, hoặc ngàm phải giãn quá 4 % |
| Lực servo | Trọng lượng của cụm đòi nhiều hơn mức cho phép của servo |
| Từ cấm | Có chữ chỉ ốc vít, ren hoặc keo trong ba file của cụm |
| Lưới và file | Lưới hở, mảnh thiếu, khóa tự mâu thuẫn. File không đọc được thì không có kết luận |

Trên bản 133 mảnh, kiểm tra nhanh thử 132 tư thế, kiểm tra đủ 1.627 tư thế. Phép tìm mảnh tuột như nhau ở cả hai mức, và chỉ tính lại quanh mảnh đã đổi. Hai thứ được liệt kê nhưng không tính là lỗi: khe dưới 0,3 mm lúc đứng thẳng, và mảnh chỉ nằm yên nhờ ma sát.

## Kết quả trên các cụm
Chạy ngày 24/12 lúc 16:45–16:55 trên mã cuối cùng. Số giây là của cả lệnh với 6 tiến trình; phần lớn kết quả đã được nhớ từ trước, nên đây không phải thời gian kiểm tra một cụm mới.

| Cụm | Kiểm tra nhanh | Kiểm tra đủ | Lỗi | Mục `NOT TESTED` (nhanh, đủ) |
|---|---|---|---|---|
| Hộp mẫu, `demo/out`, 4 mảnh | `OK`, 2 giây | `OK`, dưới 1 giây | không | 6, 6 |
| Thân dưới đang dùng, `lower-body/out`, 140 mảnh | `OK`, 9 giây | `OK`, 30 giây | không | 41, 38 |
| Khung cả con robot, `upper-body/snapshots/1-frame`, 218 mảnh | `OK, but 3 ways …`, 69 giây | **`NOT OK`**, 164 giây | servo gập bụng: 1,82 kg cm, mức cho phép 1,5 | 63, 60 |
| Cả con robot có giáp, `upper-body/snapshots/5-cap-spine-blade`, 305 mảnh | `OK, but 3 ways …`, 108 giây | **`NOT OK`**, 249 giây | servo gập bụng: 2,27 kg cm, mức cho phép 1,5 | 77, 75 |

- **Servo gập bụng của cả con robot quá tải.** Tư thế nặng nhất tìm được ở bản có giáp: `crunch` 15°, `shoulder_pitch` -20°, `elbow` -90°, `wrist` 73°, `neck_yaw` -60°, `neck_pitch` 20°. Kiểm tra nhanh chỉ báo 0,90 kg cm ở bản khung và 1,11 kg cm ở bản có giáp, vì nó không tìm tư thế nặng nhất. **Muốn biết servo có đủ khỏe không thì phải thêm `--full`.**
- **Ba bước lắp đi xuyên những mảnh mà `against` bỏ sót**, ở cả hai bản cả con robot: hai chốt thép của phần ngực (bước 149; 7,4 mm³), đĩa servo eo cùng bốn dây (bước 162 ở bản khung, 164 ở bản có giáp; tới 377 mm³ vào `waist_servo`), và mặt bích eo (bước 163, 165; 2,5 mm³). Có thể bước đó làm ngoài bàn, có thể thứ tự sai. Người thiết kế thân trên cần xem lại.
- **Đầu và ngực bụng**, chạy riêng bằng mã cuối cùng: đầu có 3 lỗi đã biết từ trước; ngực bụng không có lỗi nhưng một bước đi xuyên mảnh bị bỏ sót. Tay không có lỗi.

**Chi tiết của bản 133 mảnh** (bản cũ của thân dưới, dùng để đo):
- **Kiểm tra nhanh `OK`, kiểm tra đủ `NOT OK`.** Hai đế giày chạm nhau 18,18 mm³ khi hai gối gập 90°, hai cổ chân nghiêng -9° và hai hông dang 7°. Đây là va chạm thật, đã tính lại bằng cách khác. Bảng dang hông của bản cũ không tính tới cổ chân. Lưới góc dày hơn của lần sửa cuối mới tìm ra chỗ này. **Thân dưới đang dùng không bị:** bảng của nó có tính cổ chân, và kiểm tra đủ 1.793 tư thế không thấy lỗi.
- Bảy bước lắp chạm nhẹ, nhiều nhất 0,21 mm³. Cả bảy đã được ghi sẵn trong `build-order.json`, nên nêu riêng chứ không tính là lỗi.
- 24 bước không ghi đường đi nên chưa thử được. Bước 8 chưa có mảnh nào đứng sẵn nên không chứng minh gì.
- **Tám chỗ chỉ nằm yên nhờ ma sát:** `rear_plate`, `knee_cap`, `knee_disc_out`, `knee_disc_in`, `knee_drum_out`, `knee_drum_in`, `knee_link_bar`, và nhóm `knee_barrel` + `knee_link_bar` + `knee_barrel_gap` cùng tuột ra một khối.
- **Lực servo lớn nhất tìm được**, hai chân như nhau: gối 1,08, gập hông 0,89, dang hông 0,69 kg cm, mức cho phép 1,5; cổ chân 0,06 và 0,08 kg cm, mức cho phép 0,75. Chỉ do trọng lượng, lúc chân treo.
- **Thành mỏng, đo ở Bàn in của trang:** 44 trong 89 loại mảnh in có chỗ mỏng hơn 0,6 mm. Lệnh `check` không đo phần này. Chưa ai xem chỗ nào là mép vát, chỗ nào là thành mỏng thật; người thiết kế cần xem từng chỗ.

## Bộ kiểm tra đã được thử thế nào
- **Bài thử tự động:** ngày 24/12 lúc 16:17, cả 1.161 bài Python đạt, không bài nào trượt hay bị bỏ qua. Bài của trang: 39 đạt, 0 trượt, 7 bỏ qua vì phần trình diễn mới của trang chưa được cài.
- **So với mã cũ của chân và hông:** vị trí các khối lệch dưới 0,001 mm. Người thử độc lập so thêm 40 tư thế ngẫu nhiên của chân và 30 của thân trên, lệch dưới 0,000001 mm.
- **Người thử độc lập**, không viết dòng mã nào, tự dựng các cụm sai để xem bộ kiểm tra có báo `OK` nhầm không. Ba báo cáo thử ngày 24/12 nêu 14 lỗi nặng trong phần tính; hai trong số đó nằm ở phép tìm mảnh tuột, và một lỗi do chính lần sửa trước gây ra. Cả 14 đã được sửa và có thêm bài thử. Kết luận của các cụm thật trước và sau khi sửa như nhau.
- **Lượt thử thứ ba, xong lúc 15:05 ngày 24/12:** các lỗi cũ đã hết. Có thêm 4 lỗi nặng, 6 lỗi vừa và 3 lỗi nhẹ. Các lỗi nặng và vừa đã sửa, hoặc nay được nhắc tên; xem bảng "Những trường hợp máy chỉ nhắc" bên dưới. Hai lỗi nhẹ để nguyên: chốt ép ghi sẵn trong lỗ của khớp không bị nhắc là có thể kẹt, và một cặp mảnh gối chỉ giữ nhau bằng ma sát thì báo cáo chỉ nêu tên một mảnh.
- **Trang xem:** người thử độc lập đi hết các công cụ, đối chiếu số trên trang với phép tính riêng, và thấy hai lỗi nhẹ: đường kính chốt mảnh có khi không đo được, và danh sách bản tạm không nói là còn bản cũ hơn. Lỗi thứ hai đã sửa; lỗi thứ nhất nay có câu báo rõ hơn. Sau đó đã thử thêm việc xóa bản lưu, chạy và dừng các bước lắp, dùng bàn phím, và cửa sổ 1280 × 720.

## Đối chiếu với SPEC

| Yêu cầu | Đạt | Căn cứ |
|---|---|---|
| Mục 3, cắt lớp | có | Diện tích mặt cắt khớp phép tính riêng ở 3.598 lần cắt |
| Mục 3, tách rời | có | Mảnh đi theo đúng hướng tháo trong `build-order.json`; mảnh không có hướng được nêu số lượng |
| Mục 3, đo | một phần | Khoảng cách và khe đúng. Đường kính của chốt rất mảnh có khi không đo được; trang nói rõ, không đưa số sai |
| Mục 3, danh sách mảnh và đổi kích thước | có | Đổi kích thước chỉ dùng được với cụm có `params.json`; thân dưới chưa có |
| Mục 3, các bước lắp | có | 24 trong 131 bước không có đường đi trong file nên chỉ hiện mảnh |
| Mục 3, xoay khớp, chỗ chạm, lực servo | có | So với phép tính riêng ở 70 tư thế |
| Mục 3, ghi chú | có | Ghi trên trang, đọc lại bằng lệnh `notes` |
| Mục 3, nhập và xuất | có | STL, OBJ, 3MF vào; STL, 3MF ra. File hỏng bị từ chối kèm lý do |
| Mục 3, bản cũ | có | Lưu, so sánh, khôi phục, xóa đều đã thử trên trang |
| Mục 3, sửa tay | có | Hộp, trụ và sáu kiểu mối nối; luôn ra bản mới |
| Mục 3, bàn in | có | 172 khối trên 14 khay ví dụ, không khối nào ra ngoài khay hay gần nhau dưới 3 mm. Chưa xuất được cách xếp |
| Mục 3, độ bền | có | Khớp công thức dầm; xem phần cuối file |
| R1 mô hình | có | 133 mảnh, 257 khối; mở được cả con robot 305 mảnh, 519 khối |
| R2 chuyển động | có | Lệch dưới 0,001 mm so với mã cũ |
| R3 kiểm tra nhanh | có | Một lệnh trả lời đủ bảy câu hỏi; các giới hạn ở phần dưới |
| R4 thời gian | một phần | Kiểm tra nhanh sau khi sửa `thigh_bone` mất 23–32 giây, đích 15. Bảng ở đầu file |
| R5 thư viện mối nối | có, trên máy tính | Mỗi kiểu tự thử lắp vào và giữ lại. Mẩu in thử có sẵn ở `demo/test-pieces/`, chưa in |
| R6 trang xem | có | Chữ tiếng Việt; tên mảnh và tên bước giữ tiếng Anh theo file. 135 khung hình/giây với 257 khối, đo lúc máy bận trên máy có card đồ họa rời; máy yếu hơn chưa thử |
| R7 so với concept | có | Lệch dưới 1 điểm ảnh ở 6 điểm, 4 góc máy |
| R8 không ghi vào cụm gốc | có | Mã băm của cụm trước và sau khi thử như nhau; yêu cầu từ trang web khác bị từ chối |
| Mục 6, không ốc vít, ren, keo | có | Thư viện chỉ có chốt, ngàm, khóa xoay, khay ôm; `check` tìm từ cấm |
| Mục 6, độ giãn 4 % | có | Dùng trong mối nối, thứ tự lắp và độ bền |
| Mục 6, thành 0,6 mm | một phần | Có ở Bàn in, Sửa tay và mối nối; lệnh `check` không đo và luôn nói vậy |
| Mục 6, khe 0,3 mm | một phần | Chỉ đo lúc đứng thẳng và chỉ liệt kê, vì ổ trục cũng nằm trong danh sách này |
| Mục 6, mọi thứ trong `env/`, dưới 600 MB | có | `check` và trang tự dọn khi vượt mức |
| Mục 6, ghi "chưa in thử" | có | Có trên trang và trong mọi báo cáo |
| Mục 8, dựng cụm tay bằng bộ này trong khoảng 75 phút | chưa đo | Không tìm thấy số ghi thời gian từng bước của cụm tay |

## Những trường hợp máy chỉ nhắc, không báo lỗi
Lượt thử thứ ba ngày 24/12 tìm ra các chỗ hổng dưới đây. Sau lần sửa cuối, không trường hợp nào còn lọt qua mà báo cáo im lặng. Nhưng ở nửa sau của bảng, dòng cuối vẫn là `OK`, và lời nhắc chỉ nằm ở mục `NOT TESTED`. **Vì vậy phải đọc mục đó.**

| Trường hợp | Nay máy làm gì |
|---|---|
| Khối nằm kín trong lồng, cả hai vào cùng một bước | Báo lỗi |
| Bước lắp ở tư thế gập, các mảnh đứng sẵn đè nhau ở tư thế đó | Báo lỗi |
| Bước lắp lúc eo xoay hoặc nghiêng, mảnh bên phải đâm vào mảnh khác | Báo lỗi |
| Hai khớp cùng gập, vật cản to cỡ 8 mm nằm giữa các góc thử | Báo lỗi khi kiểm tra đủ. Vật cỡ 4 mm trở xuống vẫn lọt; báo cáo chỉ ghi bước góc lớn nhất (15° cho hai khớp, 5° cho một khớp) |
| Nhiều mảnh mới vào cùng một bước mà không tách thẳng ra được | Nhắc là chưa chứng minh lắp được |
| Mảnh giáp bên phải có thể tuột vì mảnh ở giữa không đối xứng | Nhắc tên mảnh |
| Nắp chỉ được chặn bởi một mảnh của khối khác, khối đó quay đi được | Nhắc tên nắp và mảnh chặn |
| Cánh cửa bên phải trên khớp ở giữa thân quay cùng chiều với bên trái | Nhắc tên khớp và mảnh |
| Khóa hoặc `kind` viết sai chính tả | Nhắc khóa sai và khóa gần giống nhất |
| Khe hở hẹp lúc khớp đang gập | Nhắc chung là khe chỉ đo lúc đứng thẳng |
| Bước lắp đi xuyên một mảnh mà `against` bỏ sót | Nhắc tên mảnh. Dòng cuối ghi `OK, but …` kèm số bước như vậy |

Các trường hợp trên đã được chạy lại trên mã cuối cùng, kèm mười hai biến thể mới do người khác dựng cho ba lỗi nặng về thứ tự lắp: tám cụm sai đều bị báo hoặc nhắc, bốn cụm đúng không bị báo oan.

## Giới hạn
**Chuyển động**
- Chỉ thử ở từng tư thế, không thử quãng ở giữa: gối mỗi 1°, khớp khác mỗi 5°, thêm 1, 2, 3, 4° hai bên vị trí đứng thẳng. Gập hai khớp cùng lúc thì cách nhau tới 15°, các khớp còn lại đứng thẳng. Ba khớp cùng ở góc giữa chừng thì không thử. Vật nhỏ nằm giữa hai góc thử có thể lọt.
- **Trái và phải ở hai góc khác nhau bất kỳ không được thử đầy đủ.** Hai bên chỉ được gập tới cùng một góc, tới hai đầu ngược nhau, và ở một số tư thế bước chân.
- Bảng cũ `both_knees_alike` chỉ nói về hai gối gập như nhau, nhưng hai chân gập khác nhau cũng chạm nhau. Bộ kiểm tra lấy số lớn hơn của hai chân và bỏ các tư thế dang ít hơn mức đó. Người viết phần điều khiển robot phải giữ cùng giới hạn này. Thân dưới đang dùng đã có bảng mới cho từng chân, `own_side_smallest_roll`.
- Ngàm bật của khớp phải khai trong khóa `catch` của `kinematics.json`. Trong khoảng đã khai, mọi chỗ chạm của đúng cặp đó được coi là ngàm uốn.
- Chỗ chồng mỏng hơn 0,01 mm giữa trục và lỗ tròn cùng bán kính được coi là sai số vẽ hình tròn bằng đa giác, và được nêu riêng ("round seats").
- Khớp eo không làm mảnh nào của thân dưới chuyển động, nên quét eo ở đó không chứng minh gì.

**Mảnh tự tuột**
- Chỉ thử dời, không thử xoay và uốn, ở tư thế đứng thẳng. Mảnh xoay ra được vẫn có thể bị ghi là giữ được.
- **Đường ra gồm nhiều đoạn xiên lệch với lưới dò thì chưa chắc tìm thấy.** Đường xiên thẳng một đoạn thì tìm thấy.
- Mảnh khung không được tìm. Mảnh bên phải coi như đối xứng với bên trái. Tối đa 400 nhóm, quá số đó thì báo cáo nêu số nhóm chưa tìm.
- "Giữ được" nghĩa là có vật cản hơn 0,03 mm³, một chỗ vướng nhỏ cũng tính. Trên bản 133 mảnh, `thigh_gold`, `thigh_shell_outer`, `knee_hub_in` và `knee_post_frame` có chỗ vướng như vậy và được ghi chú.
- Mối ép chỉ được tính là giữ khi không có cú dời dưới 0,1 mm nào làm hết chồng.

**Lắp ráp**
- Vật cản trong mỗi bước được suy ra theo quy tắc nếu bước không ghi `against`. Suy sai thì báo lỗi oan, nên cụm mới cần ghi `against`. Năm hoặc sáu bước của mỗi bản thân dưới lấy vật cản từ danh sách cũ `order_against.json`, và báo cáo nêu số bước.
- Danh sách `against` ghi sót một mảnh thì máy vẫn thử mảnh đó, nhưng chỉ nêu ở `NOT TESTED`, không tính là lỗi.
- Chỗ chồng của ngàm chỉ được bỏ qua nếu dời ngang một đoạn bằng `bend_mm` × 1,25 + 0,02 mm thì hết chồng. `bend_mm` và độ giãn là số do cụm tự khai, máy không kiểm lại.
- `path` phải bắt đầu từ chỗ đã lắp và ra khỏi hẳn các mảnh khác. `cranks_deg` (tay quay xoay khi thanh kéo đã tháo) chưa thử được, bước đó được nêu là chưa thử.
- Chưa thử chỗ cho ngón tay, dụng cụ và dây điện.

**Phần còn lại**
- **Chưa có mảnh nào được in.** Sai số in, độ co của nhựa và độ rơ bánh răng chưa có trong phép tính.
- Lực servo: kiểm tra nhanh chỉ lấy số ở các tư thế nó thử, không tìm tư thế nặng nhất. Cả hai mức chỉ tính trọng lượng, xương chậu cố định, chân treo; chưa tính lúc đứng, bước hay tăng tốc. Máy dò theo lưới góc rồi dò kỹ quanh chỗ nặng nhất. So với cách tìm khác trên 56 cụm dựng ngẫu nhiên, số báo cáo thấp hơn nhiều nhất 1,8 %.
- Khối lượng lấy theo vật liệu ghi trong mô tả; mảnh không ghi vật liệu được tính như nhựa resin và được nêu tên.
- Chỗ chồng có trong `check.json` hoặc `press_fits` được coi là có chủ ý. Ghi thêm vào đó là chấp nhận chỗ chồng mới.
- Từ cấm được dò theo chữ, nên câu như "không có ốc vít" hay "motor M2" cũng bị nêu. Người đọc quyết định.
- **Có lần tiến trình phụ bị ngắt giữa chừng** (ba lần trong đêm 23 rạng 24/12, lúc máy bận, chưa rõ vì sao). Khi đó lệnh `check` báo không có kết luận và trả mã 2; chạy lại thì xong.

## Độ bền một mảnh
Bài so sánh: ngàm của `carrier_out`, cắt ra ở `leg-snap/build/out/test-pieces/hook-carrier--carrier_out.stl`. Ngàm dày 1,1 mm, uốn 0,45 mm, E 1900 MPa, hệ số nở ngang 0,4 (số giả định). Giữ mặt ngoài của đĩa, đẩy ở mấu ngàm.

| Cách tính | Độ giãn lớn nhất | Lực |
|---|---|---|
| Công thức dầm, `leg-snap/CONNECTIONS.md` | 2,1 % (2,13) | 3,9 N (tính thêm, 3 E I d / L³ với L = 5,9 mm) |
| Lưới khối, ô máy tự chọn 0,275 mm | 2,0 %, máy đoán tới 2,4 % khi ô thật nhỏ | 3,7 N |
| Lưới khối, ô 0,138 mm | 2,4 %, đoán tới 2,6 % | 3,7 N |
| Lưới khối, ô 0,079 mm | 3,0 %, đoán tới 3,98 % | 3,7 N |

- Hai cách khớp nhau về lực. Về độ giãn, công thức dầm không biết góc ở chân ngàm. Lưới càng mịn thì số ở góc đó càng tăng và chưa dừng ở 3,0 %: với ô 0,079 mm, số đoán đã sát mức 4 %, nên ô nhỏ hơn nữa có thể cho “chưa kết luận được”. Phép tính coi góc này là góc nhọn tuyệt đối. Bảng đo lại sau đợt sửa 24/12.
- **Kết luận "dưới mức" chỉ được đưa ra khi** cả số đọc được, số đoán cho ô thật nhỏ và số sát chỗ giữ, chỗ đẩy đều dưới 4 %. Nếu không, trang ghi "Chưa kết luận được".
- **Ô lưới lấp vừa khít tiết diện chỗ chịu lực.** Trước đợt sửa 24/12, thanh cao 2,13 mm bị làm tròn mỏng hoặc dày đi như nhau ở cả hai lưới, nên trang ghi “dưới mức” cho một thanh giãn 4,7 % theo công thức. Nay thanh đó được ghi “quá mức” (4,5 %). Mảnh lớn tới mức không đủ ô để lấp vừa thì phần lệch được cộng vào số đoán.
- **Chỗ giữ trùm lên chân ngàm** thì đoạn đó bị giữ cứng và số ra sai. Trang ghi “chưa kết luận được” và nêu bán kính lớn nhất còn dùng được (với ngàm trên: 2,7 mm).
- **Dầm mẫu 20 × 4 × 1,2 mm:** độ võng và lực lệch dưới 10 %, độ giãn lệch dưới 20 % so với công thức (bài thử tự động).
- **Thời gian:** ngàm trên 1 đến 4 giây; cả mảnh `carrier_out` 14 đến 19 giây. Mảnh lớn có thể chạm mức 120 giây, khi đó không có kết quả.
- **Không tính được mảnh có khe hẹp hơn một ô.** Lưới sẽ dán hai mặt khe vào nhau, nên máy báo lỗi. Lúc thử với ô bằng 1/4 thành mỏng, 6 trong 133 mảnh bị vậy: `belt_gold`, `knee_skirt`, `thigh_slot`, `hip_drum`, `front_plate`, `ankle_column`. `shin_shell` và `ankle_core` cũng bị ở cỡ ô khác.
- Mảnh thép hoặc đồ mua không được kết luận, vì mức 4 % là của nhựa.
- Chưa tính rão, lớp in, độ cong lớn, và hai mảnh tì vào nhau.
