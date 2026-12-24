# Bàn thợ: cách dùng

Đây là bộ công cụ kiểm tra và xem các cụm robot in 3D. Yêu cầu ở [`SPEC.md`](SPEC.md), số đo thật và giới hạn ở [`RESULT.md`](RESULT.md). Mọi kết quả là ước tính trên máy tính, **chưa in thử**.

Mọi lệnh dưới đây gõ trong Git Bash, từ thư mục gốc của kho, sau khi gõ một lần:

```bash
source env/activate.sh
```

## Kiểm tra một cụm bằng lệnh

```bash
"$VIPLA_PY" "docs/R&D/workbench/wb.py" check "docs/R&D/lower-body/out"
"$VIPLA_PY" "docs/R&D/workbench/wb.py" check "docs/R&D/lower-body/out" --full
"$VIPLA_PY" "docs/R&D/workbench/wb.py" check "docs/R&D/workbench/demo/out" --json env/cache/workbench/bao-cao.json --jobs 4
"$VIPLA_PY" "docs/R&D/workbench/wb.py" least "docs/R&D/upper-body/arm/out" --joint shoulder_roll --against shoulder_pitch
```

- **Dòng đầu là kiểm tra nhanh**, dùng sau mỗi lần sửa một mảnh. **Thêm `--full` là kiểm tra đủ**, dùng trước khi coi cụm là xong: nhiều góc khớp hơn, có hai chân ở tư thế khác nhau, và tìm tư thế làm servo nặng nhất.
- `--json` ghi thêm báo cáo ra file. File này không được nằm trong thư mục cụm, vì lệnh chỉ đọc thư mục đó.
- `least` đo bảng `least_angle`: khớp `--joint` phải nâng ít nhất bao nhiêu độ ở mỗi góc của khớp `--against` thì không chạm gì. Dòng cuối là bảng để chép vào `kinematics.json`.
- `--jobs` là số tiến trình chạy cùng lúc, nhiều nhất 12. Máy đang bận việc khác thì giảm xuống.
- Kết quả được nhớ lại, nên lần sau chỉ tính phần có mảnh đổi hình. Thời gian đo thật nằm trong `RESULT.md`; máy bận thì chậm hơn nhiều.
- Hình và kết quả đã nhớ nằm trong `env/cache/workbench/`, tối đa 600 MB. Khi vượt mức này, lệnh `check` tự dọn sau khi in xong báo cáo. Nó xóa lần lượt, đủ chỗ thì dừng: hình của những mảnh mà không cụm nào đang mở, không bản dựng và bản lưu nào còn dùng; các kết quả đã nhớ, nếu chúng chiếm hơn 150 MB; bản dựng, bản nhập và bản xuất cũ nhất. **Bản lưu không bao giờ tự xóa.** Kết quả đã nhớ bị xóa thì lần kiểm tra sau lâu như lần đầu.

**Đọc báo cáo từ dưới lên:**

| Mục | Nghĩa |
|---|---|
| Dòng cuối `OK` hoặc `NOT OK` | `OK` chỉ có nghĩa là không thấy lỗi trong những gì đã thử. `OK, but …` nghĩa là có bước lắp vướng vào mảnh mà mục `against` của bước đó bỏ sót: xem `NOT TESTED` |
| `PROBLEMS` | Lỗi, phải sửa hoặc giải thích từng dòng |
| `NOT TESTED` | Những gì chưa thử. Luôn đọc mục này, kể cả khi `OK` |
| `NO POSITIVE CATCH` | Mảnh chỉ nằm yên nhờ ma sát, không có ngàm giữ |
| `snags on the way in` | Chỗ vướng nhẹ mà file của cụm đã ghi sẵn, không tính là lỗi |

Lệnh trả mã 0 khi không thấy lỗi, 1 khi có lỗi, 2 khi không kiểm tra được và do đó không có kết luận.

## Thư mục của một cụm

Hộp có nắp trong [`demo/`](demo/) là mẫu nhỏ nhất có đủ các file:

