# armor-shell: sinh vỏ giáp từ dữ liệu khung

Bộ công cụ sinh vỏ giáp tạo dáng cho một khung Vipla bằng mã, rồi tự kiểm. Mọi thứ chạy trong môi trường `env/` của dự án (`source env/activate.sh`).

| Script | Việc | Chạy bằng |
|---|---|---|
| `keepout.py` | Vùng cấm của từng khâu: hợp mọi chỗ bao của các khâu khác đi qua, qua 134 tư thế, nhìn từ hệ toạ độ của khâu đó | Python, ~4 phút |
| `make_shell.py` | Sinh vỏ: dựng khối theo `style.json`, khoét theo bao và vùng cấm, làm sạch mép mỏng, chia mảnh, gắn trụ đỡ chốt, khoét chéo giữa giáp các khâu, xuất STL + `armor_map.json` + `runner_spec.json` + `shell_report.json` | Python, ~14 phút |
| `verify_shell.py` | Kiểm toàn bộ tiêu chí nghiệm thu, in ĐẠT/KHÔNG, ghi `verify.json` | Python, ~2 phút |
| `render_assembly.py` | Ảnh khung + giáp theo tư thế và góc nhìn | Blender |
| `../armor-interface/hardpoint_audit.py` | Kiểm từng lỗ bắt giáp có bị khâu khác quét qua không | Python |

## Chạy

```bash
source env/activate.sh
A=docs/vipla/armors/Tusker/shell            # thư mục giáp; đường dẫn cho Blender phải tuyệt đối
"$VIPLA_PY" docs/vipla/tools/armor-shell/keepout.py --frame docs/vipla/frames/VPI --out $A/keepout
"$VIPLA_PY" docs/vipla/tools/armor-shell/make_shell.py --frame docs/vipla/frames/VPI --style $A/style.json --keepout $A/keepout --out $A
cd $A
"$VIPLA_PY" ../../../tools/runner-kit/runner.py --spec runner_spec.json --out runners --max-len 230
"$VIPLA_PY" ../../../tools/armor-shell/verify_shell.py --frame ../../../frames/VPI --armor . --runners runners --bed 256
```

Vùng cấm chỉ cần tính lại khi khung đổi. `make_shell.py` cho cùng kết quả từng byte nếu đầu vào không đổi.

## Cách dựng một mảnh

1. **Khối ngoài:** loft các mặt cắt siêu elip dọc trục khâu, kích thước = hộp bao của bao khâu + `standoff`; dáng chỉnh bằng `stations` (tỉ lệ theo chiều dài) và `n` (2 = elip, 4 = vuông bo).
2. **Vỏ:** khối ngoài trừ khối trong (offset 2D đúng `wall` mm).
3. **Khoét:** trừ bao của khâu nới 0,6 mm, trừ vùng cấm đối xứng (hợp vùng cấm bên này với ảnh gương bên kia, để mảnh trái và phải là ảnh gương của nhau), trừ phần nằm sau các chỗ nhô của khâu theo hướng lắp (để rút ra được).
4. **Làm sạch:** voxel 0,15 mm, mở hình thái bằng quả cầu Ø1,0 (bỏ mọi mép mỏng hơn 1 mm), marching cubes, làm mịn Taubin, giản lược lưới; cắt lại đúng vùng của mảnh (khe 0,1 mm giữa hai mảnh kề nhau).
5. **Chia mảnh:** theo `split` (`y`, `x`, `quad`, hoặc một hướng như `out`), bỏ nửa nào ghi trong `drop`; cắt dải màu theo `bands`.
6. **Chốt:** mỗi lỗ D3.1x5 của khung cùng hướng lắp với mảnh, không bị quét, nhận một trụ đỡ Ø7 (chỗ chật Ø5,2) có lỗ lục giác sâu 4,0 cho chốt rời Ø3 × 8,5. Nếu bao của khâu nhô quá mặt lỗ tới ~2,3 mm, trụ đứng xa hơn và dùng chốt Ø3 × 11. Mảnh thiếu chốt bắt khung được nối vào mảnh đối diện bằng chốt nối Ø3 × 6,5 đi ngang mặt tách (`seam_pins`).
7. **Khoét chéo:** theo thứ tự `priority`, mảnh của khâu đứng sau bị khoét theo vùng quét (mọi tư thế) của giáp các khâu đứng trước, nới 0,5 mm; mép mới được làm sạch lại, giữ nguyên hình học quanh lỗ chốt.

## Tiêu chí của `verify_shell.py`

1. 0 cặp va chạm qua 134 tư thế (giáp × khung, giáp × giáp).
2. Không chốt nào ở lỗ bị quét.
3. Mỗi mảnh: ≥ 2 chốt bắt khung, hoặc ≥ 2 chốt nối, hoặc 1 chốt mà xoay bị chặn (kiểm ±2°).
4. Chốt rời in nằm; mọi runner vừa bàn in.
5. Kín nước; thành đo bằng tia: p1 ≥ 0,8, p5 ≥ 1,2, trung vị ≥ 1,5 mm.
6. File khung không đổi.
8. Mảnh cùng khâu không chồng nhau.
9. Có hai ngà.
10. Khối lượng từng vùng trong ngân sách của khung; trọng tâm giáp ngực + đầu trong ±15 mm quanh trục gập ngực.

Tiêu chí 7 (lặp lại từng byte) kiểm bằng cách chạy `make_shell.py` hai lần và so cột `sha256` trong `shell_report.json`.
