# VPI: điện tử và điều khiển

Trạng thái: **khung sườn**. Chưa có dữ liệu trong tài liệu gốc ngoài loại servo và ID.

## Đã biết

- 24 servo, ID 1–24 theo `joints.json`: 12 chiếc STS3032 và 12 chiếc SCS0009.
- Bao của khâu (`envelopes/`) đã tính chỗ cho pin và mạch.

## Cần bổ sung

| Mục | Nội dung |
|---|---|
| Mạch điều khiển | ? |
| Giao tiếp với servo (bus, tốc độ, cách nối dây giữa hai loại servo) | ? |
| Nguồn: pin, điện áp, dòng đỉnh, thời gian chạy | ? |
| Sơ đồ đi dây theo từng chi | ? |
| Vị trí mạch và pin trong khung | ? |
| Firmware: kho mã, cách nạp, cách đặt ID servo | ? |
| Hiệu chuẩn tâm servo (tư thế nghỉ = 0°) | ? |
| Giới hạn mềm theo `range_deg` và giới hạn dòng | ? |
| Kết nối với app điện thoại | Xem [../../platform/app-control.md](../../platform/app-control.md) |