```
demo/
├── build.py          mã dựng cụm
├── params.json       các kích thước được phép đổi, kèm khoảng cho phép
├── test-pieces/      mẩu in thử của từng loại mối nối
└── out/              thư mục đưa cho lệnh check và trang xem
    ├── stl/              mỗi mảnh một file STL nhị phân, đơn vị mm, đặt đúng chỗ đã lắp, khớp ở góc 0
    ├── manifest.json     danh sách mảnh
    ├── kinematics.json   khớp và giới hạn góc
    └── build-order.json  thứ tự lắp
```

| File | Phải có | Nên biết |
|---|---|---|
| `manifest.json` | `parts`: mỗi mảnh có `name` và `file` | `copies` là 2 thì có thêm bản đối xứng bên phải, tên `R_…`; lớn hơn 2 thì chỉ thử một bản, và báo cáo nêu tên mảnh đó. `kind` là `shell` cho mảnh giáp: chỉ giáp mới được thử xem có tự tuột không; cụm không có giáp thì thử mọi mảnh có bước lắp. `what` ghi vật liệu ở đầu câu (`tough resin; …`, `steel pin …`), dùng để tính khối lượng. `press_fits` ghi các cặp ép chặt có chủ ý và thể tích chồng nhau |
| `kinematics.json` | `joints` (`parent`, `child`, `point`, `axis`), `bodies` (mỗi mảnh thuộc khối nào), `limits_deg` | Mảnh không có trong `bodies` bị báo lỗi. Có `sides` thì khớp có bên trái và bên phải, trừ khớp nằm ở giữa. `catch` khai ngàm bật của khớp: `parts` (hai mảnh), `until_deg`, `bend_mm`, `strain_percent`. Các khóa khác ở bảng dưới. Thiếu file này thì không thử chuyển động |
| `build-order.json` | `order`: mỗi bước có `step` (tên), `parts`, và `way_out_world` (hướng tháo thẳng) hoặc `path` (đường tháo nhiều đoạn, là các ma trận 4×4 tính từ chỗ đã lắp ra tới ngoài) | `snap` ghi ngàm phải uốn, bắt buộc có `bend_mm` và `strain_percent`. Nên ghi `pose_deg` (góc khớp lúc lắp) và `against` (mọi mảnh đang đứng đó). Không ghi `against` thì máy tự suy ra. Ghi mà sót một mảnh đã lắp trước đó thì mảnh ấy vẫn được thử thêm, và báo cáo nêu ở `NOT TESTED`, kèm tên và thể tích nếu bị đâm vào. Bước không ghi đường tháo thì không được thử. Bước có mảnh ở giữa thì mảnh `R_` của các mảnh đi cùng cũng đi theo, trừ khi `against` ghi rõ nó đang đứng đó, hoặc nó có bước lắp riêng (khi đó nó là vật cản nếu bước ấy đứng trước; báo cáo có nói). Điều ghi cho mảnh trái ở `snap`, `press_fit` và `against` cũng đúng cho mảnh `R_` của nó; muốn bên phải khác thì ghi riêng tên `R_…`. Bước chỉ lắp mảnh trái thì bên phải vẫn được thử với những mảnh giữa không đối xứng. `pose_deg` không ghi bên thì gập khớp ở bên của mảnh được lắp; góc vượt khoảng góc của khớp thì báo cáo nêu ở `NOT TESTED`. `parts_not_placed` là các mảnh để riêng, không bước nào lắp; ghi nhầm mảnh có lắp thì báo cáo không đạt, còn chỗ chồng của mảnh để riêng được nêu ở `NOT TESTED`. `limit_mm3` chỉ được nhỏ hơn 0,05 |

Các khóa dùng khi cần trong `kinematics.json`, cho cả chân, thân trên, tay và đầu:

