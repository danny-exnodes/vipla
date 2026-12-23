# Nâng cấp giáp chân trái đời 3 cho giống concept — 2026-12-22

> **ĐÍNH CHÍNH 2026-12-22, chiều: KHÔNG dùng các bảng số trong tài liệu này để sửa `leg2.py`.** Sau khi căn góc máy ba ảnh concept (`leg-straight/cameras.json`):
> - Tỉ lệ đúng là khoảng 2,96 px/mm, không phải 3,34: mọi số concept ở đây nhỏ hơn thật 12–14 %.
> - Ảnh ngang nhìn chân gần lệch 21° (bàn chân xoay ra 15°), nên vị trí trước–sau cũng sai. Đùi hiện tại **không** thừa phía sau; bắp chân hiện tại sâu gần đúng nhưng nằm quá về trước 5–6 mm và hẹp hơn concept 4 mm.
> - Dải đen trước đùi trong ảnh ngang thuộc chân bên kia.
> - Còn đúng: bàn chân quá dài (101,5 so với 80), thiếu đĩa khớp, mép vỏ cắt ngang, chụp gối quá cao (49,5 so với 35).
> - Bảng SHIN A/B và THIGH **bỏ**. Bản thay thế: thư mục `leg-straight/`.

> Danny giao qua builder: "nghiên cứu cách cải tiến nâng cấp giáp chân cho giống với concept". Đề bài: `mem:comms/active/builder-to-researcher-leg-concept-match`.
> Chỉ đo và tính. **Chưa sửa `leg2.py`, chưa dựng thử, chưa chạy `check()`.** Danny duyệt rồi builder mới sửa.
> Hình chồng nét: `figures/leg-concept-match/overlay.png`. Mã: cùng thư mục. Hệ toạ độ: hệ chân của `leg2.py` (w ngang, y trước, z lên, mm).

## 1. Kết luận

Chân hiện tại khác concept chủ yếu ở **năm chỗ**, xếp theo mức làm giống concept nhiều nhất:

1. **Bàn chân dài hơn concept khoảng 25–30 %**, thừa nhiều nhất ở gót.
2. **Thiếu đĩa khớp tròn** ở gối và cổ chân. Gối hai trục vẫn làm được: đĩa đường kính 23 gắn trên khối gối, nằm giữa hai trục, đúng chỗ đĩa của concept.
3. **Mép vỏ trắng cắt ngang.** Concept cắt chéo và khoét vòm quanh đĩa, để lộ lớp đen bên dưới.
4. **Đùi thừa phía sau khoảng 8–10 mm**, nên trông như ống.
5. **Chụp gối cao gấp rưỡi**, và phần trên ống chân nhô ra trước quá 4–5 mm.

**Không có mâu thuẫn thật giữa "bắp chân thon" và concept.** Bắp chân concept còn mỏng hơn bản hiện tại. Nó trông phồng vì phần dưới thắt mạnh, không phải vì bắp to.

## 2. Bảng đo

Đo trên `_side2` (ngang) và `_back` (sau). Quy về mm bằng khoảng cách đĩa gối – đĩa cổ chân = 102,7 mm (3,34 px/mm).

| Mục | Concept | Hiện tại | Lệch |
|---|---|---|---|
| Bàn chân, dài | 70 (khoảng 75 nếu bù góc xoay) | 101 | +26…31 |
| Bàn chân, cổ chân tới mũi / tới gót | 54 / 16 | 66 / 35 | +12 / +19 |
| Cổ chân tới mặt đất | 31 | 43–46 | +12…15 |
| Trục gối tới trục hông | 91 | 78 | −13 |
| Đùi, bề sâu ở z = 50 (vỏ trắng) | 53 | 61 | +8 |
| Đùi, mép sau ở z = 50 | −23 | −33 | thừa 10 |
| Đùi, bề ngang ở z = 30 / 50 | 46 / 51 | 45 / 50 | khớp |
| Bắp chân, bề sâu chỗ phồng nhất | 41 ở z ≈ −38 | 49 | +8 |
| Bắp chân, bề ngang lớn nhất | 38 ở z ≈ −38 | 38 | khớp |
| Ống chân, bề sâu chỗ thắt | 28 ở z ≈ −74 | 33 ở z ≈ −80 | +5 |
| Ống chân, bề ngang chỗ thắt | 25 | 30 | +5 |
| Chụp gối, cao × ngang | 32–34 × khoảng 27 | 49,5 × 33 | cao gấp 1,5 |
| Đĩa gối | Ø23, tâm giữa hai trục | vòng vàng 14, ở trục dưới | |
| Đĩa cổ chân | Ø19–20, ngang nửa bề 12,3 | không có | |

