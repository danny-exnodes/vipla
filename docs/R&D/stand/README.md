# Đế trưng bày có chỗ pin, bản nháp 2 (24/12/2026)

Danny: "tạm thời làm theo hướng pin trong đế. em cho lên bản thiết kế đế luôn đi". Lý do chọn đế: [`../20-cho-dat-pin.md`](../20-cho-dat-pin.md).

**Trạng thái:** Danny đã duyệt hình đế ngày 24/12. Lỗ dây ở `pelvis_frame` đã khoét tối 24/12. Còn phải làm: đầu nối dây, khay mạch, đưa ba khoảng cấm tay vào quy tắc. Chưa in.

**Bản 2 (chiều 24/12):** Danny: "phần đế em nên thiết kế kiểu chạc 3, thêm 1 thanh nâng chéo chứ không góc vuông sẽ dễ gãy". Khuỷu vuông `post_elbow` được thay bằng `post_fork`: một khối in liền gồm ống ôm trụ, ống ôm tay đỡ và thanh chéo 45 độ nối hai ống. Các góc trong đều bo tròn. Hai ống thép giữ nguyên chiều dài và vị trí lỗ.

| Tính trên mô hình | Khuỷu vuông (bản 1) | Chạc ba (bản 2) |
|---|---|---|
| Ứng suất ở góc nhựa | 3,4 MPa | thanh chéo 0,3 MPa |
| Ép lên thành ổ cắm ống | 0,74 MPa | 0,23 MPa |
| Robot làm đầu tay đỡ võng | 1,3 mm | 0,7 mm |
| Lắc ngang | 10 lần mỗi giây | 14,5 lần mỗi giây |

Số của bản 2 coi khối chạc là cứng tuyệt đối, nên độ võng thật sẽ lớn hơn một chút.

Mọi con số dưới đây là tính trên mô hình. Chưa in, chưa cân, chưa thử thật.

![Robot trên đế](pictures/robot-on-stand.png)

| Hình | Nội dung |
|---|---|
| [`stand-drawing.png`](pictures/stand-drawing.png) | bản vẽ kích thước, ba hướng |
| [`stand-open.png`](pictures/stand-open.png) | mở nắp, thấy chỗ đặt pin và mạch |
| [`stand-exploded.png`](pictures/stand-exploded.png) | tách rời từng mảnh |
| [`stand-closed.png`](pictures/stand-closed.png) | đế đóng nắp |
| [`wire-opening.png`](pictures/wire-opening.png) | lỗ luồn dây ở khung chậu, trước và sau khi khoét |

## Các mảnh

Đế dài 276, rộng 200, chỗ dày nhất 46 mm. Không keo, không ốc vít.

| Mảnh | Số | Làm gì | Giữ bằng |
|---|---|---|---|
| `base_tub` | 1 | hộp phía sau: ngăn pin, ngăn mạch hạ áp, ngăn mạch điều khiển, ổ cắm trụ | |
| `base_lid` | 1 | nắp hộp, có khe thoát nhiệt | bốn móc bấm |
| `battery_hatch` | 1 | cửa lấy pin, mở bằng tay | hai tai và một lò xo |
| `base_deck` | 1 | sàn dưới chân robot, khắc logo | hai thanh cắm sâu 40 mm vào hộp, mỗi thanh một lẫy |
| `foot_riser` | 2 | bục kê 27 mm dưới chân khi đứng yên | hai chốt định vị, nhấc ra được |
| `post_fork` | 1 | chạc ba 103 x 103 x 17: ôm trụ, ôm tay đỡ, thanh chéo ở giữa; in nằm nghiêng một bên, dây đi bên trong | hai lưỡi lò xo |
| `tray_power`, `tray_control` | 1 + 1 | khay giữ mạch | chốt chẻ |
| `post_tube` | 1 | ống vuông 10 x 10 x 1, dài 264,8, hai lỗ 3 mm | lưỡi lò xo ở hộp và chạc |
| `stand_arm` | 1 | ống vuông 10 x 10 x 1, dài 178,7; thay `stand_tube` | lưỡi lò xo ở chậu và chạc |