| Khóa | Nghĩa |
|---|---|
| `servo`, `ratio` (trong khớp) | Tên mảnh servo kéo khớp này, để tính lực; số độ servo quay cho mỗi độ của khớp, không ghi là 1. Một góc xoay nhiều khớp mà chỉ một khớp có servo thì servo đó gánh cả các khớp kia. Nhiều khớp cùng ghi một mảnh servo thì lực của chúng được cộng lại ở cùng tư thế, thành một dòng như `a + b`; servo chỉ có một mà kéo cả hai bên thì ghi `(L+R)`. Khớp của trục servo ở thanh kéo cũng ghi được `servo` |
| `once` (trong khớp) | `true`: khớp chỉ có một, như eo, bụng, cổ. Không ghi thì máy tự suy: điểm khớp ở x = 0 và khối mang nó chỉ có một |
| `sign`, `drives` (cạnh `range` trong `limits_deg`) | `-1` đếm góc ngược chiều quay thuận quanh `axis` (quy tắc bàn tay phải); `{"a": 0.5, "b": 0.5}` là một góc xoay hai khớp cùng lúc, chiều ghi ngay trong số. Không ghi cả hai cùng lúc. Khoảng góc của gối viết xuống số âm cũng được: đầu xa tư thế thẳng hơn là đầu gập |
| `carried` | `{"khối": "khối mang nó"}`: khối gắn chặt vào khối khác. Khối không có khớp, cũng không có dòng ở đây thì đứng yên, và báo cáo ghi tên nó |
| `least_angle` | `[{"joint", "against", "at": [...], "least": [...]}]`: góc nhỏ nhất của một khớp theo góc của khớp kia. Lệnh `least` đo bảng này. Tư thế thấp hơn bảng được nâng lên rồi mới thử |
| `avoid` | `[{"pose": {"khớp": [từ, đến], ...}, "why": "..."}]`: vùng góc phần mềm phải tránh. Máy không thử bên trong, chỉ thử sát mép ngoài. Vùng chứa tư thế thẳng bị báo lỗi |
| `own_side_smallest_roll` | Góc dang hông nhỏ nhất của **từng chân** theo gối và góc gập hông của chính nó. Có bảng này thì bảng cũ `both_knees_alike` không được dùng. Báo cáo ghi đã dùng bảng nào (`roll rule of the hips`) |

**Tên không tự quyết định điều gì.** Chỉ các file chân có khóa `rods` mới lấy vài điều từ tên khi file không ghi: `hip_pitch` và `ankle_pitch` đếm ngược (`sign`), `knee` xoay `knee_upper` và `knee_lower` mỗi khớp một nửa (`drives`), các khối `flange`, `servo_knee`, `servo_ankle_…` đi theo đùi và ống chân (`carried`), tên mảnh servo của từng thanh kéo và của eo (`servo`). Lần nào dùng tới, báo cáo cũng nêu ở `NOT TESTED`.

Muốn được thử nhiều khớp cùng lúc thì dùng đúng các tên khớp: `hip_pitch`, `hip_roll`, `knee`, `ankle_pitch`, `ankle_roll`, `waist_yaw`, `crunch`, `neck_yaw`, `neck_pitch`, `shoulder_pitch`, `shoulder_roll`, `arm_twist`, `elbow`, `wrist`. Khớp mang tên khác vẫn được gập cùng từng khớp còn lại, nhưng chỉ ở hai đầu khoảng góc; báo cáo ghi tên các khớp đó. Khớp có hai bên thì bên trái và bên phải được gập cùng lúc tới cùng một góc, và tới hai đầu ngược nhau. Báo cáo cũng ghi cặp khớp nào chưa hề được gập cùng lúc ở mức đang chạy, tính từ các tư thế đã thử thật. Tên khớp được có dấu chấm, trừ `L.` và `R.` ở đầu, vì đó là bên trái và bên phải.

`kinematics.json` tự mâu thuẫn hoặc thiếu khóa thì bị từ chối kèm lý do (mã thoát 2): `sign` cạnh `drives`, `range` viết từ lớn tới nhỏ, trục dài 0, tên khớp hoặc khối không có, một góc xoay cả khớp ở giữa lẫn khớp hai bên, thanh kéo thiếu `on_horn`, một mảnh nằm ở hai khối. Cả ba file đều bị từ chối nếu một khóa được ghi hai lần trong cùng một mục, vì JSON chỉ giữ lần sau mà không báo.

