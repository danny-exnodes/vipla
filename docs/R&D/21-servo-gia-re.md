# 21. Đổi sang servo giá rẻ (24/12/2026)

Danny: "mua servo rẻ thôi, trên shopee có loại mười mấy nghìn". Khi researcher đề xuất MG92B (210.000 đồng) cho khớp nặng, Danny trả lời: **"không, cứ thử nghiệm loại rẻ trước, sau còn sản xuất hàng loạt, giá thành phải chạm đáy"**.

Vậy hướng làm là **SG90 cho cả 22 khớp**, và sửa thiết kế cho vừa sức SG90. Số dưới đây tính trên mô hình và theo trang người bán; **chưa mua, chưa đo servo nào**.

## Kết luận

- Gắn thẳng SG90 vào khung đang có thì không được: gối cần 0,97 kg·cm và gập bụng 1,80, trong khi [shop ghi SG90 tối đa 1,2 đến 1,4](https://hshop.vn/dong-co-rc-servo-9g). Để giữ lâu mà không nóng thì chỉ nên dùng một phần ba, khoảng 0,4.
- **Cách gỡ rẻ nhất là bánh răng hoặc tay đòn in sẵn.** SG90 quay được khoảng 180 độ, nhưng nhiều khớp chỉ dùng 25 đến 110 độ. Cho servo quay hết tầm 150 độ thì lực trên servo giảm theo đúng tỉ lệ đó. Chỉ thêm mảnh nhựa, không thêm món mua nào.
- Khi đó khớp nặng nhất chỉ còn khoảng 0,58, chưa đến một nửa sức tối đa. Trên giấy là đủ để cử động và giữ ngắn. Giữ lâu thì phải thử mới biết.

| Khớp | Tầm quay (độ) | Lực trên servo, khung đang có | Tỉ số truyền tối đa | Lực sau khi có bánh răng | Thêm lò xo đỡ |
|---|---|---|---|---|---|
| Gập bụng | 40 | 1,80 | 3,75 | 0,48 | 0,48 |
| Gối | 91 | 0,97 | 1,65 | 0,48 | 0,41 |
| Hông, đưa chân | 55 | 0,82 | 2,73 | 0,58 | 0,49 |
| Vai, đưa tay | 110 | 0,76 | 1,36 | 0,56 | 0,52 |
| Vai, dang tay | 81 | 0,70 | 1,85 | 0,38 | 0,24 |
| Hông, dang chân | 25 | 0,63 | 6,00 | 0,23 | 0,11 |
| Khuỷu | 160 | 0,24 | 1 | 0,24 | 0,24 |
| Cổ chân, cổ tay, cổ, eo | | tối đa 0,07 | | không cần | |

Đơn vị kg·cm. Tính trên 1.800 tư thế ngẫu nhiên được phép, robot nặng 1.025 g khi dùng 22 SG90. Bánh răng coi như không hao; thật ra sẽ mất một phần vì ma sát.

**Ba cách giảm tiếp nếu thử thấy còn nóng**, theo thứ tự rẻ nhất:
1. Phần mềm ngắt tín hiệu servo khi robot đứng yên, để ma sát trong hộp số giữ khớp. Phải đo xem ma sát đó giữ được bao nhiêu.
2. Cấm giữ lâu các tư thế nặng: giơ thẳng tay ra trước, đưa thẳng chân ra trước, ngửa hoặc cúi hết cỡ.
3. Lò xo nhỏ đỡ một phần trọng lượng ở vai và hông.

## Tiền servo cho một robot

| | Đang ghi trong bảng vật tư | 22 SG90 |
|---|---|---|
| Servo, chưa tính dự phòng | 22 cái, khoảng 10,9 triệu, chưa gồm phí gửi và thuế | khoảng 464.000 đồng |

Giá SG90 lấy từ gói 6 cái 126.579 đồng trên Shopee, thấy qua [websosanh](https://websosanh.vn/s/sg90.htm) (21.100 đồng một cái). Chưa có báo giá số lượng lớn.

## Mua thử trước

| Món | Số | Giá |
|---|---|---|
| SG90 loại quay 180 độ | 1 gói 6 cái | khoảng 127.000 đồng |
| Mạch thử servo có núm vặn (servo tester) | 1 | khoảng 22.000 đến 50.000 đồng (thấy qua tìm kiếm ngày 24/12, chưa mở từng trang: thichphagia.com, dke.vn, nshopvn.com, robocon.vn); [nơi bán nước ngoài](https://windcatcherrc.com/product/servo-tester-ccpm-servo-consistency-master/) ghi 3,26 đô la |

Nguồn 5 V: dùng cục sạc điện thoại và một dây USB cắt đầu. Không mua loại 360 độ: loại đó quay mãi như bánh xe, không giữ được góc.

## Cách thử (tự làm được, không cần máy in)

Kẹp chặt thân servo vào mép bàn, gắn tay đòn dài 10 cm, treo túi nước ở đầu tay đòn, tay đòn nằm ngang. 10 g nước là 0,1 kg·cm.

| Lượt thử | Làm gì | Đạt khi |
|---|---|---|
| 1. Kích thước | đo thân, tai, trục, số răng của cả 6 cái | sáu cái lệch nhau dưới 0,2 mm |
| 2. Góc quay | vặn núm hết hai đầu | từ 160 độ trở lên |
| 3. Giữ lâu | treo 40 g, giữ 10 phút | không tụt, sờ vào không quá nóng |
| 4. Giữ ngắn | treo 60 g, giữ 1 phút | không tụt |
| 5. Sức tối đa | tăng 10 g mỗi lần tới khi tụt, làm với 2 cái | ghi lại số gam |
| 6. Ngắt điện | treo từ 10 g tăng dần, rút dây tín hiệu rồi rút nguồn | ghi số gam mà tay đòn vẫn đứng yên |
| 7. Độ bền | treo 40 g, cho chạy qua lại 1 giờ | bánh răng không mẻ |

Lượt 3, 4, 6 quyết định có cần bánh răng ở khớp nào, và lớn cỡ nào.

## Chỗ khó còn lại

1. **Phải sửa khung.** Khoảng 30 loại mảnh có ổ servo sẽ đổi hình, cộng thêm chỗ cho bánh răng ở gối, hông, vai, bụng. Chưa vẽ, chưa biết có đủ chỗ không. Hai servo cổ chân trong ống chân đang chạm nhau vì SG90 dài hơn. Danh sách khi thay thẳng: [`servo-re/out/vua.json`](servo-re/out/vua.json).
2. **Nhiều dây hơn.** Mỗi servo một dây tín hiệu riêng: 22 dây, thêm hai dây nguồn. Tính sơ thì lọt ống 8 x 8 mm nếu dùng dây mảnh.
3. **Robot không biết khớp đang ở góc nào**, vì SG90 không báo góc về. Phần mềm không phát hiện được khi khớp bị kẹt.
4. **Kích thước mỗi lô một khác.** Cùng tên SG90, ba trang ghi ba cỡ. Ổ servo phải có chỗ bù sai lệch.
5. **Bánh răng nhựa có độ rơ** và chậm hơn: gập bụng chậm đi 3,75 lần. Với robot trưng bày thì chấp nhận được.

MG90S (bánh răng kim loại, khoảng 60.000 đồng) không mạnh hơn nhiều: [một nhóm làm robot đi bộ](https://www.arxterra.com/servo-test/) đo servo đứng lại ở khoảng 1,0 kg·cm. MG92B chỉ là đường lùi nếu cả SG90 có bánh răng cũng không đạt.

## Kích thước theo hãng (mm)

| | Cao cả trục | Dài thân | Rộng | Dài cả tai | Đáy đến tai | Nặng |
|---|---|---|---|---|---|---|
| STS3032 (đang vẽ) | 31,9 | 23,0 | 12,0 | 32,0 | 20,5 | 20,6 g |
| [MG92B](https://towerpro.com.tw/product/mg92b/) | 35,0 | 22,6 | 12,0 | 31,5 | 22,8 | 13,8 g |
| SCS0009 (đang vẽ) | 28,5 | 23,3 | 12,1 | 32,5 | 16,8 | 13,2 g |
| [SG90](https://towerpro.com.tw/product/sg90-7/) | 30,3 | 22,7 | 12,2 | 32,3 | 17,0 | 9 g |

Trang hãng không giải thích các chữ A đến F trong bảng; cách hiểu ở đây là suy ra từ con số. Độ dày tai và vị trí trục trong script là giả định.

## Chạy lại

```bash
source env/activate.sh
"$VIPLA_PY" "docs/R&D/servo-re/scripts/toan-sg90.py" 1 600   # 22 SG90, có bánh răng và lò xo; 1 là số gieo ngẫu nhiên, khoảng 70 giây
"$VIPLA_PY" "docs/R&D/servo-re/scripts/tai.py" nay             # tư thế nặng nhất với servo đang vẽ, khoảng một phút
"$VIPLA_PY" "docs/R&D/servo-re/scripts/vua.py"               # servo mới chạm mảnh nào
```

Lực là do trọng lượng khi đứng yên, không có ma sát và gia tốc. Chạy `tai.py nay` cho kết quả trùng với lượt kiểm cả robot (gập bụng 2,235). `toan-sg90.py` lấy tư thế ngẫu nhiên nên có thể bỏ sót tư thế nặng hơn một chút.
