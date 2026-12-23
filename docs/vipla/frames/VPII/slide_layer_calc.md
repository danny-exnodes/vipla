# Lớp trượt: độ sâu (H1) và hành trình (H2) — VPII

Sinh bởi `tools/frame/slide_layer_calc.py`. Chỉ tính toán trên concept và bao khung; chưa có lớp trượt nào được dựng.

## H1. Độ sâu từ mặt concept tới bao khung (mm; % diện tích đủ sâu cho kiểu xếp lớp)

| Khâu | p5 | p50 | vỏ 1 lớp 1,7 | trượt + module 2,45 | hai vỏ lồng 3,4 | ba lớp + trụ chốt 3,9 | Gần khớp p50 | Gần khớp ≥2,45 |
|---|---|---|---|---|---|---|---|---|
| abdomen | 5.31 | 13.1 | 99.9 % | 99.5 % | 98.5 % | 98.1 % | 11.34 | 99.4 % |
| chest | 4.5 | 11.95 | 100.0 % | 99.4 % | 98.1 % | 96.9 % | 12.87 | 99.2 % |
| farm_R | 1.24 | 5.84 | 92.0 % | 84.5 % | 75.4 % | 70.5 % | 4.63 | 77.7 % |
| foot_R | 1.48 | 6.89 | 90.7 % | 85.0 % | 78.7 % | 75.3 % | 5.6 | 80.6 % |
| hand_R | 2.26 | 9.1 | 96.0 % | 94.7 % | 90.8 % | 88.1 % | 6.95 | 90.8 % |
| head | 4.19 | 7.39 | 100.0 % | 99.7 % | 97.8 % | 96.2 % | 7.36 | 99.7 % |
| neck | 6.27 | 13.42 | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 13.42 | 100.0 % |
| pelvis | 5.0 | 15.91 | 98.7 % | 98.0 % | 97.2 % | 96.9 % | 14.18 | 97.5 % |
| shin_R | 1.61 | 8.77 | 94.5 % | 89.6 % | 81.9 % | 78.6 % | 7.73 | 87.6 % |
| shyoke_R | 1.71 | 8.96 | 95.0 % | 90.5 % | 86.1 % | 83.0 % | 8.95 | 90.5 % |
| thigh_R | 4.12 | 10.32 | 100.0 % | 99.7 % | 97.3 % | 95.7 % | 12.38 | 99.6 % |
| uarm2_R | 7.09 | 14.69 | 100.0 % | 100.0 % | 100.0 % | 100.0 % | 14.56 | 100.0 % |
| uarm_R | 3.37 | 7.91 | 100.0 % | 98.9 % | 94.8 % | 91.0 % | 7.91 | 98.9 % |

## H2. Hành trình lớp trượt cần (dịch dọc khâu, ra xa khớp)

| Cặp | Hành trình lớn nhất | Tư thế | Góc khớp chính | Số tư thế cần dịch | Góc bắt đầu cần dịch | Tư thế > 40 mm |
|---|---|---|---|---|---|---|
| Bắp đùi / sau gối: đùi lùi về hông | 40.5 mm | da_chan_truoc | -60° | 134/134 | 1.2° | 5 |
| Gối: ống chân lùi xuống cổ chân | 21.5 mm | nhac_goi | -90° | 134/134 | 1.2° | 0 |
| Hông: đầu trên đùi lùi về gối | 4.0 mm | da_chan_truoc | 60° | 112/134 | 0.7° | 0 |
| Bắp tay: bắp tay dưới lùi về vai | 40.5 mm | tay_gio_cao_vay | -90° | 134/134 | 0.7° | 1 |
| Bắp tay trên: lùi xuống khuỷu (tránh vai) | 5.5 mm | motion_f116 | -101.7° | 125/134 | 0.9° | 0 |
