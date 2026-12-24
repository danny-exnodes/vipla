# Phim ngắn robot (bản thử 24/12/2026)

Mã dựng thử ba cảnh tĩnh để trả lời câu hỏi "có dựng được phim 2 phút không". Chưa phải bản làm phim. Kịch bản: `docs/superpowers/specs/2026-12-24-cutscene-bao-ve-thanh-pho.md`. Ảnh: `docs/vipla/library/demo/cutscene-thu/`.

Chạy từ gốc kho, `<T>` là thư mục tạm:

```bash
source env/activate.sh; C=docs/vipla/tools/cutscene; BL="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
"$VIPLA_PY" $C/prep.py <T>                                   # parts.json: 519 khối, khối nào thuộc khâu nào (đọc docs/R&D/upper-body/whole/out)
"$BL" -b -t 4 -P $C/robot.py -- <T>/parts.json <T>/robot.blend     # 8,0 triệu tam giác giảm còn 2,1 triệu, ~30 s; cần env/cache/whole-robot/drawings
"$VIPLA_PY" $C/poses.py $C/poses-thu.json <T>/poses.json     # tư thế trong giới hạn khớp thật, hai bàn chân tự chạm đất
"$VIPLA_PY" $C/beast.py <T>/beast.npz 3                      # quái thú có xương, ~12 s
"$BL" -b <T>/robot.blend -t 4 -P $C/film.py -- <T> doidau EEVEE <T>/ra.png 100     # cảnh: doidau | trieuhoi | danh
```

Đoạn có chuyển động 6 giây "nhát chém" (cận mặt → bầy quái thú lao tới → chém), khớp giây 96–102 của nhạc phim, cú chạm ở khung 120:

```bash
"$VIPLA_PY" $C/motion.py $C/nhat-chem.json <T>/parts.json <T>/anim.json     # khung chính → 180 tư thế, bàn chân đứng yên, trong giới hạn khớp; ~20 s
"$BL" -b -t 6 -P $C/fire_sim.py -- <T> 112                   # lửa mô phỏng, chiếu thành chuỗi ảnh <T>/lua; ~65 s
"$BL" -b <T>/robot.blend -t 3 -P $C/phim.py -- <T> A <T>/kh 100    # rồi B, C; tham số thêm: [khung đầu] [khung cuối] [bước], thử nhanh dùng 40 %
"$PFX_PY" $C/ghep.py <T>/kh <nhạc phim .wav> <ra.mp4>        # trộn tiếng, ghi nhãn, nén (dưới 30 MB)
```

## Kiểu thật (dùng từ 24/12/2026)

Danny chê bản đầu "chưa thật, còn rất nhựa". Thêm `--that` vào `phim.py` để dùng phố, giáp, da quái, trời và ánh sáng mới:

```bash
bash $C/nha.sh                                                # năm ảnh mặt tiền, sinh tại máy bằng Qwen-Image, chỉ cần chạy một lần
"$BL" -b <T>/robot.blend -t 4 -P $C/phim.py -- <T> A <T>/exr 100 0 55 1 --that        # tương tự B (56–111), C (112–179); ra EXR
"$PFX_PY" $C/hau_ky.py <T>/exr <T>/kh                         # sương theo độ sâu, quầng sáng, màu phim, hạt phim; ra PNG cho ghep.py
```

- `that.py`: sơn giáp mòn cạnh, bụi khe, vệt nước, xước; phố 1 đơn vị = 6 m với mặt tiền từ ảnh; đường nhựa ướt; `tach_den()` cho đèn phụ chỉ rọi robot và quái.
- Dựng bằng Cycles (OptiX). Nhanh được vì bỏ hẳn sương khói thể tích: sương làm ở `hau_ky.py` từ lớp Mist, khói là tấm mờ.
- Ảnh Qwen có phối cảnh thì không làm mặt tiền được: xem bằng mắt, phải chính diện. Phần lặp của từng ảnh khai ở `LOAI` trong `pho_that()`.

- Đo 24/12: 180 khung Full HD, 40 mẫu, hai tiến trình song song mất khoảng 10 phút trên RTX 5070 Ti; hậu kỳ khoảng 1 phút. EXR nặng 17 MB một khung, xong thì xoá.
- Ba ảnh `thu_*.jpg` trong thư viện là kiểu cũ, miệng robot phát sáng là sai.

## Chung

`canh.py` là phần dùng chung: thành phố, đường ướt, lửa, khói, sương, đèn, quái thú, máy quay. Bản dựng xong: `docs/vipla/library/demo/cutscene-thu/vipla-phim-thu_nhat-chem.mp4`.

Đo được: 180 khung Full HD (nhoè chuyển động, 48 mẫu) dựng khoảng 1,5 phút khi chạy hai tiến trình song song trên RTX 5070 Ti. Đây là số của kiểu cũ (EEVEE); Cycles với sương khói thể tích thì quá chậm.

Bẫy: chuỗi ảnh lửa phải lệch bằng `frame_start`, dùng `frame_offset` thì vượt số ảnh và ra ô hồng; vệt sáng để `surface_render_method = "BLENDED"`, kiểu DITHERED bị lấm tấm; tia lửa đặt ngay trước mũi kiếm (`mut`) để không che mặt robot; Blender không có scipy nên nội suy xong từ `motion.py`.