**Sai số:**
- Đọc cạnh trên ảnh: ±1 mm. Bề ngang chụp gối: ±3 mm, vì chỉ thấy ở góc chếch.
- **Tỉ lệ chung là nguồn sai lớn nhất.** Nếu quy theo chiều cao cả robot (468 mm) thì mọi số concept tăng khoảng 12 %. Khi đó bắp chân sâu 46 và bàn chân dài 79–84; thứ tự ưu tiên không đổi.
- Concept là ảnh dựng bằng AI, các góc nhìn không khớp nhau hoàn toàn.

## 3. Đề xuất theo từng mảnh

### 3.1 Bàn chân (`ys`, `tab`, `plan`)
- **Rút dài còn 78–82 mm:** mũi về y ≈ 36, gót về y ≈ −42…−46 (hệ chân). Khung `f_foot` hiện tới y = −44; muốn xuống 78 phải cắt bớt khung gót khoảng 3 mm.
- **Dải đen đổi thành đường chéo** từ mu trước (y 15, z −113) xuống sát đế (y −1, z −131), rộng 3–4 mm.
- **Mu là một tấm riêng** nằm sau dải đen, bo tròn hai góc dưới, có rãnh chữ U nông.
- **Gót là mảnh riêng**, mép trước cong ôm đĩa cổ chân; giữa gót và mu lộ lớp đen, thêm đĩa nhỏ Ø8 ở (−15, −118).
- Bỏ nẹp vàng ở mũi: concept không có vàng ở bàn chân.
- Hạ thấp bàn chân 12 mm sẽ giống hơn nữa, nhưng đổi cả khung cổ chân. Không đề xuất lần này.

### 3.2 Đĩa khớp
- **Gối:** đĩa Ø23 (r = 11,5) gắn cứng vào `knee_plate`, tâm (−8, 0), w từ 16,0 tới 18,8, ba bậc vòng đồng tâm, màu kim loại tối. **Đĩa không cần quay** vì khối gối tự nghiêng nửa góc. Bỏ vành vàng `knee_ring`.
- **Cổ chân:** đĩa Ø19,5 (r = 9,8), tâm trục cổ chân, w từ 11,4 tới 13,2, gắn vào má ống chân. Chỏm cầu `ankle_ball` cắt phẳng ở |w| = 11,2. Bàn chân nghiêng 12° cần chừa thêm khoảng 2,5 mm mỗi bên.
- **Hông:** đĩa Ø22 ở trục hông phía ngoài, nếu giá hông cho phép.

### 3.3 Mép vỏ trắng, lớp đen giữ nguyên
Nguyên tắc: **chỉ cắt vỏ trắng; lớp lót đen vẫn kéo tới mép cũ**, trừ vùng đĩa quét. Nhìn giống concept mà không lộ khung.

| Mép | Điểm đề xuất (y, z) |
|---|---|
| `low` (đùi) | (25; 21) → (6; 5,5) → (1,5; 8) → (−3; 13,6) → (−9; 17) → (−16; 17,6) → (−22; 16,8) |
| `fsh` (vòm ống chân) | (6; −33) → (−2; −17) → (−6; −16,4) → (−12; −17) → (−18; −18,2) → (−22; −17,6) → (−25; −15) |
| gấu ống chân | (3; −95) → (−5,5; −97) → (−8,5; −94) → (−10,5; −88) → (−14; −83) → (−20; −80,5) → (−27; −82) → (−32; −86) → (−36; −90) |

Kiểm trên hình phẳng: đĩa r = 11,5 cách vỏ đùi 0,9 mm và vòm ống chân 1,6 mm trong cả tầm gập. Hai vỏ còn cách nhau 5,7 mm ở 95°. **Lót và vỏ đều phải chừa vùng đĩa quét** ở |w| > 16.

### 3.4 Bảng SHIN

**Bảng A**, không đổi khung. Lưới z giữ nguyên; chỉ các cột từ z = −74 trở lên thay đổi:

| z | −74 | −62 | −50 | −38 | −27 | −16 | −4 | 8 |
|---|---|---|---|---|---|---|---|---|
| trước | −3,4 | 2,4 | 5,6 | 6,0 | 8,8 | 12,4 | 15,5 | 17 |
| sau | −36,2 | −36,8 | −37,8 | −38,2 | −37,6 | −34,5 | −30 | −26 |
| nửa ngang | 15,4 | 17,4 | 19,0 | 19,3 | 19,0 | 18,3 | 18 | 18 |
| số mũ | 2,6 | 3,4 | 4,0 | 3,2 | 3,0 | 3,0 | 3,0 | 3,0 |

- Bắp chân mỏng đi 4–6 mm. Chỗ hẹp nhất cho giáp còn 2,06 mm (bản hiện tại 2,23).
- **Chỗ thắt không mỏng thêm được:** thanh đẩy cổ chân nằm ở y = −30, chặn mép sau.

**Bảng B**, dời hai thanh đẩy ra trước 2,7 mm: tay servo 10,4 → 8, tay bàn chân 11,8 → 9. Tỉ số gần như giữ nguyên nên góc servo không đổi. Chỗ thắt mỏng thêm khoảng 2,5 mm, thân thon rõ hơn. Đổi lại: rơ tăng khoảng 30 %, và chỗ cho giáp ở z ≈ −78 chỉ còn 1,67 mm, tức **chỉ đủ một lớp** ở đó. Số đầy đủ trong `try_shin.py`.

