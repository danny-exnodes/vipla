# Nghiên cứu khung xương, giáp trượt và khớp nối của mô hình robot lắp ráp (Nhật, Trung Quốc) — 2026-12-21

> Loại: nghiên cứu, chỉ đọc. Không sửa mã, không sửa tài liệu khác, không cài đặt gì.
> Nguồn yêu cầu: Danny, 2026-12-21: tìm hiểu bản vẽ và kỹ thuật thiết kế khung xương, giáp trượt, khớp nối của đồ chơi Gundam, các hãng Nhật và Trung Quốc.
> Phiên: `researcher`. Tra cứu web bằng bốn luồng song song (bằng sáng chế, hãng Nhật, hãng Trung Quốc, quy tắc thiết kế cho in 3D).
>
> **Đính chính sau khi xem hình thật (2026-12-21, đợt 2):** tài liệu này viết khi chưa xem hình vẽ. Sau khi xem hình, có các chỗ sai: (1) ở JP5025033B1, các nắp trượt nằm ở **mặt sau gối**, không phải mặt trước; khối lưỡi liềm mới là phần ở mặt trước khi gập; (2) ở CN112675554A/JP7203005B2 có một chi tiết **lắc khoảng 8°** ở đầu hành trình, chính nó nhả tấm sau và nâng tấm trước; (3) ở JP7479556B1 chi tiết ống chân **vừa trượt vừa xoay 45–50°**; (4) ở JP6059786B1 chi tiết che là một **chụp có lỗ** bị kẹp giữa hai chi tiết, không phải vòng mềm; (5) ở JP7069288B1 các viên bi nằm trên eo và trên giáp, tay đòn là thanh hai ổ. Khi hai bên lệch nhau, lấy `figures/patents/FIGURE-NOTES.md` làm chuẩn. Phần §8 (đề xuất) được thay bằng kết luận hội đồng trong `03-council-review.md`.

## Cách đọc tài liệu này

- **Độ tin cậy không đều.** Các luồng tra cứu đọc trang web qua công cụ tóm tắt chữ: **không xem được ảnh và hình vẽ**. Mô tả hình trong bằng sáng chế lấy từ danh mục hình và phần mô tả của chính bằng đó.
- **"Nguồn nói" và "suy luận" được tách riêng.** Mọi chỗ ghi *(suy luận)* hoặc *(suy diễn)* là của phiên nghiên cứu, chưa có nguồn xác nhận, cần kiểm lại bằng mã hoặc bản in thử trước khi dùng.
- **Tình trạng pháp lý của bằng sáng chế** là ước tính của Google Patents, **không phải kết luận pháp lý**. Trước khi thương mại hoá một cơ cấu giống bằng còn hiệu lực, cần người có chuyên môn sở hữu trí tuệ kiểm tra, kể cả việc bằng đó có được nộp ở Việt Nam hay thị trường bán hàng hay không (`?`, chưa tra).
- **Nguồn `[shop]`** là blog của nhà bán lẻ (lascalemodel.com), mang tính quảng cáo.
- Chỗ chưa biết ghi `?`.

## Tóm tắt

- **Giáp liên động của Bandai hầu hết không dùng thanh nối.** Ba kiểu lặp lại nhiều nhất: (a) tấm giáp có rãnh dài, bị chính khối khớp **đẩy bằng tiếp xúc** (cam); (b) "ngón" kéo dài từ khung **đẩy hoặc mang** từng tấm giáp; (c) giáp **treo nổi** trên khớp cầu, bị chi kéo theo. Thanh nối thật (tay quay – con trượt) chỉ thấy ở một bằng của Konami và một bằng Bandai năm 2023.
- **Có một bằng mô tả đúng thứ đang cần cho gối:** JP5025033B1 (Bandai, nộp 2011), nắp gối trượt dọc đùi, bị khối trung gian của khớp kép đẩy lên khi gập và **khoá cứng khi duỗi thẳng** bằng chính khối đó. Google Patents ghi bằng này đã hết hiệu lực năm 2018 do không đóng phí.
- **Không tìm thấy bằng sáng chế nào về giáp vai tự nâng theo tay.** Trên kit thật, giáp vai được tay **đẩy lên bằng tiếp xúc** hoặc treo trên bản lề riêng. Bước "kéo vai ra rồi xoay" của Bandai là thao tác bằng tay, không áp thẳng cho robot servo.
- **Không nguồn nào công bố hình học bên trong** của cơ cấu liên động (vị trí chốt, dạng rãnh, tỉ lệ đòn), cũng không nguồn nào công bố khe hở giáp – servo của robot servo có vỏ (Zeonic Technics Zaku, Robosen). Phần này phải tự thiết kế và kiểm bằng mã.
- **Hãng Trung Quốc khác Bandai ở đường truyền lực:** khung kẽm đúc lắp sẵn hoặc khung ABS với khớp POM, giáp chỉ là vỏ thụ động cài lên. Lỗi lặp lại: khớp quá chặt, sơn dày làm sai lắp ghép, chốt nhỏ gánh chi tiết nặng, giáp làm mất tầm khớp mà khung trần có.
- **Số liệu lắp ghép cho in resin có nguồn tốt:** khe hở bán kính 0,05 mm giữ tư thế, 0,06 mm quay được, 0,07 mm lỏng (máy MSLA phổ thông; khớp với sách trắng Formlabs). Khớp cầu in resin nứt và lỏng dần; nguồn khuyên dùng trục kim loại và khớp POM mua sẵn.
- **Bandai không có bản vẽ 2D** (thiết kế hoàn toàn bằng CAD 3D, theo MONOist 2009). "Bản vẽ" xem được hợp pháp gồm: hình trong bằng sáng chế, sách hướng dẫn chính thức trên web của Bandai, và ảnh khung trần trong các bài đánh giá chi tiết.

## 1. Bản vẽ và tài liệu kỹ thuật xem được ở đâu