Không dùng ốc vít, ren hay keo. Lệnh `check` tìm các từ này trong mọi câu của ba file.

## Bắt đầu một cụm mới

Ví dụ cụm tay, đặt ở `docs/R&D/tay`:

1. Chép mẫu, bỏ kết quả cũ:

   ```bash
   cp -r "docs/R&D/workbench/demo" "docs/R&D/tay"
   rm -r "docs/R&D/tay/out" "docs/R&D/tay/test-pieces"
   ```

2. Dựng và kiểm tra ngay, trước khi vẽ gì mới, để chắc bản chép chạy được. `build.py` tự tìm thư mục `workbench`, không phải sửa gì, miễn là cụm nằm trong `docs/R&D/`:

   ```bash
   "$VIPLA_PY" "docs/R&D/tay/build.py"
   "$VIPLA_PY" "docs/R&D/workbench/wb.py" check "docs/R&D/tay/out"
   ```

3. Thay hình trong `shapes()`, tên và mô tả mảnh trong `build()`, thứ tự lắp trong `WAYS` và `_order()`, các kích thước trong `params.json`. Phần kiểm tra thành mỏng trong `checked()` là của riêng cái hộp, phải viết lại cho cụm mới.
4. Lấy mối nối từ `wb/joints.py`: chốt xẻ, chốt ép, cặp chốt thép, khóa một phần tư vòng, ngón bật, khay servo. Hàm `prove()` thử mối nối đó có lắp vào được và giữ được không.
5. Dựng lại và chạy `check` sau mỗi thay đổi, chạy `check --full` khi xong.

Muốn dựng thử một cỡ khác mà không đụng tới `out/`, ghi cỡ đó vào một file rồi chỉ chỗ xuất:

```bash
echo '{"width": 50}' > env/cache/workbench/thu.json
"$VIPLA_PY" "docs/R&D/workbench/demo/build.py" --params env/cache/workbench/thu.json --out env/cache/workbench/thu
```

## Công cụ này không thử những gì

- **Chưa in thử.** Chưa có mảnh nào được in để so với các con số ở đây.
- **Bề dày thành:** lệnh `check` không đo. Thành cần ít nhất 0,6 mm. Hộp mẫu tự từ chối bộ số làm thành mỏng hơn mức này; cụm mới phải tự viết phần đó.
- **Quãng giữa các góc khớp:** chỉ thử ở từng góc. Kiểm tra đầy đủ gập một khớp mỗi lần cách nhau nhiều nhất 5°, gập hai khớp cùng lúc cách nhau nhiều nhất 15°, hai bên như nhau. Một thanh mỏng có thể chạm ở giữa hai góc mà máy không thấy. Kiểm tra nhanh thử ít góc hơn nhiều. Báo cáo ghi bước góc lớn nhất ở `NOT TESTED`.
- **Khe hở lúc đang chuyển động:** khe chỉ được đo khi robot đứng thẳng. Lúc khớp gập, máy chỉ biết có chạm hay không.
- **Gập gối mà hông không dang đủ, và các vùng góc bị cấm:** góc dang nhỏ hơn bảng của cụm không được thử vì hai chân có thể chạm nhau; tư thế được nâng lên tới mức của bảng, hoặc bị bỏ nếu cụm chỉ có bảng cũ. `least_angle` và `avoid` cũng vậy. Phần điều khiển robot phải tự giữ đúng các bảng này.
- **Mảnh tuột do xoay hoặc do uốn:** chỉ thử dời, lúc robot đứng thẳng. Mảnh khung không được thử.
- **Ngàm:** số uốn và độ giãn lấy theo lời khai trong file của cụm. Chưa tính lực bấm, ngàm mỏi hay nhựa chảy dần theo thời gian.
- **Lắp ráp:** chưa thử chỗ cho ngón tay và dụng cụ, chưa thử dây điện. Bước nào không ghi đường tháo thì được nêu là chưa thử. Bước mà chưa có mảnh nào đứng đó cũng được nêu ở `NOT TESTED`, vì không có gì để thử. Bước đưa nhiều mảnh mới vào cùng lúc thì máy chỉ thử tách chúng ra theo đường thẳng; không tách được thì nêu ở `NOT TESTED`, còn mảnh nằm trong khoang kín của mảnh khác là lỗi.
- **Servo:** chỉ tính trọng lượng của cụm khi chân treo, chưa tính lúc đứng, bước hay tăng tốc. Servo nào không tính được, khớp nào chưa ghi servo và mảnh nào không được cân đều có tên ở `NOT TESTED`.
- **Sai số in và độ rơ của bánh răng.**
- **Chỗ chồng đã ghi sẵn** trong `press_fits` hoặc `check.json` được coi là có chủ ý. Ghi thêm vào đó là chấp nhận chỗ chồng ấy.
- **Từ cấm** được tìm theo mặt chữ: "không có ốc vít" cũng bị nêu, còn tên hãng hay từ lạ có thể lọt. Người đọc quyết định.