Các mảnh khác của ống chân:
- **Bỏ `shin_crest` và dải đen chữ V.** Thay bằng một rãnh nông: từ mép trước (2; −45) cong ra sau tới (−14; −58), rồi chạy xuống gấu.
- **Đường ghép trước–sau** giấu vào rãnh này, hoặc đi thẳng theo cạnh sau; bỏ chỗ gấp khúc.
- **Mảng carbon sau bắp chân** (`leaf`): đầu nhọn ở z −38, rộng nhất 13 mm ở z −60, chạy hết xuống gấu. Bản hiện tại hẹp hơn.

### 3.5 Bảng THIGH

| z | 12 | 26 | 38 | 50 | 62 | 74 | 86 | 94 |
|---|---|---|---|---|---|---|---|---|
| trước | 24,5 | 26,5 | 28,5 | 30 | 30,5 | 29,5 | 27 | 24 |
| sau | −22 | −27 | −30,5 | −30,5 | −29 | −31 | −32 | −30 |
| ngoài, trong | giữ nguyên | | | | | | | |

- Mép sau không về được −23 như concept: servo gối và thân đùi ở y = −27 (z 38–50), giá hông quét tới khoảng −29 ở z ≈ 78.
- **Đùi ngắn hơn concept 13 mm** vì vị trí trục hông. Bù bằng mắt: kéo đỉnh `thigh_outer` lên z ≈ 100–104, che ngoài khớp hông.
- **Mảng carbon** chạy dọc mép trước–trong từ hông xuống gối, rộng khoảng 8 mm nhìn ngang. Vỏ trắng ngoài là **một tấm liền**; bỏ đường gấp khúc, giữ rãnh chữ U và ô đen.

### 3.6 Chụp gối (`sh`, `dg`)
- **Cao 40 mm** (z −24…+16) thay cho 49,5; ngang 29–30. Vát rõ hai bên, mép sau nhọn ở (12; −2).
- Vẫn nằm ngoài giáp đùi, nhưng phủ khoảng 10 mm thay cho 20.
- Hai viền bát giác nổi trên mặt bỏ đi; concept trơn.

## 4. Chỗ concept không làm được, và cách gần đúng

| Concept | Vì sao không được | Cách gần đúng |
|---|---|---|
| Một trục gối, đĩa ở trục | Khung có hai trục | Đĩa trên khối, giữa hai trục. Nhìn như concept |
| Vỏ ống chân sau vươn lên z ≈ −7 | Chạm vỏ đùi khi gập sâu | Lên tới z ≈ −15, có thể thử −12 |
| Chỗ thắt sâu 28, ngang 25 | Thanh đẩy ở y −30, má khung ±11–12,6 | Bảng A: 33 × 30. Bảng B: khoảng 30 × 29 |
| Mép sau đùi ở −23 | Servo gối và giá hông | −29…−32 |
| Đùi dài | Trục hông cố định | Kéo vỏ ngoài lên cao |

## 5. Hoà giải góp ý theo kit và theo concept

- **Bắp chân thon / phồng:** không trái nhau (mục 1). Làm theo bảng A.
- **Khối gối dài, đùi và ống chân che một phần / concept lộ đĩa:** hợp nhau. Vỏ và lót che hai đầu khối, đĩa lấp khoảng giữa.
- **Chụp gối ngoài đùi / chụp gối nhỏ dưới đùi:** trái nhau thật, cần hỏi Danny.

**Câu hỏi cho Danny:**
1. **Chụp gối:** giữ nằm ngoài giáp đùi nhưng nhỏ lại (phủ 10 mm), hay làm đúng concept, tức nhỏ và nằm dưới mép đùi? *Đề xuất: nằm ngoài, nhỏ lại.*
2. **Màu vàng:** concept chỉ có một mảnh vàng phía trong đùi. Bỏ vàng ở gối và bàn chân? *Đề xuất: bỏ.*
3. **Có cho dời thanh đẩy cổ chân (bảng B)** để cổ chân thon hơn không? *Đề xuất: làm bảng A trước, xem hình rồi quyết.*

## 6. Thứ tự làm

1. Bàn chân, đĩa gối và cổ chân, mép vỏ trắng: đổi dáng nhiều nhất, ít đụng khung.
2. Bảng SHIN A, THIGH, chụp gối; bỏ `shin_crest`.
3. Mảng carbon, rãnh, đĩa hông.
4. Bảng B nếu Danny duyệt.

**Builder phải kiểm lại:** `check()` với đĩa ở mọi tư thế, kể cả nghiêng bàn chân; mảnh trượt trước cổ chân với gấu mới; thể tích giao của các cặp JOINED; lộ khung ≤ 2 % khi đứng.