| Nguồn | Có gì | Ghi chú |
|---|---|---|
| Hình trong bằng sáng chế (Google Patents) | Hình tách rời, chuỗi chuyển động từng bước | Tốt nhất cho mục đích này: JP5025033B1 hình 3–9; JP4641326B2 hình 8–9; JP7479556B1 hình 5–6; CN112675554A hình 2–4; CN111790164A hình 2–20; JP7069288B1 hình 4–6 |
| [Bandai WEB取説](https://manual.bandai-hobby.net/) | Sách hướng dẫn lắp chính thức, tìm theo tên, mã, JAN | Do BANDAI SPIRITS vận hành, mở từ 2023-06-23 với hơn 1.000 bản ([techno-edge](https://www.techno-edge.net/article/2023/06/23/1485.html)). Trang ghi rõ cấm sử dụng lại |
| [dalong.net](https://www.dalong.net/) | Ảnh khung trần, ảnh tháo giáp, ảnh từng cơ cấu (gối, chốt hông, vai) | Trang của người đánh giá Hàn Quốc. Tốt nhất: RG Nu, MG RX-78-2 Ver.3.0, PG Unleashed, MG Sazabi Ver.Ka |
| [MONOist 2009](https://monoist.itmedia.co.jp/mn/articles/0908/12/news067.html) | "Gunpla không có bản vẽ 2D": Bandai thiết kế hoàn toàn bằng CAD 3D | Có phác thảo thiết kế và ảnh dựng CAD |
| [GAME Watch 2012](https://game.watch.impress.co.jp/docs/review/578138.html) | Phỏng vấn nhà thiết kế RG Zeta (Nishizawa Junichi): Advanced MS Joint làm khung, giáp ngực trượt theo cổ nâng, khoá, tấm lưng 3 mm | Chỉ có ảnh kit |
| [Nikkei xTECH 2015](https://xtech.nikkei.com/dm/article/COLUMN/20150727/429568/?P=2) | Ép phun nhiều màu và ép lồng ABS/PP, 17 máy, cùng phát triển với Toshiba Machine | |
| [Hobby Japan Web 2026-03-07](https://hjweb.jp/article/2582677/) | Phỏng vấn PG Unleashed νGundam | Phần nói về khung ở trang 2, **chưa đọc** |

Chưa tìm thấy: bản vẽ hoặc phỏng vấn nhà thiết kế của hãng Trung Quốc (Bilibili, Zhihu, 78dm đều không ra kết quả đọc được).

## 2. Kiến trúc khung xương theo hãng và dòng

### 2.1 Bandai

**Lịch sử vật liệu** (MONOist, trang đọc bị lỗi chữ một phần; Wikipedia tiếng Nhật)

| Mốc | Thay đổi |
|---|---|
| 1980-07 | Kit đầu tiên, nhựa PS. Khớp PS lỏng dần |
| khoảng 1980-12 | Dùng polycap PE (ma sát thấp). Wikipedia ghi nhiều kit dùng từ 1983 |
| 1995-07 | MG ra đời, đưa ABS vào để tăng độ cứng |
| 2007 → 2010-10 | Phát triển rồi ra mắt KPS (PS gia cường), ghi trên hộp là "PS". Chảy tốt hơn và nguội nhanh hơn ABS |

**Theo dòng**

| Dòng | Kiến trúc khung | Khớp giữ ma sát bằng gì |
|---|---|---|
| HG | Không khung hoặc khung cục bộ. HGUC gần đây: KPS + polycap PC-002 | Polycap PE; khớp polycap lỏng nhanh hơn khung MG/RG |
| MG 1995 | Cơ cấu trong chỉ ở một phần tay, chân | Polycap, vít kim loại trong khung |
| MG Ver.1.5 (2000) → Ver.2.0 (2007–08) | Khung chân một khối (từ PG), rồi khung toàn thân, giáp cài lên gần như mọi nơi | ABS cho chỗ chịu tải và mài mòn |
| MG F91 (2006), MG Barbatos | Khung toàn thân, **không polycap** | Lắp ghép chi tiết; Barbatos "chắc nhưng hơi rơ" |
| RG (2010) | **Advanced MS Joint:** khung lắp sẵn ngay trên vỉ, ép PP trước rồi ép ABS chịu va đập phủ lên | Khớp ép lồng; lỏng dần dưới tải |
| RG từ Tallgeese EW | Khung chính bằng KPS, khớp lắp sẵn chỉ còn ở chỗ khó. RG Nu: chỉ còn ở bản lề fin funnel. RG RX-78-2 Ver.2.0: **bỏ hẳn**, khung ghép rời như MG | Lắp ghép chi tiết |
| PG (1998) | Khung toàn thân, hàng chục cửa mở, hông "4 piston đa khớp" thay khớp cầu, gần 1 kg | Cổ chân và khuỷu bị trôi dưới tải |
| PG 00 / PG Unicorn / PG Strike Freedom | Khớp ly hợp nhả bằng nút (8 cái) / nắp POM + polycap / polycap + nhựa mềm + khớp bánh răng | Khoá hoặc nấc, vì ma sát không đủ ở tỉ lệ 1/60 |
| PG Unleashed RX-78-2 | Lắp theo 5 pha: khung ép lồng → chi tiết cơ khí → khung giàn (mạ) → giáp → đèn và cửa. 662 chi tiết, khoảng 300 mm, hơn 90 trục, khung chân ép lồng dài 180 mm | Mỗi khớp chân có cơ cấu trượt; nam châm neodymium cho khiên; chi tiết nhôm và kim loại |

Nguồn: [MG](https://ja.wikipedia.org/wiki/マスターグレード), [RG](https://ja.wikipedia.org/wiki/リアルグレード), [PG](https://ja.wikipedia.org/wiki/パーフェクトグレード), [Famitsu PGU](https://www.famitsu.com/news/202010/08207333.html), các bài dalong ở §3.

**Quy trình ép khớp lắp sẵn (bằng sáng chế)**

- [JP7462493B2](https://patents.google.com/patent/JP7462493B2/ja) (Bandai, ưu tiên 2019, còn hiệu lực tới khoảng 2039): lần ép 1 tạo trục và phần trung gian bằng ABS, có vấu; lần ép 2 ép lồng ổ đỡ bằng PP quanh trục, mỗi ổ có ba rãnh chữ V. Vấu cứng hơn nhảy từ rãnh này sang rãnh khác tạo **khớp có nấc**. Mặt chặn giới hạn tầm; tối đa bốn trục song song lắp sẵn trên vỉ.
- [US5989658A](https://patents.google.com/patent/US5989658A/en) (Bandai, nộp 1997, **hết hạn 2017**): khuôn quay bốn trạm, ép lần lượt theo nhiệt độ nóng chảy giảm dần quanh lõi khớp để các lớp không dính nhau. Gờ nhỏ tạo nấc.
- Không bằng nào dùng tên "Advanced MS Joint". Coi hai bằng trên là kỹ thuật nền của nó là *suy luận*.

### 2.2 Hãng Nhật khác

| Hãng / dòng | Kiến trúc | Nguồn |
|---|---|---|
| Kotobukiya Frame Arms | Khung chung "Frame Architect" (1/100) + giáp, cả hai đều có **khớp 3 mm**. Bản đầu (2009) ABS lắp sẵn; từ 2013 là PS. Bản Renewal đổi đường kính polycap từ 3,2 mm về 3 mm; bản đầu hay rụng chi tiết | [Wikipedia](https://ja.wikipedia.org/wiki/フレームアームズ) |
| Kotobukiya Hexa Gear (1/24) | Khớp 3 mm dùng chung với Frame Arms và Megami Device | [GAME Watch](https://game.watch.impress.co.jp/docs/news/1233140.html) |
| Kaiyodo Revoltech | Revolver Joint có cóc bên trong, chống xệ do mòn. Bi 5, 6, 8, 10 mm (bản 4 mm không có nấc) | [Wikipedia](https://ja.wikipedia.org/wiki/リボルテック) |
| Kaiyodo (mẫu hữu ích) | [JP3136840U](https://patents.google.com/patent/JP3136840U/ja), **hết hạn 2017**: khớp nấc hai trục vuông góc, 16 rãnh cách 22,5°, bốn vấu đàn hồi. Liên hệ với Revoltech là *suy luận* | |
| Bandai Metal Build | Khung kẽm đúc lộ qua khe giáp; gập chân kéo giáp ống chân và gối cùng chuyển động | [GAME Watch](https://game.watch.impress.co.jp/docs/series/tamashii/1137102.html) |
| Bandai 30MM | Lỗ 3 mm khắp thân, chi tiết tháo được sau khi lắp | chỉ đoạn trích tìm kiếm; "C-joint" chưa kiểm chứng |
| Moderoid, Riobot, Robot Spirits, Volks, figma/PLAMAX | Không tìm thấy nội dung cơ khí | |

### 2.3 Hãng Trung Quốc

Ba tầng kiến trúc, theo cách IN ERA+ tự phân loại `[shop]`:

| Tầng | Mô tả | Ví dụ |
|---|---|---|
| Khung hợp kim lắp sẵn | Khung kẽm đúc, giáp nhựa cài lên, không cần keo | Motor Nuclear dòng Star General, CangDao Tiger Hunt, IN ERA+ Ruling/Aurora (PMD), EDDAS Salamander |
| Khung nhựa tự lắp + khớp chịu lực lắp sẵn | Khung ABS đầy đủ; hông, vai, gối, cổ chân lắp sẵn ở nhà máy (hợp kim hoặc POM, nguồn ghi không thống nhất) | IN ERA+ Fenrir/Lizard (RMD), SNAA Round Table Knights, Einta Sky Defender |
| Không khung | Giáp là kết cấu | IN ERA+ Trailblazer (UMD) |

**Theo hãng**

| Hãng | Điểm kỹ thuật | Lỗi người chơi báo |
|---|---|---|
| **Motor Nuclear (摩动核)**, Đông Hoản | Khung kẽm lắp sẵn một phần; ABS + POM + kẽm; khoảng 95 % chi tiết không cần sơn; JiHu-II quảng cáo "hơn 30 điểm giáp bung" có liên động và khe chờ LED `[shop]`. Không nguồn nào mô tả cơ cấu liên động | Khung hợp kim **quá chặt** (phải dùng kìm); chốt quá chặt, gãy khi lắp; gai giáp chặn tầm khớp và gãy |
| **Moshow (模寿)**, dòng Progenitor Effect | Mô hình hoàn thiện, không phải kit. Khung hợp kim nặng (khoảng 30 cm, hơn 1.500 g). Nhiều cơ cấu: kéo một chi tiết dưới váy làm **cả váy sau mở liên động**; công tắc ẩn nhả giáp ngực; gập chân thì giáp đùi trượt ra ("giáp kiểu ống tay"); đùi hai lớp, nâng chân thì lớp ngoài trượt tách | Khớp cố ý chặt để gánh trọng lượng nên tạo dáng mệt; phải có sách mới tìm ra công tắc; bản rẻ bỏ bớt liên động |
| **CangDao (藏道)** | CD-01: hông trượt, vai kéo ra và **giáp vai tự nâng ở 90°**, khuỷu 120°, gối 180°; ở gối 180° giáp đùi trượt mở lộ khung. Giáp ngực giữ bằng **nam châm**. Hợp kim dồn ở chân và hông để hạ trọng tâm | Sơn mỏng, xước ở chỗ gập; cằm và ba lô cản đầu và eo |
| **IN ERA+ / Infinite Dimension / SNAA (Supernova)** | Infinite Dimension là xưởng thiết kế (gốc resin garage kit); SNAA làm kỹ thuật và sản xuất; IN ERA+ là dòng chung `[shop]`. Ruling: giáp đùi tách theo chuyển động chân. **SNAA Bedivere (1/144):** giáp vai nằm trên **ống lồng riêng, độc lập với tay**; ở gối, tấm bắp chân sau thụt vào trong khi **miếng lấp trượt vào khe gối** | Khớp rất chặt; **sơn trên chi tiết kim loại làm khớp kẹt** (Genesis); sơn dày làm lỗ chốt lỏng, giáp rơi (Aurora); chốt tròn nhỏ gánh pháo nặng bị nứt (Ruling); giáp ngoài khoá mất tầm tay và gối mà khung trần có (Lancelot) |
| **Hemoxian (和模线)** | ABS kết cấu, POM khớp, **TPE mềm** phủ quanh khớp chi (biến dạng như cơ) `[shop]` | chưa thấy |
| **Earnestcore Craft (核诚治造)** | Chuẩn **lỗ 4 mm / chốt 4 mm** dùng chung. Kishin Colada: năm vật liệu (PS, ABS, PC, PA, POM); bốn cách bắt (vít, chốt bẻ, nam châm ba cỡ, cài); **đồ gá nhựa đỏ giữ pha** cho cơ cấu bánh răng khi lắp; 11 mô-đun LED lắp sẵn, bật bằng cơ khí `[shop]` | Chốt hông chặt, nhựa mềm, chi tiết mỏng |
| **Mechanicore** | Kit 30–50 cm, 1.500 đến hơn 2.000 chi tiết, có chi tiết hợp kim và bó dây LED | Khe hở 2–3 mm, phải cắt chốt và dán keo ("Glue City") |
| **Daban, Dragon Momoko** | Sao chép kit Bandai trái phép; bị khám xét 2017–2018, người điều hành bị kết án `[shop]` | **Không dùng làm tham chiếu chi tiết:** chép chúng là chép Bandai |

Nguồn chính: [Motor Nuclear](https://lascalemodel.com/blogs/gunpla-mecha-news/motor-nuclear-model-kits-the-brand-the-story-and-every-product-line-worth-knowing) `[shop]`, [CangDao CD-01](https://www.163.com/dy/article/G2GMNF6O0526GPAG.html), [Moshow Scourge of God](https://www.toy-people.com/?p=116153), [IN ERA+ quan hệ thương hiệu](https://lascalemodel.com/blogs/gunpla-mecha-news/infinite-dimension-infinite-nova-in-era-same-brand-heres-how-it-all-connects) `[shop]`, [Fenrir](https://lascalemodel.com/blogs/gunpla-mecha-news/whats-actually-inside-the-in-era-fenrir-an-unboxing-review) `[shop]`, [SNAA Bedivere](https://lascalemodel.com/blogs/gunpla-mecha-news/whats-inside-the-snaa-sc-012-rampage-lion-bedivere) `[shop]`, [Earnestcore Kishin Colada](https://lascalemodel.com/blogs/gunpla-mecha-news/whats-actually-inside-earnestcore-crafts-kishin-colada) `[shop]`, [so sánh độ khít smzdm](https://post.smzdm.com/p/a5rkz5d3/). Trang toy-people chặn đọc trực tiếp (403): nội dung lấy từ đoạn trích của công cụ tìm kiếm, độ tin cậy thấp hơn.

**Quy trình thiết kế (Motor Nuclear tự công bố):** tạo IP → thiết kế 2D → dựng 3D → kỹ thuật kết cấu → làm khuôn → sản xuất. Thử khuôn T1 đến T5 trong hơn 100 ngày; từ ý tưởng tới bán hơn 500 ngày ([Sohu](https://www.sohu.com/a/917143927_121168336)). Con số "0,01 mm" trên báo chí là lời quảng cáo, không phải dung sai lắp ghép kiểm chứng được.

**Không xác nhận được:** khớp cóc ở hông, gối, vai trên bất kỳ kit nhựa Trung Quốc nào (chỉ thấy ở đồ chơi JoyToy, Cang-Toys và một chân đế). Không có gì dùng được về Core Play, Rodams, Hobby Mio.

### 2.4 Bandai so với hãng Trung Quốc

| Mặt | Bandai | Hãng Trung Quốc |
|---|---|---|
| Vật liệu khung | PS/KPS, một phần ABS; polycap PE đang giảm dần | Kẽm đúc lắp sẵn (cao cấp); ABS + khớp POM (tầm trung) |
| Giữ khớp | Ma sát nhựa, lắp ghép chi tiết | Ma sát kim loại, khớp cầu kim loại, POM; chỉnh chặt; thêm vít, nam châm |
| Độ khít | Ổn định; không công bố dung sai | Chặt hơn và kém đều; đôi khi phải giũa, dùng kìm hoặc keo; độ dày sơn làm đổi lắp ghép |
| Mật độ cơ cấu | Cao ở MG Ver.Ka, RG, PG | Giáp đùi trượt, váy liên động, giáp nhả bằng công tắc, cửa mở, khe LED là điểm bán hàng phổ biến |
| Giá | MG khoảng ¥8.000 | 148–399 RMB phần lớn kit; Moshow hoàn thiện khoảng $320 |

## 3. Cơ cấu giáp trượt và giáp liên động theo vùng cơ thể

Cột "áp cho robot servo in 3D" là *suy luận* của phiên nghiên cứu.

### 3.1 Gối

| Kiểu | Kit / bằng sáng chế | Nguồn mô tả | Áp cho robot servo in 3D *(suy luận)* |
|---|---|---|---|
| **Nắp gối có rãnh, bị khối khớp đẩy** | [JP5025033B1](https://patents.google.com/patent/JP5025033B1/ja) (Bandai, nộp 2011, Google ghi hết hiệu lực 2018) | Đùi và ống chân nối bằng khối trung gian hình lưỡi liềm (khớp kép). Nắp hình cung có rãnh dài cưỡi trên trục đùi, cạnh bên chạy trong rãnh đùi nên **chỉ trượt dọc đùi**. Duỗi thẳng: vấu chặn trên khối trung gian tì vào nắp, nắp không lắc. Gập: vấu rời ra, trụ dưới của khối đẩy mép dưới nắp lên theo rãnh. Góc đùi – khối tới khoảng 90°, rồi ống chân gập tiếp quanh trục dưới. Nắp sau trên ống chân chạy trong rãnh nghiêng, hồi bằng lò xo xoắn | Ứng viên số một. Một chi tiết chuyển động, không thanh nối, tự khoá khi duỗi. Cần khớp gối kép hoặc một cam trên ống chân đóng vai khối trung gian |
| Chỉ một miếng gối trượt | MG Sazabi Ver.Ka ([dalong](https://www.dalong.net/reviews/mg/m175/m175_p_e.htm)) | Gập gối chỉ làm miếng đen ở gối trượt lên; giáp chân không trượt | Rẻ nhất, hợp làm mẫu thử đầu tiên |
| Gối tách đôi + giáp đùi trượt | MG Gundam Mk-II 2.0 ([dalong](https://www.dalong.net/reviews/mg/m86/m86_p_e.htm)); MG RX-78-2 Ver.3.0 ([dalong](https://www.dalong.net/reviews/mg/m172/m172_p_e.htm)) | Mk-II: gối tách-gập lấy từ PG, thêm giáp đùi trượt. Ver.3.0: giáp đùi trượt kéo theo một miếng xám phía trước; **người đánh giá cho rằng khớp kém chắc hơn bản 2.0 vì nhiều chi tiết và cơ cấu** | Một con trượt kéo theo tấm phụ qua rãnh. Tính trước độ rơ cộng dồn; giữ đường truyền lực trong khung |
| "Ngón" khung đẩy và mang tấm giáp | [CN112675554A](https://patents.google.com/patent/CN112675554A/en) (Bandai, ưu tiên 2019, còn hiệu lực) | Khối gối có hai phần kéo dài. Một phần tì vào mặt trong tấm đùi sau-dưới: duỗi thì đẩy tấm phẳng, gập thì rút đi và bắp chân đẩy tấm vào trong. Phần kia mang tấm đùi trước-dưới, nâng nó lên trên tấm trước-trên khi gập | Rất hợp in 3D: không thêm chi tiết, chỉ thêm hình dạng cho khung. **Bằng còn hiệu lực** |
| Miếng lấp khe gối | [CN111790164A](https://patents.google.com/patent/CN111790164A/en) (Bandai, còn hiệu lực); SNAA Bedivere `[shop]` | Trục gối đặt lùi sau đường tâm chân để gập sâu; chi tiết trong gối có vấu chạy trong rãnh dẫn ở bắp chân, lấp khe hở mở ra ở gối | Che được servo lộ ở khe gối khi gập |
| Tay quay – con trượt kéo nắp vào ống chân | [JP4641326B2](https://patents.google.com/patent/JP4641326B2/ja) (**Konami**, nộp 2009, còn hiệu lực tới 2029) | Tay quay nối khối trung gian với tấm ngoài; con trượt trên tấm chạy trong rãnh ống chân; nắp đi từ "đậy miệng ống chân" tới "thụt một phần vào trong" | Nhiều chi tiết hơn và **còn bảo hộ**. Chỉ tham khảo |
| Chuyển động hai giai đoạn | [JP7479556B1](https://patents.google.com/patent/JP7479556B1/ja) (Bandai, nộp 2023, còn hiệu lực) | Đùi quay tới giới hạn; ép tiếp thì chi tiết ống chân trượt lên theo rãnh, thanh nối xoay từ ngang sang dọc, gập ống phụt sau gối vào và mở thêm tầm | Ý "giáp chỉ động khi tầm chính đã hết" đáng học; cơ cấu cụ thể còn bảo hộ |
| Giáp bắp chân sau mở hoặc thụt | RG Nu ([dalong](https://www.dalong.net/reviews/rg/rg32/rg32_p_e.htm)); RG RX-78-2 Ver.2.0 ([dalong](https://www.dalong.net/reviews/rg/rg40/rg40_p_e.htm)); MG Barbatos ([dalong](https://www.dalong.net/reviews/mg/m212/m212_p_e.htm)) | RG Nu: gối gập hai nấc, ống phụt bắp chân thụt đồng bộ. RG 2.0: "gập và trượt bốn nấc", giáp bắp chân sau mở. Barbatos: giáp gối sau hạ xuống | Tấm bản lề thụ động do đùi đẩy, hồi bằng lò xo; không cần thanh nối |
| Xi lanh giả đi theo | MG Gundam 2.0, MG Nu Ver.Ka, MG Barbatos | Nu Ver.Ka: xi lanh **bật ra nếu gập quá** | Cho hành trình cần dài hơn tầm servo |

### 3.2 Vai

| Kiểu | Kit / bằng sáng chế | Nguồn mô tả | Áp cho robot servo in 3D *(suy luận)* |
|---|---|---|---|
| Kéo ra rồi xoay về trước | MG Sazabi Ver.Ka, RG Nu (khoảng 90°), RG Hi-Nu, RG RX-78-2 2.0, PG Unleashed | Vai được kéo ra ngoài rồi xoay về trước. RG 2.0: giáp nâng nhẹ để có tầm. PGU: giáp mở lên trên | Bước kéo ra là **thao tác bằng tay**. Thay bằng độ lệch ra ngoài cố định, hoặc con trượt thụ động có nấc |
| Vai kéo ra bốn khớp nối tiếp | [JP6059786B1](https://patents.google.com/patent/JP6059786B1/ja) (Bandai, nộp 2015, còn hiệu lực tới khoảng 2035) | Cầu – bản lề – cầu – bản lề. Khớp cầu đầu đặt lệch về trước và xuống dưới miệng vai để dài bán kính xoay. Một **vòng che mềm** ở miệng vai bị kéo ra, đẩy vào theo khớp nên khe luôn được che | Ý vòng che khe đi theo khớp đáng học; cơ cấu còn bảo hộ |
| Giáp ngoài và nắp trong cùng chuyển động | MG RX-78-2 Ver.3.0 | Giáp vai ngoài và nắp trong đi cùng nhau khi nâng tay; **giáp "lỏng lẻo"** | Treo giáp lên khung bằng bản lề riêng, thêm nấc giữ |
| Giáp vai trên ống lồng riêng | SNAA Bedivere `[shop]` | Giáp vai độc lập với tay | Giáp vai gắn vào thân/khung vai, tay quay tự do bên trong |
| Giáp treo nổi | [WO2014054340A1](https://patents.google.com/patent/WO2014054340A1/ja) (Bandai, ưu tiên 2012; bản JP `?`) | Giáp treo trên khớp cầu, buộc vào chi bằng thanh ngắn hai đầu cầu; đi theo chi có trễ và có độ rơ. Phương án 3 áp cho giáp bắp tay treo từ vai | Gần nhất với "giáp vai liên động". Vị trí giáp không xác định chặt theo góc |
| Giáp vai tự nâng ở 90° | CangDao CD-01 | Nguồn chỉ nói kết quả, không nói cơ cấu | Nhiều khả năng là tay đẩy bằng tiếp xúc |
| Trục vai đặt lùi sau thân | MG Nu Ver.Ka | Vai tự xoè ra ngoài; giáp trượt ra êm | Lùi trục ra sau mua được tầm vươn trước mà không cần kéo ra |
| Lỗi | PG Unicorn | Vai quá yếu, không giữ nổi vũ khí giơ lên (chỗ bị cơ cấu biến hình chiếm) | Ở cỡ lớn, khớp ma sát thua mô-men; cần khoá hoặc dẫn động |

**Không tìm thấy** bằng sáng chế nào mô tả giáp vai nâng lên liên động với tay bằng cơ cấu.

### 3.3 Khuỷu và cẳng tay

| Kiểu | Kit / bằng | Nguồn mô tả |
|---|---|---|
| Giáp tay trượt vào khi gập | MG Mk-II 2.0 | Gập khuỷu làm một phần giáp tay trượt vào trong |
| Khuỷu kép, vỏ trượt trên khung | [JP7614285B1](https://patents.google.com/patent/JP7614285B1/ja) (Bandai, nộp 2023, còn hiệu lực) | Hai vỏ ngoài trượt dọc khung qua vấu trong rãnh, tách ra để mở khe |
| Hai tấm đi cặp | MG Nu Ver.Ka | Kéo tấm cẳng tay trong-dưới thì tấm đối diện chuyển động theo; xi lanh ẩn duỗi khi gập khuỷu |
| Con trượt bị kẹt | MG RX-78-2 Ver.3.0 | Trượt cẳng tay cứng, hành trình ngắn |

### 3.4 Thân và eo

| Kiểu | Kit / bằng | Nguồn mô tả |
|---|---|---|
| Bị đẩy mở bằng tiếp xúc | RG Zeong | Ống phụt ngực bị thân nghiêng đẩy mở; người đánh giá ghi "không phải cơ cấu liên động thật" |
| Eo hai nấc, kéo ra một bậc | RG Nu, RG Hi-Nu | Eo gập trước-sau gần 120° (theo người đánh giá); phần dưới sau kéo ra một bậc; **chỗ gập trông rỗng** |
| Eo hình bình hành | [JP7474897B1](https://patents.google.com/patent/JP7474897B1/ja) (Bandai, 2023) | Eo là bốn khâu hình bình hành, xô lệch để nghiêng thân; trục hông trượt dọc trong rãnh |
| Thân bốn khâu, vỏ nổi | [JP7369111B2](https://patents.google.com/patent/JP7369111B2/ja) (Bandai, 2019) | Lõi thân là bốn khâu đầu cầu; vỏ trên và dưới dạng ống **nổi lỏng** trong hốc ngực và eo, tự định vị bằng tiếp xúc |
| Lỗi | PG Unleashed RX-78-2 | Trượt eo cứng hơn chốt nối thân trên-dưới, nên nhấc ngực là kéo tuột eo |

### 3.5 Hông và giáp váy

| Kiểu | Kit / bằng | Nguồn mô tả | Áp cho robot servo *(suy luận)* |
|---|---|---|---|
| Váy trước trên hai tay đòn hai đầu cầu | [JP7069288B1](https://patents.google.com/patent/JP7069288B1/ja) (Bandai, nộp 2020, còn hiệu lực) | Hai tay đòn gần song song, mỗi tay có ổ cầu ở đầu thân và đầu giáp. Giáp lật và xoay tránh khi đùi nâng | Đùi đẩy váy, váy tự tìm chỗ. Còn bảo hộ |
| Váy giữ bằng chốt bị nhốt | [JP7642914B1](https://patents.google.com/patent/JP7642914B1/ja) (2024); [JP6810781B1](https://patents.google.com/patent/JP6810781B1/ja) (2019), đều còn hiệu lực | Chốt váy trượt vào rãnh, xoay xuống, rồi bị chi tiết khác chặn lại; không dùng khớp cầu dễ bật | Nguyên tắc chung "trượt vào – xoay – nhốt" tốt hơn chốt ma sát |
| Giá váy xoè ngang | RG Sazabi, RG Hi-Nu | Tấm mang váy trước và bên xoè sang ngang; gối Hi-Nu gần chạm ngực | Gắn váy trên giá bản lề để đùi đẩy ra |
| Hông trượt xuống có khoá | RG Nu, RG Hi-Nu, RG Sazabi, PGU Nu, MG Barbatos | Mỗi trục hông trượt xuống độc lập và khoá bằng chốt | Thao tác tay. Trên robot servo: cố định trục ở vị trí "xuống" nếu váy cho phép |
| Váy liên động | MG Sazabi Ver.Ka (kéo đáy váy sau mở bốn tấm), MG Gundam 2.0, PGU RX-78-2 | Người đánh giá cho rằng liên động váy ở 2.0 và PGU **không tăng tầm** | Chỉ đáng làm nếu để trưng bày |
| Lỗi | MG Sazabi Ver.Ka, MG Nu Ver.Ka, MG 3.0 | Váy trước chặn hoặc **bật ra** khi nâng chân; hông khớp cầu lỏng dần | Bản lề váy phải có chốt nhốt |

### 3.6 Cổ chân, cổ và đầu

| Kiểu | Kit / bằng | Nguồn mô tả |
|---|---|---|
| Giáp cổ chân gắn vào che cổ chân, không gắn vào đế | MG Gundam 2.0 | Tăng độ linh hoạt; nắp cài chốt nhỏ vẫn rơi |
| Che bàn chân trên khớp cầu, mép sau làm chặn | [CN111790164A](https://patents.google.com/patent/CN111790164A/en) | Trục cổ chân nằm ở gót; trục nối trượt trong rãnh cong; che bàn chân gắn cầu, mép sau tì vào ống chân làm cữ |
| Bàn chân ba đoạn | MG RX-78-2 Ver.3.0 | **Khó đứng** |
| Đầu cố định, dẫn động mắt | Zeonic Technics Zaku | Đầu không động; một servo quay mắt đơn |
| Cổ – mắt liên động | RG Zeong | Xoay cổ thì mắt đơn tự quay cùng chiều |

## 4. Khớp nối: kiểu, cách giữ, số liệu

### 4.1 Kiểu khớp gặp trong các nguồn

| Kiểu | Ở đâu | Điểm cần nhớ |
|---|---|---|
| Polycap PE trong vỏ PS/ABS | HG, MG đời đầu | Ma sát thấp, lỏng dần |
| Khớp ma sát nhựa-nhựa (ABS, KPS) | MG, RG đời mới | Giữ tốt lúc đầu; KPS đuối khi kit lớn *(đoạn trích tìm kiếm, chưa mở trang)* |
| Khớp ép lồng lắp sẵn, có nấc | RG Advanced MS Joint; JP7462493B2 | Vấu ABS nhảy rãnh chữ V trên ổ PP |
| Khớp nấc / cóc | Revoltech; PG 00 (ly hợp nút bấm); PG Unicorn (nấc giữ khung bung) | Cần khi mô-men lớn |
| Khớp kép (hai trục song song + khối trung gian) | Gối, khuỷu MG/RG/PG | Nền của hầu hết giáp liên động ở gối |
| Trục có bậc, đầu cầu, kéo ra rồi nghiêng | [JP5148003B1](https://patents.google.com/patent/JP5148003B1/ja) (còn hiệu lực tới 2032) | |
| Khớp kim loại / POM | Hãng Trung Quốc, Metal Build | Chặt, bền; sơn phủ làm kẹt |
| Chốt T / chốt bẻ / nam châm / vít | RG Sazabi (chốt T giữ đùi), Earnestcore | Giữ chi tiết nặng không tuột |

Cách vỏ ngoài khoá khớp khung: [JP6285394B2](https://patents.google.com/patent/JP6285394B2/ja) (Bandai, nộp 2015, Google ghi hết hiệu lực 2026-02): vỏ kẹp lấy chi tiết ngoài, lẫy của vỏ rơi vào khấc cạnh vấu trên trục, khoá trục không tuột ra. Tức là **lắp giáp xong thì khớp mới bị khoá**.

### 4.2 Số liệu lắp ghép cho bản in

| Tham số | Giá trị | Quy trình / vật liệu | Nguồn | Tin cậy |
|---|---|---|---|---|
| Khe hở bán kính, giữ tư thế | 0,05 mm | MSLA phổ thông (Elegoo Mars 4 Ultra, resin dai) | [note.com tibimeka](https://note.com/tibimeka_ws777/n/nb791e6e386e7) | Trung bình (một người, khớp Formlabs) |
| Khe hở bán kính, quay được / lỏng | 0,06 mm / 0,07 mm | như trên | như trên | Trung bình |
| Bản lề có chốt kim loại | trục tối thiểu Ø2,3 quanh chốt đồng 0,8 mm; ổ trong 2,42, ngoài tối thiểu 4 mm | như trên | như trên | Trung bình |
| Lỗ cho chốt đồng 0,8 mm | 0,9 mm | như trên | như trên | Trung bình |
| Khớp cầu resin | Nứt khi lắp, lỏng theo thời gian; bi tối thiểu Ø4,0–4,5 mm. Tác giả khuyên mua khớp POM | như trên | như trên | Trung bình |
| Lắp lỏng trục/lỗ | ≥ 0,05 mm | SLA Formlabs Tough | [sách trắng Formlabs](https://wiki.bitraf.no/w/images/1/1b/Formlabs-white-paper_Engineering-Fit.pdf) | Cao (không ghi rõ bán kính hay đường kính) |
| Bi/ổ giữ tư thế | dung sai 0,0–0,2 mm; trên 0,3 thì lỏng | SLA Formlabs Durable | như trên | Cao |
| Bi/ổ resin cứng | **không lắp được bằng tay** | SLA Tough | như trên | Cao |
| Ma sát tĩnh / động | Durable–Durable 0,32 / 0,14; Tough–Tough 0,77 / 0,2 (giật cục) | SLA, lớp 100 µm, khô | như trên | Cao |
| Thớ lớp vuông góc hướng trượt | ma sát tĩnh giảm 43 % | SLA Durable | như trên | Cao |
| Khe hở chung SLA | chi tiết động 0,5; lắp ráp 0,2; khít 0,1 mm | SLA | [Hubs](https://www.hubs.com/knowledge-base/how-design-parts-sla-3d-printing/) | Trung bình (số an toàn "không dính nhau") |
| Thành tối thiểu SLA | có đỡ 0,4; không đỡ 0,6 mm | SLA | như trên | Trung bình |
| Khe hở mỗi bên FDM | tự do 0,20–0,30; ép 0,05–0,10 mm | FDM PLA | [42prints](https://www.42prints.com/blog/friction-fit-tolerance-stack) | Trung bình |
| Cộng dồn FDM | khoảng ±0,05 mm mỗi chi tiết; khoảng 1° rơ mỗi khớp | FDM | như trên | Trung bình |
| Biến dạng lẫy cài | ε = 1,5·t·Y / L² | mọi quy trình | [Fictiv](https://www.fictiv.com/articles/how-to-design-snap-fit-components) | Cao |
| Bo chân lẫy | ≥ 0,5 × bề dày chân | mọi quy trình | Hubs, Fictiv | Cao |
| Lẫy in dọc trục Z | giảm nửa biến dạng cho phép | FDM, SLA | Hubs, Fictiv | Cao |
| Lắp lặp nhiều lần | dùng 60 % biến dạng cho phép một lần | nhựa ép | [Bayer](https://fab.cba.mit.edu/classes/S62.12/people/vernelle.noel/Plastic_Snap_fit_design.pdf) | Cao (nhựa ép; coi là trần cho bản in) |
| Trục in làm trục quay | trục in 2,9 trong lỗ 3 mm bị vướng bậc lớp; ống đồng 2–3 mm chạy êm | FDM | [figrobokoubou](https://figrobokoubou.com/blog-entry-91.html) | Trung bình |
| Ren cấy vào resin | ép nguội + epoxy; ép nóng dễ nứt | SLA | [JLC3DP](https://jlc3dp.com/blog/threaded-inserts-3d-printing) | Trung bình (không có số cho M1,4–M2) |

Hai chỗ các nguồn lệch nhau: Formlabs và người chơi MSLA cho lắp ghép làm việc ở 0,02–0,07 mm, còn Hubs cho 0,1–0,5 mm (số của Hubs là mức chung "không dính", số nhỏ là lắp ghép đã tinh chỉnh trên máy đã cân). Số của người chơi là theo bán kính; Formlabs không nói rõ.

### 4.3 Vật liệu và quy trình cho khớp in resin

- Lắp có độ dôi cần resin giãn dài cao. Resin cứng cho hiện tượng giật cục và khớp cầu không lắp được (Formlabs).
- Cho chuyển động bền lâu, Formlabs khuyên **nhúng bạc Delrin (POM) mua sẵn** vào chi tiết in.
- Bôi trơn: dầu khoáng hoặc mỡ gốc silicone (Formlabs).
- Trục kim loại: thanh đồng 0,8 mm cho bản lề nhỏ; ống đồng 2–3 mm làm trục.
- Siết lại khớp lỏng: keo loãng hoặc sơn móng tay trong lên chốt (bài về FDM của Flashforge).

## 5. Công thức cơ cấu để giáp chuyển động theo góc khớp

Toàn bộ mục này là **suy diễn của phiên nghiên cứu, chưa kiểm chứng**, trừ lời giải vị trí bốn khâu (§5.3) lấy từ [giáo trình Williams, Ohio University](https://people.ohio.edu/williams/html/PDF/NotesBook3011.pdf). Quy ước: trục khớp tại O, khâu A (ví dụ đùi) cố định dọc +x, khâu B (ví dụ ống chân) quay góc gập θ.

### 5.1 Chốt trong rãnh, tấm trượt trên ray

- Tấm giáp chạy trên ray thẳng gắn với A. Chốt trên B ở bán kính r, pha φ₀, ăn vào rãnh trên tấm.
- Rãnh thẳng vuông góc ray: `s(θ) = r·cos(φ₀+θ)`.
- Muốn quy luật trượt bất kỳ `s(θ)`: đường tâm rãnh trong hệ toạ độ của tấm là `g(θ) = ( r·cos(φ₀+θ) − s(θ), r·sin(φ₀+θ) )`.
- **Đoạn dừng** ("không động tới 45°, rồi mới trượt"): cho rãnh là cung bán kính r quanh O trên đoạn đó.
- Góc áp lực: `tan α = |r·sin(φ₀+θ) + s′(θ)| / |r·cos(φ₀+θ)|`; giữ α nhỏ (khoảng 30° là quy tắc cam thường dùng, chưa dẫn nguồn).
- Hỏng: kẹt khi φ₀+θ gần ±90°; chốt resin bị cắt (dùng chốt kim loại 0,8–1 mm); bậc lớp trong rãnh vướng chốt (xoay thớ lớp vuông góc hướng trượt).

### 5.2 Cam đẩy bằng tiếp xúc (kiểu JP5025033B1)

- Một vấu trên B đẩy mép tấm trượt; không có rãnh kín. Hồi về bằng trọng lực, lò xo, hoặc bằng chính vấu chặn khi duỗi.
- Ưu: không kẹt nếu bị cản, không thêm tải servo ở cuối hành trình. Nhược: cần lực hồi; tấm có thể lắc ở giữa hành trình.

### 5.3 Bốn khâu (tấm lật theo góc khớp)

- Giá r₁ = O→P trên A, khâu vào r₂ = O→R trên B, thanh truyền r₃, khâu ra r₄ = P→Q (tấm lật).
- Lời giải *(có nguồn)*: `E = 2·r₄·(r₁·cos θ₁ − r₂·cos θ₂)`, `F = 2·r₄·(r₁·sin θ₁ − r₂·sin θ₂)`, `G = r₁² + r₂² − r₃² + r₄² − 2·r₁·r₂·cos(θ₁ − θ₂)`, `t = (−F ± √(E² + F² − G²)) / (G − E)`, `θ₄ = 2·atan(t)`.
- Góc truyền µ = |θ₄ − θ₃|, tốt nhất 90°. Điều kiện Grashof: L + S < P + Q.
- **Kiểm bằng mã:** quét θ trên toàn tầm servo, khẳng định biệt thức E² + F² − G² luôn dương và µ nằm trong khoảng 40–140°. Điểm chết nằm trong tầm servo sẽ làm kẹt servo hoặc gãy thanh.

### 5.4 Hình bình hành (tấm tịnh tiến, không nghiêng)

- Bốn khâu có r₁ = r₃ và r₂ = r₄. Tấm gắn trên thanh truyền, giữ hướng và đi theo cung.
- Hợp cho tấm váy hoặc tấm vai nâng lên mà không lật. Có thể lật sang phản bình hành khi các khâu thẳng hàng: cần cữ chặn trước đó.

### 5.5 Bánh chè nửa góc

- Hai thanh bằng nhau dài b, một đầu ghim trên A và B (cùng bán kính a), đầu kia chung chốt C; C chạy trong rãnh hướng tâm của bánh chè quay quanh O. Theo tính đối xứng, bánh chè luôn ở θ/2.
- Cần b > a·sin(γ_max/2) có dư. Năm chốt trong không gian nhỏ.
- **Lưu ý:** không nguồn nào nói Bandai dùng bánh chè nửa góc; các bài đánh giá mô tả chuyển động **theo giai đoạn**.

### 5.6 Bản lề kép có bánh răng

- Khối giữa mang hai trục song song; hai cung răng ăn khớp. Bán kính bằng nhau thì mỗi trục quay θ/2.
- Hệ quả cho servo *(suy luận)*: servo đặt trên một trục quay α trong khi khớp quay 2α, nên **mô-men servo gấp đôi mô-men tải**. Không có bánh răng thì trục thứ hai là bậc tự do không điều khiển.

### 5.7 Xếp lớp và va chạm mép

- Cung lộ ra ở mặt ngoài chỗ gập: R·θ (rad). Ví dụ R = 12 mm, θ = 120° thì lộ 25 mm.
- Hai mép vỏ vuông cách nhau khe g ở bán kính R chạm nhau khi `θ = 2·atan(g / 2R)`. Muốn gập 90° với mép cố định thì g = 2R. Vì thế cần vát mép, tấm thụt (§5.1, §5.2), hoặc cắt mép theo cung quanh trục khớp.

### 5.8 Nam châm và giáp nổi

- Tấm ngồi trên cặp nam châm có côn định vị, bị đẩy lệch bằng tiếp xúc. Không tốn chỗ cho cơ cấu, chịu được va chạm; vị trí không theo góc khớp, thêm khối lượng ở đầu chi.
- Hốc nam châm (chỉ có số FDM, đoạn trích): Ø + 0,2–0,3 mm.

## 6. Robot servo có giáp: bài học tìm được

| Sản phẩm | Dữ kiện có nguồn |
|---|---|
| **Bandai Zeonic Technics Zaku II** (cùng Kondo Kagaku) | Khoảng 30 cm, 1,1 kg, **17 servo** (5 mỗi chân, 3 mỗi tay, 1 mắt), không servo khuỷu, đầu cố định. Khung kết cấu và "chi tiết hệ ngoại thất" là **hai nhóm chi tiết riêng**, bắt vít toàn bộ. Người lắp nhận xét: kích thước servo quyết định dáng thân (hợp Zaku mập, quá to cho Gundam mảnh); chi tiết hay mở như ba lô cần cách bắt tốt hơn nhiều con vít. Đi bộ bị lệch, phải cân từng servo. Giá 98.890 yên. ([Famitsu](https://www.famitsu.com/news/201911/30187589.html), [GAME Watch](https://game.watch.impress.co.jp/docs/kikaku/1224256.html), [dev.to](https://dev.to/hiromichinomata/learn-biped-robot-by-zaku-zeonic-technics-2k70)) |
| **MG Gundam Mk-II gắn servo** (người chơi) | 15 khớp, servo máy bay RC siêu nhỏ; khớp làm lại bằng ống nhựa vuông để giảm nặng; dây ra sau lưng về Arduino ở đế; thân servo vẫn lòi ra ở chân. Vấn đề chính: lực và tốc độ servo thấp, đi dây phức tạp. ([gumpla.jp](https://gumpla.jp/mg/25269312)) |
| **Robosen** | T9: 22 servo, khung hợp kim nhôm ([ASME](https://asme.org/topics-resources/content/a-robotic-transformation)). Megatron: 36 servo, nhiều servo phải thiết kế lại cho vừa tỉ lệ thân (blog hãng, quảng cáo). Có bằng mẫu hữu ích về liên động tấm lưng (CN219275851U) và tấm loa vai (CN219543182U): **chỉ biết tiêu đề**, chưa mở được |
| Robot nhiều chân của người chơi | Khung giữ servo và vỏ ngoài là hai chi tiết riêng; dây đi trong khe giữa vỏ và servo; trục ra được **đỡ ở phía đối diện** để khỏi lắc. ([nyabot](https://nyabot.hatenablog.com/entry/2020/06/03/160515)) |

**Không nguồn nào công bố:** khe hở giáp – servo, cách xếp lớp giáp quanh khớp servo, hay cách giáp Zeonic Technics ôm quanh servo. Model servo của Zaku không được nêu ở đâu.

## 7. Bằng sáng chế: bảng tra

Tình trạng theo Google Patents (ước tính). Thời hạn bằng Nhật: 20 năm từ ngày nộp.

| Số | Chủ | Nộp | Tình trạng (Google) | Cơ cấu, một dòng |
|---|---|---|---|---|
| [JP5025033B1](https://patents.google.com/patent/JP5025033B1/ja) | Bandai | 2011 | Hết hiệu lực 2018 (không đóng phí) | Nắp gối có rãnh, khối khớp kép đẩy lên đùi; vấu khoá khi duỗi |
| [JP6285394B2](https://patents.google.com/patent/JP6285394B2/ja) | Bandai | 2015 | Hết hiệu lực 2026-02 | Lẫy của vỏ ngoài khoá trục khớp khung |
| [US5989658A](https://patents.google.com/patent/US5989658A/en) | Bandai | 1997 | Hết hạn 2017 | Ép lần lượt theo nhiệt độ nóng chảy giảm dần quanh lõi khớp |
| [JP3136840U](https://patents.google.com/patent/JP3136840U/ja) | Kaiyodo | 2007 | Hết hạn 2017 | Khớp nấc 16 vị trí, hai trục vuông góc |
| [JP4456139B2](https://patents.google.com/patent/JP4456139B2/ja) | Bandai | 2007 | Còn tới 2027-07-31 | Đòn nêm xoè hai cánh mang khớp cầu hông |
| [JP4641326B2](https://patents.google.com/patent/JP4641326B2/ja) | Konami | 2009 | Còn tới 2029 | Tay quay – con trượt kéo nắp gối vào ống chân |
| [JP5148003B1](https://patents.google.com/patent/JP5148003B1/ja) | Bandai | 2012 | Còn tới 2032 | Trục bậc đầu cầu: kéo ra rồi nghiêng |
| [WO2014054340A1](https://patents.google.com/patent/WO2014054340A1/ja) | Bandai | 2012 | Bản WO đã dừng; bản JP `?` | Giáp treo trên cầu + thanh hai đầu cầu |
| [JP2016077363A](https://patents.google.com/patent/JP2016077363A/ja) | Bandai | 2014 | Còn | Khối vai trung gian hai đầu cầu, lệch về trước |
| [JP6059786B1](https://patents.google.com/patent/JP6059786B1/ja) | Bandai | 2015 | Còn tới khoảng 2035 | Vai kéo ra cầu-bản lề-cầu-bản lề; vòng che bị kéo theo |
| [CN111790164A](https://patents.google.com/patent/CN111790164A/en) | Bandai | 2019 | Còn | Hông hạ xuống hai thanh rãnh cung; miếng lấp khe gối; bàn chân dẫn rãnh |
| [CN112675554A](https://patents.google.com/patent/CN112675554A/en) | Bandai | 2019 | Còn | "Ngón" khung gối đẩy và mang tấm đùi sau, trước |
| [JP7462493B2](https://patents.google.com/patent/JP7462493B2/ja) | Bandai | 2019 | Còn | Trục và vấu ABS, ổ PP ép lồng; khớp nấc lắp sẵn trên vỉ |
| [JP7369111B2](https://patents.google.com/patent/JP7369111B2/ja) | Bandai | 2019 | Còn | Thân bốn khâu đầu cầu; vỏ nổi |
| [JP6810781B1](https://patents.google.com/patent/JP6810781B1/ja) | Bandai | 2019 | Còn | Khối trượt-rồi-xoay bị nhốt, gá giáp hai trục |
| [JP7069288B1](https://patents.google.com/patent/JP7069288B1/ja) | Bandai | 2020 | Còn | Váy trước trên hai tay đòn hai đầu cầu |
| [JP7098040B1](https://patents.google.com/patent/JP7098040B1/ja) | Bandai | 2021 | Còn | Trục đùi thứ hai; gối vòng lệch, khoảng 180° |
| [JP7168806B1](https://patents.google.com/patent/JP7168806B1/ja) | Bandai | 2022 | Còn | Một moay-ơ mang cầu eo, trục hông nghiêng, chốt váy |
| [CN116617676A](https://patents.google.com/patent/CN116617676A/en) | Bandai | 2022 | Còn | Xương đùi lồng ống có nấc; vỏ đùi xoay tự do |
| [JP7479556B1](https://patents.google.com/patent/JP7479556B1/ja) | Bandai | 2023 | Còn | Con trượt + thanh nối gập ống phụt sau gối khi hết tầm chính |
| [JP7614285B1](https://patents.google.com/patent/JP7614285B1/ja) | Bandai | 2023 | Còn | Khuỷu kép; vỏ trượt trên khung |
| [JP7474897B1](https://patents.google.com/patent/JP7474897B1/ja) | Bandai | 2023 | Còn | Eo hình bình hành |
| [JP7612065B1](https://patents.google.com/patent/JP7612065B1/ja) | Bandai | 2024 | Còn | Gối hai nấc + trục xoắn lệch 90° |
| [JP7642914B1](https://patents.google.com/patent/JP7642914B1/ja) | Bandai | 2024 | Còn | Chốt váy trượt vào rãnh, xoay, bị khớp eo nhốt |
| [JP7743661B1](https://patents.google.com/patent/JP7743661B1/ja) | Bandai | 2025 | Còn | Trục hông hai nửa cầu, chừa chỗ cho giáp đùi xoay riêng |

Bằng của hãng Trung Quốc: tìm theo chủ sở hữu 摩动核 ra 9 kết quả, phần lớn là thiết bị xưởng; 模寿 và 藏道 ra 0 (không biết tên pháp nhân). **Không mở được trang bằng nào** nên không có mô tả cơ cấu.

## 8. Gợi ý áp dụng cho VPII Tusker

Mục này là **đề xuất của phiên nghiên cứu**, chưa được Danny duyệt và chưa thử. Bối cảnh: bước kế tiếp của phiên builder là giáp liên động ở gối và vai (`mem:checkpoint/claude-main-2026-12-20`).

1. **Gối, thử trước:** nắp gối có rãnh trượt dọc đùi, bị một vấu trên ống chân đẩy lên, và bị chính vấu đó chặn khi duỗi (§3.1 dòng đầu, §5.2). Một chi tiết động, không thanh nối, hợp cách sinh hình bằng mã. Bằng gốc được Google ghi là đã hết hiệu lực, vẫn cần kiểm tra pháp lý trước khi bán.
2. **Gối, bổ sung:** thêm "ngón" vào khung để đẩy phẳng tấm đùi sau khi duỗi (§3.1). Không thêm chi tiết, nhưng bằng CN112675554A còn hiệu lực: cần ý kiến pháp lý nếu làm giống.
3. **Vai:** không sao chép bước kéo-ra bằng tay. Hai hướng đáng thử: giáp vai trên **bản lề riêng gắn vào khung vai**, để tay đẩy lên bằng tiếp xúc và hồi bằng lò xo hoặc nam châm; hoặc giáp vai trên ống lồng độc lập với tay (kiểu SNAA).
4. **Váy:** bản lề có chốt nhốt, để đùi đẩy ra. Bỏ qua liên động váy (người đánh giá cho là không tăng tầm).
5. **Kiểm bằng mã, thêm vào bộ kiểm hiện có:** tầm khớp **đo khi đã lắp giáp**; quét toàn tầm servo để kiểm góc áp lực và điểm chết của từng cơ cấu (§5.1, §5.3); va chạm mép theo công thức §5.7.
6. **Vật liệu:** trục khớp và chốt dẫn bằng kim loại (thanh đồng 0,8–1 mm, ống đồng 2–3 mm); tránh khớp cầu resin chịu tải; không sơn mặt lắp ghép.
7. **Dung sai khởi điểm cho resin:** khe hở bán kính 0,05–0,07 mm cho chỗ cần giữ hoặc quay; 0,1–0,2 mm cho ray trượt bản in đầu, rồi siết dần. Cần in mẫu thử trên đúng máy và resin của dự án, vì số này lấy từ máy và resin khác.
8. **Tránh:** chốt tròn nhỏ gánh chi tiết nặng; gai giáp nằm trong vùng quét của khớp; bàn chân nhiều đoạn (robot phải đứng); cơ cấu thêm tải lên servo ở cuối hành trình.

## 9. Chưa tìm thấy, chưa kiểm chứng

- Hình học bên trong của mọi cơ cấu liên động trên kit thật (vị trí chốt, dạng rãnh, tỉ lệ đòn).
- Bằng sáng chế về giáp vai nâng liên động với tay.
- Bằng sáng chế của Kotobukiya, Good Smile/Max Factory, Sentinel (chưa quét được theo tên chủ sở hữu; không phải bằng chứng là không có).
- Chuẩn chốt/lỗ 3 mm và 2 mm của Bandai; đường kính bi; bề dày thành.
- Tỉ lệ ôm và kích thước khe xẻ của ổ cầu; kích thước răng khớp cóc in; giới hạn biến dạng đáng tin của resin ABS-like; số liệu vít M1,4–M2 và ren cấy cỡ nhỏ trong resin; lực và cỡ nam châm.
- Khe hở giáp – servo và cách xếp lớp của Zeonic Technics, Robosen, Kondo KHR; ghi chú kỹ thuật về khe giáp của Gundam Yokohama.
- MGEX Unicorn, MGSD, MG Ex-S 1.5: không có nội dung cơ khí.
- Phỏng vấn nhà thiết kế Trung Quốc; công cụ CAD, mác thép khuôn, thông số đúc kẽm.
- Hình vẽ trong mọi bằng sáng chế: **chưa xem**, chỉ đọc phần chữ.
- Các bằng thấy trong danh mục trích dẫn nhưng chưa mở: JP6774540B1, JP7203005B2, JP5358728B1, JP7342201B1, JP6562894B2, JP7455052B2, WO2023017681A1, JP7510477, CN107261510A, CN102240454A, CN102240455B, CN115300915B, JP2017077429A, JP7175258B2.
- Việc các bằng Bandai có được nộp ở Việt Nam hay không.

## 10. Ghi chú đối chiếu tên hãng

- 核诚治造 là **Earnestcore Craft** (theo toy-people).
- **Hemoxian** là 和模线 (theo lascalemodel).
- Chưa xác nhận được "Mecha Core Industry" và "MECHANICORE" là một công ty.