## Chạy bài thử của bộ công cụ

```bash
(cd "docs/R&D/workbench/tests" && "$VIPLA_PY" -m pytest -q)
node --test docs/R\&D/workbench/tests/*.mjs
```

Dòng đầu gồm 1.161 bài. Chia bốn nhóm chạy cùng lúc thì mất hơn 6 phút; chạy một lượt thì lâu hơn, thời gian bốn nhóm cộng lại gần 15 phút. Nó cần bản chép thân dưới trong `env/cache/workbench/reference/`. Dòng sau thử phần mã của trang, chỉ mất vài giây.

## Trang xem 3D

```bash
"$VIPLA_PY" "docs/R&D/workbench/wb.py" serve "docs/R&D/lower-body/out"
```

Lệnh in ra địa chỉ, thường là `http://127.0.0.1:8777/`. Mở địa chỉ đó bằng Chrome. Trang chỉ chạy trên máy này và không cần mạng. Bấm Ctrl+C trong cửa sổ lệnh để tắt. Nếu cổng 8777 đang bận, thêm `--port 8790`. Máy đang bận việc khác thì thêm `--jobs 2`; không ghi thì trang dùng tới 6 tiến trình. Muốn thử với cụm nhỏ thì thay thư mục bằng `docs/R&D/workbench/demo/out`.

**Xoay và chọn.** Kéo chuột để xoay, lăn chuột để phóng, kéo chuột phải để dời. Bấm vào mảnh để chọn, giữ Ctrl để chọn thêm. Nút **Vừa khung** (phím F) đưa phần đang chọn vào giữa.

**Dùng bàn phím.** Phím Tab đi qua các nút, Enter để bấm, Esc đóng công cụ đang mở và trở về nút của nó. Ghi chú đang viết dở thì Esc không đóng. Khi hình đang được chọn: phím mũi tên để dời, Shift và mũi tên để xoay, cộng và trừ để phóng, Enter để bấm vào chỗ dấu chữ thập ở giữa hình.