Nhựa in: 466 cm3 (robot khoảng 626 cm3). Mọi mảnh in vừa vùng 211 x 118 x 220 mm khi dựng đứng. Đế không có chốt nhỏ như robot nên có thể in sợi nhựa.

## Dùng thế nào

- **Trưng bày:** hai bục kê nằm dưới chân, robot đứng trên bục.
- **Cho cử động:** phải nhấc hai bục ra trước. Mũi chân có lúc xuống thấp hơn mặt đứng 23 mm; sàn thấp hơn 27 mm.
- **Đổi nguồn:** trong hộp chỉ có một đầu cắm vào. Cắm pin thì không cắm được cục nguồn và ngược lại, nên nguồn không thể đẩy ngược vào pin. Dây cục nguồn đi qua khe ở góc sau.
- **Sạc:** lấy pin ra, sạc bên ngoài bằng bộ sạc đúng loại.

```mermaid
flowchart LR
  P["Pin 3 cell 11,1 V, có mạch bảo vệ"] -. chọn một .-> C["Một đầu cắm vào"]
  N["Cục nguồn kín 12 V"] -. chọn một .-> C
  C --> F["Cầu chì"] --> S["Công tắc"] --> H["Mạch hạ áp 6,0 V"]
  H --> V["22 servo, dây đi trong ống"]
  S --> E["ESP32 và mạch nối servo"] --> V
```

## Đồ cần mua thêm (chưa chọn hàng, chưa có giá)

| Món | Quy cách | Ghi chú |
|---|---|---|
| Pin | 3 cell, 11,1 V, khoảng 5200 mAh, kiểu 3S2P 18650 có mạch bảo vệ, tối đa 70 x 56 x 37 mm | [mẫu tham khảo](https://keeppower.com/?p=11724): 37 x 56 x 70, 270 g. Loại này [thường chỉ cho 7 đến 9 A](https://power.tenergy.com/at-tenergy-li-ion-18650-11-1v-5200mah-rechargeable-battery-pack-w-pcb-3s2p-57-72wh-9a-rate) |
| Bộ sạc | cho pin 3 cell (12,6 V) | |
| Cầu chì | khoảng 7,5 A ở phía 12 V | chốt sau khi đo dòng thật |
| Công tắc | lỗ tròn 20 mm, ghi rõ 12 V một chiều, từ 10 A | loại chỉ ghi số cho điện 220 V thì không dùng |
| Mạch hạ áp | 60 x 53 x 27 mm, 20 A (đã có trong bảng vật tư) | |
| Chân cao su | 6 cái, không dùng loại dán | chưa tìm được nơi bán loại cắm vào lỗ 5 mm. Đề xuất cho bản 2: vòng cao su tròn (O-ring) ép vào rãnh vòng ở đáy đế |
| Ống vuông inox | 10 x 10 x 1, tổng khoảng 445 mm | đã có trong bảng vật tư, nay biết chiều dài |

Thời gian chạy, ước tính thô: khoảng 4 giờ khi 12 servo lớn quay không tải. Chưa tính 10 servo nhỏ và lúc giữ tải nên thực tế ngắn hơn. Nếu cả 12 servo lớn cùng kẹt thì cần 14,4 A ở 6 V, gần hoặc vượt mức của pin; phần mềm phải giới hạn.

## Đã kiểm trên mô hình

- **Các mảnh của đế:** không mảnh nào chồng lên nhau; mọi mảnh vào được theo đường thẳng, chỉ vướng đúng các lẫy bấm. Lẫy bị uốn nhiều nhất 1,9 % (giới hạn của dự án 4 %).
- **Robot và đế** (bản robot `snapshots/4-chin`): tay chạm thanh ngang ở một số tư thế. Thêm ba khoảng cấm (dưới đây) thì 6.000 tư thế tay ngẫu nhiên cuối cùng không chạm. 990 tư thế cả người cũng không chạm. Khe nhỏ nhất đến sàn: 4 mm.
- **Kiểm lại với robot mới** (nắp vai, cột sống, kiếm mới, `snapshots/5-cap-spine-blade` lúc 13:01 ngày 24/12): 990 tư thế cả người và 4.500 tư thế tay, không chạm. Khe nhỏ nhất đến sàn: 5,9 mm.
- **Chạc ba** (15:11, cùng bản robot): 990 tư thế cả người và 4.500 tư thế tay, không chạm. Chân co ra sau cách thanh chéo gần nhất 9,8 mm. Không phải thêm luật cấm nào.
- **Lật:** nghiêng khoảng 25 độ mới đổ khi có pin, khoảng 15 độ khi không có pin và robot ngả ra trước.
- **Ống:** robot làm ống võng khoảng 0,7 mm, ứng suất 26 MPa. Robot lắc khoảng 14 lần mỗi giây khi bị đẩy, nên servo phải khởi động và dừng từ từ.

**Luật cấm tư thế cần thêm vào phần mềm khi robot ở trên đế**

1. Eo xoay từ 15 đến 30 độ (hai phía), bắp tay xoay ra ngoài 0 đến 45, khuỷu gập ra sau từ 15 đến 90.
2. Vai đưa tới trước 10 đến 50, tay dang 0 đến 25, khuỷu gập ra sau từ 55 đến 90.

## Lỗ luồn dây ở khung chậu (tối 24/12)

Vách cuối ổ cắm ống trong `pelvis_frame` nay có lỗ vuông 8 x 8 mm, vát mép phía trước để không cứa dây. Lỗ rộng đúng bằng lòng ống nên không phụ thuộc loại servo: chỗ hẹp nhất là lòng ống, không phải lỗ. Còn gờ 1 mm quanh lỗ để chặn đầu ống như cũ. Đã kiểm trên cả robot khi đứng yên (`../hip-pelvis/build/wire_check.py`): từ ống có đường rộng ít nhất 5 mm tới rãnh dây ở bụng và tới bốn servo hông; trước khi khoét thì không có đường nào. Chưa vẽ dây, chưa thử khi eo và chân cử động.

![Lỗ luồn dây](pictures/wire-opening.png)

## Chưa xong

- Đầu nối dây và khay mạch phụ thuộc loại servo: xem [`../21-servo-gia-re.md`](../21-servo-gia-re.md). Chờ chốt servo rồi mới vẽ.
- Chưa có đầu nối dây ở chậu để tháo robot khỏi đế, chưa vẽ đường dây tới 22 servo.
- Khay mạch vẽ theo số đo trên trang bán hàng. Chỉ in sau khi đo mạch thật.
- Đáy đế đang có lỗ 5 mm cho chân cao su loại cắm; sẽ đổi sang rãnh cho vòng cao su.
- Chưa tính nhựa bị mỏi khi treo robot lâu ngày.
- Chưa có tản nhiệt chủ động; phải đo nhiệt độ mạch hạ áp khi chạy thật.

## Chạy lại

```bash
source env/activate.sh
"$VIPLA_PY" "docs/R&D/stand/build/build.py"                 # mảnh, đồ mua giả, manifest
"$VIPLA_PY" "docs/R&D/stand/build/check.py" fit             # cũng có: load; motion <số>; motion <số> arm
"$VIPLA_PY" "docs/R&D/stand/build/look.py"                  # hình
"$VIPLA_PY" "docs/R&D/stand/build/drawing.py"               # bản vẽ kích thước
```
`envelope.py` đo tầm với của robot (6 phút), chỉ cần chạy lại khi robot đổi hình hoặc đổi góc.