| Muốn làm gì | Ở đâu |
|---|---|
| Tìm mảnh | Ô **Tìm mảnh** bên trái, gõ tiếng Việt ("nắp gối") hoặc tên trong file |
| Ẩn, xem riêng, nhìn xuyên | Chọn mảnh rồi bấm **Ẩn**, **Hiện riêng**, **Trong suốt**; **Hiện tất cả** để trở lại |
| Xoay khớp | Thanh kéo bên phải, hoặc nút **Thẳng**, **Bước**, **Gập gối**, **Dang chân**. Mảnh chạm nhau hiện đỏ và có danh sách ở **Chỗ chạm**; dưới đó là **Lực servo** |
| Cắt lớp | **Cắt lớp**: X, Y, Z hoặc **Theo mặt bấm**. Không thấy phần tô thì bấm **Nhìn vào mặt cắt** |
| Đo | **Đo**: hai điểm; đường kính (bấm ba điểm quanh mép lỗ); khe nhỏ nhất giữa hai mảnh |
| Tách rời | **Tách rời**, kéo thanh trượt |
| Xem cách lắp | **Bước lắp**: chạy, lùi, tới. Dòng đầu đếm số bước thông, vướng và chưa thử được. Số của các bước cần xem là nút bấm, bấm vào để tới bước đó |
| So với ảnh concept | **Concept**: chọn góc máy, kéo thanh độ rõ. Xoay hình thì lớp ảnh tắt |
| Đổi kích thước | **Thông số**: gõ số rồi bấm **Dựng bản mới**. Chỉ dùng được với cụm có `params.json`; thân dưới chưa có |
| Ghi chỗ cần sửa | **Ghi chú**: bấm vào chỗ đó, viết, lưu. Ảnh đang xem được lưu kèm |
| Giữ lại một bản, so hai bản | **Bản lưu**: đặt tên rồi bấm **Lưu bản đang mở**. **So sánh** tô cam các mảnh khác nhau. **Khôi phục** mở bản đó trong thư mục mới, cụm gốc không đổi. **Xóa** phải bấm hai lần |
| Mở file lưới có sẵn, lấy file in | **Bản lưu**, mục **Nhập lưới** (STL, OBJ, 3MF) và mục **Xuất file in** (3MF, STL) |
| Khoét, đắp thêm, đặt mối nối | **Sửa tay**: bấm vào mặt cần sửa, chọn hình và cỡ. Trang vẽ thử trước; bấm **Áp dụng** thì ra một bản mới kèm kiểm tra nhanh. **Hoàn tác** để bỏ chỗ sửa cuối |
| Xếp mảnh lên khay, tìm chỗ quá mỏng | **Bàn in**: gõ khổ in của máy. Chấm đỏ là chỗ mỏng hơn 0,6 mm. Bấm vào một mảnh để xem mặt úp và đổi hướng đặt |
| Xem một mảnh uốn có gãy không | **Độ bền**: bấm chỗ được giữ, bấm chỗ bị đẩy, gõ độ uốn hoặc lực, bấm **Tính**. Trang tô màu chỗ căng nhất và so với mức 4 % |

Ghi chú nằm trong `docs/R&D/workbench/notes/`, không đưa lên GitHub. Phiên Claude Code đọc các ghi chú chưa làm bằng lệnh:

```bash
"$VIPLA_PY" "docs/R&D/workbench/wb.py" notes --open
```

Sau khi dựng lại mảnh, bấm **Nạp lại** để xem hình mới.

**Cần nhớ**
- Mọi kết quả là ước tính trên máy, chưa in thử.
- Trang không sửa thư mục cụm gốc. Đổi thông số luôn ra một bản mới; **Về bản gốc** để quay lại.
- Bản dựng, bản nhập và bản xuất cũ nhất tự xóa khi bộ nhớ đệm đầy 600 MB. Muốn giữ thì lưu lại ở **Bản lưu**.
- Trang chưa có khổ in của máy nào. Khổ trong ảnh `bed.png` chỉ là ví dụ. Cách xếp trên khay cũng chỉ để xem, chưa xuất ra được.
- Ô số nhận cả dấu phẩy lẫn dấu chấm: 2,5 và 2.5 là một.
- Rời một bản bằng **Hoàn tác** hay **Về bản gốc** không làm mất nó: mở lại ở **Bản lưu**, mục **Bản tạm gần đây**.
- **Xuất file in** bỏ đồ mua sẵn ra và nêu tên chúng. Cần file của món nào thì chọn món đó rồi xuất phần đang chọn.
- "Vướng nhẹ đã ghi sẵn" là chỗ vướng đã có trong `build-order.json`, không tính là lỗi. "Chưa thử được" nghĩa là chưa biết có vướng hay không.
- Tên mảnh, mô tả mảnh và tên bước lắp là tiếng Anh vì lấy nguyên từ file của cụm.
- **Đường kính** của chốt rất mảnh có khi không đo được. Trang nói rõ là không đo được, không đưa số sai.

Ảnh chụp từng công cụ nằm trong [`shots/`](shots/); `robot.png` là khung cả con robot. Các ảnh này chụp giao diện trước ngày 24/12 17:15; giao diện mới (chế độ Trình diễn và Kỹ thuật) sẽ chụp lại sau khi thử trên điện thoại thật.
